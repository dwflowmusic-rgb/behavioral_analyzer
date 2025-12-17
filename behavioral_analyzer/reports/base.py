"""
Classes base abstratas para geradores de relatórios.

Define interface que todos os generators devem implementar,
permitindo extensão com novos formatos de output.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional
from behavioral_analyzer.domain.descobertas import ResultadoAnalise


class GeradorRelatorio(ABC):
    """
    Classe base abstrata para geradores de relatórios.
    
    Generators consomem ResultadoAnalise contendo findings agregados
    e produzem documentação formatada em formato específico 
    (Markdown, JSON, HTML, etc).
    """
    
    # Nome do formato produzido (markdown, json, html)
    formato: str = "base"
    
    # Extensão de arquivo padrão
    extensao_arquivo: str = ".txt"
    
    def __init__(self, config: dict = None):
        """
        Inicializa generator com configuração opcional.
        
        Args:
            config: Dict de configuração específica do generator
        """
        self.config = config or {}
    
    @abstractmethod
    def gerar(self, resultado: ResultadoAnalise) -> str:
        """
        Gera relatório formatado a partir de resultado de análise.
        
        Args:
            resultado: ResultadoAnalise contendo findings e metadata
        
        Returns:
            String contendo relatório completo formatado
            
        Raises:
            GeradorRelatorioError: Se geração falha
        """
        pass
    
    def salvar(
        self, 
        resultado: ResultadoAnalise, 
        output_path: Path,
        nome_arquivo: Optional[str] = None
    ) -> Path:
        """
        Gera e salva relatório em arquivo.
        
        Args:
            resultado: ResultadoAnalise para gerar relatório
            output_path: Diretório onde salvar arquivo
            nome_arquivo: Nome customizado (sem extensão) ou None para auto-gerar
        
        Returns:
            Path completo do arquivo salvo
        """
        output_path.mkdir(parents=True, exist_ok=True)
        
        if nome_arquivo is None:
            # Auto-gera nome baseado em timestamp
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            nome_arquivo = f"relatorio_{timestamp}"
        
        arquivo_completo = output_path / f"{nome_arquivo}{self.extensao_arquivo}"
        
        conteudo = self.gerar(resultado)
        
        # Atomic write pattern
        arquivo_temp = arquivo_completo.with_suffix('.tmp')
        arquivo_temp.write_text(conteudo, encoding='utf-8')
        arquivo_temp.rename(arquivo_completo)
        
        return arquivo_completo


class GeradorRelatorioError(Exception):
    """Erro base para exceções de geradores de relatórios."""
    pass


class TemplateNaoEncontradoError(GeradorRelatorioError):
    """Template Jinja2 não encontrado."""
    pass
