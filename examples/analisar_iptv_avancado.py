# -*- coding: utf-8 -*-
"""
Analise avancada do IPTV Smarters Expert.
Combina ProcessMonitor + NetworkMonitor para captura completa.
"""

import sys
from pathlib import Path
import time

sys.path.insert(0, str(Path(__file__).parent.parent))

from behavioral_analyzer.domain.configuracao import ConfiguracaoGeral
from behavioral_analyzer.capture.process import ProcessMonitor
from behavioral_analyzer.capture.network import NetworkMonitor
from behavioral_analyzer.analysis.http_analyzer import HTTPAnalyzer
from behavioral_analyzer.analysis.pipeline import AnalysisPipeline
from behavioral_analyzer.reports.markdown import MarkdownReportGenerator
from behavioral_analyzer.reports.json_generator import JSONReportGenerator

print("\n" + "=" * 70)
print(" ANALISE AVANCADA: IPTV Smarters Expert")
print(" ProcessMonitor + NetworkMonitor")
print("=" * 70 + "\n")

# Obtem PID do IPTV ativo
import subprocess
result = subprocess.run(
    ['powershell', '-Command', 
     "Get-Process | Where-Object { $_.ProcessName -like '*IPTV*' } | Select-Object -First 1 -ExpandProperty Id"],
    capture_output=True,
    text=True
)

PID_IPTV = int(result.stdout.strip()) if result.stdout.strip() else None

if not PID_IPTV:
    print("[ERRO] IPTV Smarters nao esta rodando!")
    print("Abra o app e execute novamente.")
    sys.exit(1)

print(f"[INFO] IPTV detectado - PID {PID_IPTV}")

DURACAO_CAPTURA = 30  # Duraçao reduzida para teste
PORTA_PROXY = 8888

print(f"[INFO] Duracao: {DURACAO_CAPTURA}s")
print(f"[INFO] Proxy mitmproxy: 127.0.0.1:{PORTA_PROXY}")
print()

# === ETAPA 1: Captura com 2 Monitors ===
print("=" * 70)
print("ETAPA 1/3: Captura com ProcessMonitor + NetworkMonitor")
print("=" * 70 + "\n")

eventos_todos = []

# ProcessMonitor
print("[1/6] Configurando ProcessMonitor...")
config_process = {
    'pid': PID_IPTV,
    'intervalo_sampling_segundos': 2.0,
    'capturar_bibliotecas': True,
    'capturar_processos_filhos': False
}

monitor_process = ProcessMonitor(config_process)

try:
    monitor_process.setup()
    print("      OK - ProcessMonitor pronto")
    
    # NetworkMonitor
    print("[2/6] Configurando NetworkMonitor...")
    config_network = {
        'porta': PORTA_PROXY,
        'modo_transparente': False,  # Manual para IPTV
        'filtros_excluir': ['*googleapis*', '*microsoft*'],  # Foca em streaming
        'tamanho_maximo_corpo_kb': 50
    }
    
    try:
        monitor_network = NetworkMonitor(config_network)
        monitor_network.setup()
        print("      OK - NetworkMonitor pronto")
        usa_network = True
    except Exception as e:
        print(f"      AVISO - NetworkMonitor falhou: {e}")
        print("      Continuando apenas com ProcessMonitor")
        monitor_network = None
        usa_network = False
    
    print(f"[3/6] Iniciando monitors...")
    monitor_process.start()
    print("      OK - ProcessMonitor ativo")
    
    if usa_network:
        monitor_network.start()
        print(f"      OK - NetworkMonitor ativo (porta {PORTA_PROXY})")
        print()
        print("      " + "!" * 60)
        print("      IMPORTANTE: Configure o IPTV para usar proxy:")
        print(f"      HTTP Proxy: 127.0.0.1:{PORTA_PROXY}")
        print("      " + "!" * 60)
    
    print(f"\n[4/6] Capturando por {DURACAO_CAPTURA}s...")
    print("      (Reproduza conteudo no IPTV AGORA!)")
    
    # Progress
    for i in range(DURACAO_CAPTURA):
        progress = int((i / DURACAO_CAPTURA) * 50)
        bar = "#" * progress + "-" * (50 - progress)
        print(f"\r      [{bar}] {i+1}/{DURACAO_CAPTURA}s", end="", flush=True)
        time.sleep(1)
    
    print("\n      OK - Captura completa")
    
    print("[5/6] Parando monitors...")
    monitor_process.stop()
    eventos_process = monitor_process.get_events()
    print(f"      OK - ProcessMonitor: {len(eventos_process)} eventos")
    
    if usa_network:
        monitor_network.stop()
        eventos_network = monitor_network.get_events()
        print(f"      OK - NetworkMonitor: {len(eventos_network)} eventos")
        eventos_todos = eventos_process + eventos_network
    else:
        eventos_todos = eventos_process
    
    print(f"[6/6] Cleanup...")
    monitor_process.cleanup()
    if usa_network:
        monitor_network.cleanup()
    print("      OK\n")
    
    print(f"TOTAL DE EVENTOS CAPTURADOS: {len(eventos_todos)}")
    
    # Mostra tipos de eventos
    from collections import Counter
    tipos = Counter(type(e).__name__ for e in eventos_todos)
    print("\nDistribuicao por tipo:")
    for tipo, count in tipos.most_common():
        print(f"  - {tipo}: {count}")
    print()

except Exception as e:
    print(f"\n[ERRO] Falha na captura: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# === ETAPA 2: Analise ===
print("=" * 70)
print("ETAPA 2/3: Analise com HTTPAnalyzer")
print("=" * 70 + "\n")

try:
    analyzer = HTTPAnalyzer()
    pipeline = AnalysisPipeline(analisadores=[analyzer], paralelizar=False)
    resultado = pipeline.executar(eventos_todos)
    
    print(f"Total de descobertas: {len(resultado.descobertas)}")
    
    if resultado.descobertas:
        print("\nDescobertas:")
        for i, desc in enumerate(resultado.descobertas, 1):
            print(f"  {i}. [{desc.categoria}] {desc.titulo}")
            if desc.severidade:
                print(f"     Severidade: {desc.severidade}")
    print()

except Exception as e:
    print(f"\n[ERRO] Falha na analise: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# === ETAPA 3: Relatorios ===
print("=" * 70)
print("ETAPA 3/3: Geracao de Relatorios")
print("=" * 70 + "\n")

output_dir = Path("./analise_iptv_completa")

try:
    md_gen = MarkdownReportGenerator(config={'verbose': True, 'tipo_aplicacao': 'iptv'})
    md_path = md_gen.salvar(resultado, output_dir, nome_arquivo="relatorio_completo")
    print(f"[OK] Markdown: {md_path}")
    
    json_gen = JSONReportGenerator()
    json_path = json_gen.salvar(resultado, output_dir, nome_arquivo="relatorio_completo")
    print(f"[OK] JSON: {json_path}\n")

except Exception as e:
    print(f"\n[ERRO] Falha nos relatorios: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# === Resumo ===
print("=" * 70)
print(" ANALISE COMPLETA!")
print("=" * 70 + "\n")

print(f"Aplicacao: IPTV Smarters Expert (PID {PID_IPTV})")
print(f"Eventos capturados: {len(eventos_todos)}")
print(f"  - ProcessMonitor: {len(eventos_process)}")
if usa_network:
    print(f"  - NetworkMonitor: {len(eventos_network)}")
print(f"Descobertas geradas: {len(resultado.descobertas)}")
print(f"\nRelatorios: {output_dir}/")
print()
