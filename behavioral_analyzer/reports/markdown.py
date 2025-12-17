"""
MarkdownReportGenerator - Gerador de relatórios em Markdown.

Utiliza templates Jinja2 para gerar relatórios técnicos formatados
com suporte a especialização por tipo de aplicação.
"""

from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

try:
    from jinja2 import Environment, FileSystemLoader, Template, TemplateNotFound
except ImportError:
    raise ImportError(
        "jinja2 é requerido para MarkdownReportGenerator. "
        "Instale via: pip install jinja2"
    )

import structlog

from behavioral_analyzer.reports.base import (
    GeradorRelatorio,
    TemplateNaoEncontradoError
)
from behavioral_analyzer.domain.descobertas import ResultadoAnalise


class MarkdownReportGenerator(GeradorRelatorio):
    """
    Gerador de relatórios em Markdown usando Jinja2.
    
    Suporta templates especializados por tipo de aplicação
    (IPTV player, navegador, genérico) com fallback para template padrão.
    """
    
    formato = "markdown"
    extensao_arquivo = ".md"
    
    def __init__(self, config: dict = None):
        """
        Inicializa generator.
        
        Args:
            config: Configuração contendo:
                - diretorio_templates: Path para templates (default: ./templates/markdown)
                - tipo_aplicacao: Tipo de app para template especializado
                - verbose: Incluir detalhes técnicos (default: False)
        """
        super().__init__(config)
        
        self.logger = structlog.get_logger()
        
        # Diretório de templates
        templates_dir = self.config.get(
            'diretorio_templates',
            Path(__file__).parent.parent.parent / "templates" / "markdown"
        )
        
        # Configura Jinja2
        self.env = Environment(
            loader=FileSystemLoader(str(templates_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )
        
        # Registra filtros customizados
        self.env.filters['formato_duracao'] = self._formato_duracao
        self.env.filters['formato_timestamp'] = self._formato_timestamp
        self.env.filters['formato_numero'] = self._formato_numero
        
        self.tipo_aplicacao = self.config.get('tipo_aplicacao')
        self.verbose = self.config.get('verbose', False)
    
    def gerar(self, resultado: ResultadoAnalise) -> str:
        """
        Gera relatório Markdown.
        
        Args:
            resultado: ResultadoAnalise com findings
            
        Returns:
            String Markdown formatada
        """
        # Seleciona template baseado em tipo de aplicação
        template_nome = self._selecionar_template()
        
        try:
            template = self.env.get_template(template_nome)
        except TemplateNotFound:
            # Fallback para template genérico
            self.logger.warning(
                "Template não encontrado, usando genérico",
                template_solicitado=template_nome
            )
            template = self.env.get_template("relatorio_generico.md")
        
        # Prepara contexto para template
        contexto = self._preparar_contexto(resultado)
        
        # Renderiza
        conteudo_markdown = template.render(**contexto)
        
        return conteudo_markdown
    
    def _selecionar_template(self) -> str:
        """
        Seleciona template apropriado baseado em tipo de aplicação.
        
        Returns:
            Nome do arquivo de template
        """
        if self.tipo_aplicacao:
            # Tenta template especializado
            return f"relatorio_{self.tipo_aplicacao}.md"
        
        # Fallback genérico
        return "relatorio_generico.md"
    
    def _preparar_contexto(self, resultado: ResultadoAnalise) -> Dict[str, Any]:
        """
        Prepara contexto de variáveis para template Jinja2.
        
        Args:
            resultado: ResultadoAnalise
            
        Returns:
            Dict com variáveis do contexto
        """
        # Agrupa descobertas por categoria
        descobertas_por_categoria = resultado.agrupar_por_categoria()
        
        # Estatísticas gerais
        total_descobertas = len(resultado.descobertas)
        categorias = list(descobertas_por_categoria.keys())
        
        # Descobertas com severidade
        descobertas_com_severidade = [
            d for d in resultado.descobertas if d.severidade is not None
        ]
        
        contexto = {
            # Metadata
            'timestamp_geracao': datetime.now(),
            'verbose': self.verbose,
            'tipo_aplicacao': self.tipo_aplicacao,
            
            # Resultado
            'resultado': resultado,
            'descobertas_por_categoria': descobertas_por_categoria,
            
            # Estatísticas
            'total_descobertas': total_descobertas,
            'total_categorias': len(categorias),
            'categorias': categorias,
            'descobertas_com_severidade': descobertas_com_severidade,
            
            # Helpers
            'tem_descobertas': total_descobertas > 0,
        }
        
        return contexto
    
    def _formato_duracao(self, segundos: float) -> str:
        """
        Formata duração em segundos para string legível.
        
        Args:
            segundos: Duração em segundos
            
        Returns:
            String formatada (ex: "2m 30s", "45s")
        """
        if segundos < 60:
            return f"{segundos:.1f}s"
        
        minutos = int(segundos // 60)
        segundos_restantes = segundos % 60
        
        if minutos < 60:
            return f"{minutos}m {segundos_restantes:.0f}s"
        
        horas = int(minutos // 60)
        minutos_restantes = minutos % 60
        return f"{horas}h {minutos_restantes}m"
    
    def _formato_timestamp(self, timestamp_iso: str) -> str:
        """
        Formata timestamp ISO para formato brasileiro.
        
        Args:
            timestamp_iso: Timestamp em formato ISO8601
            
        Returns:
            String formatada (ex: "16/12/2025 18:30:45")
        """
        try:
            dt = datetime.fromisoformat(timestamp_iso)
            return dt.strftime("%d/%m/%Y %H:%M:%S")
        except:
            return timestamp_iso
    
    def _formato_numero(self, numero: float, decimais: int = 2) -> str:
        """
        Formata número com separadores de milhares.
        
        Args:
            numero: Número a formatar
            decimais: Casas decimais
            
        Returns:
            String formatada (ex: "1.234,56")
        """
        return f"{numero:,.{decimais}f}".replace(",", "X").replace(".", ",").replace("X", ".")
