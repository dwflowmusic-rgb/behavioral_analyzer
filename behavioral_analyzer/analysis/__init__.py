"""Inicialização do package analysis com exports atualizados."""

from behavioral_analyzer.analysis.base import (
    Analisador,
    AnalisadorError,
    AnalisadorTimeoutError,
    AnalisadorDependenciaError,
)

from behavioral_analyzer.analysis.http_analyzer import HTTPAnalyzer
from behavioral_analyzer.analysis.plugin_loader import PluginLoader
from behavioral_analyzer.analysis.pipeline import AnalysisPipeline

__all__ = [
    # Base
    "Analisador",
    "AnalisadorError",
    "AnalisadorTimeoutError",
    "AnalisadorDependenciaError",
    # Analisadores concretos
    "HTTPAnalyzer",
    # Componentes de pipeline
    "PluginLoader",
    "AnalysisPipeline",
]
