"""
Behavioral Analyzer - Framework Genérico de Análise Comportamental de Aplicações Desktop

Framework Python reutilizável para análise não-invasiva de aplicações desktop através de 
captura de interações com sistema operacional e rede, análise extensível via plugins, e 
geração de relatórios técnicos estruturados.

Arquitetura em 3 Camadas:
- Captura Universal: Monitors para rede, filesystem, processos
- Análise Extensível: Pipeline com sistema de plugins dinâmicos
- Relatórios Configuráveis: Generators com templates especializados
"""

__version__ = "0.1.0"
__author__ = "Behavioral Analyzer Team"
__license__ = "MIT"

from behavioral_analyzer.domain.eventos import EventoBase
from behavioral_analyzer.domain.descobertas import Descoberta
from behavioral_analyzer.domain.configuracao import ConfiguracaoGeral

__all__ = [
    "EventoBase",
    "Descoberta",
    "ConfiguracaoGeral",
]
