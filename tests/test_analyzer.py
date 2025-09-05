import pytest
import pandas as pd
from unittest.mock import patch, MagicMock

from app.services.analyzer import (
    CreditAnalyzer, RiskLevel, CreditDecision, CreditAnalysis
)


class TestCreditAnalyzer:
    """Testes para a classe CreditAnalyzer"""
    
    def setup_method(self):
        """Setup executado antes de cada teste"""
        self.analyzer = CreditAnalyzer()
    
    def create_sample_company_data(self, **kwargs):
        """Cria dados de exemplo para uma empresa"""
        default_data = {
            'empresa': 'Empresa Teste',
            'receita': 1000000,
            'divida': 500000,
            'setor': 'Tecnologia',
            'rating': 'A',
            'prazo_pagamento': 30
        }
        default_data.update(kwargs)
        return pd.Series(default_data)
    
    def test_calculate_financial_metrics_basic(self):
        """Testa cálculo de métricas financeiras básicas"""
        company_data = self.create_sample_company_data()
        
        metrics = self.analyzer.calculate_financial_metrics(company_data)
        
        assert 'indice_endividamento' in metrics
        assert 'capacidade_pagamento' in metrics
        assert 'margem_seguranca' in metrics
        assert 'score_setor' in metrics
        assert 'score_rating' in metrics
        
        # Verificar cálculos específicos
        assert metrics['indice_endividamento'] == 0.5  # 500000 / 1000000
        assert metrics['capacidade_pagamento'] == 2.0  # 1000000 / 500000
    
    def test_calculate_financial_metrics_zero_division(self):
        """Testa cálculo de métricas com divisão por zero"""
        # Teste com receita zero
        company_data = self.create_sample_company_data(receita=0)
        metrics = self.analyzer.calculate_financial_metrics(company_data)
        assert metrics['indice_endividamento'] == 1.0  # Valor padrão
        
        # Teste com dívida zero
        company_data = self.create_sample_company_data(divida=0)
        metrics = self.analyzer.calculate_financial_metrics(company_data)
        assert metrics['capacidade_pagamento'] == 10.0  # Valor padrão
    
    def test_calculate_credit_score_high_quality(self):
        """Testa cálculo de score para empresa de alta qualidade"""
        company_data = self.create_sample_company_data(
            receita=2000000,
            divida=200000,  # Baixo endividamento
            rating='AAA'
        )
        
        score = self.analyzer.calculate_credit_score(company_data)
        
        assert isinstance(score, float)
        assert score > 70  # Score alto esperado
    
    def test_calculate_credit_score_low_quality(self):
        """Testa cálculo de score para empresa de baixa qualidade"""
        company_data = self.create_sample_company_data(
            receita=500000,
            divida=800000,  # Alto endividamento
            rating='CCC'
        )
        
        score = self.analyzer.calculate_credit_score(company_data)
        
        assert isinstance(score, float)
        assert score < 50  # Score baixo esperado
    
    def test_assess_risk_level_low(self):
        """Testa avaliação de risco baixo"""
        risk_level = self.analyzer.assess_risk_level(85)
        assert risk_level == RiskLevel.BAIXO
    
    def test_assess_risk_level_medium(self):
        """Testa avaliação de risco médio"""
        risk_level = self.analyzer.assess_risk_level(65)
        assert risk_level == RiskLevel.MEDIO
    
    def test_assess_risk_level_high(self):
        """Testa avaliação de risco alto"""
        risk_level = self.analyzer.assess_risk_level(35)
        assert risk_level == RiskLevel.ALTO
    
    def test_make_credit_decision_approved(self):
        """Testa decisão de crédito aprovado"""
        decision = self.analyzer.make_credit_decision(80, RiskLevel.BAIXO)
        assert decision == CreditDecision.APROVADO
    
    def test_make_credit_decision_rejected(self):
        """Testa decisão de crédito rejeitado"""
        decision = self.analyzer.make_credit_decision(30, RiskLevel.ALTO)
        assert decision == CreditDecision.REJEITADO
    
    def test_make_credit_decision_review(self):
        """Testa decisão de revisão necessária"""
        decision = self.analyzer.make_credit_decision(55, RiskLevel.MEDIO)
        assert decision == CreditDecision.REVISAO_NECESSARIA
    
    def test_generate_justification_approved(self):
        """Testa geração de justificativa para aprovação"""
        company_data = self.create_sample_company_data()
        metrics = self.analyzer.calculate_financial_metrics(company_data)
        
        justification = self.analyzer.generate_justification(
            company_data, CreditDecision.APROVADO, 80, RiskLevel.BAIXO, metrics
        )
        
        assert isinstance(justification, str)
        assert len(justification) > 0
        assert 'aprovado' in justification.lower() or 'aprovação' in justification.lower()
    
    def test_generate_justification_rejected(self):
        """Testa geração de justificativa para rejeição"""
        company_data = self.create_sample_company_data()
        metrics = self.analyzer.calculate_financial_metrics(company_data)
        
        justification = self.analyzer.generate_justification(
            company_data, CreditDecision.REJEITADO, 30, RiskLevel.ALTO, metrics
        )
        
        assert isinstance(justification, str)
        assert len(justification) > 0
        assert 'rejeitado' in justification.lower() or 'rejeição' in justification.lower()
    
    def test_generate_recommendations_approved(self):
        """Testa geração de recomendações para crédito aprovado"""
        recommendations = self.analyzer.generate_recommendations(
            CreditDecision.APROVADO, RiskLevel.BAIXO, {'indice_endividamento': 0.3}
        )
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        assert all(isinstance(rec, str) for rec in recommendations)
    
    def test_generate_recommendations_rejected(self):
        """Testa geração de recomendações para crédito rejeitado"""
        recommendations = self.analyzer.generate_recommendations(
            CreditDecision.REJEITADO, RiskLevel.ALTO, {'indice_endividamento': 0.9}
        )
        
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        assert all(isinstance(rec, str) for rec in recommendations)
    
    def test_calculate_confidence_high_score(self):
        """Testa cálculo de confiança para score alto"""
        confidence = self.analyzer.calculate_confidence(85, RiskLevel.BAIXO)
        assert isinstance(confidence, float)
        assert 0 <= confidence <= 100
        assert confidence > 80  # Alta confiança esperada
    
    def test_calculate_confidence_low_score(self):
        """Testa cálculo de confiança para score baixo"""
        confidence = self.analyzer.calculate_confidence(25, RiskLevel.ALTO)
        assert isinstance(confidence, float)
        assert 0 <= confidence <= 100
        assert confidence > 70  # Ainda alta confiança para decisão clara
    
    def test_calculate_confidence_medium_score(self):
        """Testa cálculo de confiança para score médio"""
        confidence = self.analyzer.calculate_confidence(55, RiskLevel.MEDIO)
        assert isinstance(confidence, float)
        assert 0 <= confidence <= 100
        assert confidence < 80  # Menor confiança para casos limítrofes
    
    @patch('app.services.analyzer.LLMIntegrationService')
    def test_analyze_company_complete_workflow(self, mock_llm_service):
        """Testa o fluxo completo de análise de empresa"""
        # Mock do serviço LLM
        mock_llm_instance = MagicMock()
        mock_llm_service.return_value = mock_llm_instance
        mock_llm_instance.enhance_credit_analysis.return_value = (
            "Justificativa melhorada",
            ["Recomendação melhorada"],
            {"model_used": "mock", "tokens_used": 100}
        )
        
        company_data = self.create_sample_company_data()
        
        analysis = self.analyzer.analyze_company(company_data)
        
        # Verificar estrutura do resultado
        assert isinstance(analysis, CreditAnalysis)
        assert analysis.empresa == 'Empresa Teste'
        assert isinstance(analysis.score_credito, float)
        assert isinstance(analysis.nivel_risco, RiskLevel)
        assert isinstance(analysis.decisao, CreditDecision)
        assert isinstance(analysis.justificativa, str)
        assert isinstance(analysis.recomendacoes, list)
        assert isinstance(analysis.confianca, float)
        assert isinstance(analysis.metricas_financeiras, dict)
        
        # Verificar valores dentro dos limites esperados
        assert 0 <= analysis.score_credito <= 100
        assert 0 <= analysis.confianca <= 100
        assert len(analysis.justificativa) > 0
        assert len(analysis.recomendacoes) > 0
    
    def test_batch_analyze_companies(self):
        """Testa análise em lote de empresas"""
        companies_data = pd.DataFrame([
            self.create_sample_company_data(empresa='Empresa A').to_dict(),
            self.create_sample_company_data(empresa='Empresa B', receita=2000000).to_dict(),
            self.create_sample_company_data(empresa='Empresa C', divida=800000).to_dict()
        ])
        
        results = self.analyzer.batch_analyze(companies_data)
        
        assert isinstance(results, list)
        assert len(results) == 3
        assert all(isinstance(analysis, CreditAnalysis) for analysis in results)
        assert results[0].empresa == 'Empresa A'
        assert results[1].empresa == 'Empresa B'
        assert results[2].empresa == 'Empresa C'
    
    def test_batch_analyze_empty_dataframe(self):
        """Testa análise em lote com DataFrame vazio"""
        empty_df = pd.DataFrame()
        
        results = self.analyzer.batch_analyze(empty_df)
        
        assert isinstance(results, list)
        assert len(results) == 0
    
    def test_sector_score_mapping(self):
        """Testa mapeamento de scores por setor"""
        # Testar setores conhecidos
        tech_data = self.create_sample_company_data(setor='Tecnologia')
        tech_metrics = self.analyzer.calculate_financial_metrics(tech_data)
        assert tech_metrics['score_setor'] == 1.2
        
        retail_data = self.create_sample_company_data(setor='Varejo')
        retail_metrics = self.analyzer.calculate_financial_metrics(retail_data)
        assert retail_metrics['score_setor'] == 0.9
        
        # Testar setor desconhecido
        unknown_data = self.create_sample_company_data(setor='Setor Desconhecido')
        unknown_metrics = self.analyzer.calculate_financial_metrics(unknown_data)
        assert unknown_metrics['score_setor'] == 1.0
    
    def test_rating_score_mapping(self):
        """Testa mapeamento de scores por rating"""
        # Testar ratings conhecidos
        aaa_data = self.create_sample_company_data(rating='AAA')
        aaa_metrics = self.analyzer.calculate_financial_metrics(aaa_data)
        assert aaa_metrics['score_rating'] == 1.5
        
        ccc_data = self.create_sample_company_data(rating='CCC')
        ccc_metrics = self.analyzer.calculate_financial_metrics(ccc_data)
        assert ccc_metrics['score_rating'] == 0.3
        
        # Testar rating desconhecido
        unknown_data = self.create_sample_company_data(rating='UNKNOWN')
        unknown_metrics = self.analyzer.calculate_financial_metrics(unknown_data)
        assert unknown_metrics['score_rating'] == 1.0


if __name__ == "__main__":
    pytest.main([__file__])