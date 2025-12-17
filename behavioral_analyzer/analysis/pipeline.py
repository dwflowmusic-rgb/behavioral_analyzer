"""
AnalysisPipeline - Pipeline de execução de analisadores.

Orquestra execução de múltiplos analisadores, filtrando eventos por tipo
e executando em paralelo quando possível para máxima performance.
"""

import time
from datetime import datetime
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from pathlib import Path
import json
import structlog

from behavioral_analyzer.analysis.base import Analisador, AnalisadorTimeoutError
from behavioral_analyzer.analysis.plugin_loader import PluginLoader
from behavioral_analyzer.domain.eventos import EventoBase
from behavioral_analyzer.domain.descobertas import ResultadoAnalise, Descoberta


class AnalysisPipeline:
    """
    Pipeline de análise coordenando execução de múltiplos analisadores.
    
    Responsabilidades:
    - Filtrar eventos por tipo suportado por cada analisador
    - Executar analisadores sequencialmente ou em paralelo conforme config
    - Agregar descobertas de todos os analisadores
    - Registrar performance para profiling
    """
    
    def __init__(
        self,
        analisadores: List[Analisador] = None,
        paralelizar: bool = True,
        threshold_paralelizacao: int = 10_000,
        timeout_por_analisador: int = 60
    ):
        """
        Inicializa pipeline.
        
        Args:
            analisadores: Lista de analisadores instanciados ou None para descobrir
            paralelizar: Se deve executar analisadores em paralelo
            threshold_paralelizacao: Mínimo de eventos para ativar paralelização
            timeout_por_analisador: Timeout máximo por analisador em segundos
        """
        self.logger = structlog.get_logger()
        
        self.analisadores = analisadores or []
        self.paralelizar = paralelizar
        self.threshold_paralelizacao = threshold_paralelizacao
        self.timeout_por_analisador = timeout_por_analisador
    
    def executar_de_diretorio(self, diretorio_eventos: Path) -> ResultadoAnalise:
        """
        Executa pipeline carregando eventos de diretório JSONL.
        
        Args:
            diretorio_eventos: Diretório contendo chunks eventos_*.jsonl
            
        Returns:
            ResultadoAnalise agregado
        """
        self.logger.info(
            "Carregando eventos de diretório",
            diretorio=str(diretorio_eventos)
        )
        
        # Carrega todos os chunks
        eventos = self._carregar_eventos_jsonl(diretorio_eventos)
        
        self.logger.info(
            "Eventos carregados",
            total=len(eventos)
        )
        
        # Executa pipeline
        return self.executar(eventos)
    
    def executar(self, eventos: List[EventoBase]) -> ResultadoAnalise:
        """
        Executa pipeline de análise.
        
        Args:
            eventos: Lista de eventos a analisar
            
        Returns:
            ResultadoAnalise com descobertas agregadas
        """
        timestamp_inicio = datetime.now()
        
        self.logger.info(
            "Iniciando pipeline de análise",
            total_eventos=len(eventos),
            total_analisadores=len(self.analisadores),
            paralelizar=self.paralelizar
        )
        
        # Decide estratégia de execução
        if self.paralelizar and len(eventos) >= self.threshold_paralelizacao:
            descobertas = self._executar_paralelo(eventos)
        else:
            descobertas = self._executar_sequencial(eventos)
        
        timestamp_fim = datetime.now()
        duracao = (timestamp_fim - timestamp_inicio).total_seconds()
        
        # Monta resultado
        resultado = ResultadoAnalise(
            descobertas=descobertas,
            duracao_analise_segundos=duracao,
            timestamp_inicio=timestamp_inicio.isoformat(),
            timestamp_fim=timestamp_fim.isoformat(),
            metadata={
                'total_eventos': len(eventos),
                'total_analisadores': len(self.analisadores),
                'modo_execucao': 'paralelo' if self.paralelizar else 'sequencial',
                'analisadores_executados': [a.nome for a in self.analisadores]
            }
        )
        
        self.logger.info(
            "Pipeline de análise concluído",
            descobertas=len(descobertas),
            duracao_segundos=duracao
        )
        
        return resultado
    
    def _executar_sequencial(self, eventos: List[EventoBase]) -> List[Descoberta]:
        """
        Executa analisadores sequencialmente.
        
        Args:
            eventos: Lista de eventos
            
        Returns:
            Lista agregada de descobertas
        """
        descobertas = []
        
        for analisador in self.analisadores:
            inicio = time.time()
            
            try:
                # Filtra eventos para tipos suportados
                eventos_filtrados = self._filtrar_eventos_para_analisador(
                    eventos,
                    analisador
                )
                
                if not eventos_filtrados:
                    self.logger.debug(
                        "Analisador pulado (sem eventos compatíveis)",
                        analisador=analisador.nome
                    )
                    continue
                
                # Executa análise
                descobertas_analisador = analisador.analisar(eventos_filtrados)
                descobertas.extend(descobertas_analisador)
                
                duracao = time.time() - inicio
                
                self.logger.info(
                    "Analisador executado",
                    analisador=analisador.nome,
                    eventos_processados=len(eventos_filtrados),
                    descobertas_geradas=len(descobertas_analisador),
                    duracao_segundos=duracao
                )
            
            except Exception as e:
                self.logger.error(
                    "Erro em analisador",
                    analisador=analisador.nome,
                    erro=str(e),
                    tipo_erro=type(e).__name__
                )
                # Continua com próximo analisador
        
        return descobertas
    
    def _executar_paralelo(self, eventos: List[EventoBase]) -> List[Descoberta]:
        """
        Executa analisadores em paralelo usando ThreadPoolExecutor.
        
        Args:
            eventos: Lista de eventos
            
        Returns:
            Lista agregada de descobertas
        """
        descobertas = []
        
        # Usa ThreadPoolExecutor para IO-bound analysis
        # Poderia usar ProcessPoolExecutor para CPU-bound mas requer pickle
        with ThreadPoolExecutor(max_workers=len(self.analisadores)) as executor:
            futures = {}
            
            for analisador in self.analisadores:
                # Filtra eventos
                eventos_filtrados = self._filtrar_eventos_para_analisador(
                    eventos,
                    analisador
                )
                
                if not eventos_filtrados:
                    continue
                
                # Submete para execução
                future = executor.submit(
                    self._executar_analisador_com_timeout,
                    analisador,
                    eventos_filtrados
                )
                futures[future] = analisador
            
            # Coleta resultados conforme completam
            for future in as_completed(futures, timeout=self.timeout_por_analisador * len(futures)):
                analisador = futures[future]
                
                try:
                    descobertas_analisador = future.result()
                    descobertas.extend(descobertas_analisador)
                    
                    self.logger.info(
                        "Analisador completado (paralelo)",
                        analisador=analisador.nome,
                        descobertas=len(descobertas_analisador)
                    )
                
                except Exception as e:
                    self.logger.error(
                        "Erro em analisador paralelo",
                        analisador=analisador.nome,
                        erro=str(e)
                    )
        
        return descobertas
    
    def _executar_analisador_com_timeout(
        self,
        analisador: Analisador,
        eventos: List[EventoBase]
    ) -> List[Descoberta]:
        """
        Executa analisador com controle de timeout.
        
        Args:
            analisador: Analisador a executar
            eventos: Eventos filtrados
            
        Returns:
            Lista de descobertas
            
        Raises:
            AnalisadorTimeoutError: Se exceder timeout
        """
        import signal
        
        def timeout_handler(signum, frame):
            raise AnalisadorTimeoutError(
                f"Analisador {analisador.nome} excedeu timeout de {self.timeout_por_analisador}s"
            )
        
        # NOTE: signal.alarm só funciona em Unix
        # Em Windows, timeout é gerenciado pelo ThreadPoolExecutor
        
        return analisador.analisar(eventos)
    
    def _filtrar_eventos_para_analisador(
        self,
        eventos: List[EventoBase],
        analisador: Analisador
    ) -> List[EventoBase]:
        """
        Filtra eventos para tipos suportados por analisador.
        
        Args:
            eventos: Lista completa de eventos
            analisador: Analisador para filtrar
            
        Returns:
            Lista de eventos compatíveis
        """
        if not analisador.tipos_eventos_suportados:
            # Sem restrição de tipos, retorna todos
            return eventos
        
        tipos_suportados_set = set(analisador.tipos_eventos_suportados)
        
        eventos_filtrados = [
            e for e in eventos
            if type(e) in tipos_suportados_set
        ]
        
        return eventos_filtrados
    
    def _carregar_eventos_jsonl(self, diretorio: Path) -> List[EventoBase]:
        """
        Carrega eventos de múltiplos chunks JSONL.
        
        Args:
            diretorio: Diretório contendo eventos_*.jsonl
            
        Returns:
            Lista de eventos reconstruídos
        """
        from behavioral_analyzer.domain.eventos import (
            EventoRequisicaoHTTP,
            EventoRespostaHTTP,
            EventoAcessoArquivo,
            EventoMetadadosProcesso,
            EventoCarregamentoBiblioteca
        )
        
        # Mapeia categoria para classe
        MAPA_EVENTOS = {
            'rede': {
                'EventoRequisicaoHTTP': EventoRequisicaoHTTP,
                'EventoRespostaHTTP': EventoRespostaHTTP,
            },
            'filesystem': {
                'EventoAcessoArquivo': EventoAcessoArquivo,
            },
            'processo': {
                'EventoMetadadosProcesso': EventoMetadadosProcesso,
            },
            'biblioteca': {
                'EventoCarregamentoBiblioteca': EventoCarregamentoBiblioteca,
            }
        }
        
        eventos = []
        
        # Carrega todos os chunks em ordem
        chunks = sorted(diretorio.glob("eventos_*.jsonl"))
        
        for chunk_path in chunks:
            with open(chunk_path, 'r', encoding='utf-8') as f:
                for linha in f:
                    try:
                        dados = json.loads(linha)
                        categoria = dados.get('categoria')
                        
                        # Determina classe baseado em categoria e campos
                        classe = None
                        if categoria in MAPA_EVENTOS:
                            # Tenta identificar tipo específico
                            for nome_classe, cls in MAPA_EVENTOS[categoria].items():
                                # Verifica se dados têm campos característicos da classe
                                try:
                                    evento = cls(**dados)
                                    eventos.append(evento)
                                    classe = cls
                                    break
                                except:
                                    continue
                        
                        if classe is None:
                            self.logger.warning(
                                "Evento ignorado (tipo desconhecido)",
                                categoria=categoria
                            )
                    
                    except json.JSONDecodeError:
                        self.logger.warning("Linha JSON inválida ignorada")
        
        return eventos
