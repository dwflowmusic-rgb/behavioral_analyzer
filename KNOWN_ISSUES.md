# Issues Conhecidos e Pendências

## 🐛 Issues Ativos

### Import Failure no Teste Funcional (Prioridade: Baixa)

**Status**: Documentado, não-bloqueante  
**Descoberto**: 2025-12-16 durante testes funcionais  
**Impacto**: 1 de 5 testes de imports falhou

**Descrição**:
Durante execução de `examples/teste_funcional.py`, um import específico falhou enquanto outros 4 testes passaram com sucesso. Provavelmente relacionado ao NetworkMonitor que requer `mitmproxy` (dependência opcional não instalada nos testes).

**Testes que PASSARAM** (80%):

- ✅ Validação Pydantic (serialização/desserialização JSON)
- ✅ Sistema de Configuração Hierárquica
- ✅ ProcessMonitor (setup com psutil)
- ✅ FilesystemMonitor (configuração)

**Possível Causa**:

```python
from behavioral_analyzer.capture.network import NetworkMonitor
# Falha se mitmproxy não instalado
```

**Workaround Atual**:
NetworkMonitor é opcional. Framework funciona sem ele para captura básica (process + filesystem).

**Como Reproduzir**:

```bash
cd behavioral-analyzer
pip install pydantic psutil structlog  # Sem mitmproxy
python examples/teste_funcional.py
```

**Correção Proposta**:

1. Instalar dependência opcional: `pip install mitmproxy`
2. OU: Tornar import condicional em tests com try/except
3. OU: Skip NetworkMonitor test se mitmproxy não disponível

**Impacto nos Relatórios**:

- NetworkMonitor captura tráfego HTTP/HTTPS
- Se ausente, relatórios não terão análise de rede
- ProcessMonitor e FilesystemMonitor continuam funcionais

**Próxima Ação**:
Verificar se relatórios da Fase 4 necessitam NetworkMonitor obrigatório. Se sim, corrigir antes de finalizar Fase 4.

---

## 📋 Pendências Técnicas

### Fase 3: Análise (Em Progresso)

- [ ] HTTPAnalyzer genérico
- [ ] HLSAnalyzer para playlists M3U8
- [ ] AnalysisPipeline com paralelização
- [ ] PluginLoader com descoberta dinâmica
- [ ] DiffAnalyzer para comparações

### Fase 4: Relatórios (Planejada)

- [ ] MarkdownReportGenerator com Jinja2
- [ ] JSONReportGenerator
- [ ] HTMLReportGenerator
- [ ] Templates especializados (IPTV, genérico)
- [ ] Macros reutilizáveis

### Fase 5: CLI (Planejada)

- [ ] Comando `analisar`
- [ ] Comando `diff`
- [ ] Comando `listar-plugins`

### Melhorias Futuras

**Prioridade Alta**:

- [ ] Testes unitários com pytest (~500 LOC estimadas)
- [ ] Validação completa com aplicação IPTV real
- [ ] Documentação ADRs para decisões arquiteturais

**Prioridade Média**:

- [ ] Suporte a mais formatos de log (procmon v4.0+)
- [ ] Cache de análise para evitar reprocessamento
- [ ] Compressão de chunks JSONL grandes

**Prioridade Baixa**:

- [ ] UI web para visualização de relatórios
- [ ] Exportação para formatos adicionais (CSV, SQLite)
- [ ] Integração com CI/CD

---

## ✅ Resolvidos

_Nenhum issue resolvido ainda (projeto novo)_

---

**Última atualização**: 2025-12-16 18:50 BRT  
**Mantido por**: Behavioral Analyzer Team
