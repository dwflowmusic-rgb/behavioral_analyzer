# Relatório de Análise Comportamental

**Gerado em**: {{ timestamp_geracao.strftime('%d/%m/%Y às %H:%M:%S') }}  
{% if tipo_aplicacao -%}
**Tipo de Aplicação**: {{ tipo_aplicacao }}  
{% endif -%}
**Duração da Análise**: {{ resultado.duracao_analise_segundos | formato_duracao }}

---

## 📊 Resumo Executivo

{% if tem_descobertas -%}
Esta análise identificou **{{ total_descobertas }} descoberta(s)** distribuídas em **{{ total_categorias }} categoria(s)**:

{% for categoria in categorias %}

- **{{ categoria }}**: {{ descobertas_por_categoria[categoria] | length }} descoberta(s)
{%- endfor %}

{% if descobertas_com_severidade %}

### ⚠️ Descobertas que Requerem Atenção

{% for descoberta in descobertas_com_severidade | sort(attribute='severidade', reverse=True) %}
**{{ descoberta.severidade.upper() }}**: {{ descoberta.titulo }}  
{% endfor %}
{% endif %}

{% else -%}
**Nenhuma descoberta gerada.** Isso pode indicar que não houve eventos suficientes para análise ou que nenhum analisador foi executado.
{% endif %}

---

## 🔍 Descobertas Detalhadas

{% if tem_descobertas %}
{% for categoria, descobertas in descobertas_por_categoria.items() %}

### {{ categoria }}

{% for descoberta in descobertas %}

#### {{ descoberta.titulo }}

{% if descoberta.severidade -%}
**Severidade**: `{{ descoberta.severidade.upper() }}`  
{% endif -%}

{{ descoberta.descricao }}

{% if descoberta.evidencias and verbose %}

**Evidências** ({{ descoberta.evidencias | length }}):

{% for evidencia in descoberta.evidencias[:5] %}

- **{{ evidencia.tipo }}**: {{ evidencia.conteudo[:200] }}{% if evidencia.conteudo | length > 200 %}...{% endif %}
{%- if evidencia.descricao %}  
  _{{ evidencia.descricao }}_
{%- endif %}
{% endfor %}

{% if descoberta.evidencias | length > 5 %}
_... e mais {{ descoberta.evidencias | length - 5 }} evidência(s)_
{% endif %}

{% endif %}

{% if descoberta.metadata and verbose %}

**Metadata**:

```json
{{ descoberta.metadata | tojson(indent=2) }}
```

{% endif %}

---

{% endfor %}
{% endfor %}

{% endif %}

## 📈 Informações Técnicas

**Timestamp Início**: {{ resultado.timestamp_inicio | formato_timestamp }}  
**Timestamp Fim**: {{ resultado.timestamp_fim | formato_timestamp }}  
**Duração Total**: {{ resultado.duracao_analise_segundos | formato_duracao }}

{% if resultado.metadata %}

### Metadata da Análise

{% if resultado.metadata.get('total_eventos') -%}
**Total de Eventos Processados**: {{ resultado.metadata.total_eventos | formato_numero(0) }}  
{% endif -%}

{% if resultado.metadata.get('total_analisadores') -%}
**Analisadores Executados**: {{ resultado.metadata.total_analisadores }}  
{% endif -%}

{% if resultado.metadata.get('modo_execucao') -%}
**Modo de Execução**: {{ resultado.metadata.modo_execucao }}  
{% endif -%}

{% if resultado.metadata.get('analisadores_executados') and verbose -%}

**Lista de Analisadores**:
{% for analisador in resultado.metadata.analisadores_executados %}

- {{ analisador }}
{%- endfor %}
{% endif -%}

{% endif %}

---

## 🛠️ Framework

**Behavioral Analyzer v0.1.0**  
Framework genérico de análise comportamental de aplicações desktop  
Análise não-invasiva através de captura de interações com sistema operacional e rede

{% if not verbose %}

> _Para relatório mais detalhado com evidências completas, execute com opção `--verbose`_

{% endif %}
