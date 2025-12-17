# -*- coding: utf-8 -*-
"""
compare_apps.py - Sistema de Analise Comparativa e Roadmap Automatico.

Dois modos:
1. BOOTSTRAP: Analisa referencia e gera blueprint inicial
2. COMPARE: Analisa referencia + desenvolvimento e gera roadmap de gaps

Uso:
    # Modo Bootstrap - gerar plano inicial
    python compare_apps.py bootstrap --reference IPTV.exe --output blueprint.md
    
    # Modo Compare - comparar e gerar roadmap
    python compare_apps.py compare --reference IPTV.exe --development MeuApp.exe --output roadmap.md
"""

import sys
import click
from pathlib import Path
import subprocess

# Adiciona framework ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from behavioral_analyzer.capture.process import ProcessMonitor
from behavioral_analyzer.analysis.http_analyzer import HTTPAnalyzer
from behavioral_analyzer.analysis.diff_analyzer import DiffAnalyzer
from behavioral_analyzer.analysis.pipeline import AnalysisPipeline
from behavioral_analyzer.reports.roadmap_generator import RoadmapGenerator
from behavioral_analyzer.reports.bootstrap_generator import BootstrapGenerator
from behavioral_analyzer.domain.descobertas import ResultadoAnalise


def analisar_aplicacao(executavel: Path, duracao: int, nome_app: str) -> ResultadoAnalise:
    """
    Analisa uma aplicacao e retorna ResultadoAnalise.
    
    Args:
        executavel: Path do executavel
        duracao: Duracao da captura em segundos
        nome_app: Nome descritivo do app (para logs)
        
    Returns:
        ResultadoAnalise completo
    """
    print(f"\n{'='*70}")
    print(f" Analisando: {nome_app}")
    print(f"{'='*70}\n")
    
    # Obtem ou inicia processo
    pid = obter_ou_iniciar_processo(executavel, nome_app)
    
    if not pid:
        print(f"[ERRO] Nao foi possivel iniciar/detectar {nome_app}")
        sys.exit(1)
    
    print(f"[INFO] PID: {pid}")
    print(f"[INFO] Duracao: {duracao}s\n")
    
    # Captura com ProcessMonitor
    print("[1/3] Capturando eventos...")
    
    config = {
        'pid': pid,
        'intervalo_sampling_segundos': 1.0,
        'capturar_bibliotecas': True,
        'capturar_processos_filhos': True
    }
    
    monitor = ProcessMonitor(config)
    
    try:
        monitor.setup()
        monitor.start()
        
        # Progress simples
        import time
        for i in range(duracao):
            print(f"\r      Progresso: {i+1}/{duracao}s", end="", flush=True)
            time.sleep(1)
        
        print()
        monitor.stop()
        
        eventos = monitor.get_events()
        print(f"      OK - {len(eventos)} eventos capturados\n")
        
        monitor.cleanup()
    
    except Exception as e:
        print(f"\n[ERRO] Falha na captura: {e}")
        sys.exit(1)
    
    # Analise com HTTPAnalyzer
    print("[2/3] Analisando eventos...")
    
    analyzer = HTTPAnalyzer()
    pipeline = AnalysisPipeline(analisadores=[analyzer], paralelizar=False)
    resultado = pipeline.executar(eventos)
    
    print(f"      OK - {len(resultado.descobertas)} descobertas\n")
    
    print("[3/3] Analise completa!\n")
    
    return resultado


def obter_ou_iniciar_processo(executavel: Path, nome_app: str) -> int:
    """
    Tenta obter PID de processo rodando ou inicia novo.
    
    Args:
        executavel: Path do executavel
        nome_app: Nome do app (para procurar processo)
        
    Returns:
        PID do processo ou None
    """
    # Tenta encontrar processo ja rodando
    try:
        proc_name = executavel.stem  # Nome sem extensao
        
        result = subprocess.run(
            ['powershell', '-Command',
             f"Get-Process | Where-Object {{ $_.ProcessName -like '*{proc_name}*' }} | Select-Object -First 1 -ExpandProperty Id"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.stdout.strip():
            pid = int(result.stdout.strip())
            print(f"[INFO] Processo {nome_app} ja rodando (PID {pid})")
            return pid
    
    except:
        pass
    
    # Se nao encontrou, tenta iniciar
    print(f"[INFO] Iniciando {nome_app}...")
    
    try:
        subprocess.Popen([str(executavel)])
        
        # Aguarda processo iniciar
        import time
        time.sleep(3)
        
        # Tenta obter PID novamente
        result = subprocess.run(
            ['powershell', '-Command',
             f"Get-Process | Where-Object {{ $_.ProcessName -like '*{proc_name}*' }} | Select-Object -First 1 -ExpandProperty Id"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.stdout.strip():
            return int(result.stdout.strip())
    
    except Exception as e:
        print(f"[ERRO] Falha ao iniciar: {e}")
    
    return None


@click.group()
def cli():
    """Sistema de Analise Comparativa para Apps Desktop."""
    pass


@cli.command()
@click.option('--reference', '-r', type=click.Path(exists=True, path_type=Path), required=True,
              help='Executavel do app referencia')
@click.option('--output', '-o', type=click.Path(path_type=Path), default=Path('blueprint.md'),
              help='Arquivo de saida (default: blueprint.md)')
@click.option('--duration', '-d', type=int, default=30,
              help='Duracao da captura em segundos (default: 30)')
def bootstrap(reference, output, duration):
    """
    Modo BOOTSTRAP: Gera blueprint inicial baseado apenas em app referencia.
    
    Use para iniciar desenvolvimento analisando apenas o app que deseja replicar.
    """
    print("\n" + "="*70)
    print(" MODO: BOOTSTRAP - Gerando Blueprint Inicial")
    print("="*70)
    
    nome_ref = reference.stem
    
    # 1. Analisar referencia
    resultado_ref = analisar_aplicacao(reference, duration, f"Referencia: {nome_ref}")
    
    # 2. Gerar blueprint
    print(f"{'='*70}")
    print(" Gerando Blueprint")
    print(f"{'='*70}\n")
    
    generator = BootstrapGenerator()
    blueprint = generator.gerar(resultado_ref, nome_referencia=nome_ref)
    
    # 3. Salvar
    output.write_text(blueprint, encoding='utf-8')
    
    print(f"[OK] Blueprint salvo em: {output}\n")
    
    # Resumo
    print("="*70)
    print(" SUCESSO!")
    print("="*70)
    print(f"\nBlueprint gerado baseado em: {nome_ref}")
    print(f"Arquivo: {output}")
    print("\nProximo passo:")
    print("1. Revisar blueprint.md")
    print("2. Implementar features identificadas")
    print(f"3. Comparar com: python {Path(__file__).name} compare --reference {reference} --development SeuApp.exe")
    print()


@cli.command()
@click.option('--reference', '-r', type=click.Path(exists=True, path_type=Path), required=True,
              help='Executavel do app referencia')
@click.option('--development', '-d', type=click.Path(exists=True, path_type=Path), required=True,
              help='Executavel do seu app em desenvolvimento')
@click.option('--output', '-o', type=click.Path(path_type=Path), default=Path('roadmap.md'),
              help='Arquivo de saida (default: roadmap.md)')
@click.option('--duration', '-t', type=int, default=30,
              help='Duracao da captura em segundos (default: 30)')
def compare(reference, development, output, duration):
    """
    Modo COMPARE: Compara referencia vs desenvolvimento e gera roadmap de melhorias.
    
    Analisa ambos os apps e identifica gaps/vantagens.
    """
    print("\n" + "="*70)
    print(" MODO: COMPARE - Analise Comparativa")
    print("="*70)
    
    nome_ref = reference.stem
    nome_dev = development.stem
    
    # 1. Analisar referencia
    resultado_ref = analisar_aplicacao(reference, duration, f"Referencia: {nome_ref}")
    
    # 2. Analisar desenvolvimento
    resultado_dev = analisar_aplicacao(development, duration, f"Desenvolvimento: {nome_dev}")
    
    # 3. Comparar
    print(f"{'='*70}")
    print(" Comparando Aplicacoes")
    print(f"{'='*70}\n")
    
    diff_analyzer = DiffAnalyzer()
    diferencas = diff_analyzer.comparar(resultado_ref, resultado_dev)
    
    print(f"[OK] {len(diferencas)} diferencas identificadas\n")
    
    # Mostra resumo
    from collections import Counter
    tipos = Counter(d.tipo_diferenca for d in diferencas)
    print("Distribuicao:")
    for tipo, count in tipos.items():
        print(f"  - {tipo}: {count}")
    print()
    
    # 4. Gerar roadmap
    print(f"{'='*70}")
    print(" Gerando Roadmap")
    print(f"{'='*70}\n")
    
    generator = RoadmapGenerator()
    roadmap = generator.gerar(
        diferencas,
        nome_referencia=nome_ref,
        nome_desenvolvimento=nome_dev
    )
    
    # 5. Salvar
    output.write_text(roadmap, encoding='utf-8')
    
    print(f"[OK] Roadmap salvo em: {output}\n")
    
    # Resumo final
    print("="*70)
    print(" SUCESSO!")
    print("="*70)
    print(f"\nComparacao: {nome_dev} vs {nome_ref}")
    print(f"Diferencas: {len(diferencas)}")
    print(f"Arquivo: {output}")
    print("\nProximo passo:")
    print("1. Revisar roadmap.md")
    print("2. Implementar gaps criticos")
    print("3. Re-executar compare para validar progressos")
    print()


if __name__ == '__main__':
    cli()
