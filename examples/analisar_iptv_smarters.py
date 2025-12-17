# -*- coding: utf-8 -*-
"""
Script de análise do IPTV Smarters Expert.
Executa captura com ProcessMonitor por 60 segundos e gera relatório.
"""

import sys
from pathlib import Path
import time

# Adiciona framework ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from behavioral_analyzer.domain.configuracao import ConfiguracaoGeral
from behavioral_analyzer.capture.process import ProcessMonitor
from behavioral_analyzer.analysis.http_analyzer import HTTPAnalyzer
from behavioral_analyzer.analysis.pipeline import AnalysisPipeline
from behavioral_analyzer.reports.markdown import MarkdownReportGenerator
from behavioral_analyzer.reports.json_generator import JSONReportGenerator

print("\n" + "=" * 70)
print(" ANALISE: IPTV Smarters Expert")
print("=" * 70 + "\n")

# PID do app (obtido anteriormente)
PID_IPTV = 20992
DURACAO_CAPTURA = 60  # segundos

print(f"[INFO] Configurando captura para PID {PID_IPTV}")
print(f"[INFO] Duracao: {DURACAO_CAPTURA}s")
print()

# === ETAPA 1: Captura ===
print("=" * 70)
print("ETAPA 1/3: Captura de Eventos")
print("=" * 70 + "\n")

config_monitor = {
    'pid': PID_IPTV,
    'intervalo_sampling_segundos': 1.0,
    'capturar_bibliotecas': True,
    'capturar_processos_filhos': True
}

monitor = ProcessMonitor(config_monitor)

try:
    print("[1/4] Setup do monitor...")
    monitor.setup()
    print("      OK - Processo detectado")
    
    print(f"[2/4] Iniciando captura por {DURACAO_CAPTURA}s...")
    monitor.start()
    print("      OK - Monitor ativo")
    
    print(f"[3/4] Aguardando {DURACAO_CAPTURA}s...")
    print("      (Interaja com o app IPTV agora!)")
    
    # Progress bar simples
    for i in range(DURACAO_CAPTURA):
        progress = int((i / DURACAO_CAPTURA) * 50)
        bar = "#" * progress + "-" * (50 - progress)
        print(f"\r      [{bar}] {i+1}/{DURACAO_CAPTURA}s", end="", flush=True)
        time.sleep(1)
    
    print("\n      OK - Captura completa")
    
    print("[4/4] Finalizando monitor...")
    monitor.stop()
    
    eventos = monitor.get_events()
    print(f"      OK - {len(eventos)} eventos capturados")
    
    monitor.cleanup()
    print("      OK - Cleanup executado\n")

except Exception as e:
    print(f"\n[ERRO] Falha na captura: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# === ETAPA 2: Análise ===
print("=" * 70)
print("ETAPA 2/3: Analise de Eventos")
print("=" * 70 + "\n")

try:
    print("[1/2] Instanciando HTTPAnalyzer...")
    analyzer = HTTPAnalyzer()
    print("      OK")
    
    print("[2/2] Executando pipeline de analise...")
    pipeline = AnalysisPipeline(analisadores=[analyzer], paralelizar=False)
    resultado = pipeline.executar(eventos)
    
    print(f"      OK - {len(resultado.descobertas)} descobertas geradas")
    print(f"      Duracao: {resultado.duracao_analise_segundos:.3f}s\n")
    
    # Mostra resumo das descobertas
    if resultado.descobertas:
        print("   Descobertas:")
        for i, descoberta in enumerate(resultado.descobertas, 1):
            print(f"   {i}. [{descoberta.categoria}] {descoberta.titulo}")
    print()

except Exception as e:
    print(f"\n[ERRO] Falha na analise: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# === ETAPA 3: Relatórios ===
print("=" * 70)
print("ETAPA 3/3: Geracao de Relatorios")
print("=" * 70 + "\n")

output_dir = Path("./analise_iptv_smarters")

try:
    print("[1/2] Gerando relatorio Markdown...")
    md_gen = MarkdownReportGenerator(config={'verbose': True, 'tipo_aplicacao': 'iptv'})
    md_path = md_gen.salvar(resultado, output_dir, nome_arquivo="relatorio_iptv")
    print(f"      OK - Salvo em: {md_path}")
    
    print("[2/2] Gerando relatorio JSON...")
    json_gen = JSONReportGenerator()
    json_path = json_gen.salvar(resultado, output_dir, nome_arquivo="relatorio_iptv")
    print(f"      OK - Salvo em: {json_path}\n")

except Exception as e:
    print(f"\n[ERRO] Falha nos relatorios: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# === Resumo Final ===
print("=" * 70)
print(" ANALISE COMPLETA!")
print("=" * 70 + "\n")

print(f"Aplicacao: IPTV Smarters Expert (PID {PID_IPTV})")
print(f"Eventos capturados: {len(eventos)}")
print(f"Descobertas geradas: {len(resultado.descobertas)}")
print(f"Relatorios salvos em: {output_dir}/")
print()
print(f"Veja o relatorio completo em:")
print(f"  {md_path}")
print()

print("=" * 70)
print(" Framework funcionando perfeitamente!")
print("=" * 70 + "\n")
