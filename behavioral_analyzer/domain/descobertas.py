"""
Modelos de descobertas (findings) geradas por analisadores.

Define estruturas de dados para representar descobertas estruturadas sobre 
comportamento observado, incluindo evidências, severidade e metadata.
"""

from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class SeveridadeEnum(str, Enum):
    """
    Níveis de severidade para descobertas.
    
    Usado quando descoberta indica potencial problema que requer atenção.
    """
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TipoEvidencia(str, Enum):
    """Tipos de evidência que suportam descobertas."""
    EVENTO = "evento"
    SNIPPET = "snippet"
    METRICA = "metrica"
    REFERENCIA = "referencia"


class Evidencia(BaseModel):
    """
    Evidência que suporta uma descoberta.
    
    Liga descoberta a eventos específicos ou snippets de dados capturados
    que demonstram comportamento descrito.
    """
    tipo: TipoEvidencia = Field(
        description="Tipo de evidência fornecida"
    )
    conteudo: str = Field(
        description="Conteúdo da evidência (snippet de dados, ID de evento, etc)"
    )
    descricao: Optional[str] = Field(
        default=None,
        description="Descrição opcional explicando relevância da evidência"
    )
    referencia_evento: Optional[str] = Field(
        default=None,
        description="Referência a timestamp ou ID de evento específico quando aplicável"
    )


class Descoberta(BaseModel):
    """
    Descoberta estruturada sobre comportamento observado.
    
    Classe base para todos os findings gerados por analisadores. Findings
    específicos devem herdar e adicionar campos customizados em metadata.
    """
    categoria: str = Field(
        description="Categoria da descoberta (Network, Performance, Security, etc)"
    )
    titulo: str = Field(
        description="Título resumido da descoberta"
    )
    descricao: str = Field(
        description="Descrição detalhada em prosa, suporta Markdown"
    )
    severidade: Optional[SeveridadeEnum] = Field(
        default=None,
        description="Severidade quando descoberta indica problema potencial"
    )
    evidencias: List[Evidencia] = Field(
        default_factory=list,
        description="Evidências que suportam esta descoberta"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Campos adicionais específicos do tipo de descoberta"
    )
    
    def adicionar_evidencia(
        self, 
        tipo: TipoEvidencia, 
        conteudo: str, 
        descricao: Optional[str] = None,
        referencia_evento: Optional[str] = None
    ) -> None:
        """
        Helper para adicionar evidência a descoberta.
        
        Args:
            tipo: Tipo de evidência
            conteudo: Conteúdo da evidência
            descricao: Descrição opcional
            referencia_evento: Referência opcional a evento
        """
        evidencia = Evidencia(
            tipo=tipo,
            conteudo=conteudo,
            descricao=descricao,
            referencia_evento=referencia_evento
        )
        self.evidencias.append(evidencia)


class DescobertaEstatisticasHTTP(Descoberta):
    """
    Descoberta contendo estatísticas agregadas de tráfego HTTP.
    
    Gerada pelo HTTPAnalyzer contendo métricas quantitativas sobre
    requisições, respostas, latências e volumes de dados.
    """
    categoria: str = "Network"
    
    def __init__(self, **data):
        """Inicializa descoberta de estatísticas HTTP."""
        super().__init__(
            titulo="Estatísticas de Tráfego HTTP",
            **data
        )


class DescobertaPadraoHTTP(Descoberta):
    """
    Descoberta descrevendo padrão qualitativo observado em tráfego HTTP.
    
    Gerada pelo HTTPAnalyzer para comportamentos como uso consistente
    de headers, gestão de conexões, seguimento de redirects, etc.
    """
    categoria: str = "Network"


class DescobertaAnomaliaHTTP(Descoberta):
    """
    Descoberta de comportamento anômalo em tráfego HTTP.
    
    Indica potenciais problemas como alta taxa de erros, latências
    extremas ou ausência de headers obrigatórios.
    """
    categoria: str = "Network"
    severidade: SeveridadeEnum = SeveridadeEnum.MEDIUM  # Default, pode ser sobrescrito


class DescobertaPlaylistHLS(Descoberta):
    """
    Descoberta de playlist HLS (HTTP Live Streaming).
    
    Gerada pelo HLSAnalyzer contendo metadados completos de playlists
    M3U8 incluindo variantes, segmentos, criptografia e tipo de stream.
    """
    categoria: str = "Streaming"
    
    def __init__(self, **data):
        """Inicializa descoberta de playlist HLS."""
        super().__init__(
            titulo="Playlist HLS Detectada",
            **data
        )


class DescobertaAnomaliaHLS(Descoberta):
    """
    Descoberta de inconsistência ou anomalia em playlist HLS.
    
    Indica problemas estruturais como divergência de durações ou
    discontinuities sem razão aparente.
    """
    categoria: str = "Streaming"
    severidade: SeveridadeEnum = SeveridadeEnum.MEDIUM


class DescobertaDiferenca(Descoberta):
    """
    Descoberta de diferença entre duas análises.
    
    Gerada pelo DiffAnalyzer quando comparando comportamentos de
    duas aplicações diferentes.
    """
    categoria: str = "Comparison"
    
    def __init__(self, **data):
        """Inicializa descoberta de diferença."""
        # Metadata deve conter: 'campo', 'valor_analise1', 'valor_analise2', 'divergencia'
        super().__init__(**data)


class DescobertaAusente(Descoberta):
    """
    Descoberta de funcionalidade presente apenas em uma análise.
    
    Gerada pelo DiffAnalyzer quando finding está presente em uma
    análise mas ausente em outra, indicando gap de funcionalidade.
    """
    categoria: str = "Comparison"
    severidade: SeveridadeEnum = SeveridadeEnum.MEDIUM
    
    def __init__(self, **data):
        """Inicializa descoberta de ausência."""
        # Metadata deve conter: 'presente_em' ('analise1' ou 'analise2')
        super().__init__(**data)


class ResultadoAnalise(BaseModel):
    """
    Resultado agregado de execução do pipeline de análise.
    
    Contém todas as descobertas geradas por analisadores mais
    metadata sobre execução (duração, analisadores executados, etc).
    """
    descobertas: List[Descoberta] = Field(
        default_factory=list,
        description="Lista consolidada de todas as descobertas"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Metadata sobre execução da análise"
    )
    duracao_analise_segundos: float = Field(
        default=0.0,
        description="Duração total da análise em segundos"
    )
    timestamp_inicio: Optional[str] = Field(
        default=None,
        description="Timestamp ISO8601 de início da análise"
    )
    timestamp_fim: Optional[str] = Field(
        default=None,
        description="Timestamp ISO8601 de término da análise"
    )
    
    def agrupar_por_categoria(self) -> Dict[str, List[Descoberta]]:
        """Helper para agrupar descobertas por categoria."""
        grupos = {}
        for descoberta in self.descobertas:
            cat = descoberta.categoria
            if cat not in grupos:
                grupos[cat] = []
            grupos[cat].append(descoberta)
        return grupos


# === Modelos para Análise Comparativa ===

class TipoDiferenca(str, Enum):
    """Tipos de diferenças entre apps."""
    GAP_FEATURE = "gap_feature"          # Feature faltando
    GAP_PERFORMANCE = "gap_performance"  # Performance inferior
    VANTAGEM = "vantagem"                # Seu app é melhor!
    ANOMALIA_EXTRA = "anomalia_extra"    # Problema extra no seu
    PARIDADE = "paridade"                # Implementação similar


class DescobertaDiferenca(Descoberta):
    """
    Descoberta representando diferença entre dois apps.
    
    Usada por DiffAnalyzer para comparar referência vs desenvolvimento.
    """
    tipo_diferenca: TipoDiferenca
    metrica_referencia: Optional[float] = None
    metrica_desenvolvimento: Optional[float] = None
    gap_percentual: Optional[float] = None  # Positivo = pior, Negativo = melhor
    prioridade: SeveridadeEnum = SeveridadeEnum.MEDIUM
    acao_sugerida: str = ""
    
    def __init__(self, **data):
        super().__init__(**data)
        # Calcula gap% automaticamente se métricas fornecidas
        if (self.metrica_referencia is not None and 
            self.metrica_desenvolvimento is not None and
            self.gap_percentual is None):
            
            if self.metrica_referencia > 0:
                diff = self.metrica_desenvolvimento - self.metrica_referencia
                self.gap_percentual = (diff / self.metrica_referencia) * 100
    
    def filtrar_por_severidade(
        self, 
        minima: SeveridadeEnum
    ) -> List[Descoberta]:
        """
        Filtra descobertas por severidade mínima.
        
        Args:
            minima: Severidade mínima para incluir
            
        Returns:
            Lista de descobertas com severidade >= mínima
        """
        ordem_severidade = {
            SeveridadeEnum.INFO: 0,
            SeveridadeEnum.LOW: 1,
            SeveridadeEnum.MEDIUM: 2,
            SeveridadeEnum.HIGH: 3,
            SeveridadeEnum.CRITICAL: 4,
        }
        minima_valor = ordem_severidade.get(minima, 0)
        
        return [
            d for d in self.descobertas
            if d.severidade and ordem_severidade.get(d.severidade, 0) >= minima_valor
        ]
