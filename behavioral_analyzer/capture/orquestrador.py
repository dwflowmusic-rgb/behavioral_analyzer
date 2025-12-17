"""
CaptureOrchestrator - Orquestrador do ciclo de vida de captura.

Coordena múltiplos monitors, lança aplicação target, aguarda término,
coleta eventos com chunking automático e trata erros robustamente.
"""

import subprocess
import time
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import structlog

from behavioral_analyzer.capture.base import Monitor, MonitorSetupError, MonitorStartError
from behavioral_analyzer.domain.eventos import EventoBase
from behavioral_analyzer.domain.configuracao import ConfiguracaoGeral


class TargetApplicationCrashError(Exception):
    """Aplicação target terminou prematuramente."""
    pass


class CaptureOrchestrator:
    """
    Orquestrador mestre do processo de captura.
    
    Responsável por:
    - Validar ferramentas necessárias
    - Configurar e iniciar monitors
    - Lançar aplicação target
    - Aguardar condição de término
    - Finalizar monitors e coletar eventos
    - Persistir eventos em JSONL com chunking automático
    - Cleanup robusto mesmo em caso de falhas
    """
    
    def __init__(self, config: ConfiguracaoGeral):
        """
        Inicializa orquestrador.
        
        Args:
            config: Configuração geral do framework
        """
        self.config = config
        self.logger = structlog.get_logger()
        
        self._monitors: Dict[str, Monitor] = {}
        self._processo_target: Optional[subprocess.Popen] = None
        self._pid_target: Optional[int] = None
    
    def executar(self) -> Path:
        """
        Executa captura completa coordenando todo ciclo de vida.
        
        Returns:
            Path do diretório contendo arquivos JSONL de eventos
            
        Raises:
            MonitorSetupError: Se monitors não podem ser configurados
            TargetApplicationCrashError: Se aplicação crasha durante captura
        """
        timestamp_inicio = datetime.now()
        
        try:
            # 1. Validar ferramentas
            self.logger.info("Validando disponibilidade de ferramentas")
            self._validar_ferramentas()
            
            # 2. Lançar aplicação target primeiro para obter PID
            self.logger.info(
                "Lançando aplicação target",
                executavel=str(self.config.executavel_target)
            )
            self._lancar_aplicacao_target()
            
            # 3. Configurar monitors com PID
            self.logger.info("Configurando monitors")
            self._configurar_monitors()
            
            # 4. Iniciar monitors em paralelo
            self.logger.info(
                "Iniciando monitors",
                monitors=list(self._monitors.keys())
            )
            self._iniciar_monitors()
            
            # 5. Aguardar condição de término
            duracao_config = self.config.captura.duracao_segundos
            
            if duracao_config:
                self.logger.info(
                    "Aguardando duração configurada",
                    segundos=duracao_config
                )
                self._aguardar_com_polling(duracao_config)
            else:
                self.logger.info("Aguardando processo target finalizar naturalmente")
                self._aguardar_processo_finalizar()
            
            # 6. Finalizar monitors
            self.logger.info("Finalizando monitors")
            self._finalizar_monitors()
            
            # 7. Coletar e persistir eventos
            self.logger.info("Coletando eventos de monitors")
            eventos = self._coletar_eventos()
            
            self.logger.info(
                "Persistindo eventos",
                total_eventos=len(eventos)
            )
            output_dir = self._persistir_eventos_com_chunking(eventos)
            
            # 8. Cleanup
            self.logger.info("Executando cleanup")
            self._cleanup()
            
            # Salva metadata de captura
            self._salvar_metadata(
                output_dir,
                timestamp_inicio,
                datetime.now(),
                len(eventos)
            )
            
            return output_dir
        
        except Exception as e:
            self.logger.error(
                "Erro durante captura",
                erro=str(e),
                tipo_erro=type(e).__name__
            )
            # Tenta cleanup mesmo em caso de erro
            try:
                self._cleanup()
            except:
                pass
            raise
    
    def _validar_ferramentas(self) -> None:
        """
        Valida que ferramentas necessárias estão disponíveis.
        
        Verifica executável target existe e monitors habilitados podem operar.
        """
        # Valida executável target
        if not self.config.executavel_target:
            raise MonitorSetupError("executavel_target não especificado")
        
        if not self.config.executavel_target.exists():
            raise MonitorSetupError(
                f"Executável target não encontrado: {self.config.executavel_target}"
            )
        
        if not self.config.executavel_target.is_file():
            raise MonitorSetupError(
                f"executavel_target não é arquivo: {self.config.executavel_target}"
            )
    
    def _lancar_aplicacao_target(self) -> None:
        """
        Lança aplicação target via subprocess.
        
        Captura PID para passar aos monitors.
        
        Raises:
            MonitorStartError: Se aplicação não pode ser lançada
        """
        cmd = [str(self.config.executavel_target)] + self.config.args_target
        
        try:
            self._processo_target = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            self._pid_target = self._processo_target.pid
            
            # Aguarda brevemente para garantir processo iniciou
            time.sleep(1)
            
            # Verifica se processo não crashou imediatamente
            if self._processo_target.poll() is not None:
                stdout, stderr = self._processo_target.communicate(timeout=1)
                raise MonitorStartError(
                    f"Aplicação target terminou imediatamente. "
                    f"Exit code: {self._processo_target.returncode}. "
                    f"Stderr: {stderr.decode('utf-8', errors='ignore')[:200]}"
                )
            
            self.logger.info(
                "Aplicação target lançada",
                pid=self._pid_target
            )
        
        except FileNotFoundError:
            raise MonitorStartError(
                f"Executável não encontrado: {self.config.executavel_target}"
            )
        except Exception as e:
            raise MonitorStartError(
                f"Falha ao lançar aplicação: {e}"
            )
    
    def _configurar_monitors(self) -> None:
        """
        Configura monitors habilitados.
        
        Instancia monitors baseado em configuração, passando PID target.
        """
        monitors_habilitados = self.config.captura.monitors_habilitados
        
        for monitor_nome in monitors_habilitados:
            try:
                if monitor_nome == 'network':
                    from behavioral_analyzer.capture.network import NetworkMonitor
                    monitor_config = {
                        'porta': self.config.captura.network.porta,
                        'modo_transparente': self.config.captura.network.modo_transparente,
                        'filtros_incluir': self.config.captura.network.filtros_incluir,
                        'filtros_excluir': self.config.captura.network.filtros_excluir,
                        'tamanho_maximo_corpo_kb': self.config.captura.network.tamanho_maximo_corpo_kb,
                    }
                    monitor = NetworkMonitor(monitor_config)
                
                elif monitor_nome == 'filesystem':
                    from behavioral_analyzer.capture.filesystem import FilesystemMonitor
                    monitor_config = {
                        'pid': self._pid_target,
                        'ignorar_patterns': self.config.captura.filesystem.ignorar_patterns,
                        'ferramentas_preferencia': self.config.captura.filesystem.ferramentas_preferencia,
                        'path_procmon': self.config.captura.filesystem.path_procmon,
                    }
                    monitor = FilesystemMonitor(monitor_config)
                
                elif monitor_nome == 'process':
                    from behavioral_analyzer.capture.process import ProcessMonitor
                    monitor_config = {
                        'pid': self._pid_target,
                        'intervalo_sampling_segundos': self.config.captura.process.intervalo_sampling_segundos,
                        'capturar_bibliotecas': self.config.captura.process.capturar_bibliotecas,
                        'capturar_processos_filhos': self.config.captura.process.capturar_processos_filhos,
                    }
                    monitor = ProcessMonitor(monitor_config)
                
                else:
                    self.logger.warning(
                        "Monitor desconhecido ignorado",
                        monitor=monitor_nome
                    )
                    continue
                
                # Setup do monitor
                monitor.setup()
                self._monitors[monitor_nome] = monitor
            
            except Exception as e:
                self.logger.error(
                    "Falha ao configurar monitor",
                    monitor=monitor_nome,
                    erro=str(e)
                )
                # Continua com outros monitors
    
    def _iniciar_monitors(self) -> None:
        """
        Inicia todos os monitors em paralelo.
        
        Usa ThreadPoolExecutor para iniciar simultaneamente.
        """
        with ThreadPoolExecutor(max_workers=len(self._monitors)) as executor:
            futures = {}
            
            for nome, monitor in self._monitors.items():
                future = executor.submit(monitor.start)
                futures[future] = nome
            
            # Aguarda todos iniciarem
            for future in as_completed(futures, timeout=30):
                nome = futures[future]
                try:
                    future.result()
                    self.logger.info("Monitor iniciado", monitor=nome)
                except Exception as e:
                    self.logger.error(
                        "Erro ao iniciar monitor",
                        monitor=nome,
                        erro=str(e)
                    )
    
    def _aguardar_com_polling(self, duracao_segundos: int) -> None:
        """
        Aguarda duração configurada com polling do processo.
        
        Verifica periodicamente se processo target ainda está vivo.
        
        Args:
            duracao_segundos: Duração para aguardar
            
        Raises:
            TargetApplicationCrashError: Se processo termina prematuramente
        """
        tempo_decorrido = 0
        intervalo_polling = 1  # Verifica a cada segundo
        
        while tempo_decorrido < duracao_segundos:
            # Verifica se processo ainda está vivo
            if self._processo_target.poll() is not None:
                raise TargetApplicationCrashError(
                    f"Aplicação target terminou após {tempo_decorrido}s. "
                    f"Exit code: {self._processo_target.returncode}"
                )
            
            time.sleep(intervalo_polling)
            tempo_decorrido += intervalo_polling
    
    def _aguardar_processo_finalizar(self) -> None:
        """Aguarda processo target finalizar naturalmente."""
        self._processo_target.wait()
    
    def _finalizar_monitors(self) -> None:
        """
        Finaliza todos monitors em ordem reversa de início.
        
        Respeita possíveis dependências entre monitors.
        """
        # Ordem reversa de inicialização
        for nome in reversed(list(self._monitors.keys())):
            monitor = self._monitors[nome]
            try:
                monitor.stop()
                self.logger.info("Monitor finalizado", monitor=nome)
            except Exception as e:
                self.logger.error(
                    "Erro ao finalizar monitor",
                    monitor=nome,
                    erro=str(e)
                )
    
    def _coletar_eventos(self) -> List[EventoBase]:
        """
        Coleta eventos de todos monitors e mescla cronologicamente.
        
        Returns:
            Lista consolidada de eventos ordenados por timestamp
        """
        eventos_consolidados = []
        
        for nome, monitor in self._monitors.items():
            try:
                eventos = monitor.get_events()
                eventos_consolidados.extend(eventos)
                
                self.logger.info(
                    "Eventos coletados de monitor",
                    monitor=nome,
                    quantidade=len(eventos)
                )
            except Exception as e:
                self.logger.error(
                    "Erro ao coletar eventos de monitor",
                    monitor=nome,
                    erro=str(e)
                )
        
        # Ordena cronologicamente por timestamp
        eventos_consolidados.sort(key=lambda e: e.timestamp)
        
        return eventos_consolidados
    
    def _persistir_eventos_com_chunking(
        self,
        eventos: List[EventoBase]
    ) -> Path:
        """
        Persiste eventos em arquivos JSONL com chunking automático.
        
        Particiona em múltiplos arquivos ao atingir limite de tamanho
        conforme otimização proposta (100MB/chunk).
        
        Args:
            eventos: Lista de eventos a persistir
            
        Returns:
            Path do diretório contendo chunks
        """
        # Cria diretório de output com timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = self.config.output_dir / f"capture_{timestamp}"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        tamanho_chunk_bytes = self.config.captura.tamanho_chunk_eventos_mb * 1024 * 1024
        
        chunk_numero = 1
        tamanho_atual = 0
        linhas_chunk = []
        
        for evento in eventos:
            # Serializa evento para JSON
            linha_json = evento.model_dump_json() + '\n'
            tamanho_linha = len(linha_json.encode('utf-8'))
            
            # Se chunk atual + nova linha excede limite, salva chunk
            if tamanho_atual + tamanho_linha > tamanho_chunk_bytes and linhas_chunk:
                self._salvar_chunk(output_dir, chunk_numero, linhas_chunk)
                chunk_numero += 1
                tamanho_atual = 0
                linhas_chunk = []
            
            linhas_chunk.append(linha_json)
            tamanho_atual += tamanho_linha
        
        # Salva chunk final
        if linhas_chunk:
            self._salvar_chunk(output_dir, chunk_numero, linhas_chunk)
        
        self.logger.info(
            "Eventos persistidos com chunking",
            output_dir=str(output_dir),
            total_chunks=chunk_numero,
            total_eventos=len(eventos)
        )
        
        return output_dir
    
    def _salvar_chunk(
        self,
        output_dir: Path,
        numero: int,
        linhas: List[str]
    ) -> None:
        """
        Salva chunk individual usando atomic write pattern.
        
        Args:
            output_dir: Diretório de output
            numero: Número do chunk
            linhas: Linhas JSON para escrever
        """
        arquivo_chunk = output_dir / f"eventos_{numero:03d}.jsonl"
        arquivo_temp = arquivo_chunk.with_suffix('.tmp')
        
        # Escreve para temp
        arquivo_temp.write_text(''.join(linhas), encoding='utf-8')
        
        # Atomic rename
        arquivo_temp.rename(arquivo_chunk)
        
        self.logger.debug(
            "Chunk salvo",
            arquivo=arquivo_chunk.name,
            linhas=len(linhas)
        )
    
    def _salvar_metadata(
        self,
        output_dir: Path,
        timestamp_inicio: datetime,
        timestamp_fim: datetime,
        total_eventos: int
    ) -> None:
        """
        Salva metadata de captura.
        
        Args:
            output_dir: Diretório de output
            timestamp_inicio: Timestamp de início
            timestamp_fim: Timestamp de fim
            total_eventos: Total de eventos capturados
        """
        metadata = {
            'timestamp_inicio': timestamp_inicio.isoformat(),
            'timestamp_fim': timestamp_fim.isoformat(),
            'duracao_segundos': (timestamp_fim - timestamp_inicio).total_seconds(),
            'total_eventos': total_eventos,
            'monitors_usados': list(self._monitors.keys()),
            'executavel_target': str(self.config.executavel_target),
            'args_target': self.config.args_target,
            'pid_target': self._pid_target,
            'exit_code': self._processo_target.returncode if self._processo_target else None,
        }
        
        arquivo_metadata = output_dir / "metadata.json"
        arquivo_metadata.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False),
            encoding='utf-8'
        )
    
    def _cleanup(self) -> None:
        """
        Cleanup robusto de todos os monitors.
        
        Executa cleanup mesmo se alguns falharem, acumulando erros.
        """
        erros_cleanup = []
        
        for nome, monitor in self._monitors.items():
            try:
                monitor.cleanup()
                self.logger.debug("Cleanup executado", monitor=nome)
            except Exception as e:
                erros_cleanup.append((nome, str(e)))
                self.logger.warning(
                    "Erro durante cleanup de monitor",
                    monitor=nome,
                    erro=str(e)
                )
        
        if erros_cleanup:
            self.logger.warning(
                "Cleanup completado com erros",
                erros=erros_cleanup
            )
