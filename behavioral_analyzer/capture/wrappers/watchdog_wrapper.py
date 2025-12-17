"""
WatchdogWrapper - Fallback multiplataforma para monitoramento de filesystem.

Utiliza biblioteca watchdog (Python puro) como alternativa quando
ferramentas específicas de plataforma (procmon/strace) não estão disponíveis.

Observação: Menos completo que procmon/strace mas funciona em qualquer OS.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Set, Optional
from collections import deque

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler, FileSystemEvent
except ImportError:
    raise ImportError(
        "watchdog é requerido para WatchdogWrapper. "
        "Instale via: pip install behavioral-analyzer[watchdog]"
    )

from behavioral_analyzer.domain.eventos import EventoAcessoArquivo, OperacaoArquivo


class BehavioralFileSystemEventHandler(FileSystemEventHandler):
    """
    Handler de eventos do watchdog adaptado para gerar EventoAcessoArquivo.
    
    Converte eventos do watchdog (created, modified, deleted, moved) para
    formato padronizado do framework.
    """
    
    def __init__(self, ignorar_patterns: List[str] = None):
        """
        Inicializa handler.
        
        Args:
            ignorar_patterns: Lista de glob patterns para ignorar
        """
        super().__init__()
        self.ignorar_patterns = ignorar_patterns or []
        self.eventos: deque = deque(maxlen=100000)  # Buffer circular limitado
        self._paths_vistos: Set[str] = set()
    
    def _deve_ignorar(self, path: str) -> bool:
        """
        Verifica se path deve ser ignorado baseado em patterns.
        
        Args:
            path: Path do arquivo a verificar
            
        Returns:
            True se deve ignorar, False caso contrário
        """
        path_obj = Path(path)
        
        for pattern in self.ignorar_patterns:
            if path_obj.match(pattern):
                return True
        
        return False
    
    def _registrar_evento(
        self, 
        path: str, 
        operacao: OperacaoArquivo,
        resultado: bool = True
    ) -> None:
        """
        Registra evento de filesystem.
        
        Args:
            path: Path do arquivo
            operacao: Tipo de operação
            resultado: Se operação foi bem-sucedida
        """
        if self._deve_ignorar(path):
            return
        
        evento = EventoAcessoArquivo(
            timestamp=datetime.now(),
            path=str(Path(path).resolve()),  # Normaliza para absoluto
            operacao=operacao,
            resultado=resultado,
            detalhes={'source': 'watchdog'}
        )
        self.eventos.append(evento)
    
    def on_created(self, event: FileSystemEvent) -> None:
        """Callback quando arquivo/diretório é criado."""
        if not event.is_directory:
            self._registrar_evento(event.src_path, OperacaoArquivo.CREATE)
    
    def on_modified(self, event: FileSystemEvent) -> None:
        """Callback quando arquivo/diretório é modificado."""
        if not event.is_directory:
            self._registrar_evento(event.src_path, OperacaoArquivo.WRITE)
    
    def on_deleted(self, event: FileSystemEvent) -> None:
        """Callback quando arquivo/diretório é deletado."""
        if not event.is_directory:
            self._registrar_evento(event.src_path, OperacaoArquivo.DELETE)
    
    def on_moved(self, event: FileSystemEvent) -> None:
        """Callback quando arquivo/diretório é movido."""
        if not event.is_directory:
            # Registra como delete no source e create no dest
            self._registrar_evento(event.src_path, OperacaoArquivo.DELETE)
            self._registrar_evento(event.dest_path, OperacaoArquivo.CREATE)


class WatchdogWrapper:
    """
    Wrapper para watchdog como fallback de monitoramento de filesystem.
    
    Mais limitado que procmon/strace pois só detecta mudanças no filesystem,
    não acesso de leitura a arquivos existentes sem modificação.
    """
    
    def __init__(
        self,
        diretorio_monitorar: str,
        ignorar_patterns: List[str] = None,
        recursivo: bool = True
    ):
        """
        Inicializa wrapper.
        
        Args:
            diretorio_monitorar: Diretório raiz para monitorar
            ignorar_patterns: Patterns para ignorar
            recursivo: Se deve monitorar subdiretórios
        """
        self.diretorio = diretorio_monitorar
        self.recursivo = recursivo
        
        self.event_handler = BehavioralFileSystemEventHandler(ignorar_patterns)
        self.observer: Optional[Observer] = None
    
    def start(self) -> None:
        """Inicia monitoramento."""
        self.observer = Observer()
        self.observer.schedule(
            self.event_handler,
            self.diretorio,
            recursive=self.recursivo
        )
        self.observer.start()
    
    def stop(self) -> None:
        """Para monitoramento."""
        if self.observer:
            self.observer.stop()
            self.observer.join(timeout=5.0)
    
    def get_eventos(self) -> List[EventoAcessoArquivo]:
        """
        Retorna eventos capturados.
        
        Returns:
            Lista de EventoAcessoArquivo
        """
        return list(self.event_handler.eventos)
