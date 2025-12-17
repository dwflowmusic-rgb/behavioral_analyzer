"""Inicialização do package reports com exports atualizados."""

from behavioral_analyzer.reports.base import (
    GeradorRelatorio,
    GeradorRelatorioError,
    TemplateNaoEncontradoError,
)

from behavioral_analyzer.reports.markdown import MarkdownReportGenerator
from behavioral_analyzer.reports.json_generator import JSONReportGenerator

__all__ = [
    # Base
    "GeradorRelatorio",
    "GeradorRelatorioError",
    "TemplateNaoEncontradoError",
    # Generators concretos
    "MarkdownReportGenerator",
    "JSONReportGenerator",
]
