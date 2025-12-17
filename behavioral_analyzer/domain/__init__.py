"""Inicialização do package domain."""

from behavioral_analyzer.domain.eventos import (
    EventoBase,
    EventoRequisicaoHTTP,
    EventoRespostaHTTP,
    EventoAcessoArquivo,
    EventoCarregamentoBiblioteca,
    EventoMetadadosProcesso,
    CategoriaEvento,
    OperacaoArquivo,
)

from behavioral_analyzer.domain.descobertas import (
    Descoberta,
    Evidencia,
    SeveridadeEnum,
    TipoEvidencia,
    DescobertaEstatisticasHTTP,
    DescobertaPadraoHTTP,
    DescobertaAnomaliaHTTP,
    DescobertaPlaylistHLS,
    DescobertaAnomaliaHLS,
    DescobertaDiferenca,
    DescobertaAusente,
    ResultadoAnalise,
)

from behavioral_analyzer.domain.configuracao import (
    ConfiguracaoGeral,
    ConfiguracaoCaptura,
    ConfiguracaoAnalise,
    ConfiguracaoRelatorios,
    ConfiguracaoDiff,
)

__all__ = [
    # Eventos
    "EventoBase",
    "EventoRequisicaoHTTP",
    "EventoRespostaHTTP",
    "EventoAcessoArquivo",
    "EventoCarregamentoBiblioteca",
    "EventoMetadadosProcesso",
    "CategoriaEvento",
    "OperacaoArquivo",
    # Descobertas
    "Descoberta",
    "Evidencia",
    "SeveridadeEnum",
    "TipoEvidencia",
    "DescobertaEstatisticasHTTP",
    "DescobertaPadraoHTTP",
    "DescobertaAnomaliaHTTP",
    "DescobertaPlaylistHLS",
    "DescobertaAnomaliaHLS",
    "DescobertaDiferenca",
    "DescobertaAusente",
    "ResultadoAnalise",
    # Configuração
    "ConfiguracaoGeral",
    "ConfiguracaoCaptura",
    "ConfiguracaoAnalise",
    "ConfiguracaoRelatorios",
    "ConfiguracaoDiff",
]
