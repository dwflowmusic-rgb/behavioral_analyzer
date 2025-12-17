"""
BootstrapGenerator - Gerador de plano inicial de desenvolvimento.

Analisa APENAS app referência e gera blueprint de features/arquitetura base
para iniciar desenvolvimento do zero.
"""

from pathlib import Path
from typing import List
from datetime import datetime

from behavioral_analyzer.reports.base import GeradorRelatorio
from behavioral_analyzer.domain.descobertas import ResultadoAnalise, DescobertaEstatisticasHTTP


class BootstrapGenerator(GeradorRelatorio):
    """
    Gera blueprint de desenvolvimento baseado em app referência.
    
    Extrai features/arquitetura da referência para servir como
    ponto de partida para novo desenvolvimento.
    """
    
    formato = "blueprint"
    extensao_arquivo = ".md"
    
    def gerar(self, resultado: ResultadoAnalise, **kwargs) -> str:
        """
        Gera blueprint a partir de análise de referência.
        
        Args:
            resultado: ResultadoAnalise do app referência
            kwargs: Opcionais:
                - nome_referencia: Nome do app analisado
                
        Returns:
            String Markdown do blueprint
        """
        nome_ref = kwargs.get('nome_referencia', 'App Referência')
        
        partes = []
        
        # Header
        partes.append(self._gerar_header(nome_ref))
        
        # Features identificadas
        partes.append(self._gerar_features(resultado))
        
        # Arquitetura técnica
        partes.append(self._gerar_arquitetura(resultado))
        
        # Métricas de performance alvo
        partes.append(self._gerar_metricas_alvo(resultado))
        
        # Checklist de implementação
        partes.append(self._gerar_checklist())
        
        return "\n\n".join(partes)
    
    def _gerar_header(self, nome_ref: str) -> str:
        """Gera header do blueprint."""
        return f"""# Blueprint de Desenvolvimento: Baseado em {nome_ref}

**Gerado em**: {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}  
**Referência**: {nome_ref}  
**Tipo**: Plano base para iniciar desenvolvimento

---

## 🎯 Objetivo

Este blueprint documenta features e arquitetura identificadas em **{nome_ref}**
através de análise comportamental. Use como guia para iniciar desenvolvimento
de aplicação equivalente.

---"""
    
    def _gerar_features(self, resultado: ResultadoAnalise) -> str:
        """Identifica features baseadas em descobertas."""
        partes = ["## 📋 Features Identificadas\n"]
        
        categorias = resultado.agrupar_por_categoria()
        
        if categorias:
            for categoria, descobertas in categorias.items():
                partes.append(f"### {categoria.title()}\n")
                for descoberta in descobertas:
                    partes.append(f"- **{descoberta.titulo}**")
                    if descoberta.descricao:
                        # Primeira linha da descrição
                        primeira_linha = descoberta.descricao.split('\\n')[0]
                        partes.append(f"  _{primeira_linha}_")
                partes.append("")
        else:
            partes.append("_Nenhuma descoberta específica - considere análise mais longa_\n")
        
        return "\n".join(partes)
    
    def _gerar_arquitetura(self, resultado: ResultadoAnalise) -> str:
        """Gera seção de arquitetura técnica."""
        partes = ["## 🏗️ Arquitetura Técnica\n"]
        
        # Extrai info de metadata
        metadata = resultado.metadata or {}
        
        partes.append("### Componentes Básicos\n")
        partes.append("- [ ] UI/Frontend")
        partes.append("- [ ] Backend/Business Logic")
        partes.append("- [ ] Camada de Rede")
        partes.append("- [ ] Persistência/Cache")
        partes.append("")
        
        # Se tem HTTP, sugere networking
        tem_http = any('http' in d.categoria.lower() or 'rede' in d.categoria.lower() 
                       for d in resultado.descobertas)
        
        if tem_http:
            partes.append("### Networking")
            partes.append("- [ ] Cliente HTTP")
            partes.append("- [ ] Tratamento de erros e retry")
            partes.append("- [ ] Pool de conexões")
            partes.append("")
        
        return "\n".join(partes)
    
    def _gerar_metricas_alvo(self, resultado: ResultadoAnalise) -> str:
        """Gera seção com métricas de performance alvo."""
        partes = ["## 📊 Métricas de Performance Alvo\n"]
        
        # Extrai estatísticas HTTP se existirem
        stat_http = None
        for descoberta in resultado.descobertas:
            if isinstance(descoberta, DescobertaEstatisticasHTTP):
                stat_http = descoberta
                break
        
        if stat_http and stat_http.metadata:
            md = stat_http.metadata
            
            if 'latencia_media_ms' in md:
                partes.append(f"**Latência Média**: ~{md['latencia_media_ms']:.0f}ms")
            
            if 'taxa_erros_total' in md:
                taxa = md['taxa_erros_total'] * 100
                partes.append(f"**Taxa de Erros Aceitável**: <{taxa:.1f}%")
            
            if 'total_requisicoes' in md:
                partes.append(f"**Volume Observado**: {md['total_requisicoes']} requests")
            
            partes.append("")
        else:
            partes.append("_Análise sem NetworkMonitor - execute com tráfego HTTP para métricas_\n")
        
        # Métricas de processo (de metadata geral)
        metadata = resultado.metadata or {}
        if 'total_eventos' in metadata:
            partes.append(f"**Eventos de Sistema**: {metadata['total_eventos']} eventos em {resultado.duracao_analise_segundos:.0f}s")
        
        return "\n".join(partes)
    
    def _gerar_checklist(self) -> str:
        """Gera checklist inicial de implementação."""
        return """## ✅ Checklist de Implementação

### Fase 1: Setup Inicial
- [ ] Criar estrutura de projeto
- [ ] Definir dependencies
- [ ] Setup CI/CD básico

### Fase 2: Core Features
- [ ] Implementar features identificadas (ver seção Features)
- [ ] Criar testes unitários
- [ ] Implementar error handling

### Fase 3: Performance
- [ ] Atingir métricas alvo (ver seção Métricas)
- [ ] Otimizar recursos (CPU, memória)
- [ ] Profile e ajustes

### Fase 4: Validação
- [ ] Executar análise comportamental do seu app
- [ ] Comparar com referência usando compare_apps.py
- [ ] Ajustar baseado no roadmap gerado

---

## 🚀 Próximo Passo

Após implementar versão inicial, execute:

```bash
python examples/compare_apps.py \\
    --reference "ReferênciaApp.exe" \\
    --development "SeuApp.exe" \\
    --output roadmap.md
```

Isso gerará roadmap priorizado de gaps e melhorias!"""
