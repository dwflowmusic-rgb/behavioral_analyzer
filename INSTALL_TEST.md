# Guia de Instalação e Testes - Behavioral Analyzer

## 🚀 Instalação de Dependências

### Dependências Core (Obrigatórias)

```bash
pip install pydantic>=2.0
pip install psutil>=5.9
pip install structlog>=24.1
pip install click>=8.1
pip install jinja2>=3.1
pip install pyyaml>=6.0
```

**Ou instalar todas de uma vez**:

```bash
pip install pydantic psutil structlog click jinja2 pyyaml
```

### Dependências Opcionais

**Para NetworkMonitor** (captura de rede via mitmproxy):

```bash
pip install mitmproxy>=10.0
```

**Para HLSAnalyzer** (parsing de playlists M3U8):

```bash
pip install m3u8>=3.5
```

**Para WatchdogWrapper** (fallback filesystem multiplataforma):

```bash
pip install watchdog>=4.0
```

**Instalar TODAS as opcionais**:

```bash
pip install mitmproxy m3u8 watchdog
```

---

## ✅ Testes de Validação

### Teste 1: Validação Estrutural (Sem Dependências)

Este teste valida apenas que arquivos Python existem e têm sintaxe válida:

```bash
cd behavioral-analyzer
python examples/teste_rapido_captura.py
```

**Resultado esperado**: Todos os arquivos devem passar ✅

### Teste 2: Imports e Instanciação (Requer Dependências Core)

Após instalar dependências core, execute teste completo:

```bash
python examples/teste_completo.py
```

Este teste valida:

- ✅ Imports de todos os módulos
- ✅ Instanciação de eventos Pydantic
- ✅ Sistema de configuração hierárquica
- ✅ ProcessMonitor (setup sem privilégios)

### Teste 3: Captura Real com Aplicação Dummy (Opcional)

Para testar captura completa (requer dependências instaladas):

```bash
python examples/teste_captura_dummy.py
```

Este teste:

1. Lança aplicação dummy que cria arquivos e consome CPU
2. Executa ProcessMonitor capturando metadados
3. Salva eventos em JSONL
4. Valida que eventos foram capturados

---

## 🐛 Troubleshooting

### Erro: "ModuleNotFoundError: No module named 'pydantic'"

**Solução**: Instale dependências core

```bash
pip install pydantic psutil structlog
```

### Erro: "mitmproxy não encontrado"

**Solução**: NetworkMonitor é opcional. Desabilite ou instale:

```bash
pip install mitmproxy
```

### Erro: "procmon.exe não encontrado" (Windows)

**Solução**:

1. Baixe Process Monitor: <https://learn.microsoft.com/sysinternals/downloads/procmon>
2. Extraia procmon.exe para PATH ou especifique path em config

### Erro: "strace não instalado" (Linux)

**Solução**:

```bash
sudo apt install strace  # Debian/Ubuntu
sudo yum install strace  # RedHat/CentOS
```

### Permissões Negadas (Linux)

NetworkMonitor e alguns filesystem monitors requerem privilégios:

```bash
sudo python examples/teste_captura_dummy.py
```

Ou configure capabilities:

```bash
sudo setcap cap_net_raw,cap_net_admin=eip /usr/bin/python3
```

---

## 📊 Status de Implementação

### ✅ Completado (Testável)

- **Domain Models**: eventos, descobertas, configuração
- **ProcessMonitor**: Funciona sem privilégios elevados
- **FilesystemMonitor**: Requer procmon/strace/watchdog
- **NetworkMonitor**: Requer mitmproxy
- **CaptureOrchestrator**: Coordenação completa

### ⏳ Pendente

- Camada de Análise (Fase 3)
- Camada de Relatórios (Fase 4)
- Interface CLI (Fase 5)

---

## 🔍 Próximos Passos

1. **Instalar dependências core** para testes funcionais
2. **Executar teste_rapido_captura.py** (validação estrutural)
3. **Executar teste_completo.py** (requer deps)
4. **Reportar qualquer problema** encontrado
5. **Continuar para Fase 3** (análise) se tudo OK

---

## 💡 Dicas

- Use ambiente virtual (venv) para isolar dependências
- Instale apenas extras necessários para seu caso de uso
- ProcessMonitor funciona imediatamente (não requer procmon/strace)
- NetworkMonitor é mais complexo (requer mitmproxy + privilégios)

**Ambiente Virtual Recomendado**:

```bash
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

pip install pydantic psutil structlog click jinja2 pyyaml
```
