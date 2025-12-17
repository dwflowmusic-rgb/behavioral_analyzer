# -*- coding: utf-8 -*-
"""
Teste funcional completo da camada de captura.

Valida imports, instanciação, validação Pydantic e lógica básica.
USA APENAS ASCII PURO PARA COMPAT Windows terminal
"""

import sys
from pathlib import Path

# Adiciona diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent.parent))


def teste_imports():
    """Teste 1: Imports funcionais."""
    print("=" * 70)
    print("TESTE 1: Imports Funcionais")
    print("=" * 70)
    
    try:
        from behavioral_analyzer.domain.eventos import (
            EventoRequisicaoHTTP,
            EventoRespostaHTTP,
            EventoAcessoArquivo,
            EventoMetadadosProcesso,
            OperacaoArquivo
        )
        print("[OK] Eventos importados")
        
        from behavioral_analyzer.domain.descobertas import (
            Descoberta,
            ResultadoAnalise,
            SeveridadeEnum
        )
        print("[OK] Descobertas importadas")
        
        from behavioral_analyzer.domain.configuracao import ConfiguracaoGeral
        print("[OK] Configuracao importada")
        
        from behavioral_analyzer.capture.process import ProcessMonitor
        print("[OK] ProcessMonitor importado")
        
        from behavioral_analyzer.capture.filesystem import FilesystemMonitor
        print("[OK] FilesystemMonitor importado")
        
        from behavioral_analyzer.capture.orquestrador import CaptureOrchestrator
        print("[OK] CaptureOrchestrator importado")
        
        print("\n[PASSOU] Todos os imports OK\n")
        return True
    except Exception as e:
        print(f"\n[FALHOU] {e}\n")
        import traceback
        traceback.print_exc()
        return False


def teste_validacao_pydantic():
    """Teste 2: Validação Pydantic."""
    print("=" * 70)
    print("TESTE 2: Validacao Pydantic")
    print("=" * 70)
    
    try:
        from datetime import datetime
        from behavioral_analyzer.domain.eventos import (
            EventoRequisicaoHTTP,
            EventoRespostaHTTP
        )
        
        # Evento válido
        req = EventoRequisicaoHTTP(
            timestamp=datetime.now(),
            url="http://example.com/test",
            metodo="GET",
            headers={"User-Agent": "Test"},
            tamanho_total_bytes=0
        )
        print(f"[OK] Evento valido criado: {req.url}")
        
        # Testa validação de status_code
        try:
            EventoRespostaHTTP(
                timestamp=datetime.now(),
                url="http://test.com",
                metodo="GET",
                status_code=999,  # Inválido
                headers={},
                tamanho_total_bytes=0,
                latencia_ms=100
            )
            print("[ERRO] Validacao deveria ter falhado para status_code=999")
            return False
        except Exception:
            print("[OK] Validacao Pydantic OK (rejeitou status_code invalido)")
        
        # Serialização JSON
        json_str = req.model_dump_json()
        print(f"[OK] Serializacao JSON: {len(json_str)} bytes")
        
        # Desserialização
        import json
        dados = json.loads(json_str)
        req2 = EventoRequisicaoHTTP(**dados)
        print(f"[OK] Desserializacao OK: {req2.url}")
        
        print("\n[PASSOU] Validacao Pydantic funcionando\n")
        return True
    except Exception as e:
        print(f"\n[FALHOU] {e}\n")
        import traceback
        traceback.print_exc()
        return False


def teste_configuracao_hierarquica():
    """Teste 3: Sistema de configuração."""
    print("=" * 70)
    print("TESTE 3: Configuracao Hierarquica")
    print("=" * 70)
    
    try:
        from pathlib import Path
        from behavioral_analyzer.domain.configuracao import ConfiguracaoGeral
        
        # Configuração com defaults
        config = ConfiguracaoGeral(
            executavel_target=Path("./test.exe"),
            output_dir=Path("./output")
        )
        print(f"[OK] Config criada com defaults")
        print(f"  - Duracao: {config.captura.duracao_segundos}s")
        print(f"  - Monitors: {config.captura.monitors_habilitados}")
        print(f"  - Porta proxy: {config.captura.network.porta}")
        
        print("[OK] Sistema de config OK")
        
        print("\n[PASSOU] Configuracao hierarquica funcional\n")
        return True
    except Exception as e:
        print(f"\n[FALHOU] {e}\n")
        import traceback
        traceback.print_exc()
        return False


def teste_process_monitor_basico():
    """Teste 4: ProcessMonitor básico."""
    print("=" * 70)
    print("TESTE 4: ProcessMonitor (Setup)")
    print("=" * 70)
    
    try:
        import os
        from behavioral_analyzer.capture.process import ProcessMonitor
        
        pid_atual = os.getpid()
        
        config = {
            'pid': pid_atual,
            'intervalo_sampling_segundos': 1.0,
            'capturar_bibliotecas': False,
            'capturar_processos_filhos': False
        }
        
        monitor = ProcessMonitor(config)
        print(f"[OK] ProcessMonitor instanciado para PID {pid_atual}")
        
        # Setup
        monitor.setup()
        print("[OK] Setup executado com sucesso")
        
        # Verifica que processo interno foi detectado
        if monitor._process is not None:
            print(f"[OK] Processo detectado: {monitor._process.name()}")
        
        print("\n[PASSOU] ProcessMonitor funcional\n")
        return True
    except Exception as e:
        print(f"\n[FALHOU] {e}\n")
        import traceback
        traceback.print_exc()
        return False


def teste_filesystem_monitor_config():
    """Teste 5: FilesystemMonitor configuração."""
    print("=" * 70)
    print("TESTE 5: FilesystemMonitor (Configuracao)")
    print("=" * 70)
    
    try:
        import os
        from behavioral_analyzer.capture.filesystem import FilesystemMonitor
        
        pid_atual = os.getpid()
        
        config = {
            'pid': pid_atual,
            'ignorar_patterns': ['**/cache/**'],
            'ferramentas_preferencia': ['watchdog'],
        }
        
        monitor = FilesystemMonitor(config)
        print(f"[OK] FilesystemMonitor instanciado")
        
        print("[OK] Configuracao aceita")
        
        print("\n[PASSOU] FilesystemMonitor configuravel\n")
        return True
    except Exception as e:
        print(f"\n[FALHOU] {e}\n")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Executa bateria de testes."""
    print("\n" + "=" * 70)
    print(" TESTES FUNCIONAIS - BEHAVIORAL ANALYZER")
    print("=" * 70 + "\n")
    
    resultados = []
    
    # Executa testes
    resultados.append(("Imports", teste_imports()))
    resultados.append(("Validacao Pydantic", teste_validacao_pydantic()))
    resultados.append(("Configuracao", teste_configuracao_hierarquica()))
    resultados.append(("ProcessMonitor", teste_process_monitor_basico()))
    resultados.append(("FilesystemMonitor", teste_filesystem_monitor_config()))
    
    # Resumo
    print("\n" + "=" * 70)
    print(" RESUMO DOS TESTES")
    print("=" * 70 + "\n")
    
    total = len(resultados)
    aprovados = sum(1 for _, resultado in resultados if resultado)
    
    for nome, resultado in resultados:
        status = "[PASSOU]" if resultado else "[FALHOU]"
        print(f"{status:<12} {nome}")
    
    print(f"\nTotal: {aprovados}/{total} testes passaram")
    
    if aprovados == total:
        print("\n" + "=" * 70)
        print("   SUCESSO! Camada de Captura Validada Funcionalmente")
        print("=" * 70 + "\n")
        print("[OK] Todos os componentes principais funcionando")
        print("[OK] Validacao Pydantic operacional")
        print("[OK] Sistema de configuracao OK")
        print("[OK] ProcessMonitor funcional")
        print("\n>>>  Pronto para continuar para Fase 3 (Analise)\n")
        return 0
    else:
        print(f"\n[AVISO] {total - aprovados} teste(s) falharam")
        return 1


if __name__ == "__main__":
    sys.exit(main())
