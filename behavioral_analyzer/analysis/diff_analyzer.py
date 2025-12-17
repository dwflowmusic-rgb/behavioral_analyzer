"""
DiffAnalyzer - Analisador de diferenças entre aplicações.

Compara ResultadoAnalise de app referência vs desenvolvimento,
identificando gaps de features, performance e gerando descobertas acionáveis.
"""

from typing import List, Dict, Any, Optional
from collections import defaultdict

from behavioral_analyzer.analysis.base import Analisador
from behavioral_analyzer.domain.eventos import EventoBase
from behavioral_analyzer.domain.descobertas import (
    Descoberta,
    ResultadoAnalise,
    DescobertaDiferenca,
    TipoDiferenca,
    SeveridadeEnum,
    DescobertaEstatisticasHTTP
)


class DiffAnalyzer(Analisador):
    """
    Compara dois ResultadoAnalise identificando diferenças.
    
    Gera DescobertaDiferenca com gaps priorizados e ações sugeridas.
    """
    
    # Não processa eventos diretamente
    tipos_eventos_suportados = []
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Inicializa DiffAnalyzer.
        
        Args:
            config: Configuração contendo:
                - threshold_gap_critico: % para considerar gap crítico (default: 100)
                - threshold_gap_medio: % para gap médio (default: 50)
        """
        super().__init__(config)
        
        self.threshold_critico = self.config.get('threshold_gap_critico', 100.0)
        self.threshold_medio = self.config.get('threshold_gap_medio', 50.0)
    
    def analisar(self, eventos: List[EventoBase]) -> List[Descoberta]:
        """
        DiffAnalyzer não processa eventos.
        Use comparar() para comparar ResultadoAnalise.
        """
        return []
    
    def comparar(
        self,
        referencia: ResultadoAnalise,
        desenvolvimento: ResultadoAnalise
    ) -> List[DescobertaDiferenca]:
        """
        Compara dois resultados de análise.
        
        Args:
            referencia: Análise do app benchmark
            desenvolvimento: Análise do app em desenvolvimento
            
        Returns:
            Lista de diferenças identificadas
        """
        diferencas = []
        
        # 1. Compara estatísticas HTTP se existirem
        stat_ref = self._extrair_estatisticas_http(referencia)
        stat_dev = self._extrair_estatisticas_http(desenvolvimento)
        
        if stat_ref and stat_dev:
            diferencas.extend(self._comparar_estatisticas_http(stat_ref, stat_dev))
        elif stat_ref and not stat_dev:
            # Referência tem HTTP mas desenvolvimento não
            diferencas.append(DescobertaDiferenca(
                categoria="features",
                titulo="Network Monitor Não Implementado",
                descricao=(
                    "Aplicação referência captura tráfego HTTP mas seu app não. "
                    "Considere implementar monitoramento de rede."
                ),
                tipo_diferenca=TipoDiferenca.GAP_FEATURE,
                prioridade=SeveridadeEnum.MEDIUM,
                acao_sugerida="Habilitar NetworkMonitor na captura"
            ))
        
        # 2. Compara descobertas por categoria
        diferencas.extend(self._comparar_categorias(referencia, desenvolvimento))
        
        # 3. Identifica anomalias extras no desenvolvimento
        diferencas.extend(self._identificar_anomalias_extras(referencia, desenvolvimento))
        
        return diferencas
    
    def _extrair_estatisticas_http(
        self,
        resultado: ResultadoAnalise
    ) -> Optional[DescobertaEstatisticasHTTP]:
        """Extrai primeira descoberta de estatísticas HTTP se existir."""
        for descoberta in resultado.descobertas:
            if isinstance(descoberta, DescobertaEstatisticasHTTP):
                return descoberta
        return None
    
    def _comparar_estatisticas_http(
        self,
        ref: DescobertaEstatisticasHTTP,
        dev: DescobertaEstatisticasHTTP
    ) -> List[DescobertaDiferenca]:
        """Compara estatísticas HTTP entre apps."""
        diferencas = []
        
        # Compara latências se existirem
        if 'latencia_media_ms' in ref.metadata and 'latencia_media_ms' in dev.metadata:
            lat_ref = ref.metadata['latencia_media_ms']
            lat_dev = dev.metadata['latencia_media_ms']
            
            diff = DescobertaDiferenca(
                categoria="performance",
                titulo="Latência Média de Rede",
                descricao=self._formatar_comparacao(
                    "Latência média",
                    lat_ref,
                    lat_dev,
                    "ms",
                    menor_melhor=True
                ),
                tipo_diferenca=TipoDiferenca.GAP_PERFORMANCE if lat_dev > lat_ref else TipoDiferenca.VANTAGEM,
                metrica_referencia=lat_ref,
                metrica_desenvolvimento=lat_dev,
                prioridade=self._calcular_prioridade(lat_ref, lat_dev, menor_melhor=True),
                acao_sugerida=self._sugerir_acao_latencia(lat_ref, lat_dev)
            )
            diferencas.append(diff)
        
        # Compara taxa de erros
        if 'taxa_erros_total' in ref.metadata and 'taxa_erros_total' in dev.metadata:
            err_ref = ref.metadata['taxa_erros_total'] * 100
            err_dev = dev.metadata['taxa_erros_total'] * 100
            
            diff = DescobertaDiferenca(
                categoria="reliability",
                titulo="Taxa de Erros HTTP",
                descricao=self._formatar_comparacao(
                    "Taxa de erros",
                    err_ref,
                    err_dev,
                    "%",
                    menor_melhor=True
                ),
                tipo_diferenca=TipoDiferenca.GAP_PERFORMANCE if err_dev > err_ref else TipoDiferenca.VANTAGEM,
                metrica_referencia=err_ref,
                metrica_desenvolvimento=err_dev,
                prioridade=self._calcular_prioridade(err_ref, err_dev, menor_melhor=True),
                acao_sugerida="Implementar retry logic e melhor error handling"
            )
            diferencas.append(diff)
        
        return diferencas
    
    def _comparar_categorias(
        self,
        referencia: ResultadoAnalise,
        desenvolvimento: ResultadoAnalise
    ) -> List[DescobertaDiferenca]:
        """Identifica categorias presentes em ref mas ausentes em dev."""
        diferencas = []
        
        cats_ref = set(d.categoria for d in referencia.descobertas)
        cats_dev = set(d.categoria for d in desenvolvimento.descobertas)
        
        faltando = cats_ref - cats_dev
        
        for cat in faltando:
            diferencas.append(DescobertaDiferenca(
                categoria="features",
                titulo=f"Categoria '{cat}' Ausente",
                descricao=(
                    f"Aplicação referência tem descobertas na categoria '{cat}' "
                    f"mas seu app não. Isso pode indicar feature não implementada."
                ),
                tipo_diferenca=TipoDiferenca.GAP_FEATURE,
                prioridade=SeveridadeEnum.MEDIUM,
                acao_sugerida=f"Investigar e implementar features relacionadas a '{cat}'"
            ))
        
        return diferencas
    
    def _identificar_anomalias_extras(
        self,
        referencia: ResultadoAnalise,
        desenvolvimento: ResultadoAnalise
    ) -> List[DescobertaDiferenca]:
        """Identifica anomalias presentes em dev mas não em ref."""
        diferencas = []
        
        # Conta anomalias (descobertas com severidade)
        anomalias_ref = sum(1 for d in referencia.descobertas if d.severidade)
        anomalias_dev = sum(1 for d in desenvolvimento.descobertas if d.severidade)
        
        if anomalias_dev > anomalias_ref:
            diferencas.append(DescobertaDiferenca(
                categoria="quality",
                titulo="Anomalias Extras Detectadas",
                descricao=(
                    f"Seu app tem {anomalias_dev} anomalias vs {anomalias_ref} na referência. "
                    f"Isso pode indicar problemas de qualidade a resolver."
                ),
                tipo_diferenca=TipoDiferenca.ANOMALIA_EXTRA,
                metrica_referencia=float(anomalias_ref),
                metrica_desenvolvimento=float(anomalias_dev),
                prioridade=SeveridadeEnum.HIGH if anomalias_dev > anomalias_ref * 2 else SeveridadeEnum.MEDIUM,
                acao_sugerida="Revisar e corrigir anomalias detectadas"
            ))
        
        return diferencas
    
    def _formatar_comparacao(
        self,
        nome_metrica: str,
        valor_ref: float,
        valor_dev: float,
        unidade: str,
        menor_melhor: bool = False
    ) -> str:
        """Formata comparação de métrica."""
        diff = valor_dev - valor_ref
        gap_pct = (diff / valor_ref * 100) if valor_ref > 0 else 0
        
        if menor_melhor:
            status = "melhor" if diff < 0 else "pior"
        else:
            status = "melhor" if diff > 0 else "pior"
        
        return (
            f"{nome_metrica}:\n"
            f"- Referência: {valor_ref:.2f}{unidade}\n"
            f"- Seu App: {valor_dev:.2f}{unidade}\n"
            f"- Diferença: {abs(gap_pct):.1f}% {status}"
        )
    
    def _calcular_prioridade(
        self,
        valor_ref: float,
        valor_dev: float,
        menor_melhor: bool = False
    ) -> SeveridadeEnum:
        """Calcula prioridade baseado em gap percentual."""
        diff = valor_dev - valor_ref
        gap_pct = abs((diff / valor_ref * 100)) if valor_ref > 0 else 0
        
        # Se menor é melhor e dev é menor, é vantagem (LOW)
        if menor_melhor and valor_dev < valor_ref:
            return SeveridadeEnum.LOW
        
        # Se maior é melhor e dev é maior, é vantagem (LOW)
        if not menor_melhor and valor_dev > valor_ref:
            return SeveridadeEnum.LOW
        
        # Gap percentual determina prioridade
        if gap_pct >= self.threshold_critico:
            return SeveridadeEnum.HIGH
        elif gap_pct >= self.threshold_medio:
            return SeveridadeEnum.MEDIUM
        else:
            return SeveridadeEnum.LOW
    
    def _sugerir_acao_latencia(self, lat_ref: float, lat_dev: float) -> str:
        """Sugere ação para melhorar latência."""
        if lat_dev > lat_ref * 2:
            return "Revisar arquitetura de rede, implementar connection pooling e cache"
        elif lat_dev > lat_ref * 1.5:
            return "Otimizar requests HTTP, considerar paralelização"
        else:
            return "Gap menor, monitorar e otimizar conforme necessário"
