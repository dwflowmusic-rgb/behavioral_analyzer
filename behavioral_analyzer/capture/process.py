"""
ProcessMonitor - Monitor de metadados de processos.

Utiliza psutil para coletar metadados de execução sem requerer privilégios
elevados: CPU, memória, threads, bibliotecas carregadas e processos filhos.
"""

import time
import threading
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path

try:
    import psutil
except ImportError:
    raise ImportError(
        "psutil é requerido para ProcessMonitor. "
        "Instale via: pip install psutil"
    )

from behavioral_analyzer.capture.base import Monitor, MonitorStartError, MonitorStopError
from behavioral_analyzer.domain.eventos import (
    EventoMetadadosProcesso,
    EventoCarregamentoBiblioteca,
    EventoBase,
)


class ProcessMonitor(Monitor):
    """
    Monitor de metadados de processos usando psutil.
    
    Captura periodicamente snapshots de uso de recursos (CPU, memória, threads)
    e detecta bibliotecas carregadas e processos filhos spawned.
    
    Não requer privilégios elevados pois apenas observa processo já existente.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Inicializa ProcessMonitor.
        
        Args:
            config: Configuração contendo:
                - pid: PID do processo target (obrigatório)
                - intervalo_sampling_segundos: Intervalo de sampling (default: 1.0)
                - capturar_bibliotecas: Se deve enumerar bibliotecas (default: True)
                - capturar_processos_filhos: Se deve rastrear filhos (default: True)
        """
        super().__init__(config)
        
        self.pid: Optional[int] = config.get('pid')
        self.intervalo_sampling = config.get('intervalo_sampling_segundos', 1.0)
        self.capturar_bibliotecas = config.get('capturar_bibliotecas', True)
        self.capturar_processos_filhos = config.get('capturar_processos_filhos', True)
        
        self._process: Optional[psutil.Process] = None
        self._thread_sampling: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._bibliotecas_iniciais: set = set()
    
    def setup(self) -> None:
        """
        Prepara monitor validando que processo target existe.
        
        Raises:
            MonitorSetupError: Se PID não fornecido ou processo não existe
        """
        if self.pid is None:
            raise MonitorStartError(
                "PID do processo target é obrigatório para ProcessMonitor"
            )
        
        try:
            self._process = psutil.Process(self.pid)
            # Valida que processo existe e está acessível
            self._process.status()
        except psutil.NoSuchProcess:
            raise MonitorStartError(
                f"Processo com PID {self.pid} não existe"
            )
        except psutil.AccessDenied:
            raise MonitorStartError(
                f"Acesso negado ao processo PID {self.pid}. "
                "Pode requerer privilégios elevados."
            )
    
    def start(self) -> None:
        """
        Inicia captura de metadados em background.
        
        Cria thread daemon que executa loop de sampling periódico.
        Também captura bibliotecas inicialmente carregadas se habilitado.
        """
        self._stop_event.clear()
        
        # Captura bibliotecas iniciais se habilitado
        if self.capturar_bibliotecas:
            self._capturar_bibliotecas_iniciais()
        
        # Inicia thread de sampling
        self._thread_sampling = threading.Thread(
            target=self._loop_sampling,
            daemon=True,
            name="ProcessMonitor-Sampling"
        )
        self._thread_sampling.start()
        self._is_running = True
    
    def stop(self) -> None:
        """
        Finaliza captura gracefully.
        
        Sinaliza thread de sampling para parar e aguarda até 5 segundos.
        """
        self._stop_event.set()
        
        if self._thread_sampling and self._thread_sampling.is_alive():
            self._thread_sampling.join(timeout=5.0)
            
            if self._thread_sampling.is_alive():
                # Thread não finalizou no timeout, mas continua como daemon
                import structlog
                logger = structlog.get_logger()
                logger.warning(
                    "Thread de sampling não finalizou no timeout",
                    timeout_segundos=5.0
                )
        
        self._is_running = False
    
    def get_events(self) -> List[EventoBase]:
        """
        Retorna eventos capturados.
        
        Returns:
            Lista de EventoMetadadosProcesso e EventoCarregamentoBiblioteca
        """
        return self._eventos.copy()
    
    def cleanup(self) -> None:
        """Cleanup - ProcessMonitor não modifica estado do sistema."""
        pass
    
    def _capturar_bibliotecas_iniciais(self) -> None:
        """
        Captura bibliotecas carregadas no momento inicial.
        
        Gera EventoCarregamentoBiblioteca para cada DLL/SO detectado.
        """
        try:
            # memory_maps() retorna informações de mapeamentos de memória
            # incluindo bibliotecas compartilhadas
            maps = self._process.memory_maps()
            
            for mmap in maps:
                path = Path(mmap.path)
                
                # Filtra apenas bibliotecas dinâmicas
                if path.suffix.lower() in ['.dll', '.so', '.dylib']:
                    self._bibliotecas_iniciais.add(str(path))
                    
                    evento = EventoCarregamentoBiblioteca(
                        timestamp=datetime.now(),
                        nome_biblioteca=path.name,
                        path_completo=str(path),
                        versao=self._extrair_versao_biblioteca(path)
                    )
                    self._eventos.append(evento)
        
        except (psutil.AccessDenied, psutil.NoSuchProcess) as e:
            import structlog
            logger = structlog.get_logger()
            logger.warning(
                "Não foi possível enumerar bibliotecas",
                erro=str(e)
            )
    
    def _extrair_versao_biblioteca(self, path: Path) -> Optional[str]:
        """
        Tenta extrair versão de biblioteca de metadata de arquivo.
        
        Args:
            path: Path da biblioteca
            
        Returns:
            String de versão ou None se não disponível
        """
        # TODO: Implementar extração de versão de DLL/SO
        # Windows: pode usar win32api.GetFileVersionInfo
        # Linux: parsing de versioned symlinks ou readelf
        return None
    
    def _loop_sampling(self) -> None:
        """
        Loop principal de sampling executado em thread daemon.
        
        Captura snapshots periódicos de metadados até stop_event ser sinalizado.
        """
        import structlog
        logger = structlog.get_logger()
        
        while not self._stop_event.is_set():
            try:
                # Verifica se processo ainda existe
                if not self._process.is_running():
                    logger.info(
                        "Processo target finalizou, parando sampling",
                        pid=self.pid
                    )
                    break
                
                # Captura snapshot de metadados
                snapshot = self._capturar_snapshot()
                if snapshot:
                    self._eventos.append(snapshot)
                
                # Detecta novas bibliotecas carregadas
                if self.capturar_bibliotecas:
                    self._detectar_novas_bibliotecas()
                
                # Detecta processos filhos
                if self.capturar_processos_filhos:
                    self._detectar_processos_filhos()
                
                # Aguarda intervalo de sampling ou até stop_event
                self._stop_event.wait(self.intervalo_sampling)
            
            except psutil.NoSuchProcess:
                logger.info("Processo target finalizou durante sampling")
                break
            
            except Exception as e:
                logger.error(
                    "Erro durante sampling de processo",
                    erro=str(e),
                    tipo_erro=type(e).__name__
                )
                # Continua sampling mesmo com erro
    
    def _capturar_snapshot(self) -> Optional[EventoMetadadosProcesso]:
        """
        Captura snapshot atual de metadados do processo.
        
        Returns:
            EventoMetadadosProcesso ou None se captura falhou
        """
        try:
            # cpu_percent() deve ser chamado com intervalo para medição precisa
            # Como estamos em loop, a medição é relativa ao último call
            cpu_percent = self._process.cpu_percent(interval=None)
            
            # memory_info() retorna informações de memória
            mem_info = self._process.memory_info()
            memoria_mb = mem_info.rss / (1024 * 1024)  # Converter bytes para MB
            
            # num_threads() retorna número de threads
            threads_ativas = self._process.num_threads()
            
            # Conta processos filhos se habilitado
            processos_filhos = None
            if self.capturar_processos_filhos:
                try:
                    filhos = self._process.children(recursive=False)
                    processos_filhos = len(filhos)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            return EventoMetadadosProcesso(
                timestamp=datetime.now(),
                cpu_percent=cpu_percent,
                memoria_mb=memoria_mb,
                threads_ativas=threads_ativas,
                processos_filhos=processos_filhos
            )
        
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            import structlog
            logger = structlog.get_logger()
            logger.warning(
                "Falha ao capturar snapshot",
                erro=str(e)
            )
            return None
    
    def _detectar_novas_bibliotecas(self) -> None:
        """
        Detecta bibliotecas carregadas desde última verificação.
        
        Gera eventos para bibliotecas não vistas anteriormente.
        """
        try:
            maps = self._process.memory_maps()
            
            for mmap in maps:
                path = Path(mmap.path)
                
                if path.suffix.lower() in ['.dll', '.so', '.dylib']:
                    path_str = str(path)
                    
                    # Só gera evento se biblioteca é nova
                    if path_str not in self._bibliotecas_iniciais:
                        self._bibliotecas_iniciais.add(path_str)
                        
                        evento = EventoCarregamentoBiblioteca(
                            timestamp=datetime.now(),
                            nome_biblioteca=path.name,
                            path_completo=path_str,
                            versao=self._extrair_versao_biblioteca(path)
                        )
                        self._eventos.append(evento)
        
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            pass  # Silencia erros de acesso
    
    def _detectar_processos_filhos(self) -> None:
        """
        Detecta spawning de processos filhos.
        
        TODO: Implementar tracking de processos filhos com eventos dedicados.
        Por ora, apenas contabilizado em processos_filhos do snapshot.
        """
        # Implementação futura: criar EventoProcessoFilho quando novo filho detectado
        pass
