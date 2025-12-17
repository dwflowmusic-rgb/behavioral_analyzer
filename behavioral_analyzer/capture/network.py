"""
NetworkMonitor - Monitor de tráfego HTTP/HTTPS usando mitmproxy.

Captura requisições e respostas HTTP/HTTPS através de proxy local transparente,
com snapshot de configuração de rede, detecção de proxy corporativo e filtros.
"""

import subprocess
import platform
import time
from datetime import datetime
from typing import List, Dict, Any, Optional, Set
from pathlib import Path
import threading
import json

try:
    from mitmproxy import options, proxy
    from mitmproxy.tools.dump import DumpMaster
    from mitmproxy.http import HTTPFlow
    from mitmproxy import ctx
    import mitmproxy.addons.proxyserver
    MITMPROXY_AVAILABLE = True
except ImportError:
    MITMPROXY_AVAILABLE = False
    # Define placeholders para type hints funcionarem
    DumpMaster = None
    HTTPFlow = None

import structlog

from behavioral_analyzer.capture.base import Monitor, MonitorSetupError, MonitorStartError
from behavioral_analyzer.domain.eventos import (
    EventoRequisicaoHTTP,
    EventoRespostaHTTP,
    EventoBase,
)


class BehavioralProxyAddon:
    """
    Addon customizado do mitmproxy para capturar eventos HTTP.
    
    Implementa hooks request() e response() convertendo Flow objects
    em eventos tipados do framework.
    """
    
    def __init__(
        self,
        eventos_lista: List[EventoBase],
        filtros_incluir: List[str] = None,
        filtros_excluir: List[str] = None,
        tamanho_maximo_corpo_kb: int = 100
    ):
        """
        Inicializa addon.
        
        Args:
            eventos_lista: Lista compartilhada onde eventos serão adicionados
            filtros_incluir: Patterns de URL para incluir (vazio = todos)
            filtros_excluir: Patterns de URL para excluir
            tamanho_maximo_corpo_kb: Limite de corpo em KB
        """
        self.eventos = eventos_lista
        self.filtros_incluir = filtros_incluir or []
        self.filtros_excluir = filtros_excluir or []
        self.tamanho_maximo_bytes = tamanho_maximo_corpo_kb * 1024
        
        self.logger = structlog.get_logger()
        self._flows_em_andamento: Dict[str, datetime] = {}
    
    def _deve_capturar(self, url: str) -> bool:
        """
        Verifica se URL deve ser capturada baseado em filtros.
        
        Args:
            url: URL para verificar
            
        Returns:
            True se deve capturar, False caso contrário
        """
        # Se há filtros de exclusão, verifica primeiro
        if self.filtros_excluir:
            for pattern in self.filtros_excluir:
                if self._match_pattern(url, pattern):
                    return False
        
        # Se há filtros de inclusão, URL deve match algum
        if self.filtros_incluir:
            return any(self._match_pattern(url, p) for p in self.filtros_incluir)
        
        # Sem filtros de inclusão = captura tudo não excluído
        return True
    
    def _match_pattern(self, url: str, pattern: str) -> bool:
        """
        Verifica se URL match pattern (simples glob-style).
        
        Args:
            url: URL para verificar
            pattern: Pattern (suporta * como wildcard)
            
        Returns:
            True se match
        """
        import fnmatch
        return fnmatch.fnmatch(url, pattern)
    
    def request(self, flow: HTTPFlow) -> None:
        """
        Hook chamado quando requisição HTTP é interceptada.
        
        Args:
            flow: Flow object do mitmproxy contendo request
        """
        try:
            url = flow.request.pretty_url
            
            if not self._deve_capturar(url):
                return
            
            # Registra timestamp de início para calcular latência depois
            self._flows_em_andamento[flow.id] = datetime.now()
            
            # Extrai corpo limitado por tamanho
            corpo = None
            tamanho_total = 0
            
            if flow.request.content:
                tamanho_total = len(flow.request.content)
                if tamanho_total <= self.tamanho_maximo_bytes:
                    try:
                        corpo = flow.request.content.decode('utf-8', errors='ignore')
                    except:
                        corpo = None
            
            # Converte headers para dict
            headers = dict(flow.request.headers)
            
            evento = EventoRequisicaoHTTP(
                timestamp=datetime.now(),
                url=url,
                metodo=flow.request.method,
                headers=headers,
                corpo=corpo,
                tamanho_total_bytes=tamanho_total
            )
            
            self.eventos.append(evento)
        
        except Exception as e:
            self.logger.warning(
                "Erro ao processar request",
                erro=str(e),
                url=getattr(flow.request, 'pretty_url', 'unknown')
            )
    
    def response(self, flow: HTTPFlow) -> None:
        """
        Hook chamado quando resposta HTTP é interceptada.
        
        Args:
            flow: Flow object do mitmproxy contendo response
        """
        try:
            url = flow.request.pretty_url
            
            if not self._deve_capturar(url):
                return
            
            # Calcula latência se temos timestamp de request
            latencia_ms = 0.0
            if flow.id in self._flows_em_andamento:
                inicio = self._flows_em_andamento.pop(flow.id)
                latencia_ms = (datetime.now() - inicio).total_seconds() * 1000
            
            # Extrai corpo limitado
            corpo = None
            tamanho_total = 0
            
            if flow.response.content:
                tamanho_total = len(flow.response.content)
                if tamanho_total <= self.tamanho_maximo_bytes:
                    try:
                        corpo = flow.response.content.decode('utf-8', errors='ignore')
                    except:
                        corpo = None
            
            # Converte headers
            headers = dict(flow.response.headers)
            
            evento = EventoRespostaHTTP(
                timestamp=datetime.now(),
                url=url,
                metodo=flow.request.method,
                status_code=flow.response.status_code,
                headers=headers,
                corpo=corpo,
                tamanho_total_bytes=tamanho_total,
                latencia_ms=latencia_ms
            )
            
            self.eventos.append(evento)
        
        except Exception as e:
            self.logger.warning(
                "Erro ao processar response",
                erro=str(e),
                url=getattr(flow.request, 'pretty_url', 'unknown')
            )


class NetworkMonitor(Monitor):
    """
    Monitor de tráfego HTTP/HTTPS usando mitmproxy como proxy local.
    
    Implementa snapshot de configuração de rede pré-existente e detecção
    de proxy corporativo conforme mitigações de risco propostas.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Inicializa NetworkMonitor.
        
        Args:
            config: Configuração contendo:
                - porta: Porta do proxy (default: 8888)
                - modo_transparente: Configurar proxy no sistema (default: True)
                - filtros_incluir: Patterns de URL para incluir
                - filtros_excluir: Patterns de URL para excluir
                - tamanho_maximo_corpo_kb: Limite de corpo (default: 100)
        """
        if not MITMPROXY_AVAILABLE:
            raise ImportError(
                "mitmproxy é requerido para NetworkMonitor. "
                "Instale via: pip install behavioral-analyzer[network]"
            )
        
        super().__init__(config)
        
        self.logger = structlog.get_logger()
        self.porta = config.get('porta', 8888)
        self.modo_transparente = config.get('modo_transparente', True)
        self.filtros_incluir = config.get('filtros_incluir', [])
        self.filtros_excluir = config.get('filtros_excluir', [])
        self.tamanho_maximo_corpo_kb = config.get('tamanho_maximo_corpo_kb', 100)
        
        self._proxy_master: Optional[DumpMaster] = None
        self._thread_proxy: Optional[threading.Thread] = None
        self._addon: Optional[BehavioralProxyAddon] = None
        
        # Snapshot de configuração de rede pré-existente
        self._snapshot_proxy: Optional[Dict[str, str]] = None
        self._proxy_corporativo_detectado = False
    
    def setup(self) -> None:
        """
        Prepara ambiente de captura.
        
        Cria snapshot de configuração de rede, detecta proxy corporativo
        e oferece opções ao usuário se necessário.
        
        Raises:
            MonitorSetupError: Se setup falha
        """
        # Cria snapshot de configuração de proxy atual
        self._snapshot_proxy = self._capturar_snapshot_proxy()
        
        # Detecta se há proxy corporativo
        self._proxy_corporativo_detectado = self._detectar_proxy_corporativo()
        
        if self._proxy_corporativo_detectado and self.modo_transparente:
            self.logger.warning(
                "Proxy corporativo detectado",
                proxy_info=self._snapshot_proxy,
                acao="Modo transparente pode causar conflitos. "
                     "Considere desabilitar modo_transparente e configurar "
                     "aplicação target manualmente para usar proxy."
            )
            
            # Por ora, procede com warning. Em produção, poderia oferecer
            # opções interativas ao usuário (abortar/sobrescrever/manual)
    
    def _capturar_snapshot_proxy(self) -> Dict[str, str]:
        """
        Captura snapshot completo de configuração de proxy do sistema.
        
        Returns:
            Dict contendo configurações detectadas
        """
        snapshot = {}
        sistema = platform.system()
        
        try:
            if sistema == 'Windows':
                # Query registry para proxy settings
                import winreg
                key_path = r'Software\Microsoft\Windows\CurrentVersion\Internet Settings'
                
                try:
                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                        try:
                            proxy_enable = winreg.QueryValueEx(key, 'ProxyEnable')[0]
                            snapshot['proxy_enable'] = str(proxy_enable)
                        except:
                            pass
                        
                        try:
                            proxy_server = winreg.QueryValueEx(key, 'ProxyServer')[0]
                            snapshot['proxy_server'] = proxy_server
                        except:
                            pass
                except:
                    pass
            
            elif sistema in ['Linux', 'Darwin']:
                # Verifica variáveis de ambiente
                import os
                for var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
                    valor = os.environ.get(var)
                    if valor:
                        snapshot[var] = valor
        
        except Exception as e:
            self.logger.debug(
                "Erro ao capturar snapshot de proxy",
                erro=str(e)
            )
        
        return snapshot
    
    def _detectar_proxy_corporativo(self) -> bool:
        """
        Detecta se há proxy corporativo configurado.
        
        Returns:
            True se proxy corporativo detectado
        """
        if not self._snapshot_proxy:
            return False
        
        # Windows: ProxyEnable=1 e ProxyServer definido
        if self._snapshot_proxy.get('proxy_enable') == '1' and self._snapshot_proxy.get('proxy_server'):
            return True
        
        # Linux/Mac: Variáveis de ambiente definidas
        if any(k in self._snapshot_proxy for k in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']):
            return True
        
        return False
    
    def start(self) -> None:
        """
        Inicia proxy mitmproxy em background.
        
        Configura addon customizado e opcionalmente configura proxy
        do sistema para redirecionar tráfego.
        """
        # Cria addon customizado compartilhando lista de eventos
        self._addon = BehavioralProxyAddon(
            eventos_lista=self._eventos,
            filtros_incluir=self.filtros_incluir,
            filtros_excluir=self.filtros_excluir,
            tamanho_maximo_corpo_kb=self.tamanho_maximo_corpo_kb
        )
        
        # Configura opções do mitmproxy
        opts = options.Options(
            listen_host='127.0.0.1',
            listen_port=self.porta,
        )
        
        # Cria master
        self._proxy_master = DumpMaster(opts)
        self._proxy_master.addons.add(self._addon)
        
        # Inicia proxy em thread separada
        self._thread_proxy = threading.Thread(
            target=self._run_proxy,
            daemon=True,
            name="NetworkMonitor-Proxy"
        )
        self._thread_proxy.start()
        
        # Aguarda proxy inicializar
        time.sleep(2)
        
        # Configura proxy do sistema se modo transparente
        if self.modo_transparente:
            self._configurar_proxy_sistema()
        
        self._is_running = True
        
        self.logger.info(
            "NetworkMonitor iniciado",
            porta=self.porta,
            modo_transparente=self.modo_transparente
        )
    
    def _run_proxy(self) -> None:
        """Executa proxy master em thread."""
        try:
            self._proxy_master.run()
        except Exception as e:
            self.logger.error(
                "Erro ao executar proxy",
                erro=str(e)
            )
    
    def _configurar_proxy_sistema(self) -> None:
        """
        Configura proxy do sistema para redirecionar para nosso proxy local.
        
        Sobrescreve temporariamente configuração existente (será restaurada em cleanup).
        """
        sistema = platform.system()
        proxy_url = f"127.0.0.1:{self.porta}"
        
        try:
            if sistema == 'Windows':
                # Usa netsh para configurar proxy
                subprocess.run(
                    ['netsh', 'winhttp', 'set', 'proxy', proxy_url],
                    check=True,
                    capture_output=True
                )
            
            elif sistema in ['Linux', 'Darwin']:
                # Exporta variáveis de ambiente (aplica apenas ao processo atual)
                import os
                os.environ['HTTP_PROXY'] = f'http://{proxy_url}'
                os.environ['HTTPS_PROXY'] = f'http://{proxy_url}'
            
            self.logger.info(
                "Proxy do sistema configurado",
                proxy=proxy_url
            )
        
        except Exception as e:
            self.logger.warning(
                "Falha ao configurar proxy do sistema",
                erro=str(e)
            )
    
    def stop(self) -> None:
        """Finaliza proxy."""
        if self._proxy_master:
            self._proxy_master.shutdown()
        
        if self._thread_proxy and self._thread_proxy.is_alive():
            self._thread_proxy.join(timeout=5.0)
        
        self._is_running = False
        
        self.logger.info(
            "NetworkMonitor parado",
            eventos_capturados=len(self._eventos)
        )
    
    def get_events(self) -> List[EventoBase]:
        """Retorna eventos capturados."""
        return self._eventos.copy()
    
    def cleanup(self) -> None:
        """
        Restaura configuração original do sistema.
        
        Restaura snapshot de proxy capturado em setup().
        """
        if not self.modo_transparente:
            return
        
        sistema = platform.system()
        
        try:
            if sistema == 'Windows' and self._snapshot_proxy:
                # Restaura configuração de proxy do Windows
                if self._snapshot_proxy.get('proxy_enable') == '0':
                    # Proxy estava desabilitado, desabilita novamente
                    subprocess.run(
                        ['netsh', 'winhttp', 'reset', 'proxy'],
                        check=True,
                        capture_output=True
                    )
                elif self._snapshot_proxy.get('proxy_server'):
                    # Restore proxy original
                    proxy_original = self._snapshot_proxy['proxy_server']
                    subprocess.run(
                        ['netsh', 'winhttp', 'set', 'proxy', proxy_original],
                        check=True,
                        capture_output=True
                    )
            
            elif sistema in ['Linux', 'Darwin'] and self._snapshot_proxy:
                # Restaura variáveis de ambiente
                import os
                for var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
                    valor_original = self._snapshot_proxy.get(var)
                    if valor_original:
                        os.environ[var] = valor_original
                    elif var in os.environ:
                        del os.environ[var]
            
            self.logger.info("Configuração de proxy restaurada")
        
        except Exception as e:
            self.logger.warning(
                "Erro ao restaurar configuração de proxy",
                erro=str(e)
            )
