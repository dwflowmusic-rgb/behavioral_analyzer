"""
JSONReportGenerator - Gerador de relatórios em JSON.

Exporta ResultadoAnalise para formato machine-readable permitindo
integração com ferramentas externas, pipelines CI/CD, etc.
"""

import json
from datetime import datetime
from pathlib import Path

from behavioral_analyzer.reports.base import GeradorRelatorio
from behavioral_analyzer.domain.descobertas import ResultadoAnalise


class JSONReportGenerator(GeradorRelatorio):
    """
    Gerador de relatórios em JSON machine-readable.
    
    Exporta estrutura completa de ResultadoAnalise incluindo
    todas as descobertas com evidências e metadata.
    """
    
    formato = "json"
    extensao_arquivo = ".json"
    
    def __init__(self, config: dict = None):
        """
        Inicializa generator.
        
        Args:
            config: Configuração contendo:
                - indent: Espaços de indentação (default: 2)
                - ensure_ascii: Forçar ASCII (default: False para UTF-8)
        """
        super().__init__(config)
        
        self.indent = self.config.get('indent', 2)
        self.ensure_ascii = self.config.get('ensure_ascii', False)
    
    def gerar(self, resultado: ResultadoAnalise) -> str:
        """
        Gera relatório JSON.
        
        Args:
            resultado: ResultadoAnalise
            
        Returns:
            String JSON formatada
        """
        # Usa model_dump do Pydantic para serialização automática
        dados = resultado.model_dump(mode='json')
        
        # Adiciona metadata de geração
        dados['_metadata_relatorio'] = {
            'formato': self.formato,
            'timestamp_geracao': datetime.now().isoformat(),
            'versao_framework': '0.1.0'
        }
        
        # Serializa para JSON
        json_str = json.dumps(
            dados,
            indent=self.indent,
            ensure_ascii=self.ensure_ascii,
            default=str  # Fallback para tipos não serializáveis
        )
        
        return json_str
