# -*- coding: utf-8 -*-
"""
Analise detalhada do IPTV Smarters - versao estavel.
Usa apenas ProcessMonitor para evitar complexidade do mitmproxy.
"""

import sys
from pathlib import Path
import time

sys.path.insert(0, str(Path(__file__).parent.parent))

from behavioral_analyzer.capture.process import ProcessMonitor
from behavioral_analyzer.analysis.http_analyzer import HTTPAnalyzer
from behavioral_analyzer.analysis.pipeline import AnalysisPipeline
from behavioral_analyzer.reports.markdown import MarkdownReportGenerator
from behavioral_analyzer.reports.json_generator import JSONReportGenerator

print("\n" + "=" * 70)
print(" ANALISE DETALHADA: IPTV Smarters Expert")
print(" ProcessMonitor (Versao Estavel)")
print("=" * 70 + "\n")

# Obtem PID ativo
import subprocess
result = subprocess.run(
    ['powershell', '-Command', 
     "Get-Process | Where-Object { $_.ProcessName -like '*IPTV*' } | Select-Object -First 1 -ExpandProperty Id"],
    capture_output=True,
    text=True
)

PID_IPTV = int(result.stdout.strip()) if result.stdout.strip() else None

if not PID_IPTV:
    print("[ERRO] IPTV Smarters nao detectado!")
    print("Abra o app primeiro.")
    sys.exit(1)

print(f"[INFO] IPTV detectado - PID {PID_IPTV}")

DURACAO = 60  # 1 minuto completo

print(f"[INFO] Duracao: {DURACAO}s com sampling a cada 0.5s")
print("[INFO] Capturando: CPU, memoria, threads, bibliotecas, processos filhos")
print()

# Captura detalhada
print("=" * 70)
print("ETAPA 1/3: Captura Detalhada")
print("=" * 70 + "\n")

config = {
    'pid': PID_IPTV,
    'intervalo_sampling_segundos': 0.5,  # Mais frequente
    'capturar_bibliotecas': True,
    'capturar_processos_filhos': True
}

monitor = ProcessMonitor(config)

try:
    print("[1/4] Setup...")
    monitor.setup()
    processo = monitor._process
    print(f"      OK - Processo: {processo.name()}")
    print(f"      Caminho: {processo.exe()}")
    print(f"      Threads: {processo.num_threads()}")
    print()
    
    print(f"[2/4] Iniciando captura...")
    monitor.start()
    print("      OK - Monitor ativo")
    print()
    
    print(f"[3/4] Capturando {DURACAO}s...")
    print("      (USE o IPTV agora - reproduza videos, navegue, etc)")
    print()
    
    # Progress detalhado
    for i in range(DURACAO):
        progress = int((i / DURACAO) * 50)
        bar = "#" * progress + "-" * (50 - progress)
        
        # Mostra stats em tempo real
        try:
            cpu = processo.cpu_percent()
            mem = processo.memory_info().rss / (1024 * 1024)  # MB
            threads = processo.num_threads()
            stats = f"CPU:{cpu:5.1f}% MEM:{mem:6.1f}MB Threads:{threads}"
        except:
            stats = ""
        
        print(f"\r      [{bar}] {i+1}/{DURACAO}s {stats}", end="", flush=True)
        time.sleep(1)
    
    print("\n      OK - Captura completa")
    print()
    
    print("[4/4] Finalizando...")
    monitor.stop()
    
    eventos = monitor.get_events()
    print(f"      OK - {len(eventos)} eventos capturados")
    
    monitor.cleanup()
    print("      OK - Cleanup\n")
    
    # Analise dos eventos
    print("Distribuicao de eventos:")
    from collections import Counter
    tipos = Counter(type(e).__name__ for e in eventos)
    for tipo, count in tipos.most_common():
        print(f"  - {tipo}: {count}")
    print()

except Exception as e:
    print(f"\n[ERRO] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Analise
print("=" * 70)
print("ETAPA 2/3: Analise")
print("=" * 70 + "\n")

try:
    analyzer = HTTPAnalyzer()
    pipeline = AnalysisPipeline(analisadores=[analyzer], paralelizar=False)
    resultado = pipeline.executar(eventos)
    
    print(f"Descobertas: {len(resultado.descobertas)}")
    print(f"Duracao: {resultado.duracao_analise_segundos:.3f}s")
    
    if resultado.descobertas:
        print("\nDescobertas geradas:")
        for i, d in enumerate(resultado.descobertas, 1):
            print(f"  {i}. [{d.categoria}] {d.titulo}")
    print()

except Exception as e:
    print(f"\n[ERRO] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Relatorios
print("=" * 70)
print("ETAPA 3/3: Relatorios")
print("=" * 70 + "\n")

output_dir = Path("./analise_iptv_detalhada")

try:
    md_gen = MarkdownReportGenerator(config={'verbose': True, 'tipo_aplicacao': 'iptv'})
    md_path = md_gen.salvar(resultado, output_dir, nome_arquivo="relatorio_detalhado")
    print(f"[OK] Markdown: {md_path}")
    
    json_gen = JSONReportGenerator()
    json_path = json_gen.salvar(resultado, output_dir, nome_arquivo="relatorio_detalhado")
    print(f"[OK] JSON: {json_path}\n")

except Exception as e:
    print(f"\n[ERRO] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Resumo final
print("=" * 70)
print(" SUCESSO!")
print("=" * 70 + "\n")

print(f"Aplicacao: IPTV Smarters Expert")
print(f"PID: {PID_IPTV}")
print(f"Eventos: {len(eventos)}")
print(f"Descobertas: {len(resultado.descobertas)}")
print(f"Relatorios: {output_dir}/\n")

print("Veja os detalhes em:")
print(f"  {md_path}")
print()
