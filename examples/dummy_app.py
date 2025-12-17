"""
Aplicação dummy para testes de captura.

Script Python simples que simula comportamento de aplicação real:
- Faz algumas requisições HTTP
- Cria/lê arquivos
- Consome CPU/memória
- Executa por duração configurável
"""

import time
import sys
from pathlib import Path
from datetime import datetime


def main():
    """Executa comportamento dummy."""
    print(f"[{datetime.now()}] Aplicação dummy iniciada - PID: {os.getpid()}")
    
    duracao = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    print(f"[{datetime.now()}] Executando por {duracao} segundos...")
    
    inicio = time.time()
    contador = 0
    
    # Cria diretório temporário
    temp_dir = Path("./temp_dummy_app")
    temp_dir.mkdir(exist_ok=True)
    print(f"[{datetime.now()}] Diretório criado: {temp_dir}")
    
    while (time.time() - inicio) < duracao:
        contador += 1
        
        # Simula operação de filesystem
        if contador % 2 == 0:
            arquivo = temp_dir / f"teste_{contador}.txt"
            arquivo.write_text(f"Dados teste {contador} - {datetime.now()}")
        
        # Simula trabalho CPU
        resultado = sum(range(1000))
        
        # Aguarda
        time.sleep(0.5)
        
        if contador % 4 == 0:
            print(f"[{datetime.now()}] Iteração {contador}, resultado: {resultado}")
    
    # Cleanup
    print(f"[{datetime.now()}] Limpando arquivos temporários...")
    for arquivo in temp_dir.glob("*.txt"):
        arquivo.unlink()
    temp_dir.rmdir()
    
    print(f"[{datetime.now()}] Aplicação dummy finalizada após {contador} iterações")
    return 0


if __name__ == "__main__":
    import os
    sys.exit(main())
