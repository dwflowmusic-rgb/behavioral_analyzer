"""
Modelos de eventos capturados do sistema.

Define hierarquia de classes Pydantic representando diferentes tipos de eventos 
observados durante execução da aplicação target. Todos eventos herdam de EventoBase
garantindo campos comuns e validação consistente.
"""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class CategoriaEvento(str, Enum):
    """Categorias de eventos capturados."""
    REDE = "rede"
    FILESYSTEM = "filesystem"
    PROCESSO = "processo"
    BIBLIOTECA = "biblioteca"


class EventoBase(BaseModel):
    """
    Classe base abstrata para todos os eventos capturados.
    
    Todos eventos devem ter timestamp de alta precisão e categoria 
    que permite filtragem eficiente durante análise.
    """
    timestamp: datetime = Field(
        description="Timestamp de alta precisão quando evento foi capturado"
    )
    categoria: CategoriaEvento = Field(
        description="Categoria do evento para filtragem e agrupamento"
    )
    
    class Config:
        """Configuração Pydantic."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        use_enum_values = True


class EventoRequisicaoHTTP(EventoBase):
    """
    Evento de requisição HTTP capturado.
    
    Contém informações completas de requisição incluindo URL, método, headers
    e corpo (limitado para evitar consumo excessivo de memória).
    """
    categoria: CategoriaEvento = CategoriaEvento.REDE
    
    url: str = Field(
        description="URL completa incluindo query string"
    )
    metodo: str = Field(
        description="Método HTTP (GET, POST, PUT, DELETE, etc)"
    )
    headers: Dict[str, str] = Field(
        default_factory=dict,
        description="Headers da requisição (chave: valor)"
    )
    corpo: Optional[str] = Field(
        default=None,
        max_length=100_000,
        description="Corpo da requisição limitado a 100KB para evitar memória excessiva"
    )
    tamanho_total_bytes: int = Field(
        default=0,
        description="Tamanho total original do corpo (mesmo se truncado)"
    )


class EventoRespostaHTTP(EventoBase):
    """
    Evento de resposta HTTP capturado.
    
    Complementa requisição com status code, latência medida e corpo de response.
    """
    categoria: CategoriaEvento = CategoriaEvento.REDE
    
    url: str = Field(
        description="URL da requisição correspondente"
    )
    metodo: str = Field(
        description="Método HTTP da requisição correspondente"
    )
    status_code: int = Field(
        ge=100,
        le=599,
        description="Código de status HTTP"
    )
    headers: Dict[str, str] = Field(
        default_factory=dict,
        description="Headers da resposta"
    )
    corpo: Optional[str] = Field(
        default=None,
        max_length=100_000,
        description="Corpo da resposta limitado a 100KB"
    )
    tamanho_total_bytes: int = Field(
        default=0,
        description="Tamanho total original do corpo"
    )
    latencia_ms: float = Field(
        ge=0,
        description="Latência medida entre request e response em milissegundos"
    )
    
    @field_validator('status_code')
    @classmethod
    def validar_status_code(cls, v: int) -> int:
        """Valida que status code está em range válido HTTP."""
        if not (100 <= v <= 599):
            raise ValueError(f"Status code inválido: {v}. Deve estar entre 100-599")
        return v


class OperacaoArquivo(str, Enum):
    """Tipos de operações em arquivos."""
    READ = "read"
    WRITE = "write"
    CREATE = "create"
    DELETE = "delete"
    OPEN = "open"
    CLOSE = "close"


class EventoAcessoArquivo(EventoBase):
    """
    Evento de acesso a arquivo capturado.
    
    Registra operações de filesystem normalizadas de formato específico 
    de plataforma (procmon no Windows, strace no Linux).
    """
    categoria: CategoriaEvento = CategoriaEvento.FILESYSTEM
    
    path: str = Field(
        description="Path absoluto normalizado do arquivo acessado"
    )
    operacao: OperacaoArquivo = Field(
        description="Tipo de operação realizada"
    )
    resultado: bool = Field(
        description="Se operação foi bem-sucedida (True) ou falhou (False)"
    )
    detalhes: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Detalhes adicionais específicos da plataforma"
    )


class EventoCarregamentoBiblioteca(EventoBase):
    """
    Evento de carregamento de biblioteca dinâmica (DLL/SO).
    
    Registra bibliotecas carregadas pelo processo permitindo identificar
    dependências e potenciais problemas de versão.
    """
    categoria: CategoriaEvento = CategoriaEvento.BIBLIOTECA
    
    nome_biblioteca: str = Field(
        description="Nome da biblioteca carregada"
    )
    path_completo: str = Field(
        description="Path absoluto onde biblioteca foi carregada"
    )
    versao: Optional[str] = Field(
        default=None,
        description="Versão da biblioteca extraída de metadata quando disponível"
    )


class EventoMetadadosProcesso(EventoBase):
    """
    Evento de snapshot de metadados do processo.
    
    Captura periódica de uso de recursos (CPU, memória, threads) permitindo
    análise de performance e detecção de vazamentos ou degradação.
    """
    categoria: CategoriaEvento = CategoriaEvento.PROCESSO
    
    cpu_percent: float = Field(
        ge=0,
        le=100,
        description="Percentual de uso de CPU (0-100)"
    )
    memoria_mb: float = Field(
        ge=0,
        description="Uso de memória em megabytes"
    )
    threads_ativas: int = Field(
        ge=0,
        description="Número de threads ativas no processo"
    )
    processos_filhos: Optional[int] = Field(
        default=None,
        description="Número de processos filhos spawned"
    )


# Tipo union para facilitar type hints
TipoEvento = (
    EventoRequisicaoHTTP | 
    EventoRespostaHTTP | 
    EventoAcessoArquivo | 
    EventoCarregamentoBiblioteca | 
    EventoMetadadosProcesso
)
