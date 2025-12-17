# -*- coding: utf-8 -*-
"""
Script de teste end-to-end completo do Behavioral Analyzer.
VERSAO SEM EMOJIS para compatibilidade Windows terminal.
"""

import sys
import os
from pathlib import Path
import time
import shutil

# Adiciona raiz ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

print("\nIniciando testes end-to-end...")


def limpar_resultados_anteriores():
    """Remove resultados de testes anteriores."""
    dirs_para_limpar = [
        Path("./test_output"),
        Path("./analysis_results"),
    ]
    
    for dir_path in dirs_para_limpar:
        if dir_path.exists():
            print(f"Limpando: {dir_path}")
            shutil.rmtree(dir_path)


def teste_imports():
    """Teste 1: Valida imports críticos."""
    print("\n" + "=" * 70)
    print("TESTE 1: Imports Criticos")
    print("=" * 70 + "\n")
    
    componentes = [
        ("Domain - Eventos", "behavioral_analyzer.domain.eventos", "EventoRequisicaoHTTP"),
        ("Domain - Descobertas", "behavioral_analyzer.domain.descobertas", "Descoberta"),
        ("Domain - Configuracao", "behavioral_analyzer.domain.configuracao", "ConfiguracaoGeral"),
        ("Capture - ProcessMonitor", "behavioral_analyzer.capture.process", "ProcessMonitor"),
        ("Capture - Orquestrador", "behavioral_analyzer.capture.orquestrador", "CaptureOrchestrator"),
        ("Analysis - HTTPAnalyzer", "behavioral_analyzer.analysis.http_analyzer", "HTTPAnalyzer"),
        ("Analysis - Pipeline", "behavioral_analyzer.analysis.pipeline", "AnalysisPipeline"),
        ("Analysis - PluginLoader", "behavioral_analyzer.analysis.plugin_loader", "PluginLoader"),
        ("Reports - Markdown", "behavioral_analyzer.reports.markdown", "MarkdownReportGenerator"),
        ("Reports - JSON", "behavioral_analyzer.reports.json_generator", "JSONReportGenerator"),
        ("CLI - Principal", "behavioral_analyzer.cli.principal", "main"),
    ]
    
    falhas = []
    
    for nome, modulo, classe in componentes:
        try:
            mod = __import__(modulo, fromlist=[classe])
            getattr(mod, classe)
            print(f"[OK] {nome}")
        except Exception as e:
            print(f"[FALHOU] {nome}: {e}")
            falhas.append((nome, str(e)))
            import traceback
            traceback.print_exc()
    
    if falhas:
        print(f"\n[ERRO] {len(falhas)} import(s) falharam:")
        for nome, erro in falhas:
            print(f"  - {nome}: {erro}")
        return False
    
    print("\n[SUCESSO] Todos os imports OK\n")
    return True


def teste_captura_basica():
    """Teste 2: Captura básica com ProcessMonitor."""
    print("\n" + "=" * 70)
    print("TESTE 2: Captura Basica (ProcessMonitor)")
    print("=" * 70 + "\n")
    
    try:
        from behavioral_analyzer.capture.process import ProcessMonitor
        import os
        
        pid_atual = os.getpid()
        
        config = {
            'pid': pid_atual,
            'intervalo_sampling_segundos': 0.5,
            'capturar_bibliotecas': False,
            'capturar_processos_filhos': False
        }
        
        monitor = ProcessMonitor(config)
        print(f"[OK] ProcessMonitor instanciado para PID {pid_atual}")
        
        monitor.setup()
        print("[OK] Setup executado")
        
        monitor.start()
        print("[OK] Monitor iniciado, aguardando 2s...")
        time.sleep(2)
        
        monitor.stop()
        print("[OK] Monitor parado")
        
        eventos = monitor.get_events()
        print(f"[OK] Eventos capturados: {len(eventos)}")
        
        if len(eventos) > 0:
            print(f"     Primeiro evento: {type(eventos[0]).__name__}")
        
        monitor.cleanup()
        print("[OK] Cleanup executado")
        
        print("\n[SUCESSO] Captura basica funcional\n")
        return True
        
    except Exception as e:
        print(f"\n[FALHOU] {e}\n")
        import traceback
        traceback.print_exc()
        return False


def teste_analise_mock():
    """Teste 3: Análise com dados mock."""
    print("\n" + "=" * 70)
    print("TESTE 3: Analise com Dados Mock")
    print("=" * 70 + "\n")
    
    try:
        from datetime import datetime
        from behavioral_analyzer.domain.eventos import EventoRequisicaoHTTP, EventoRespostaHTTP
        from behavioral_analyzer.analysis.http_analyzer import HTTPAnalyzer
        from behavioral_analyzer.analysis.pipeline import AnalysisPipeline
        
        print("[INFO] Criando 20 eventos HTTP mock...")
        
        eventos = []
        
        for i in range(10):
            req = EventoRequisicaoHTTP(
                timestamp=datetime.now(),
                url=f"http://example.com/api/test{i}",
                metodo="GET",
                headers={"User-Agent": "TestClient/1.0"},
                tamanho_total_bytes=0
            )
            eventos.append(req)
            
            resp = EventoRespostaHTTP(
                timestamp=datetime.now(),
                url=f"http://example.com/api/test{i}",
                metodo="GET",
                status_code=200 if i < 8 else 500,
                headers={"Content-Type": "application/json"},
                corpo='{"status": "ok"}',
                tamanho_total_bytes=20,
                latencia_ms=50.0 + (i * 10)
            )
            eventos.append(resp)
        
        print(f"[OK] Criados {len(eventos)} eventos")
        
        analyzer = HTTPAnalyzer()
        descobertas = analyzer.analisar(eventos)
        print(f"[OK] Analise executada: {len(descobertas)} descobertas")
        
        for i, descoberta in enumerate(descobertas, 1):
            print(f"  {i}. [{descoberta.categoria}] {descoberta.titulo}")
        
        pipeline = AnalysisPipeline(analisadores=[analyzer])
        resultado = pipeline.executar(eventos)
        
        print(f"[OK] Pipeline executado: {len(resultado.descobertas)} descobertas")
        print(f"     Duracao: {resultado.duracao_analise_segundos:.3f}s")
        
        print("\n[SUCESSO] Analise funcional\n")
        return True
        
    except Exception as e:
        print(f"\n[FALHOU] {e}\n")
        import traceback
        traceback.print_exc()
        return False


def teste_relatorios_mock():
    """Teste 4: Geração de relatórios."""
    print("\n" + "=" * 70)
    print("TESTE 4: Geracao de Relatorios")
    print("=" * 70 + "\n")
    
    try:
        from datetime import datetime
        from behavioral_analyzer.domain.descobertas import (
            ResultadoAnalise,
            DescobertaEstatisticasHTTP
        )
        from behavioral_analyzer.reports.markdown import MarkdownReportGenerator
        from behavioral_analyzer.reports.json_generator import JSONReportGenerator
        
        print("[INFO] Criando ResultadoAnalise mock...")
        
        descoberta = DescobertaEstatisticasHTTP(
            descricao="Teste de estatisticas HTTP",
            metadata={'total_requisicoes': 10}
        )
        
        resultado = ResultadoAnalise(
            descobertas=[descoberta],
            duracao_analise_segundos=1.5,
            timestamp_inicio=datetime.now().isoformat(),
            timestamp_fim=datetime.now().isoformat(),
            metadata={'total_eventos': 20}
        )
        
        print("[OK] ResultadoAnalise criado")
        
        md_gen = MarkdownReportGenerator()
        md_content = md_gen.gerar(resultado)
        print(f"[OK] Markdown gerado ({len(md_content)} bytes)")
        
        output_dir = Path("./test_output")
        md_path = md_gen.salvar(resultado, output_dir)
        print(f"[OK] Markdown salvo: {md_path}")
        
        json_gen = JSONReportGenerator()
        json_content = json_gen.gerar(resultado)
        print(f"[OK] JSON gerado ({len(json_content)} bytes)")
        
        json_path = json_gen.salvar(resultado, output_dir)
        print(f"[OK] JSON salvo: {json_path}")
        
        print("\n[SUCESSO] Relatorios gerados\n")
        return True
        
    except Exception as e:
        print(f"\n[FALHOU] {e}\n")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Executa bateria completa."""
    print("\n" + "=" * 70)
    print(" TESTE END-TO-END - BEHAVIORAL ANALYZER")
    print("=" * 70)
    
    limpar_resultados_anteriores()
    
    resultados = []
    
    resultados.append(("Imports Criticos", teste_imports()))
    resultados.append(("Captura Basica", teste_captura_basica()))
    resultados.append(("Analise Mock", teste_analise_mock()))
    resultados.append(("Relatorios Mock", teste_relatorios_mock()))
    
    print("\n" + "=" * 70)
    print(" RESUMO DOS TESTES")
    print("=" * 70 + "\n")
    
    total = len(resultados)
    aprovados = sum(1 for _, resultado in resultados if resultado)
    
    for nome, resultado in resultados:
        status = "[PASSOU]" if resultado else "[FALHOU]"
        print(f"{status:<12} {nome}")
    
    print(f"\nTotal: {aprovados}/{total} passaram ({aprovados/total*100:.0f}%)")
    
    if aprovados == total:
        print("\n" + "=" * 70)
        print(" SUCESSO TOTAL!")
        print("=" * 70)
        print("\nFramework pronto para uso!")
        return 0
    else:
        print(f"\n[AVISO] {total - aprovados} teste(s) falharam")
        return 1


if __name__ == "__main__":
    sys.exit(main())
