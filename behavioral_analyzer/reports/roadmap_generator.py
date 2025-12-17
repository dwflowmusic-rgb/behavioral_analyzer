"""
RoadmapGenerator - Gerador de roadmaps de melhorias.

Gera roadmaps Markdown priorizados baseados em DescobertaDiferenca.
"""

from pathlib import Path
from typing import List, Dict
from datetime import datetime
from collections import defaultdict

from behavioral_analyzer.reports.base import GeradorRelatorio
from behavioral_analyzer.domain.descobertas import (
    DescobertaDiferenca,
    TipoDiferenca,
    SeveridadeEnum
)


class RoadmapGenerator(GeradorRelatorio):
    """
    Gera roadmap de melhorias em Markdown.
    
    Agrupa diferenças por prioridade e gera plano acionável.
    """
    
    formato = "roadmap"
    extensao_arquivo = ".md"
    
    def __init__(self, config: dict = None):
        """
        Inicializa generator.
        
        Args:
            config: Configuração contendo:
                - incluir_vantagens: Mostrar vantagens do app (default: True)
                - incluir_sprints: Sugerir sprints (default: True)
        """
        super().__init__(config)
        
        self.incluir_vantagens = self.config.get('incluir_vantagens', True)
        self.incluir_sprints = self.config.get('incluir_sprints', True)
    
    def gerar(self, diferencas: List[DescobertaDiferenca], **kwargs) -> str:
        """
        Gera roadmap a partir de diferenças.
        
        Args:
            diferencas: Lista de DescobertaDiferenca
            kwargs: Opcionais:
                - nome_referencia: Nome do app referência
                - nome_desenvolvimento: Nome do app em dev
                
        Returns:
            String Markdown do roadmap
        """
        nome_ref = kwargs.get('nome_referencia', 'App Referência')
        nome_dev = kwargs.get('nome_desenvolvimento', 'Seu App')
        
        # Agrupa por prioridade e tipo
        por_prioridade = self._agrupar_por_prioridade(diferencas)
        vantagens = self._extrair_vantagens(diferencas)
        
        # Constrói roadmap
        partes = []
        
        # Header
        partes.append(self._gerar_header(nome_dev, nome_ref))
        
        # Resumo executivo
        partes.append(self._gerar_resumo(por_prioridade, vantagens))
        
        # Gaps críticos
        if SeveridadeEnum.HIGH in por_prioridade:
            partes.append(self._gerar_secao_prioridade(
                "Gaps Críticos (Alta Prioridade)",
                por_prioridade[SeveridadeEnum.HIGH],
                "🔴"
            ))
        
        # Melhorias médias
        if SeveridadeEnum.MEDIUM in por_prioridade:
            partes.append(self._gerar_secao_prioridade(
                "Melhorias Médias",
                por_prioridade[SeveridadeEnum.MEDIUM],
                "🟡"
            ))
        
        # Melhorias baixas
        if SeveridadeEnum.LOW in por_prioridade:
            # Filtra vantagens das LOW
            baixas_nao_vantagens = [
                d for d in por_prioridade[SeveridadeEnum.LOW]
                if d.tipo_diferenca != TipoDiferenca.VANTAGEM
            ]
            if baixas_nao_vantagens:
                partes.append(self._gerar_secao_prioridade(
                    "Melhorias Baixas (Nice-to-Have)",
                    baixas_nao_vantagens,
                    "🟢"
                ))
        
        # Vantagens
        if self.incluir_vantagens and vantagens:
            partes.append(self._gerar_secao_vantagens(vantagens))
        
        # Plano de implementação
        if self.incluir_sprints:
            partes.append(self._gerar_plano_sprints(por_prioridade))
        
        return "\n\n".join(partes)
    
    def _agrupar_por_prioridade(
        self,
        diferencas: List[DescobertaDiferenca]
    ) -> Dict[SeveridadeEnum, List[DescobertaDiferenca]]:
        """Agrupa diferenças por nível de prioridade."""
        grupos = defaultdict(list)
        for diff in diferencas:
            grupos[diff.prioridade].append(diff)
        return dict(grupos)
    
    def _extrair_vantagens(
        self,
        diferencas: List[DescobertaDiferenca]
    ) -> List[DescobertaDiferenca]:
        """Extrai apenas vantagens (seu app melhor que referência)."""
        return [d for d in diferencas if d.tipo_diferenca == TipoDiferenca.VANTAGEM]
    
    def _gerar_header(self, nome_dev: str, nome_ref: str) -> str:
        """Gera header do roadmap."""
        return f"""# Roadmap: {nome_dev} → Nível {nome_ref}

**Gerado em**: {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}  
**Benchmark**: {nome_ref}  
**Em Desenvolvimento**: {nome_dev}

---"""
    
    def _gerar_resumo(
        self,
        por_prioridade: Dict[SeveridadeEnum, List[DescobertaDiferenca]],
        vantagens: List[DescobertaDiferenca]
    ) -> str:
        """Gera resumo executivo."""
        count_high = len(por_prioridade.get(SeveridadeEnum.HIGH, []))
        count_medium = len(por_prioridade.get(SeveridadeEnum.MEDIUM, []))
        count_vantagens = len(vantagens)
        
        return f"""## 📊 Resumo Executivo

- **Gaps Críticos**: {count_high}
- **Melhorias Médias**: {count_medium}
- **Vantagens Atuais**: {count_vantagens}

---"""
    
    def _gerar_secao_prioridade(
        self,
        titulo: str,
        diferencas: List[DescobertaDiferenca],
        emoji: str
    ) -> str:
        """Gera seção de roadmap para uma prioridade."""
        partes = [f"## {emoji} {titulo}\n"]
        
        for i, diff in enumerate(diferencas, 1):
            partes.append(f"### {i}. {diff.titulo}\n")
            partes.append(f"{diff.descricao}\n")
            
            if diff.acao_sugerida:
                partes.append(f"**Ação Sugerida**: {diff.acao_sugerida}\n")
            
            if diff.gap_percentual is not None:
                partes.append(f"**Gap**: {abs(diff.gap_percentual):.1f}%\n")
            
            partes.append("---\n")
        
        return "\n".join(partes)
    
    def _gerar_secao_vantagens(
        self,
        vantagens: List[DescobertaDiferenca]
    ) -> str:
        """Gera seção de vantagens (motivação!)."""
        partes = ["## ✅ Suas Vantagens (Mantenha!)\n"]
        
        for vantagem in vantagens:
            gap_texto = f" ({abs(vantagem.gap_percentual):.1f}% melhor)" if vantagem.gap_percentual else ""
            partes.append(f"- **{vantagem.titulo}**{gap_texto}")
            if vantagem.descricao:
                partes.append(f"  _{vantagem.descricao}_")
        
        return "\n".join(partes)
    
    def _gerar_plano_sprints(
        self,
        por_prioridade: Dict[SeveridadeEnum, List[DescobertaDiferenca]]
    ) -> str:
        """Gera sugestão de sprints."""
        partes = ["## 📈 Plano de Implementação Sugerido\n"]
        
        # Sprint 1: Críticos
        criticos = por_prioridade.get(SeveridadeEnum.HIGH, [])
        if criticos:
            partes.append("### Sprint 1 (Semana 1-2): Gaps Críticos\n")
            for diff in criticos:
                partes.append(f"- [ ] {diff.titulo}")
                if diff.acao_sugerida:
                    partes.append(f"  - {diff.acao_sugerida}")
            partes.append("")
        
        # Sprint 2: Médios
        medios = por_prioridade.get(SeveridadeEnum.MEDIUM, [])
        if medios:
            partes.append("### Sprint 2 (Semana 3-4): Melhorias Médias\n")
            for diff in medios[:5]:  # Top 5
                partes.append(f"- [ ] {diff.titulo}")
            if len(medios) > 5:
                partes.append(f"- ... e mais {len(medios) - 5} itens")
            partes.append("")
        
        # Backlog
        baixos = por_prioridade.get(SeveridadeEnum.LOW, [])
        if baixos:
            partes.append("### Backlog: Melhorias Baixas\n")
            partes.append(f"- {len(baixos)} itens de prioridade baixa")
            partes.append("- Implementar conforme capacidade")
        
        return "\n".join(partes)
