# Behavioral Analyzer

> Framework Gen érico de Análise Comportamental de Aplicações Desktop

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 📋 Visão Geral

O **Behavioral Analyzer** é um framework Python reutilizável para análise comportamental não-invasiva de aplicações desktop. Captura interações com sistema operacional e rede, analisa através de plugins extensíveis e gera relatórios técnicos estruturados.

### Casos de Uso

- **Diagnóstico de Players IPTV**: Identificar protocolos usados, playlists HLS, adaptive bitrate
- **Análise de Navegadores**: Documentar requisições, cookies, gestão de cache
- **Debugging de Performance**: Detectar vazamentos de memória, latências de rede
- **Comparação de Aplicações**: Identificar diferenças comportamentais entre versões ou concorrentes

### Arquitetura em 3 Camadas

1. **Captura Universal**: Monitors para rede (mitmproxy), filesystem (procmon/strace), processos (psutil)
2. **Análise Extensível**: Pipeline com sistema de plugins dinâmicos
3. **Relatórios Configuráveis**: Templates Jinja2 especializados por tipo de aplicação

## 🚀 Quick Start

### Instalação

```bash
# Instalação básica (sem captura de rede)
pip install behavioral-analyzer

# Com captura de rede (requer mitmproxy)
pip install behavioral-analyzer[network]

# Com análise de HLS
pip install behavioral-analyzer[hls]

# Instalação completa
pip install behavioral-analyzer[all]
```

### Uso Básico

```bash
# Analisar aplicação por 60 segundos
behavioral-analyzer analisar /caminho/para/app.exe

# Análise de player IPTV com playlist específica
behavioral-analyzer analisar /caminho/para/player.exe \
  --args "http://example.com/playlist.m3u8" \
  --duration 90 \
  --tipo-aplicacao iptv_player

# Comparar duas análises
behavioral-analyzer diff ./resultados/analise1 ./resultados/analise2
```

### Exemplo Python

```python
from behavioral_analyzer.capture.orquestrador import CaptureOrchestrator
from behavioral_analyzer.analysis.pipeline import AnalysisPipeline
from behavioral_analyzer.domain.configuracao import ConfiguracaoGeral

# Configurar
config = ConfiguracaoGeral(
    executavel_target="/caminho/para/app.exe",
    output_dir="./resultados"
)

# Capturar
orquestrador = CaptureOrchestrator(config)
eventos_path = orquestrador.executar()

# Analisar
pipeline = AnalysisPipeline(config)
resultado = pipeline.executar(eventos_path)

# Gerar relatório
from behavioral_analyzer.reports.markdown import MarkdownReportGenerator
generator = MarkdownReportGenerator()
relatorio_path = generator.salvar(resultado, config.output_dir)
```

## 📦 Estrutura do Projeto

```
behavioral-analyzer/
├── behavioral_analyzer/      # Package principal
│   ├── domain/              # Modelos de dados (eventos, descobertas, config)
│   ├── capture/             # Monitors de captura
│   ├── analysis/            # Pipeline e analisadores
│   ├── reports/             # Geradores de relatórios
│   └── cli/                 # Interface de linha de comando
├── templates/               # Templates Jinja2 para relatórios
├── plugins/                 # Diretório para plugins de usuário
├── examples/                # Exemplos de uso
├── tests/                   # Testes automatizados
└── docs/                    # Documentação técnica
```

## 🔌 Sistema de Plugins

Crie analisadores customizados facilmente:

```python
from behavioral_analyzer.analysis.base import Analisador
from behavioral_analyzer.domain.eventos import EventoRequisicaoHTTP
from behavioral_analyzer.domain.descobertas import Descoberta

class MeuAnalisador(Analisador):
    """Descrição do seu analisador."""
    
    tipos_eventos_suportados = [EventoRequisicaoHTTP]
    
    def analisar(self, eventos):
        descobertas = []
        # Sua lógica aqui
        return descobertas
```

Salve em `plugins/meu_analisador.py` e será descoberto automaticamente!

## ⚙️ Configuração

### Arquivo YAML

```yaml
# behavioral_analyzer.yaml
captura:
  duracao_segundos: 120
  monitors_habilitados: [network, process]
  network:
    porta: 8888
    filtros_incluir: ["*.m3u8", "*.ts"]

analise:
  analisadores_habilitados: [http, hls]
  hls:
    threshold_anomalia_duracao: 0.10

relatorios:
  formatos: [markdown, json]
  tipo_aplicacao: iptv_player
```

### Variáveis de Ambiente

```bash
export BA_DURATION=120
export BA_OUTPUT_DIR=./meus_resultados
export BA_TIPO_APLICACAO=iptv_player
behavioral-analyzer analisar app.exe
```

## 🎯 Funcionalidades Principais

- ✅ **Captura Não-Invasiva**: Sem modificar aplicação target
- ✅ **Multiplataforma**: Windows e Linux suportados
- ✅ **Degradação Graceful**: Continua mesmo se ferramenta opcional indisponível
- ✅ **Paralelização Inteligente**: ThreadPoolExecutor para IO, ProcessPoolExecutor para CPU-bound
- ✅ **Chunking Automático**: Arquivos JSONL particionados a cada 100MB
- ✅ **Hierarquia de Configuração**: Defaults → YAML → EnvVars → CLI
- ✅ **Análise Diferencial**: Compare comportamentos entre aplicações
- ✅ **Templates Especializados**: Relatórios otimizados por tipo de aplicação

## 📊 Analisadores Incluídos

- **HTTPAnalyzer**: Estatísticas de tráfego HTTP, detecção de padrões e anomalias
- **HLSAnalyzer**: Parsing de playlists M3U8, identificação de variantes e segmentos

## 📚 Documentação

- [Criando Plugins](docs/criando_plugins.md)
- [Architecture Decision Records](docs/adr/)
- [API Reference](docs/api/)

## 🛠️ Desenvolvimento

```bash
# Clone o repositório
git clone https://github.com/behavioral-analyzer/behavioral-analyzer
cd behavioral-analyzer

# Instalar dependências de desenvolvimento
poetry install --with dev

# Executar testes
pytest

# Verificar cobertura
pytest --cov=behavioral_analyzer --cov-report=html

# Linting
ruff check behavioral_analyzer/
black behavioral_analyzer/
mypy behavioral_analyzer/
```

## 🤝 Contribuindo

Contribuições são bem-vindas! Por favor:

1. Fork o projeto
2. Crie branch para sua feature (`git checkout -b feature/MinhaFeature`)
3. Commit suas mudanças (`git commit -m 'Adiciona MinhaFeature'`)
4. Push para branch (`git push origin feature/MinhaFeature`)
5. Abra Pull Request

## 📝 Licença

Este projeto está licenciado sob a MIT License - veja [LICENSE](LICENSE) para detalhes.

## ✨ Agradecimentos

Desenvolvido com análise arquitetural profunda e princípios de Clean Code, SOLID e extensibilidade.

---

**Status**: Alpha | **Versão**: 0.1.0 | **Python**: 3.10+
