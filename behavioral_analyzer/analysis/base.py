"""
Classes base abstratas para analisadores.

Define interface que todos os analisadores devem implementar,
permitindo sistema de plugins descoberto dinamicamente.
"""

from abc import ABC, abstractmethod
from typing import List, Type, Dict, Any
from behavioral_analyzer.domain.eventos import EventoBase
from behavioral_analyzer.domain.descobertas import Descoberta


class Analisador(ABC):
    """
    Classe base abstrata para todos os analisadores.
    
    Analisadores processam eventos capturados de perspectiva específica
    (protocolo HTTP genérico, HLS especializado, performance, etc)
    gerando descobertas estruturadas sobre comportamento observado.
    
    Sistema de plugins descobre automaticamente subclasses concretas
    em behavioral_analyzer/analysis e diretório plugins/ externo.
    """
    
    # Declaração de classe: tipos de eventos que analisador processa
    # Subclasses DEVEM sobrescrever com lista específica
    tipos_eventos_suportados: List[Type[EventoBase]] = []
    
    # Opcional: dependências de outros analisadores
    # Se especificado, estes analisadores executam primeiro e findings
    # ficam disponíveis via contexto
    dependencias: List[str] = []
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Inicializa analisador com configuração opcional.
        
        Args:
            config: Dict de configuração específica do analisador
        """
        self.config = config or {}
        self._nome = self.__class__.__name__
    
    @abstractmethod
    def analisar(self, eventos: List[EventoBase]) -> List[Descoberta]:
        """
        Processa eventos e retorna descobertas.
        
        Args:
            eventos: Lista de eventos já filtrados para tipos suportados
                    por este analisador (conforme tipos_eventos_suportados)
        
        Returns:
            Lista de Descoberta objects representando findings estruturados
            
        Raises:
            AnalisadorError: Se análise falha por erro não-recuperável
        """
        pass
    
    def configurar(self, config: Dict[str, Any]) -> None:
        """
        Configuração opcional pós-inicialização.
        
        Permite ajustar thresholds, habilitar features opcionais, etc.
        
        Args:
            config: Dict de configuração específica
        """
        self.config.update(config)
    
    @property
    def nome(self) -> str:
        """Nome do analisador (class name por padrão)."""
        return self._nome
    
    @property
    def descricao(self) -> str:
        """
        Descrição do propósito do analisador.
        
        Extraída de docstring da classe se disponível.
        """
        return self.__class__.__doc__ or "Sem descrição disponível"
    
    def validar_eventos(self, eventos: List[EventoBase]) -> None:
        """
        Valida que eventos recebidos são tipos suportados.
        
        Args:
            eventos: Lista de eventos a validar
            
        Raises:
            AnalisadorError: Se eventos contêm tipos não suportados
        """
        if not self.tipos_eventos_suportados:
            return  # Analisador aceita qualquer tipo
        
        tipos_suportados_set = set(self.tipos_eventos_suportados)
        for evento in eventos:
            if type(evento) not in tipos_suportados_set:
                raise AnalisadorError(
                    f"{self.nome} recebeu evento tipo {type(evento).__name__} "
                    f"mas suporta apenas {[t.__name__ for t in self.tipos_eventos_suportados]}"
                )


class AnalisadorError(Exception):
    """Erro base para exceções de analisadores."""
    pass


class AnalisadorTimeoutError(AnalisadorError):
    """Analisador excedeu timeout configurado."""
    pass


class AnalisadorDependenciaError(AnalisadorError):
    """Erro relacionado a dependências entre analisadores."""
    pass
