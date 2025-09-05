import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
import logging
from enum import Enum
from dataclasses import dataclass
import json
from .llm_integration import enhance_credit_analysis

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RiskLevel(Enum):
    MUITO_BAIXO = "muito_baixo"
    BAIXO = "baixo"
    MEDIO = "medio"
    ALTO = "alto"
    MUITO_ALTO = "muito_alto"

class CreditDecision(Enum):
    APROVAR = "aprovar"
    APROVAR_COM_RESTRICOES = "aprovar_com_restricoes"
    NEGAR = "negar"
    REVISAR_MANUALMENTE = "revisar_manualmente"

@dataclass
class CreditAnalysis:
    empresa: str
    score_credito: float
    nivel_risco: RiskLevel
    decisao: CreditDecision
    justificativa: str
    metricas_financeiras: Dict[str, float]
    recomendacoes: List[str]
    confianca: float

class CreditAnalyzer:
    
    def __init__(self):
        self.rating_weights = {
            'AAA': 1.0, 'AA': 0.9, 'A': 0.8, 'BBB': 0.7, 'BB': 0.6,
            'B': 0.5, 'CCC': 0.4, 'CC': 0.3, 'C': 0.2, 'D': 0.1, 'NR': 0.5
        }
        
        self.sector_risk_multipliers = {
            'tecnologia': 0.8, 'saude': 0.9, 'educacao': 0.9, 'servicos': 1.0,
            'industria': 1.1, 'construcao': 1.3, 'turismo': 1.4, 'outros': 1.2
        }
    
    def analyze_company(self, company_data: pd.Series) -> CreditAnalysis:
        """Analisa uma empresa específica e retorna análise completa"""
        logger.info(f"Analisando empresa: {company_data.get('empresa', 'N/A')}")
        
        # Calcular métricas financeiras
        metrics = self._calculate_financial_metrics(company_data)
        
        # Calcular score de crédito
        credit_score = self._calculate_credit_score(company_data, metrics)
        
        # Determinar nível de risco
        risk_level = self._determine_risk_level(credit_score)
        
        # Tomar decisão de crédito
        decision = self._make_credit_decision(credit_score, risk_level, metrics)
        
        # Gerar justificativa e recomendações com LLM
        analysis_data = {
            'empresa': company_data.get('empresa', 'N/A'),
            'score_credito': credit_score,
            'receita': company_data.get('receita', 0),
            'divida': company_data.get('divida', 0),
            'setor': company_data.get('setor', ''),
            'rating': company_data.get('rating', ''),
            'noticias': company_data.get('noticias', ''),
            'metricas_financeiras': metrics
        }
        
        # Enriquecer com LLM
        llm_enhancement = enhance_credit_analysis(analysis_data, decision.value, metrics)
        
        # Usar justificativa do LLM se disponível, senão usar regras tradicionais
        if llm_enhancement.get('llm_justification', {}).get('success', False):
            justification = llm_enhancement['llm_justification']['content']
        else:
            justification = self._generate_justification(company_data, metrics, credit_score, risk_level)
        
        # Usar recomendações do LLM se disponível, senão usar regras tradicionais
        if llm_enhancement.get('llm_recommendations', {}).get('success', False):
            recommendations = llm_enhancement['llm_recommendations']['content'].split('\n')
        else:
            recommendations = self._generate_recommendations(company_data, metrics, risk_level)
        
        # Calcular confiança na análise
        confidence = self._calculate_confidence(company_data, metrics)
        
        # Criar análise com informações do LLM
        analysis = CreditAnalysis(
            empresa=company_data.get('empresa', 'N/A'),
            score_credito=credit_score,
            nivel_risco=risk_level,
            decisao=decision,
            justificativa=justification,
            metricas_financeiras=metrics,
            recomendacoes=recommendations,
            confianca=confidence
        )
        
        # Adicionar metadados do LLM se disponível
        if llm_enhancement:
            analysis.llm_metadata = {
                'llm_used': True,
                'model_used': llm_enhancement.get('model_used', 'unknown'),
                'tokens_used': llm_enhancement.get('total_tokens_used', 0),
                'llm_confidence': {
                    'justification': llm_enhancement.get('llm_justification', {}).get('confidence', 0),
                    'recommendations': llm_enhancement.get('llm_recommendations', {}).get('confidence', 0),
                    'risk_analysis': llm_enhancement.get('llm_risk_analysis', {}).get('confidence', 0)
                },
                'risk_analysis': llm_enhancement.get('llm_risk_analysis', {}).get('content', '')
            }
        else:
            analysis.llm_metadata = {'llm_used': False}
        
        return analysis
    
    def analyze_batch(self, df: pd.DataFrame) -> List[CreditAnalysis]:
        """Analisa múltiplas empresas em lote"""
        logger.info(f"Iniciando análise em lote de {len(df)} empresas")
        
        results = []
        for idx, row in df.iterrows():
            try:
                analysis = self.analyze_company(row)
                results.append(analysis)
            except Exception as e:
                logger.error(f"Erro ao analisar empresa {row.get('empresa', idx)}: {str(e)}")
                continue
        
        logger.info(f"Análise concluída: {len(results)} empresas processadas")
        return results
    
    def _calculate_financial_metrics(self, data: pd.Series) -> Dict[str, float]:
        """Calcula métricas financeiras fundamentais"""
        metrics = {}
        
        receita = data.get('receita', 0)
        divida = data.get('divida', 0)
        prazo_pagamento = data.get('prazo_pagamento', 30)
        
        # Índice de endividamento
        metrics['indice_endividamento'] = divida / receita if receita > 0 else float('inf')
        
        # Capacidade de pagamento
        metrics['capacidade_pagamento'] = receita / (divida + 1) if divida >= 0 else receita
        
        # Liquidez estimada (baseada no prazo de pagamento)
        metrics['liquidez_estimada'] = receita / (prazo_pagamento / 30) if prazo_pagamento > 0 else receita
        
        # Margem de segurança
        metrics['margem_seguranca'] = max(0, (receita - divida) / receita) if receita > 0 else 0
        
        # Risco de prazo
        metrics['risco_prazo'] = min(1.0, prazo_pagamento / 90)  # Normalizado para 90 dias
        
        # Score de saúde financeira
        if receita > 0 and divida >= 0:
            debt_ratio = divida / receita
            if debt_ratio <= 0.3:
                metrics['saude_financeira'] = 1.0
            elif debt_ratio <= 0.6:
                metrics['saude_financeira'] = 0.7
            elif debt_ratio <= 1.0:
                metrics['saude_financeira'] = 0.4
            else:
                metrics['saude_financeira'] = 0.1
        else:
            metrics['saude_financeira'] = 0.0
        
        return metrics
    
    def _calculate_credit_score(self, data: pd.Series, metrics: Dict[str, float]) -> float:
        """Calcula score de crédito baseado em múltiplos fatores"""
        score = 0.0
        
        # Componente de saúde financeira (40%)
        score += metrics.get('saude_financeira', 0) * 0.4
        
        # Componente de capacidade de pagamento (25%)
        cap_pagamento = min(1.0, metrics.get('capacidade_pagamento', 0) / 2.0)
        score += cap_pagamento * 0.25
        
        # Componente de rating (20%)
        rating = data.get('rating', 'NR')
        rating_score = self.rating_weights.get(rating.upper(), 0.5)
        score += rating_score * 0.20
        
        # Componente de setor (10%)
        setor = data.get('setor', 'outros').lower()
        setor_multiplier = self.sector_risk_multipliers.get(setor, 1.2)
        setor_score = max(0, 1.0 - (setor_multiplier - 0.8) / 0.6)  # Normalizar
        score += setor_score * 0.10
        
        # Componente de liquidez (5%)
        liquidez_score = min(1.0, metrics.get('liquidez_estimada', 0) / 100000)  # Normalizar
        score += liquidez_score * 0.05
        
        return min(1.0, max(0.0, score))  # Garantir que está entre 0 e 1
    
    def _determine_risk_level(self, credit_score: float) -> RiskLevel:
        """Determina nível de risco baseado no score"""
        if credit_score >= 0.8:
            return RiskLevel.MUITO_BAIXO
        elif credit_score >= 0.65:
            return RiskLevel.BAIXO
        elif credit_score >= 0.5:
            return RiskLevel.MEDIO
        elif credit_score >= 0.3:
            return RiskLevel.ALTO
        else:
            return RiskLevel.MUITO_ALTO
    
    def _make_credit_decision(self, score: float, risk_level: RiskLevel, metrics: Dict[str, float]) -> CreditDecision:
        """Toma decisão de crédito baseada em regras de negócio"""
        endividamento = metrics.get('indice_endividamento', float('inf'))
        
        if risk_level == RiskLevel.MUITO_BAIXO and endividamento < 0.4:
            return CreditDecision.APROVAR
        elif risk_level == RiskLevel.BAIXO and endividamento < 0.6:
            return CreditDecision.APROVAR
        elif risk_level == RiskLevel.MEDIO and endividamento < 0.8:
            return CreditDecision.APROVAR_COM_RESTRICOES
        elif risk_level == RiskLevel.ALTO:
            return CreditDecision.REVISAR_MANUALMENTE
        else:
            return CreditDecision.NEGAR
    
    def _generate_justification(self, data: pd.Series, metrics: Dict[str, float], 
                              score: float, risk_level: RiskLevel) -> str:
        """Gera justificativa detalhada da análise"""
        empresa = data.get('empresa', 'Empresa')
        receita = data.get('receita', 0)
        divida = data.get('divida', 0)
        rating = data.get('rating', 'NR')
        setor = data.get('setor', 'N/A')
        
        justification_parts = [
            f"Análise de crédito para {empresa}:",
            f"• Score de crédito: {score:.2f} (Risco: {risk_level.value.replace('_', ' ').title()})",
            f"• Receita: R$ {receita:,.2f}",
            f"• Dívida: R$ {divida:,.2f}",
            f"• Índice de endividamento: {metrics.get('indice_endividamento', 0):.2f}",
            f"• Rating: {rating}",
            f"• Setor: {setor}"
        ]
        
        # Adicionar observações específicas
        endividamento = metrics.get('indice_endividamento', 0)
        if endividamento > 1.0:
            justification_parts.append("⚠️ Alto nível de endividamento detectado")
        elif endividamento < 0.3:
            justification_parts.append("✅ Baixo nível de endividamento")
        
        capacidade = metrics.get('capacidade_pagamento', 0)
        if capacidade > 2.0:
            justification_parts.append("✅ Excelente capacidade de pagamento")
        elif capacidade < 1.0:
            justification_parts.append("⚠️ Capacidade de pagamento limitada")
        
        return "\n".join(justification_parts)
    
    def _generate_recommendations(self, data: pd.Series, metrics: Dict[str, float], 
                                risk_level: RiskLevel) -> List[str]:
        """Gera recomendações baseadas na análise"""
        recommendations = []
        
        endividamento = metrics.get('indice_endividamento', 0)
        capacidade = metrics.get('capacidade_pagamento', 0)
        
        if risk_level in [RiskLevel.MUITO_ALTO, RiskLevel.ALTO]:
            recommendations.append("Solicitar garantias adicionais")
            recommendations.append("Reduzir limite de crédito")
            recommendations.append("Monitoramento mensal obrigatório")
        
        if endividamento > 0.8:
            recommendations.append("Avaliar plano de reestruturação da dívida")
            recommendations.append("Solicitar demonstrações financeiras atualizadas")
        
        if capacidade < 1.2:
            recommendations.append("Considerar prazo de pagamento estendido")
            recommendations.append("Avaliar fluxo de caixa projetado")
        
        prazo = data.get('prazo_pagamento', 30)
        if prazo > 60:
            recommendations.append("Negociar redução do prazo de pagamento")
        
        rating = data.get('rating', 'NR')
        if rating in ['NR', 'C', 'CC', 'CCC']:
            recommendations.append("Solicitar rating atualizado de agência especializada")
        
        if not recommendations:
            recommendations.append("Perfil adequado para crédito padrão")
        
        return recommendations
    
    def _calculate_confidence(self, data: pd.Series, metrics: Dict[str, float]) -> float:
        """Calcula nível de confiança na análise"""
        confidence = 1.0
        
        # Reduzir confiança se dados estão ausentes
        required_fields = ['empresa', 'receita', 'divida']
        missing_fields = sum(1 for field in required_fields if pd.isna(data.get(field)))
        confidence -= missing_fields * 0.2
        
        # Reduzir confiança se rating não disponível
        if data.get('rating', 'NR') == 'NR':
            confidence -= 0.1
        
        # Reduzir confiança se setor não especificado
        if data.get('setor', 'outros').lower() == 'outros':
            confidence -= 0.05
        
        # Reduzir confiança para valores extremos
        endividamento = metrics.get('indice_endividamento', 0)
        if endividamento > 5.0 or endividamento < 0:
            confidence -= 0.15
        
        return max(0.0, min(1.0, confidence))
    
    def get_portfolio_summary(self, analyses: List[CreditAnalysis]) -> Dict[str, Any]:
        """Gera resumo do portfólio analisado"""
        if not analyses:
            return {}
        
        total = len(analyses)
        decisions = {}
        risk_levels = {}
        
        for analysis in analyses:
            # Contar decisões
            decision = analysis.decisao.value
            decisions[decision] = decisions.get(decision, 0) + 1
            
            # Contar níveis de risco
            risk = analysis.nivel_risco.value
            risk_levels[risk] = risk_levels.get(risk, 0) + 1
        
        # Calcular estatísticas
        scores = [a.score_credito for a in analyses]
        confidences = [a.confianca for a in analyses]
        
        return {
            'total_empresas': total,
            'distribuicao_decisoes': {k: f"{(v/total)*100:.1f}%" for k, v in decisions.items()},
            'distribuicao_riscos': {k: f"{(v/total)*100:.1f}%" for k, v in risk_levels.items()},
            'score_medio': np.mean(scores),
            'confianca_media': np.mean(confidences),
            'aprovacao_total': f"{((decisions.get('aprovar', 0) + decisions.get('aprovar_com_restricoes', 0))/total)*100:.1f}%"
        }