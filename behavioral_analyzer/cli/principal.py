"""
CLI Principal - Interface de linha de comando do Behavioral Analyzer.

Implementa comandos Click para análise de aplicações desktop.
"""

import sys
import click
from pathlib import Path
from typing import Optional

# Configuração de logging ANTES de imports do framework
import structlog

# Configura structlog para output legível
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.dev.ConsoleRenderer(colors=True)
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)


@click.group()
@click.version_option(version='0.1.0')
def cli():
    """
    Behavioral Analyzer - Framework de Análise Comportamental de Aplicações Desktop.
    
    Analise aplicações desktop de forma não-invasiva capturando interações
    com sistema operacional e rede, processando via pipeline extensível
    e gerando relatórios técnicos estruturados.
    """
    pass


@cli.command()
@click.argument('executavel_target', type=click.Path(exists=True, path_type=Path))
@click.option(
    '--args',
    multiple=True,
    help='Argumentos para passar ao executável target'
)
@click.option(
    '--duracao',
    type=int,
    default=60,
    help='Duração da captura em segundos (default: 60)'
)
@click.option(
    '--output-dir',
    type=click.Path(path_type=Path),
    default=Path('./analysis_results'),
    help='Diretório para salvar resultados'
)
@click.option(
    '--monitors',
    multiple=True,
    type=click.Choice(['process', 'filesystem', 'network'], case_sensitive=False),
    default=['process'],
    help='Monitors a habilitar (default: process)'
)
@click.option(
    '--analisadores',
    multiple=True,
    default=['HTTPAnalyzer'],
    help='Analisadores a executar (default: HTTPAnalyzer)'
)
@click.option(
    '--formato-relatorio',
    multiple=True,
    type=click.Choice(['markdown', 'json'], case_sensitive=False),
    default=['markdown'],
    help='Formatos de relatório (default: markdown)'
)
@click.option(
    '--verbose',
    is_flag=True,
    help='Modo verbose com logging detalhado'
)
@click.option(
    '--debug',
    is_flag=True,
    help='Modo debug com informações técnicas maximizadas'
)
def analisar(
    executavel_target: Path,
    args: tuple,
    duracao: int,
    output_dir: Path,
    monitors: tuple,
    analisadores: tuple,
    formato_relatorio: tuple,
    verbose: bool,
    debug: bool
):
    """
    Analisa aplicação desktop capturando comportamento.
    
    EXECUTAVEL_TARGET: Path do executável da aplicação a analisar
    
    Exemplo:
        behavioral-analyzer analisar ./app.exe --duracao 30 --monitors process network
    """
    logger = structlog.get_logger()
    
    # Configura nível de log
    import logging
    if debug:
        logging.basicConfig(level=logging.DEBUG)
        logger.debug("Modo DEBUG ativado")
    elif verbose:
        logging.basicConfig(level=logging.INFO)
        logger.info("Modo VERBOSE ativado")
    else:
        logging.basicConfig(level=logging.WARNING)
    
    logger.info(
        "Iniciando análise",
        executavel=str(executavel_target),
        duracao=duracao,
        monitors=list(monitors)
    )
    
    try:
        # Importa componentes do framework
        from behavioral_analyzer.domain.configuracao import ConfiguracaoGeral
        from behavioral_analyzer.capture.orquestrador import CaptureOrchestrator
        from behavioral_analyzer.analysis.pipeline import AnalysisPipeline
        from behavioral_analyzer.analysis.plugin_loader import PluginLoader
        from behavioral_analyzer.reports.markdown import MarkdownReportGenerator
        from behavioral_analyzer.reports.json_generator import JSONReportGenerator
        
        # === ETAPA 1: Configuração ===
        logger.info("Etapa 1/4: Configurando análise")
        
        config = ConfiguracaoGeral(
            executavel_target=executavel_target,
            args_target=list(args),
            output_dir=output_dir
        )
        
        # Configura duração e monitors
        config.captura.duracao_segundos = duracao
        config.captura.monitors_habilitados = list(monitors)
        
        logger.info(
            "Configuração criada",
            monitors=config.captura.monitors_habilitados,
            duracao=config.captura.duracao_segundos
        )
        
        # === ETAPA 2: Captura ===
        logger.info("Etapa 2/4: Executando captura")
        
        orquestrador = CaptureOrchestrator(config)
        
        click.echo("\n🔍 Iniciando captura de eventos...")
        click.echo(f"   Executável: {executavel_target}")
        click.echo(f"   Duração: {duracao}s")
        click.echo(f"   Monitors: {', '.join(monitors)}")
        click.echo()
        
        try:
            diretorio_eventos = orquestrador.executar()
            
            click.echo(f"✅ Captura concluída")
            click.echo(f"   Eventos salvos em: {diretorio_eventos}")
            click.echo()
            
        except Exception as e:
            logger.error("Erro durante captura", erro=str(e), tipo=type(e).__name__)
            click.echo(f"\n❌ Erro durante captura: {e}", err=True)
            if debug:
                import traceback
                traceback.print_exc()
            sys.exit(1)
        
        # === ETAPA 3: Análise ===
        logger.info("Etapa 3/4: Executando análise")
        
        click.echo("📊 Iniciando análise de eventos...")
        
        # Descobre e instancia analisadores
        loader = PluginLoader()
        analisadores_disponiveis = loader.descobrir_analisadores()
        
        logger.info(
            "Analisadores disponíveis",
            total=len(analisadores_disponiveis),
            nomes=list(analisadores_disponiveis.keys())
        )
        
        # Filtra analisadores solicitados
        analisadores_nomes = list(analisadores) if analisadores else list(analisadores_disponiveis.keys())
        analisadores_instancias = loader.instanciar_analisadores(nomes=analisadores_nomes)
        
        click.echo(f"   Analisadores: {', '.join([a.nome for a in analisadores_instancias])}")
        click.echo()
        
        # Executa pipeline
        pipeline = AnalysisPipeline(analisadores=analisadores_instancias)
        
        try:
            resultado = pipeline.executar_de_diretorio(diretorio_eventos)
            
            click.echo(f"✅ Análise concluída")
            click.echo(f"   Descobertas: {len(resultado.descobertas)}")
            click.echo(f"   Duração: {resultado.duracao_analise_segundos:.2f}s")
            click.echo()
            
        except Exception as e:
            logger.error("Erro durante análise", erro=str(e), tipo=type(e).__name__)
            click.echo(f"\n❌ Erro durante análise: {e}", err=True)
            if debug:
                import traceback
                traceback.print_exc()
            sys.exit(1)
        
        # === ETAPA 4: Relatórios ===
        logger.info("Etapa 4/4: Gerando relatórios")
        
        click.echo("📝 Gerando relatórios...")
        
        relatorios_gerados = []
        
        for formato in formato_relatorio:
            try:
                if formato == 'markdown':
                    generator = MarkdownReportGenerator(config={'verbose': verbose or debug})
                    relatorio_path = generator.salvar(resultado, output_dir, nome_arquivo="relatorio")
                    relatorios_gerados.append((formato, relatorio_path))
                    
                elif formato == 'json':
                    generator = JSONReportGenerator()
                    relatorio_path = generator.salvar(resultado, output_dir, nome_arquivo="relatorio")
                    relatorios_gerados.append((formato, relatorio_path))
                
                logger.info("Relatório gerado", formato=formato, path=str(relatorio_path))
                
            except Exception as e:
                logger.error(
                    "Erro ao gerar relatório",
                    formato=formato,
                    erro=str(e)
                )
                click.echo(f"   ⚠️  Erro ao gerar relatório {formato}: {e}", err=True)
        
        # === Resumo Final ===
        click.echo()
        click.echo("=" * 70)
        click.echo("✅ ANÁLISE COMPLETA")
        click.echo("=" * 70)
        click.echo()
        click.echo(f"📁 Diretório de Resultados: {output_dir}")
        click.echo(f"📊 Total de Descobertas: {len(resultado.descobertas)}")
        click.echo()
        click.echo("📝 Relatórios Gerados:")
        for formato, path in relatorios_gerados:
            click.echo(f"   - {formato.upper()}: {path}")
        click.echo()
        
        logger.info("Análise finalizada com sucesso")
        
    except KeyboardInterrupt:
        click.echo("\n\n⚠️  Análise interrompida pelo usuário", err=True)
        logger.warning("Análise interrompida por KeyboardInterrupt")
        sys.exit(130)
    
    except Exception as e:
        logger.error(
            "Erro fatal não tratado",
            erro=str(e),
            tipo=type(e).__name__
        )
        click.echo(f"\n❌ Erro fatal: {e}", err=True)
        if debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command()
def listar_plugins():
    """Lista analisadores disponíveis (built-in e plugins)."""
    from behavioral_analyzer.analysis.plugin_loader import PluginLoader
    
    click.echo("\n📦 Analisadores Disponíveis\n")
    
    loader = PluginLoader()
    analisadores = loader.descobrir_analisadores()
    
    if not analisadores:
        click.echo("   Nenhum analisador encontrado.")
        return
    
    for nome, classe in analisadores.items():
        tipos_suportados = [t.__name__ for t in classe.tipos_eventos_suportados]
        dependencias = getattr(classe, 'dependencias', [])
        
        click.echo(f"• {nome}")
        click.echo(f"  Tipos de eventos: {', '.join(tipos_suportados) if tipos_suportados else 'Todos'}")
        if dependencias:
            click.echo(f"  Dependências: {', '.join(dependencias)}")
        click.echo()


def main():
    """Entry point principal."""
    cli()


if __name__ == '__main__':
    main()
