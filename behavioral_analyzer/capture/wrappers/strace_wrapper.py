"""
StraceWrapper - Wrapper para strace no Linux.

Encapsula execução e parsing de strace para monitoramento de syscalls
relacionadas a filesystem.
"""

import subprocess
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import tempfile

from behavioral_analyzer.domain.eventos import EventoAcessoArquivo, OperacaoArquivo


class StraceWrapper:
    """
    Wrapper para strace (Linux).
    
    Requer strace instalado (apt/yum install strace) e execução como root
    ou com CAP_SYS_PTRACE capability para attach a processo.
    """
    
    # Mapeamento de syscalls para OperacaoArquivo
    SYSCALL_MAP = {
        'open': OperacaoArquivo.OPEN,
        'openat': OperacaoArquivo.OPEN,
        'creat': OperacaoArquivo.CREATE,
        'read': OperacaoArquivo.READ,
        'write': OperacaoArquivo.WRITE,
        'unlink': OperacaoArquivo.DELETE,
        'unlinkat': OperacaoArquivo.DELETE,
        'close': OperacaoArquivo.CLOSE,
    }
    
    def __init__(
        self,
        pid_target: int,
        ignorar_patterns: List[str] = None
    ):
        """
        Inicializa wrapper.
        
        Args:
            pid_target: PID do processo a rastrear
            ignorar_patterns: Patterns de paths para ignorar
        """
        self.pid_target = pid_target
        self.ignorar_patterns = ignorar_patterns or []
        
        self.arquivo_output: Optional[Path] = None
        self._processo_strace: Optional[subprocess.Popen] = None
    
    def verificar_disponibilidade(self) -> bool:
        """
        Verifica se strace está disponível.
        
        Returns:
            True se disponível, False caso contrário
        """
        try:
            result = subprocess.run(
                ["strace", "-V"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def start(self) -> None:
        """
        Inicia rastreamento com strace.
        
        Raises:
            RuntimeError: Se strace não pode ser iniciado
        """
        # Cria arquivo temporário para output
        temp_dir = Path(tempfile.gettempdir()) / "behavioral_analyzer"
        temp_dir.mkdir(exist_ok=True)
        
        self.arquivo_output = temp_dir / f"strace_{self.pid_target}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        # Monta comando strace
        # -p PID - attach ao processo
        # -e trace= - syscalls a rastrear
        # -f - seguir forks
        # -ttt - timestamps com microsegundos
        # -o - arquivo de output
        cmd = [
            "strace",
            "-p", str(self.pid_target),
            "-e", "trace=open,openat,creat,read,write,unlink,unlinkat,close",
            "-f",  # Seguir forks
            "-ttt",  # Timestamps precisos
            "-o", str(self.arquivo_output),
        ]
        
        try:
            self._processo_strace = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Aguarda breve momento para strace attach
            import time
            time.sleep(1)
        
        except FileNotFoundError:
            raise RuntimeError(
                "strace não encontrado. Instale via: sudo apt install strace"
            )
        except PermissionError:
            raise RuntimeError(
                "Permissão negada para strace. Execute como root ou configure CAP_SYS_PTRACE"
            )
        except Exception as e:
            raise RuntimeError(f"Falha ao iniciar strace: {e}")
    
    def stop(self) -> None:
        """Finaliza rastreamento."""
        if not self._processo_strace:
            return
        
        try:
            # Envia SIGINT para strace finalizar gracefully
            self._processo_strace.terminate()
            self._processo_strace.wait(timeout=5)
        except subprocess.TimeoutExpired:
            # Força terminação
            self._processo_strace.kill()
    
    def parse_output(self) -> List[EventoAcessoArquivo]:
        """
        Parse output do strace gerando EventoAcessoArquivo.
        
        Returns:
            Lista de eventos parseados
            
        Raises:
            RuntimeError: Se arquivo de output não existe
        """
        if not self.arquivo_output or not self.arquivo_output.exists():
            raise RuntimeError("Arquivo de output não existe, captura não foi executada")
        
        eventos = []
        
        try:
            with open(self.arquivo_output, 'r', encoding='utf-8', errors='ignore') as f:
                for linha in f:
                    evento = self._parse_linha(linha.strip())
                    if evento and not self._deve_ignorar(evento.path):
                        eventos.append(evento)
        
        except Exception as e:
            raise RuntimeError(f"Falha ao parse output strace: {e}")
        
        return eventos
    
    def _parse_linha(self, linha: str) -> Optional[EventoAcessoArquivo]:
        """
        Parse linha individual do strace.
        
        Formato típico:
        1234567890.123456 open("/path/to/file", O_RDONLY) = 3
        1234567890.123457 read(3, "data", 4096) = 4096
        
        Args:
            linha: Linha do log strace
            
        Returns:
            EventoAcessoArquivo ou None se linha não é relevante
        """
        # Regex para capturar timestamp, syscall, args e resultado
        # Exemplo: 1234567890.123456 open("/path/to/file", O_RDONLY) = 3
        pattern = r'^([\d.]+)\s+(\w+)\((.*?)\)\s*=\s*(.+)$'
        match = re.match(pattern, linha)
        
        if not match:
            return None
        
        timestamp_str, syscall, args, resultado_str = match.groups()
        
        # Mapeia syscall
        operacao = self.SYSCALL_MAP.get(syscall)
        if not operacao:
            return None
        
        # Extrai path dependendo do syscall
        path = self._extrair_path(syscall, args)
        if not path:
            return None
        
        # Parse timestamp
        try:
            timestamp = datetime.fromtimestamp(float(timestamp_str))
        except ValueError:
            timestamp = datetime.now()
        
        # Determina resultado (negativo = erro)
        resultado = not resultado_str.startswith('-')
        
        return EventoAcessoArquivo(
            timestamp=timestamp,
            path=str(Path(path).resolve()) if path else path,
            operacao=operacao,
            resultado=resultado,
            detalhes={
                'source': 'strace',
                'syscall': syscall,
                'result_raw': resultado_str,
            }
        )
    
    def _extrair_path(self, syscall: str, args: str) -> Optional[str]:
        """
        Extrai path dos argumentos do syscall.
        
        Args:
            syscall: Nome do syscall
            args: String de argumentos
            
        Returns:
            Path extraído ou None
        """
        # Para open, openat, creat, unlink - path é primeiro argumento entre aspas
        # Para read, write - não tem path, retorna None
        if syscall in ['read', 'write', 'close']:
            return None
        
        # Procura por string entre aspas (path)
        match = re.search(r'"([^"]+)"', args)
        if match:
            return match.group(1)
        
        return None
    
    def _deve_ignorar(self, path: str) -> bool:
        """Verifica se path deve ser ignorado."""
        if not path:
            return True
        
        path_obj = Path(path)
        for pattern in self.ignorar_patterns:
            if path_obj.match(pattern):
                return True
        
        return False
    
    def cleanup(self) -> None:
        """Remove arquivo temporário."""
        if self.arquivo_output and self.arquivo_output.exists():
            try:
                self.arquivo_output.unlink()
            except:
                pass  # Ignora erros de cleanup
