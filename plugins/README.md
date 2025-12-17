# Placeholder para plugins de usuário

Este diretório permite adicionar analisadores customizados que serão descobertos automaticamente pelo framework.

## Como Criar um Plugin

1. Crie arquivo Python neste diretório (ex: `meu_plugin.py`)
2. Importe a classe base `Analisador`
3. Crie classe que herda de `Analisador`
4. Implemente método `analisar()`
5. Declare `tipos_eventos_suportados`

## Exemplo

```python
from behavioral_analyzer.analysis.base import Analisador
from behavioral_analyzer.domain.eventos import EventoRequisicaoHTTP
from behavioral_analyzer.domain.descobertas import Descoberta

class MQTTAnalyzer(Analisador):
    """Detecta comunicação MQTT em tráfego HTTP."""
    
    tipos_eventos_suportados = [EventoRequisicaoHTTP]
    
    def analisar(self, eventos):
        descobertas = []
        for evento in eventos:
            if 'mqtt' in evento.url.lower():
                descoberta = Descoberta(
                    categoria="MQTT",
                    titulo="Comunicação MQTT Detectada",
                    descricao=f"Detectada requisição MQTT para {evento.url}"
                )
                descobertas.append(descoberta)
        return descobertas
```

Veja documentação completa em `docs/criando_plugins.md`
