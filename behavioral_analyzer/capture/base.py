"""
Classes base abstratas para monitors de captura.

Define interface que todos os monitors devem implementar garantindo
contrato consistente para orquestrador coordenar ciclo de vida.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from behavioral_analyzer.domain.eventos import EventoBase


class Monitor(ABC):
    """
    Classe base abstrata para todos os monitors de captura.
    
    Monitors são responsáveis por observar categoria específica de eventos
    do sistema (rede, filesystem, processos) convertendo observações raw
    em estruturas de dados tipadas (EventoBase e subclasses).
    
    Todos monitors devem implementar ciclo de vida completo:
    setup -> start -> [captura] -> stop -> get_events -> cleanup
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Inicializa monitor com configuração.
        
        Args:
            config: Dict de configuração específica do monitor
        """
        self.config = config
        self._eventos: List[EventoBase] = []
        self._is_running = False
    
    @abstractmethod
    def setup(self) -> None:
        """
        Prepara ambiente de captura.
        
        Pode incluir:
        - Instalação de certificados (NetworkMonitor)
        - Configuração de sistema operacional (proxies, etc)
        - Validação de disponibilidade de ferramentas externas
        - Snapshot de configuração pré-existente para restauração
        
        Raises:
            MonitorSetupError: Se setup falha e monitor não pode operar
        """
        pass
    
    @abstractmethod
    def start(self) -> None:
        """
        Inicia captura em background.
        
        Deve ser não-bloqueante, iniciando threads/processos daemon ou
        lançando ferramentas externas que capturam continuamente.
        
        Sets: self._is_running = True
        
        Raises:
            MonitorStartError: Se captura não pode ser iniciada
        """
        pass
    
    @abstractmethod
    def stop(self) -> None:
        """
        Finaliza captura gracefully.
        
        Deve aguardar flush de buffers e finalização limpa de threads/processos
        antes de retornar, mas com timeout para evitar hang indefinido.
        
        Sets: self._is_running = False
        """
        pass
    
    @abstractmethod
    def get_events(self) -> List[EventoBase]:
        """
        Retorna eventos capturados desde start().
        
        Eventos devem ser ordenados cronologicamente por timestamp.
        Múltiplas chamadas devem retornar mesma lista (idempotente).
        
        Returns:
            Lista de EventoBase e subclasses capturados
        """
        pass
    
    @abstractmethod
    def cleanup(self) -> None:
        """
        Restaura estado original do sistema.
        
        Deve reverter todas as modificações feitas em setup(),
        como remoção de certificados, restauração de proxies, etc.
        
        Deve ser idempotente e robusto mesmo se setup/start falharam parcialmente.
        """
        pass
    
    @property
    def is_running(self) -> bool:
        """Indica se monitor está atualmente capturando."""
        return self._is_running
    
    def __enter__(self):
        """Context manager support para uso em with statement."""
        self.setup()
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Garante cleanup mesmo em caso de exceptions."""
        try:
            if self.is_running:
                self.stop()
        finally:
            self.cleanup()
        return False  # Não suprime exceptions


class MonitorError(Exception):
    """Erro base para exceções de monitors."""
    pass


class MonitorSetupError(MonitorError):
    """Erro durante setup de monitor."""
    pass


class MonitorStartError(MonitorError):
    """Erro ao iniciar captura."""
    pass


class MonitorStopError(MonitorError):
    """Erro ao finalizar captura."""
    pass
