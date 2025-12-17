"""
Modelos de configuração do framework.

Define estruturas Pydantic para configuração hierárquica do framework,
suportando defaults em código, arquivo YAML, variáveis de ambiente e CLI.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from pathlib import Path


class ConfiguracaoNetworkMonitor(BaseModel):
    """Configuração específica do NetworkMonitor."""
    porta: int = Field(
        default=8888,
        ge=1024,
        le=65535,
        description="Porta do proxy HTTP local"
    )
    modo_transparente: bool = Field(
        default=True,
        description="Configurar proxy transparente no sistema (requer privilégios)"
    )
    filtros_incluir: List[str] = Field(
        default_factory=list,
        description="Patterns de URL para incluir na captura (glob format)"
    )
    filtros_excluir: List[str] = Field(
        default_factory=list,
        description="Patterns de URL para excluir da captura"
    )
    tamanho_maximo_corpo_kb: int = Field(
        default=100,
        ge=1,
        description="Tamanho máximo de corpo de request/response a capturar (KB)"
    )


class ConfiguracaoFilesystemMonitor(BaseModel):
    """Configuração específica do FilesystemMonitor."""
    ignorar_patterns: List[str] = Field(
        default_factory=lambda: ["**/AppData/**", "**/cache/**", "**/.git/**"],
        description="Patterns de paths a ignorar (glob format)"
    )
    ferramentas_preferencia: List[str] = Field(
        default_factory=lambda: ["procmon", "strace", "watchdog"],
        description="Ordem de preferência de ferramentas (primeira disponível é usada)"
    )
    path_procmon: Optional[Path] = Field(
        default=None,
        description="Path customizado para procmon.exe (Windows)"
    )


class ConfiguracaoProcessMonitor(BaseModel):
    """Configuração específica do ProcessMonitor."""
    intervalo_sampling_segundos: float = Field(
        default=1.0,
        ge=0.1,
        description="Intervalo de sampling de metadados de processo"
    )
    capturar_bibliotecas: bool = Field(
        default=True,
        description="Enumerar bibliotecas carregadas"
    )
    capturar_processos_filhos: bool = Field(
        default=True,
        description="Rastrear processos filhos spawned"
    )


class ConfiguracaoCaptura(BaseModel):
    """Configuração da camada de captura."""
    duracao_segundos: Optional[int] = Field(
        default=60,
        ge=1,
        description="Duração fixa de captura (None para aguardar até processo terminar)"
    )
    monitors_habilitados: List[str] = Field(
        default_factory=lambda: ["network", "filesystem", "process"],
        description="Lista de monitors para habilitar"
    )
    network: ConfiguracaoNetworkMonitor = Field(
        default_factory=ConfiguracaoNetworkMonitor,
        description="Configuração do NetworkMonitor"
    )
    filesystem: ConfiguracaoFilesystemMonitor = Field(
        default_factory=ConfiguracaoFilesystemMonitor,
        description="Configuração do FilesystemMonitor"
    )
    process: ConfiguracaoProcessMonitor = Field(
        default_factory=ConfiguracaoProcessMonitor,
        description="Configuração do ProcessMonitor"
    )
    tamanho_chunk_eventos_mb: int = Field(
        default=100,
        ge=10,
        description="Tamanho máximo de chunk de eventos JSONL antes de particionar"
    )


class ConfiguracaoHTTPAnalyzer(BaseModel):
    """Configuração específica do HTTPAnalyzer."""
    threshold_taxa_erros: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Threshold para detectar taxa alta de erros (0.05 = 5%)"
    )
    threshold_latencia_p99_ms: float = Field(
        default=5000.0,
        ge=0.0,
        description="Threshold para detectar latência extrema no p99 (milissegundos)"
    )


class ConfiguracaoHLSAnalyzer(BaseModel):
    """Configuração específica do HLSAnalyzer."""
    threshold_anomalia_duracao: float = Field(
        default=0.15,
        ge=0.0,
        le=1.0,
        description="Threshold para detectar inconsistências de duração (0.15 = ±15%)"
    )


class ConfiguracaoAnalise(BaseModel):
    """Configuração da camada de análise."""
    analisadores_habilitados: List[str] = Field(
        default_factory=lambda: ["http", "hls"],
        description="Lista de analisadores para executar"
    )
    paralelizar: bool = Field(
        default=True,
        description="Executar analisadores independentes em paralelo"
    )
    threshold_paralelizacao_eventos: int = Field(
        default=10_000,
        ge=100,
        description="Threshold de eventos para ativar paralelização"
    )
    timeout_analisador_segundos: int = Field(
        default=60,
        ge=1,
        description="Timeout máximo por analisador"
    )
    http: ConfiguracaoHTTPAnalyzer = Field(
        default_factory=ConfiguracaoHTTPAnalyzer,
        description="Configuração do HTTPAnalyzer"
    )
    hls: ConfiguracaoHLSAnalyzer = Field(
        default_factory=ConfiguracaoHLSAnalyzer,
        description="Configuração do HLSAnalyzer"
    )


class ConfiguracaoRelatorios(BaseModel):
    """Configuração da camada de relatórios."""
    formatos: List[str] = Field(
        default_factory=lambda: ["markdown"],
        description="Formatos de relatório a gerar (markdown, json, html)"
    )
    verbose: bool = Field(
        default=False,
        description="Incluir informações técnicas detalhadas nos relatórios"
    )
    tipo_aplicacao: Optional[str] = Field(
        default=None,
        description="Tipo de aplicação para template especializado (iptv_player, web_browser, etc)"
    )


class ConfiguracaoDiff(BaseModel):
    """Configuração do comando diff."""
    categorias_filtro: Optional[List[str]] = Field(
        default=None,
        description="Categorias de findings a comparar (None = todas)"
    )
    ignorar_filesystem: bool = Field(
        default=False,
        description="Ignorar diferenças de acesso a arquivos na comparação"
    )
    threshold_diferenca_percentual: float = Field(
        default=0.10,
        ge=0.0,
        description="Threshold percentual para reportar diferenças (0.10 = ±10%)"
    )
    threshold_diferenca_absoluta_ms: float = Field(
        default=20.0,
        ge=0.0,
        description="Threshold absoluto para diferenças de latência (milissegundos)"
    )


class ConfiguracaoGeral(BaseModel):
    """
    Configuração geral consolidated do framework.
    
    Suporta hierarquia de configuração:
    1. Defaults hard-coded (este modelo)
    2. Arquivo YAML (carregado via --config)
    3. Variáveis de ambiente (BA_*)
    4. Argumentos CLI (precedência máxima)
    """
    executavel_target: Optional[Path] = Field(
        default=None,
        description="Path do executável da aplicação a analisar"
    )
    args_target: List[str] = Field(
        default_factory=list,
        description="Argumentos para passar ao executável target"
    )
    output_dir: Path = Field(
        default=Path("./analysis_results"),
        description="Diretório para salvar resultados da análise"
    )
    
    captura: ConfiguracaoCaptura = Field(
        default_factory=ConfiguracaoCaptura,
        description="Configuração da camada de captura"
    )
    analise: ConfiguracaoAnalise = Field(
        default_factory=ConfiguracaoAnalise,
        description="Configuração da camada de análise"
    )
    relatorios: ConfiguracaoRelatorios = Field(
        default_factory=ConfiguracaoRelatorios,
        description="Configuração da camada de relatórios"
    )
    diff: ConfiguracaoDiff = Field(
        default_factory=ConfiguracaoDiff,
        description="Configuração do comando diff"
    )
    
    @field_validator('output_dir')
    @classmethod
    def criar_output_dir(cls, v: Path) -> Path:
        """Garante que output_dir existe."""
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    @classmethod
    def from_yaml(cls, yaml_path: Path) -> "ConfiguracaoGeral":
        """
        Carrega configuração de arquivo YAML.
        
        Args:
            yaml_path: Path do arquivo YAML de configuração
            
        Returns:
            Instância de ConfiguracaoGeral com settings do YAML
        """
        import yaml
        
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        return cls(**data)
    
    @classmethod
    def from_env_vars(cls, base_config: Optional["ConfiguracaoGeral"] = None) -> "ConfiguracaoGeral":
        """
        Sobrescreve configuração com variáveis de ambiente BA_*.
        
        Args:
            base_config: Configuração base (defaults ou YAML) para sobrescrever
            
        Returns:
            Configuração com env vars aplicadas
        """
        import os
        
        config_dict = base_config.model_dump() if base_config else {}
        
        # Mapeia env vars para campos de configuração
        env_mappings = {
            'BA_DURATION': ('captura', 'duracao_segundos'),
            'BA_OUTPUT_DIR': ('output_dir',),
            'BA_MONITORS': ('captura', 'monitors_habilitados'),
            'BA_FORMATOS': ('relatorios', 'formatos'),
            'BA_TIPO_APLICACAO': ('relatorios', 'tipo_aplicacao'),
        }
        
        for env_var, path in env_mappings.items():
            if env_var in os.environ:
                value = os.environ[env_var]
                
                # Parse value baseado no tipo
                if 'MONITORS' in env_var or 'FORMATOS' in env_var:
                    value = value.split(',')
                elif 'DURATION' in env_var:
                    value = int(value)
                
                # Aplica valor no config_dict navegando o path
                current = config_dict
                for key in path[:-1]:
                    current = current.setdefault(key, {})
                current[path[-1]] = value
        
        return cls(**config_dict)
    
    def merge_with_cli_args(self, **cli_args) -> "ConfiguracaoGeral":
        """
        Merge configuração com argumentos CLI (precedência máxima).
        
        Args:
            **cli_args: Argumentos vindos do CLI
            
        Returns:
            Nova instância com CLI args aplicados
        """
        config_dict = self.model_dump()
        
        # Atualiza apenas keys especificadas no CLI (não-None)
        for key, value in cli_args.items():
            if value is not None:
                # Navega estrutura nested se necessário
                if '.' in key:
                    parts = key.split('.')
                    current = config_dict
                    for part in parts[:-1]:
                        current = current.setdefault(part, {})
                    current[parts[-1]] = value
                else:
                    config_dict[key] = value
        
        return ConfiguracaoGeral(**config_dict)
