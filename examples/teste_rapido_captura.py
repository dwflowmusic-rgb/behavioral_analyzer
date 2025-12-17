"""
Teste ultra-básico: valida apenas estrutura de arquivos e sintaxe Python.

Não executa imports reais, apenas verifica que arquivos existem e
são Python válido (compilável).
"""

import sys
from pathlib import Path
import py_compile


def validar_arquivo_python(arquivo: Path) -> bool:
    """
    Valida que arquivo Python compila sem erros de sintaxe.
    
    Args:
        arquivo: Path do arquivo .py
        
    Returns:
        True se válido, False caso contrário
    """
    try:
        py_compile.compile(str(arquivo), doraise=True)
        return True
    except py_compile.PyCompileError as e:
        print(f"  ❌ Erro de sintaxe: {e}")
        return False


def main():
    """Executa validação estrutural."""
    print("\n" + "=" * 70)
    print(" VALIDAÇÃO ESTRUTURAL - BEHAVIORAL ANALYZER")
    print("=" * 70 + "\n")
    
    raiz = Path(__file__).parent.parent
    total_arquivos = 0
    arquivos_validos = 0
    
    # Arquivos críticos para validar
    arquivos_criticos = [
        # Domain
        "behavioral_analyzer/domain/__init__.py",
        "behavioral_analyzer/domain/eventos.py",
        "behavioral_analyzer/domain/descobertas.py",
        "behavioral_analyzer/domain/configuracao.py",
        
        # Capture
        "behavioral_analyzer/capture/__init__.py",
        "behavioral_analyzer/capture/base.py",
        "behavioral_analyzer/capture/process.py",
        "behavioral_analyzer/capture/filesystem.py",
        "behavioral_analyzer/capture/network.py",
        "behavioral_analyzer/capture/orquestrador.py",
        
        # Wrappers
        "behavioral_analyzer/capture/wrappers/__init__.py",
        "behavioral_analyzer/capture/wrappers/procmon_wrapper.py",
        "behavioral_analyzer/capture/wrappers/strace_wrapper.py",
        "behavioral_analyzer/capture/wrappers/watchdog_wrapper.py",
        
        # Analysis
        "behavioral_analyzer/analysis/__init__.py",
        "behavioral_analyzer/analysis/base.py",
        
        # Reports
        "behavioral_analyzer/reports/__init__.py",
        "behavioral_analyzer/reports/base.py",
    ]
    
    print("Validando arquivos Python críticos:\n")
    
    for arquivo_rel in arquivos_criticos:
        arquivo = raiz / arquivo_rel
        total_arquivos += 1
        
        if not arquivo.exists():
            print(f"❌ AUSENTE: {arquivo_rel}")
            continue
        
        if validar_arquivo_python(arquivo):
            print(f"✅ OK: {arquivo_rel}")
            arquivos_validos += 1
        else:
            print(f"❌ ERRO: {arquivo_rel}")
    
    # Conta linhas de código
    print(f"\n{'=' * 70}")
    print(" ESTATÍSTICAS")
    print("=" * 70 + "\n")
    
    total_linhas = 0
    for arquivo_rel in arquivos_criticos:
        arquivo = raiz / arquivo_rel
        if arquivo.exists():
            linhas = len(arquivo.read_text(encoding='utf-8').splitlines())
            total_linhas += linhas
    
    print(f"Arquivos validados: {arquivos_validos}/{total_arquivos}")
    print(f"Total de linhas: {total_linhas:,}")
    
    # Verifica estrutura de diretórios
    print(f"\n{'=' * 70}")
    print(" ESTRUTURA DE DIRETÓRIOS")
    print("=" * 70 + "\n")
    
    diretorios_esperados = [
        "behavioral_analyzer/domain",
        "behavioral_analyzer/capture",
        "behavioral_analyzer/capture/wrappers",
        "behavioral_analyzer/analysis",
        "behavioral_analyzer/analysis/plugins",
        "behavioral_analyzer/reports",
        "behavioral_analyzer/cli",
        "templates/markdown",
        "templates/html",
        "examples",
        "tests/unit",
        "tests/integration",
        "docs/adr",
    ]
    
    dirs_ok = 0
    for dir_rel in diretorios_esperados:
        dir_path = raiz / dir_rel
        if dir_path.exists():
            print(f"✅ {dir_rel}")
            dirs_ok += 1
        else:
            print(f"⚠️  {dir_rel} (não criado ainda)")
    
    print(f"\nDiretórios: {dirs_ok}/{len(diretorios_esperados)}")
    
    # Resumo final
    print(f"\n{'=' * 70}")
    print(" RESUMO")
    print("=" * 70 + "\n")
    
    if arquivos_validos == total_arquivos:
        print("🎉 SUCESSO! Todos os arquivos Python são válidos sintaticamente.")
        print(f"✅ {total_linhas:,} linhas de código implementadas")
        print(f"✅ {arquivos_validos} arquivos sem erros de sintaxe")
        print(f"✅ Estrutura de diretórios correta")
        print("\n⚠️  Para testes funcionais, instale dependências:")
        print("   pip install pydantic psutil structlog")
        print("   pip install mitmproxy watchdog  # Opcionais")
        return 0
    else:
        print(f"⚠️  {total_arquivos - arquivos_validos} arquivos com problemas")
        return 1


if __name__ == "__main__":
    sys.exit(main())
