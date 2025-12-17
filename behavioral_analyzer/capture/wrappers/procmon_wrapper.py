"""
ProcmonWrapper - Wrapper para Sysinternals Process Monitor no Windows.

Encapsula lançamento, configuração, captura e parsing de logs do procmon.exe
convertendo para formato padronizado do framework.
"""

import subprocess
import csv
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
import re

from behavioral_analyzer.domain.eventos import EventoAcessoArquivo, OperacaoArquivo


class ProcmonWrapper:
    """
    Wrapper para Sysinternals Process Monitor.
    
    Requer procmon.exe disponível no PATH ou path configurado explicitamente.
    Apenas Windows.
    """
    
    # Mapeamento de operações do procmon para OperacaoArquivo
    OPERACAO_MAP = {
        'CreateFile': OperacaoArquivo.OPEN,
        'CreateFileMapping': OperacaoArquivo.OPEN,
        'ReadFile': OperacaoArquivo.READ,
        'WriteFile': OperacaoArquivo.WRITE,
        'SetInformationFile': OperacaoArquivo.WRITE,
        'DeleteFile': OperacaoArquivo.DELETE,
        'CloseFile': OperacaoArquivo.CLOSE,
        'RegCreateKey': OperacaoArquivo.CREATE,
        'RegSetValue': OperacaoArquivo.WRITE,
        'RegQueryValue': OperacaoArquivo.READ,
        'RegDeleteKey': OperacaoArquivo.DELETE,
    }
    
    def __init__(
        self,
        pid_target: int,
        path_procmon: Optional[Path] = None,
        ignorar_patterns: List[str] = None
    ):
        """
        Inicializa wrapper.
        
        Args:
            pid_target: PID do processo a monitorar
            path_procmon: Path customizado para procmon.exe ou None para PATH
            ignorar_patterns: Patterns de paths para ignorar
        """
        self.pid_target = pid_target
        self.path_procmon = path_procmon or Path("procmon.exe")
        self.ignorar_patterns = ignorar_patterns or []
        
        self.arquivo_pml: Optional[Path] = None
        self.arquivo_csv: Optional[Path] = None
        self._processo_procmon: Optional[subprocess.Popen] = None
        self._versao: Optional[str] = None
    
    def verificar_disponibilidade(self) -> bool:
        """
        Verifica se procmon.exe está disponível.
        
        Returns:
            True se disponível, False caso contrário
        """
        try:
            result = subprocess.run(
                [str(self.path_procmon), "/?"],
                capture_output=True,
                timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def detectar_versao(self) -> Optional[str]:
        """
        Detecta versão do procmon.exe.
        
        Returns:
            String de versão ou None se não detectável
        """
        try:
            result = subprocess.run(
                [str(self.path_procmon), "/?"],
                capture_output=True,
                timeout=5,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            # Procura por padrão de versão no output
            match = re.search(r'v(\d+\.\d+)', result.stdout)
            if match:
                self._versao = match.group(1)
                return self._versao
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        
        return None
    
    def start(self) -> None:
        """
        Inicia captura do procmon.
        
        Raises:
            RuntimeError: Se procmon não pode ser iniciado
        """
        # Cria arquivos temporários para output
        temp_dir = Path(tempfile.gettempdir()) / "behavioral_analyzer"
        temp_dir.mkdir(exist_ok=True)
        
        self.arquivo_pml = temp_dir / f"procmon_{self.pid_target}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pml"
        
        # Monta comando procmon
        # /Quiet - sem UI
        # /Minimized - minimizado
        # /BackingFile - arquivo de output
        # /Runtime - duração (não usado, vamos finalizar manualmente via stop)
        cmd = [
            str(self.path_procmon),
            "/Quiet",
            "/Minimized",
            "/BackingFile", str(self.arquivo_pml),
        ]
        
        try:
            self._processo_procmon = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            # Aguarda breve momento para procmon inicializar
            import time
            time.sleep(2)
            
        except FileNotFoundError:
            raise RuntimeError(
                f"procmon.exe não encontrado em {self.path_procmon}. "
                "Baixe de https://learn.microsoft.com/sysinternals/downloads/procmon"
            )
        except Exception as e:
            raise RuntimeError(f"Falha ao iniciar procmon: {e}")
    
    def stop(self) -> None:
        """
        Finaliza captura do procmon.
        
        Envia comando para procmon parar e exporta log para CSV.
        """
        if not self._processo_procmon:
            return
        
        # Finaliza procmon enviando /Terminate
        try:
            subprocess.run(
                [str(self.path_procmon), "/Terminate"],
                timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            # Aguarda processo finalizar
            self._processo_procmon.wait(timeout=5)
        
        except subprocess.TimeoutExpired:
            # Força terminação
            self._processo_procmon.kill()
    
    def exportar_para_csv(self) -> Path:
        """
        Exporta log PML para CSV para parsing.
        
        Returns:
            Path do arquivo CSV gerado
            
        Raises:
            RuntimeError: Se exportação falha
        """
        if not self.arquivo_pml or not self.arquivo_pml.exists():
            raise RuntimeError("Arquivo PML não existe, captura não foi executada")
        
        self.arquivo_csv = self.arquivo_pml.with_suffix('.csv')
        
        # Comando procmon para carregar PML e exportar CSV
        cmd = [
            str(self.path_procmon),
            "/Quiet",
            "/Minimized",
            "/OpenLog", str(self.arquivo_pml),
            "/SaveAs", str(self.arquivo_csv),
        ]
        
        try:
            result = subprocess.run(
                cmd,
                timeout=30,
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            if result.returncode != 0 or not self.arquivo_csv.exists():
                raise RuntimeError(f"Exportação CSV falhou: {result.stderr.decode()}")
            
            return self.arquivo_csv
        
        except subprocess.TimeoutExpired:
            raise RuntimeError("Timeout ao exportar CSV de procmon")
    
    def parse_csv(self) -> List[EventoAcessoArquivo]:
        """
        Parse arquivo CSV do procmon gerando EventoAcessoArquivo.
        
        Returns:
            Lista de eventos parseados
            
        Raises:
            RuntimeError: Se CSV não existe ou parsing falha
        """
        if not self.arquivo_csv or not self.arquivo_csv.exists():
            raise RuntimeError("Arquivo CSV não existe, execute exportar_para_csv() primeiro")
        
        eventos = []
        
        try:
            with open(self.arquivo_csv, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    # Filtra apenas eventos do PID target
                    try:
                        pid = int(row.get('PID', 0))
                        if pid != self.pid_target:
                            continue
                    except ValueError:
                        continue
                    
                    # Extrai informações
                    operacao_str = row.get('Operation', '')
                    path = row.get('Path', '')
                    resultado_str = row.get('Result', '')
                    
                    # Mapeia operação
                    operacao = self.OPERACAO_MAP.get(operacao_str)
                    if not operacao:
                        continue  # Ignora operações não mapeadas
                    
                    # Verifica se deve ignorar path
                    if self._deve_ignorar(path):
                        continue
                    
                    # Parse timestamp
                    timestamp_str = row.get('Time of Day', '')
                    timestamp = self._parse_timestamp(timestamp_str)
                    
                    # Determina resultado (SUCCESS vs ERROR)
                    resultado = not ('error' in resultado_str.lower() or 'fail' in resultado_str.lower())
                    
                    evento = EventoAcessoArquivo(
                        timestamp=timestamp,
                        path=str(Path(path).resolve()) if path else path,
                        operacao=operacao,
                        resultado=resultado,
                        detalhes={
                            'source': 'procmon',
                            'operation_raw': operacao_str,
                            'result_raw': resultado_str,
                        }
                    )
                    eventos.append(evento)
        
        except Exception as e:
            raise RuntimeError(f"Falha ao parse CSV: {e}")
        
        return eventos
    
    def _deve_ignorar(self, path: str) -> bool:
        """Verifica se path deve ser ignorado."""
        if not path:
            return True
        
        path_obj = Path(path)
        for pattern in self.ignorar_patterns:
            if path_obj.match(pattern):
                return True
        
        return False
    
    def _parse_timestamp(self, timestamp_str: str) -> datetime:
        """
        Parse timestamp do formato procmon.
        
        Args:
            timestamp_str: String de timestamp
            
        Returns:
            datetime object ou datetime.now() se parsing falha
        """
        try:
            # Formato típico procmon: "10:30:15.1234567 AM"
            # Tenta múltiplos formatos
            for fmt in ["%I:%M:%S.%f %p", "%H:%M:%S.%f", "%Y-%m-%d %H:%M:%S.%f"]:
                try:
                    return datetime.strptime(timestamp_str, fmt)
                except ValueError:
                    continue
        except:
            pass
        
        # Fallback para timestamp atual
        return datetime.now()
    
    def cleanup(self) -> None:
        """Remove arquivos temporários."""
        for arquivo in [self.arquivo_pml, self.arquivo_csv]:
            if arquivo and arquivo.exists():
                try:
                    arquivo.unlink()
                except:
                    pass  # Ignora erros de cleanup
