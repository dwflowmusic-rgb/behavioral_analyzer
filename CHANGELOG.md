# Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Unreleased]

Nenhuma mudança pendente.

## [0.1.0] - 2025-12-16

### Added

**Framework Core (~5,565 LOC)**

- Implementação inicial do framework genérico de análise comportamental não-invasiva
- Arquitetura em três camadas independentes (Captura, Análise, Relatórios)
- Modelos Pydantic validados para eventos, descobertas e configuração

**Camada de Captura (~2,200 LOC)**

- `NetworkMonitor`: Captura tráfego HTTP/HTTPS via mitmproxy com proxy transparente
- `FilesystemMonitor`: Abstração multiplataforma (Windows: Procmon, Linux: strace, fallback: Watchdog)
- `ProcessMonitor`: Metadados de execução via psutil (CPU, memória, threads)
- `CaptureOrchestrator`: Coordenação de ciclo de vida com cleanup robusto
- Wrappers específicos: `ProcmonWrapper`, `StraceWrapper`, `WatchdogWrapper`

**Camada de Análise (~1,100 LOC)**

- `PluginLoader`: Sistema de plugins com descoberta automática
- `HTTPAnalyzer`: Análise de tráfego HTTP (estatísticas, padrões, anomalias)
- `DiffAnalyzer`: Comparação comportamental entre aplicações (~250 LOC)
- `AnalysisPipeline`: Orquestração com execução paralela opcional

**Camada de Relatórios (~850 LOC)**

- `MarkdownReportGenerator`: Relatórios técnicos via Jinja2
- `JSONReportGenerator`: Saída estruturada JSON
- `RoadmapGenerator`: Roadmaps de melhorias priorizados (~150 LOC)
- `BootstrapGenerator`: Blueprints de desenvolvimento (~120 LOC)

**Sistema de Análise Comparativa (~865 LOC)**

- Script `compare_apps.py` com modo Bootstrap e Compare
- `DescobertaDiferenca`: Modelo para gaps entre apps
- Priorização automática por severidade (CRÍTICO/MÉDIO/BAIXO)
- Identificação automática de vantagens
- Sugestões de ações corretivas

**CLI e Automação (~450 LOC)**

- Interface completa via Click
- Detecção automática de processos
- Progress bars visuais

**Testes e Validação**

- 75% testes funcionais passando (3/4)
- Análises reais: IPTV Smarters Expert (228 eventos)
- Blueprint gerado automaticamente
- Pipeline end-to-end validado

### Dependencies

**Core**

- Python >=3.10
- pydantic ^2.0
- psutil ^5.9
- click ^8.1
- jinja2 ^3.1
- pyyaml ^6.0
- structlog

**Extras**

- mitmproxy ^11.0 (extra `[network]`)
- watchdog (extra `[filesystem]`)

### Known Limitations

- NetworkMonitor requer configuração manual de proxy
- FilesystemMonitor não suporta macOS nativamente
- HTMLReportGenerator não implementado
- HLSAnalyzer não implementado
- API não estabilizada (breaking changes possíveis em 0.x)

### Tested With

- Windows 10/11, Python 3.10
- IPTV Smarters Expert (Microsoft Store)
- Capturas 30-60s, até 228 eventos

[Unreleased]: https://github.com/user/behavioral-analyzer/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/user/behavioral-analyzer/releases/tag/v0.1.0
