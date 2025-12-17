"""
HTTPAnalyzer - Analisador genérico de tráfego HTTP.

Processa eventos de rede gerando estatísticas agregadas, identificando
padrões de comportamento e detectando anomalias.
"""

from typing import List, Dict, Any
from collections import defaultdict, Counter
from statistics import mean, median, stdev
from datetime import datetime

from behavioral_analyzer.analysis.base import Analisador
from behavioral_analyzer.domain.eventos import (
    EventoBase,
    EventoRequisicaoHTTP,
    EventoRespostaHTTP
)
from behavioral_analyzer.domain.descobertas import (
    Descoberta,
    DescobertaEstatisticasHTTP,
    DescobertaPadraoHTTP,
    DescobertaAnomaliaHTTP,
    SeveridadeEnum,
    TipoEvidencia
)


class HTTPAnalyzer(Analisador):
    """
    Analisador genérico de tráfego HTTP/HTTPS.
    
    Gera descobertas sobre:
    - Estatísticas agregadas (volume, latências, status codes)
    - Padrões de comportamento (headers consistentes, user agents)
    - Anomalias (taxas de erro altas, latências extremas)
    """
    
    tipos_eventos_suportados = [EventoRequisicaoHTTP, EventoRespostaHTTP]
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Inicializa HTTPAnalyzer.
        
        Args:
            config: Configuração contendo:
                - threshold_taxa_erros: Threshold para taxa de erros (default: 0.05)
                - threshold_latencia_p99_ms: Threshold latência p99 (default: 5000)
        """
        super().__init__(config)
        
        self.threshold_taxa_erros = self.config.get('threshold_taxa_erros', 0.05)
        self.threshold_latencia_p99_ms = self.config.get('threshold_latencia_p99_ms', 5000.0)
    
    def analisar(self, eventos: List[EventoBase]) -> List[Descoberta]:
        """
        Analisa eventos HTTP gerando descobertas.
        
        Args:
            eventos: Lista de EventosHTTP (requisições e respostas)
            
        Returns:
            Lista de descobertas sobre tráfego HTTP
        """
        descobertas = []
        
        # Separa requisições e respostas
        requisicoes = [e for e in eventos if isinstance(e, EventoRequisicaoHTTP)]
        respostas = [e for e in eventos if isinstance(e, EventoRespostaHTTP)]
        
        if not respostas:
            # Sem respostas, não há muito a analisar
            return descobertas
        
        # Gera estatísticas agregadas
        stats = self._calcular_estatisticas(requisicoes, respostas)
        descoberta_stats = self._gerar_descoberta_estatisticas(stats)
        descobertas.append(descoberta_stats)
        
        # Identifica padrões
        padroes = self._identificar_padroes(requisicoes, respostas)
        descobertas.extend(padroes)
        
        # Detecta anomalias
        anomalias = self._detectar_anomalias(stats, respostas)
        descobertas.extend(anomalias)
        
        return descobertas
    
    def _calcular_estatisticas(
        self,
        requisicoes: List[EventoRequisicaoHTTP],
        respostas: List[EventoRespostaHTTP]
    ) -> Dict[str, Any]:
        """
        Calcula estatísticas agregadas do tráfego HTTP.
        
        Args:
            requisicoes: Lista de requisições
            respostas: Lista de respostas
            
        Returns:
            Dict com estatísticas calculadas
        """
        stats = {
            'total_requisicoes': len(requisicoes),
            'total_respostas': len(respostas),
            'metodos': Counter(),
            'status_codes': Counter(),
            'dominios': Counter(),
            'latencias_ms': [],
            'tamanhos_request': [],
            'tamanhos_response': [],
        }
        
        # Processa requisições
        for req in requisicoes:
            stats['metodos'][req.metodo] += 1
            stats['tamanhos_request'].append(req.tamanho_total_bytes)
            
            # Extrai domínio da URL
            try:
                from urllib.parse import urlparse
                dominio = urlparse(req.url).netloc
                stats['dominios'][dominio] += 1
            except:
                pass
        
        # Processa respostas
        for resp in respostas:
            stats['status_codes'][resp.status_code] += 1
            stats['latencias_ms'].append(resp.latencia_ms)
            stats['tamanhos_response'].append(resp.tamanho_total_bytes)
        
        # Calcula métricas derivadas
        if stats['latencias_ms']:
            stats['latencia_media_ms'] = mean(stats['latencias_ms'])
            stats['latencia_mediana_ms'] = median(stats['latencias_ms'])
            stats['latencia_p95_ms'] = self._percentil(stats['latencias_ms'], 95)
            stats['latencia_p99_ms'] = self._percentil(stats['latencias_ms'], 99)
            stats['latencia_max_ms'] = max(stats['latencias_ms'])
            
            if len(stats['latencias_ms']) > 1:
                stats['latencia_desvio_ms'] = stdev(stats['latencias_ms'])
        
        # Taxa de erros (status 4xx e 5xx)
        total_respostas = len(respostas)
        erros_cliente = sum(count for code, count in stats['status_codes'].items() if 400 <= code < 500)
        erros_servidor = sum(count for code, count in stats['status_codes'].items() if 500 <= code < 600)
        
        stats['taxa_erros_cliente'] = erros_cliente / total_respostas if total_respostas > 0 else 0
        stats['taxa_erros_servidor'] = erros_servidor / total_respostas if total_respostas > 0 else 0
        stats['taxa_erros_total'] = (erros_cliente + erros_servidor) / total_respostas if total_respostas > 0 else 0
        
        return stats
    
    def _percentil(self, valores: List[float], percentil: int) -> float:
        """
        Calcula percentil de lista de valores.
        
        Args:
            valores: Lista de valores numéricos
            percentil: Percentil a calcular (0-100)
            
        Returns:
            Valor do percentil
        """
        valores_ordenados = sorted(valores)
        indice = int(len(valores_ordenados) * (percentil / 100.0))
        return valores_ordenados[min(indice, len(valores_ordenados) - 1)]
    
    def _gerar_descoberta_estatisticas(self, stats: Dict[str, Any]) -> DescobertaEstatisticasHTTP:
        """
        Gera descoberta de estatísticas HTTP.
        
        Args:
            stats: Dict de estatísticas calculadas
            
        Returns:
            Descoberta formatada
        """
        descricao_partes = [
            f"Análise de {stats['total_respostas']} requisições HTTP/HTTPS:",
            "",
            "**Distribuição de Métodos**:",
        ]
        
        for metodo, count in stats['metodos'].most_common():
            porcentagem = (count / stats['total_requisicoes']) * 100
            descricao_partes.append(f"- {metodo}: {count} ({porcentagem:.1f}%)")
        
        descricao_partes.append("")
        descricao_partes.append("**Status Codes**:")
        for code, count in sorted(stats['status_codes'].items()):
            porcentagem = (count / stats['total_respostas']) * 100
            descricao_partes.append(f"- {code}: {count} ({porcentagem:.1f}%)")
        
        if 'latencia_media_ms' in stats:
            descricao_partes.append("")
            descricao_partes.append("**Latências**:")
            descricao_partes.append(f"- Média: {stats['latencia_media_ms']:.2f}ms")
            descricao_partes.append(f"- Mediana: {stats['latencia_mediana_ms']:.2f}ms")
            descricao_partes.append(f"- P95: {stats['latencia_p95_ms']:.2f}ms")
            descricao_partes.append(f"- P99: {stats['latencia_p99_ms']:.2f}ms")
            descricao_partes.append(f"- Máxima: {stats['latencia_max_ms']:.2f}ms")
        
        descricao_partes.append("")
        descricao_partes.append("**Taxa de Erros**:")
        descricao_partes.append(f"- Erros Cliente (4xx): {stats['taxa_erros_cliente']*100:.2f}%")
        descricao_partes.append(f"- Erros Servidor (5xx): {stats['taxa_erros_servidor']*100:.2f}%")
        descricao_partes.append(f"- Total: {stats['taxa_erros_total']*100:.2f}%")
        
        descoberta = DescobertaEstatisticasHTTP(
            descricao="\n".join(descricao_partes),
            metadata=stats
        )
        
        return descoberta
    
    def _identificar_padroes(
        self,
        requisicoes: List[EventoRequisicaoHTTP],
        respostas: List[EventoRespostaHTTP]
    ) -> List[DescobertaPadraoHTTP]:
        """
        Identifica padrões comportamentais no tráfego HTTP.
        
        Args:
            requisicoes: Lista de requisições
            respostas: Lista de respostas
            
        Returns:
            Lista de descobertas de padrões
        """
        padroes = []
        
        # Padrão: User-Agent consistente
        user_agents = Counter()
        for req in requisicoes:
            ua = req.headers.get('User-Agent', req.headers.get('user-agent'))
            if ua:
                user_agents[ua] += 1
        
        if user_agents:
            ua_mais_comum, count = user_agents.most_common(1)[0]
            consistencia = (count / len(requisicoes)) * 100
            
            if consistencia > 90:
                padrao = DescobertaPadraoHTTP(
                    titulo="User-Agent Consistente",
                    descricao=(
                        f"Aplicação usa User-Agent consistente em {consistencia:.1f}% "
                        f"das requisições: `{ua_mais_comum}`"
                    ),
                    metadata={
                        'user_agent': ua_mais_comum,
                        'consistencia_percentual': consistencia
                    }
                )
                padroes.append(padrao)
        
        return padroes
    
    def _detectar_anomalias(
        self,
        stats: Dict[str, Any],
        respostas: List[EventoRespostaHTTP]
    ) -> List[DescobertaAnomaliaHTTP]:
        """
        Detecta anomalias no tráfego HTTP.
        
        Args:
            stats: Estatísticas calculadas
            respostas: Lista de respostas
            
        Returns:
            Lista de descobertas de anomalias
        """
        anomalias = []
        
        # Anomalia: Taxa de erros alta
        if stats['taxa_erros_total'] > self.threshold_taxa_erros:
            anomalia = DescobertaAnomaliaHTTP(
                titulo="Taxa de Erros Elevada",
                descricao=(
                    f"Taxa de erros HTTP ({stats['taxa_erros_total']*100:.2f}%) "
                    f"excede threshold configurado ({self.threshold_taxa_erros*100:.2f}%). "
                    f"Isso pode indicar problemas de conectividade, autenticação ou "
                    f"indisponibilidade de serviços."
                ),
                severidade=SeveridadeEnum.HIGH if stats['taxa_erros_total'] > 0.20 else SeveridadeEnum.MEDIUM,
                metadata={
                    'taxa_erros_percentual': stats['taxa_erros_total'] * 100,
                    'threshold_percentual': self.threshold_taxa_erros * 100,
                    'erros_cliente': stats['taxa_erros_cliente'] * 100,
                    'erros_servidor': stats['taxa_erros_servidor'] * 100
                }
            )
            anomalias.append(anomalia)
        
        # Anomalia: Latência P99 extrema
        if 'latencia_p99_ms' in stats and stats['latencia_p99_ms'] > self.threshold_latencia_p99_ms:
            anomalia = DescobertaAnomaliaHTTP(
                titulo="Latência P99 Extrema",
                descricao=(
                    f"Latência no percentil 99 ({stats['latencia_p99_ms']:.2f}ms) "
                    f"excede threshold ({self.threshold_latencia_p99_ms:.2f}ms). "
                    f"1% das requisições experimentam latências muito altas, "
                    f"indicando possíveis timeouts ou gargalos de rede."
                ),
                severidade=SeveridadeEnum.MEDIUM,
                metadata={
                    'latencia_p99_ms': stats['latencia_p99_ms'],
                    'threshold_ms': self.threshold_latencia_p99_ms,
                    'latencia_media_ms': stats.get('latencia_media_ms', 0)
                }
            )
            anomalias.append(anomalia)
        
        return anomalias
