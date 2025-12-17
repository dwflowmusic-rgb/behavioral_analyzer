"""
PluginLoader - Carregador de plugins de análise.

Descobre automaticamente analisadores em behavioral_analyzer/analysis
e diretório plugins/ externo, resolvendo dependências via topological sort.
"""

import importlib
import inspect
import sys
from pathlib import Path
from typing import List, Dict, Type, Set
from collections import defaultdict, deque
import structlog

from behavioral_analyzer.analysis.base import Analisador, AnalisadorDependenciaError


class PluginLoader:
    """
    Carregador dinâmico de plugins de análise.
    
    Descobre subclasses de `Analisador` em:
    1. behavioral_analyzer/analysis/ (built-in)
    2. plugins/ (usuário)
    
    Resolve dependências entre analisadores via topological sort
    garantindo ordem correta de execução.
    """
    
    def __init__(self, diretorio_plugins_usuario: Path = None):
        """
        Inicializa loader.
        
        Args:
            diretorio_plugins_usuario: Path customizado para plugins (default: ./plugins)
        """
        self.logger = structlog.get_logger()
        self.diretorio_plugins_usuario = diretorio_plugins_usuario or Path("./plugins")
        
        self._analisadores_descobertos: Dict[str, Type[Analisador]] = {}
    
    def descobrir_analisadores(self) -> Dict[str, Type[Analisador]]:
        """
        Descobre todos os analisadores disponíveis.
        
        Returns:
            Dict mapeando nome_classe -> classe Analisador
        """
        self._analisadores_descobertos = {}
        
        # Descobre built-ins
        self._descobrir_builtin()
        
        # Descobre plugins de usuário
        if self.diretorio_plugins_usuario.exists():
            self._descobrir_usuario()
        
        self.logger.info(
            "Analisadores descobertos",
            total=len(self._analisadores_descobertos),
            nomes=list(self._analisadores_descobertos.keys())
        )
        
        return self._analisadores_descobertos
    
    def _descobrir_builtin(self) -> None:
        """Descobre analisadores built-in em behavioral_analyzer/analysis."""
        # Importa módulos conhecidos
        modulos_builtin = [
            'behavioral_analyzer.analysis.http_analyzer',
            # Futuros: hls_analyzer, diff_analyzer, etc
        ]
        
        for modulo_nome in modulos_builtin:
            try:
                modulo = importlib.import_module(modulo_nome)
                self._extrair_analisadores_de_modulo(modulo, fonte='builtin')
            except ImportError as e:
                self.logger.warning(
                    "Módulo built-in não encontrado",
                    modulo=modulo_nome,
                    erro=str(e)
                )
    
    def _descobrir_usuario(self) -> None:
        """Descobre analisadores de usuário em plugins/."""
        # Adiciona diretório de plugins ao path
        plugins_dir_str = str(self.diretorio_plugins_usuario.absolute())
        if plugins_dir_str not in sys.path:
            sys.path.insert(0, plugins_dir_str)
        
        # Descobre arquivos .py no diretório
        for arquivo in self.diretorio_plugins_usuario.glob("*.py"):
            if arquivo.name.startswith('_'):
                continue  # Ignora __init__.py e arquivos privados
            
            try:
                modulo_nome = arquivo.stem
                spec = importlib.util.spec_from_file_location(modulo_nome, arquivo)
                modulo = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(modulo)
                
                self._extrair_analisadores_de_modulo(modulo, fonte=str(arquivo))
            except Exception as e:
                self.logger.error(
                    "Erro ao carregar plugin de usuário",
                    arquivo=str(arquivo),
                    erro=str(e)
                )
    
    def _extrair_analisadores_de_modulo(self, modulo, fonte: str) -> None:
        """
        Extrai classes Analisador de módulo.
        
        Args:
            modulo: Módulo Python importado
            fonte: String descrevendo fonte (para logging)
        """
        for nome, obj in inspect.getmembers(modulo, inspect.isclass):
            # Verifica se é subclasse de Analisador (mas não a própria classe base)
            if issubclass(obj, Analisador) and obj is not Analisador:
                self._analisadores_descobertos[nome] = obj
                
                self.logger.debug(
                    "Analisador descoberto",
                    nome=nome,
                    fonte=fonte,
                    tipos_suportados=[t.__name__ for t in obj.tipos_eventos_suportados]
                )
    
    def instanciar_analisadores(
        self,
        nomes: List[str] = None,
        config: Dict[str, Dict] = None
    ) -> List[Analisador]:
        """
        Instancia analisadores em ordem resolvendo dependências.
        
        Args:
            nomes: Lista de nomes de analisadores ou None para todos
            config: Dict mapeando nome_analisador -> config específica
            
        Returns:
            Lista de analisadores instanciados em ordem de execução

        Raises:
            AnalisadorDependenciaError: Se dependências circulares detectadas
        """
        if not self._analisadores_descobertos:
            self.descobrir_analisadores()
        
        config = config or {}
        
        # Se nomes não especificados, usa todos
        if nomes is None:
            nomes = list(self._analisadores_descobertos.keys())
        
        # Valida que todos os nomes existem
        for nome in nomes:
            if nome not in self._analisadores_descobertos:
                raise AnalisadorDependenciaError(
                    f"Analisador '{nome}' não encontrado. "
                    f"Disponíveis: {list(self._analisadores_descobertos.keys())}"
                )
        
        # Resolve ordem de dependências
        ordem = self._resolver_dependencias(nomes)
        
        # Instancia em ordem
        analisadores = []
        for nome in ordem:
            classe = self._analisadores_descobertos[nome]
            config_analisador = config.get(nome, {})
            
            instancia = classe(config=config_analisador)
            analisadores.append(instancia)
            
            self.logger.debug(
                "Analisador instanciado",
                nome=nome,
                config=config_analisador
            )
        
        return analisadores
    
    def _resolver_dependencias(self, nomes: List[str]) -> List[str]:
        """
        Resolve dependências entre analisadores via topological sort.
        
        Args:
            nomes: Lista de nomes de analisadores a ordenar
            
        Returns:
            Lista de nomes em ordem topológica (dependências primeiro)
            
        Raises:
            AnalisadorDependenciaError: Se dependências circulares detectadas
        """
        # Constrói grafo de dependências
        graph = defaultdict(list)  # nome -> [dependentes]
        in_degree = defaultdict(int)  # nome -> grau de entrada
        
        # Inicializa todos os nomes no graph
        for nome in nomes:
            in_degree[nome] = 0
        
        # Popula grafo com dependências
        for nome in nomes:
            classe = self._analisadores_descobertos[nome]
            dependencias = getattr(classe, 'dependencias', [])
            
            for dep in dependencias:
                if dep not in nomes:
                    raise AnalisadorDependenciaError(
                        f"Analisador '{nome}' depende de '{dep}' que não está "
                        f"na lista de analisadores habilitados"
                    )
                
                graph[dep].append(nome)
                in_degree[nome] += 1
        
        # Kahn's algorithm for topological sort
        queue = deque([nome for nome in nomes if in_degree[nome] == 0])
        ordem = []
        
        while queue:
            atual = queue.popleft()
            ordem.append(atual)
            
            # Reduz in_degree dos dependentes
            for dependente in graph[atual]:
                in_degree[dependente] -= 1
                if in_degree[dependente] == 0:
                    queue.append(dependente)
        
        # Verifica se há dependências circulares
        if len(ordem) != len(nomes):
            nao_visitados = set(nomes) - set(ordem)
            raise AnalisadorDependenciaError(
                f"Dependências circulares detectadas envolvendo: {nao_visitados}"
            )
        
        return ordem
