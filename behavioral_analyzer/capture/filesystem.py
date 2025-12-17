"""
FilesystemMonitor - Monitor de filesystem com estratégia de fallback cascata.

Abstração multiplataforma que tenta ferramentas em ordem de preferência
implementando degradação graceful conforme mitigações de risco propostas.
"""

import platform
from typing import List, Dict, Any, Optional
import structlog

from behavioral_analyzer.capture.base import Monitor, MonitorSetupError, MonitorStartError
from behavioral_analyzer.domain.eventos import EventoAcessoArquivo, EventoBase

# Imports condicionais de wrappers
try:
    from behavioral_analyzer.capture.wrappers.procmon_wrapper import ProcmonWrapper
    PROCMON_AVAILABLE = True
except ImportError:
    PROCMON_AVAILABLE = False

try:
    from behavioral_analyzer.capture.wrappers.strace_wrapper import StraceWrapper
    STRACE_AVAILABLE = True
except ImportError:
    STRACE_AVAILABLE = False

try:
    from behavioral_analyzer.capture.wrappers.watchdog_wrapper import WatchdogWrapper
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False


class FilesystemMonitor(Monitor):
    """
    Monitor de filesystem com estratégia de fallback em cascata.
    
    Ordem de preferência (primeira disponível é usada):
    - Windows: procmon → watchdog
    - Linux: strace → watchdog
    
    Implementa degradação graceful conforme mitigação de riscos:
    se ferramenta ideal indisponível, usa fallback menos completo mas funcional.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Inicializa FilesystemMonitor.
        
        Args:
            config: Configuração contendo:
                - pid: PID do processo target (obrigatório)
                - ignorar_patterns: Patterns para ignorar (opcional)
                - ferramentas_preferencia: Ordem customizada (opcional)
                - path_procmon: Path customizado para procmon.exe (opcional, Windows)
                - diretorio_monitorar: Para watchdog fallback (opcional)
        """
        super().__init__(config)
        
        self.logger = structlog.get_logger()
        self.pid: Optional[int] = config.get('pid')
        self.ignorar_patterns: List[str] = config.get(
            'ignorar_patterns',
            ['**/AppData/**', '**/cache/**', '**/.git/**']
        )
        
        # Ordem preferencial customizável
        self.ferramentas_preferencia: List[str] = config.get(
            'ferramentas_preferencia',
            ['procmon', 'strace', 'watchdog']
        )
        
        self.wrapper_ativo: Optional[Any] = None
        self.ferramenta_usada: Optional[str] = None
    
    def setup(self) -> None:
        """
        Seleciona e configura ferramenta de monitoramento.
        
        Tenta ferramentas em ordem de preferência até encontrar disponível.
        
        Raises:
            MonitorSetupError: Se nenhuma ferramenta disponível
        """
        if self.pid is None:
            raise MonitorSetupError("PID é obrigatório para FilesystemMonitor")
        
        sistema = platform.system()
        tentativas = []
        
        for ferramenta in self.ferramentas_preferencia:
            try:
                if ferramenta == 'procmon' and sistema == 'Windows':
                    if not PROCMON_AVAILABLE:
                        tentativas.append(('procmon', 'Wrapper não disponível (import falhou)'))
                        continue
                    
                    wrapper = ProcmonWrapper(
                        pid_target=self.pid,
                        path_procmon=self.config.get('path_procmon'),
                        ignorar_patterns=self.ignorar_patterns
                    )
                    
                    if wrapper.verificar_disponibilidade():
                        versao = wrapper.detectar_versao()
                        self.wrapper_ativo = wrapper
                        self.ferramenta_usada = f'procmon (v{versao})'if versao else 'procmon'
                        
                        self.logger.info(
                            "FilesystemMonitor usando procmon",
                            versao=versao,
                            pid=self.pid
                        )
                        return
                    else:
                        tentativas.append(('procmon', 'procmon.exe não encontrado no PATH'))
                
                elif ferramenta == 'strace' and sistema == 'Linux':
                    if not STRACE_AVAILABLE:
                        tentativas.append(('strace', 'Wrapper não disponível'))
                        continue
                    
                    wrapper = StraceWrapper(
                        pid_target=self.pid,
                        ignorar_patterns=self.ignorar_patterns
                    )
                    
                    if wrapper.verificar_disponibilidade():
                        self.wrapper_ativo = wrapper
                        self.ferramenta_usada = 'strace'
                        
                        self.logger.info(
                            "FilesystemMonitor usando strace",
                            pid=self.pid
                        )
                        return
                    else:
                        tentativas.append(('strace', 'strace não instalado'))
                
                elif ferramenta == 'watchdog':
                    if not WATCHDOG_AVAILABLE:
                        tentativas.append(('watchdog', 'Biblioteca não instalada'))
                        continue
                    
                    # Watchdog precisa de diretório para monitorar
                    diretorio = self.config.get('diretorio_monitorar', '.')
                    
                    wrapper = WatchdogWrapper(
                        diretorio_monitorar=diretorio,
                        ignorar_patterns=self.ignorar_patterns,
                        recursivo=True
                    )
                    
                    self.wrapper_ativo = wrapper
                    self.ferramenta_usada = 'watchdog (fallback)'
                    
                    self.logger.warning(
                        "FilesystemMonitor usando watchdog fallback",
                        limitacoes="Não detecta reads de arquivos existentes",
                        diretorio=diretorio
                    )
                    return
            
            except Exception as e:
                tentativas.append((ferramenta, f'Erro ao configurar: {str(e)}'))
                self.logger.debug(
                    "Tentativa de ferramenta falhou",
                    ferramenta=ferramenta,
                    erro=str(e)
                )
        
        # Nenhuma ferramenta disponível
        detalhes_tentativas = '; '.join([f"{f}: {r}" for f, r in tentativas])
        raise MonitorSetupError(
            f"Nenhuma ferramenta de filesystem disponível. Tentativas: {detalhes_tentativas}. "
            f"Instale procmon (Windows) ou strace (Linux) ou watchdog library."
        )
    
    def start(self) -> None:
        """Inicia captura com ferramenta selecionada."""
        if not self.wrapper_ativo:
            raise MonitorStartError("Setup não foi executado ou falhou")
        
        try:
            self.wrapper_ativo.start()
            self._is_running = True
            
            self.logger.info(
                "FilesystemMonitor iniciado",
                ferramenta=self.ferramenta_usada
            )
        
        except Exception as e:
            raise MonitorStartError(
                f"Falha ao iniciar {self.ferramenta_usada}: {e}"
            )
    
    def stop(self) -> None:
        """Finaliza captura."""
        if not self.wrapper_ativo:
            return
        
        try:
            self.wrapper_ativo.stop()
            
            # Coleta eventos baseado no tipo de wrapper
            if isinstance(self.wrapper_ativo, ProcmonWrapper):
                # Procmon precisa exportar CSV e fazer parse
                self.wrapper_ativo.exportar_para_csv()
                self._eventos = self.wrapper_ativo.parse_csv()
            
            elif isinstance(self.wrapper_ativo, StraceWrapper):
                # Strace parse output diretamente
                self._eventos = self.wrapper_ativo.parse_output()
            
            elif isinstance(self.wrapper_ativo, WatchdogWrapper):
                # Watchdog já acumulou eventos
                self._eventos = self.wrapper_ativo.get_eventos()
            
            self._is_running = False
            
            self.logger.info(
                "FilesystemMonitor parado",
                eventos_capturados=len(self._eventos)
            )
        
        except Exception as e:
            self.logger.error(
                "Erro ao finalizar FilesystemMonitor",
                erro=str(e)
            )
            # Não re-raise, captura parcial é valiosa
    
    def get_events(self) -> List[EventoBase]:
        """Retorna eventos capturados."""
        return self._eventos.copy()
    
    def cleanup(self) -> None:
        """Cleanup de recursos."""
        if self.wrapper_ativo and hasattr(self.wrapper_ativo, 'cleanup'):
            try:
                self.wrapper_ativo.cleanup()
            except Exception as e:
                self.logger.debug(
                    "Erro durante cleanup de wrapper",
                    erro=str(e)
                )
