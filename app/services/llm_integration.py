import os
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import json
from abc import ABC, abstractmethod

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class LLMResponse:
    content: str
    confidence: float
    tokens_used: int
    model_used: str
    success: bool
    error_message: Optional[str] = None

class LLMProvider(ABC):
    
    @abstractmethod
    def generate_justification(self, analysis_data: Dict[str, Any], 
                             decision: str, metrics: Dict[str, float]) -> LLMResponse:
        pass
    
    @abstractmethod
    def generate_recommendations(self, analysis_data: Dict[str, Any], 
                               current_score: float) -> LLMResponse:
        pass
    
    @abstractmethod
    def analyze_risk_factors(self, company_data: Dict[str, Any]) -> LLMResponse:
        pass
    
    @abstractmethod
    def analyze_pdf_content(self, text: str, filename: str) -> LLMResponse:
        pass

class MockLLMProvider(LLMProvider):
    
    def __init__(self):
        self.model_name = "mock-llm-v1"
        logger.info("Inicializando Mock LLM Provider")
    
    def generate_justification(self, analysis_data: Dict[str, Any], 
                             decision: str, metrics: Dict[str, float]) -> LLMResponse:
        """Gera justificativa mock baseada em regras"""
        try:
            empresa = analysis_data.get('empresa', 'Empresa não identificada')
            score = analysis_data.get('score_credito', 0)
            receita = analysis_data.get('receita', 0)
            divida = analysis_data.get('divida', 0)
            
            # Gerar justificativa baseada em regras
            justification_parts = []
            
            if decision == "APROVAR":
                justification_parts.append(f"A empresa {empresa} apresenta um perfil de crédito favorável.")
                if score >= 80:
                    justification_parts.append("Score de crédito excelente indica baixo risco de inadimplência.")
                elif score >= 70:
                    justification_parts.append("Score de crédito bom demonstra capacidade de pagamento adequada.")
                
                if metrics.get('indice_endividamento', 0) < 0.3:
                    justification_parts.append("Índice de endividamento baixo indica saúde financeira sólida.")
                
                if receita > divida * 2:
                    justification_parts.append("Receita significativamente superior à dívida total.")
            
            elif decision == "APROVAR_COM_RESTRICOES":
                justification_parts.append(f"A empresa {empresa} apresenta perfil de risco moderado.")
                justification_parts.append("Recomenda-se aprovação com condições especiais e monitoramento.")
                
                if metrics.get('indice_endividamento', 0) > 0.5:
                    justification_parts.append("Índice de endividamento elevado requer atenção especial.")
            
            elif decision == "NEGAR":
                justification_parts.append(f"A análise da empresa {empresa} indica alto risco de crédito.")
                
                if score < 50:
                    justification_parts.append("Score de crédito baixo sugere histórico de inadimplência ou dificuldades financeiras.")
                
                if metrics.get('indice_endividamento', 0) > 0.7:
                    justification_parts.append("Índice de endividamento crítico compromete a capacidade de pagamento.")
                
                if receita < divida:
                    justification_parts.append("Receita insuficiente para cobrir as obrigações existentes.")
            
            elif decision == "REVISAR_MANUALMENTE":
                justification_parts.append(f"A empresa {empresa} apresenta características que requerem análise manual detalhada.")
                justification_parts.append("Fatores contraditórios ou dados insuficientes impedem decisão automatizada.")
            
            # Adicionar contexto do setor se disponível
            setor = analysis_data.get('setor', '')
            if setor:
                setor_risks = {
                    'tecnologia': 'Setor de alta volatilidade mas com potencial de crescimento.',
                    'varejo': 'Setor sensível a ciclos econômicos e sazonalidade.',
                    'industrial': 'Setor com demandas de capital intensivo.',
                    'servicos': 'Setor com menor necessidade de capital fixo.',
                    'financeiro': 'Setor altamente regulamentado com riscos específicos.'
                }
                
                sector_context = setor_risks.get(setor.lower(), f'Setor {setor} com características específicas de risco.')
                justification_parts.append(sector_context)
            
            justification = " ".join(justification_parts)
            
            return LLMResponse(
                content=justification,
                confidence=0.85,
                tokens_used=len(justification.split()),
                model_used=self.model_name,
                success=True
            )
        
        except Exception as e:
            logger.error(f"Erro ao gerar justificativa mock: {str(e)}")
            return LLMResponse(
                content="Erro na geração de justificativa.",
                confidence=0.0,
                tokens_used=0,
                model_used=self.model_name,
                success=False,
                error_message=str(e)
            )
    
    def generate_recommendations(self, analysis_data: Dict[str, Any], 
                               current_score: float) -> LLMResponse:
        """Gera recomendações mock para melhoria"""
        try:
            recommendations = []
            metrics = analysis_data.get('metricas_financeiras', {})
            
            # Recomendações baseadas no score atual
            if current_score < 50:
                recommendations.extend([
                    "Reestruturação urgente da dívida para reduzir o endividamento",
                    "Implementação de plano de recuperação financeira",
                    "Busca por aporte de capital ou investidores"
                ])
            elif current_score < 70:
                recommendations.extend([
                    "Otimização do fluxo de caixa e redução de custos operacionais",
                    "Negociação de prazos mais favoráveis com fornecedores",
                    "Diversificação de fontes de receita"
                ])
            else:
                recommendations.extend([
                    "Manutenção da disciplina financeira atual",
                    "Consideração de oportunidades de crescimento sustentável",
                    "Fortalecimento das reservas de caixa"
                ])
            
            # Recomendações específicas baseadas em métricas
            if metrics.get('indice_endividamento', 0) > 0.6:
                recommendations.append("Priorizar redução do endividamento através de quitação antecipada")
            
            if metrics.get('capacidade_pagamento', 0) < 1.2:
                recommendations.append("Melhorar capacidade de pagamento através do aumento de receitas")
            
            # Recomendações por setor
            setor = analysis_data.get('setor', '').lower()
            sector_recommendations = {
                'tecnologia': "Investir em inovação e proteção de propriedade intelectual",
                'varejo': "Implementar estratégias de fidelização de clientes",
                'industrial': "Otimizar processos produtivos e eficiência energética",
                'servicos': "Focar na qualidade do atendimento e retenção de clientes"
            }
            
            if setor in sector_recommendations:
                recommendations.append(sector_recommendations[setor])
            
            recommendations_text = "\n• ".join(["Recomendações para melhoria:"] + recommendations)
            
            return LLMResponse(
                content=recommendations_text,
                confidence=0.80,
                tokens_used=len(recommendations_text.split()),
                model_used=self.model_name,
                success=True
            )
        
        except Exception as e:
            logger.error(f"Erro ao gerar recomendações mock: {str(e)}")
            return LLMResponse(
                content="Erro na geração de recomendações.",
                confidence=0.0,
                tokens_used=0,
                model_used=self.model_name,
                success=False,
                error_message=str(e)
            )
    
    def analyze_risk_factors(self, company_data: Dict[str, Any]) -> LLMResponse:
        """Analisa fatores de risco específicos"""
        try:
            risk_factors = []
            
            # Análise de fatores financeiros
            receita = company_data.get('receita', 0)
            divida = company_data.get('divida', 0)
            prazo_pagamento = company_data.get('prazo_pagamento', 30)
            
            if divida > receita:
                risk_factors.append("ALTO RISCO: Dívida superior à receita anual")
            
            if prazo_pagamento > 60:
                risk_factors.append("RISCO MODERADO: Prazo de pagamento elevado pode indicar dificuldades de fluxo de caixa")
            
            # Análise por setor
            setor = company_data.get('setor', '').lower()
            sector_risks = {
                'tecnologia': "Risco de obsolescência tecnológica e alta competitividade",
                'varejo': "Sensibilidade a mudanças econômicas e comportamento do consumidor",
                'industrial': "Dependência de commodities e ciclos econômicos",
                'financeiro': "Exposição a riscos regulatórios e de mercado"
            }
            
            if setor in sector_risks:
                risk_factors.append(f"RISCO SETORIAL: {sector_risks[setor]}")
            
            # Análise de rating
            rating = company_data.get('rating', '').upper()
            if rating in ['C', 'D']:
                risk_factors.append("ALTO RISCO: Rating de crédito baixo")
            elif rating in ['B', 'BB']:
                risk_factors.append("RISCO MODERADO: Rating de crédito médio")
            
            # Análise de notícias (simulada)
            noticias = company_data.get('noticias', '')
            if noticias and any(word in noticias.lower() for word in ['crise', 'falência', 'dívida', 'problema']):
                risk_factors.append("RISCO REPUTACIONAL: Notícias negativas identificadas")
            
            if not risk_factors:
                risk_factors.append("Perfil de risco dentro dos parâmetros aceitáveis")
            
            risk_analysis = "\n• ".join(["Fatores de risco identificados:"] + risk_factors)
            
            return LLMResponse(
                content=risk_analysis,
                confidence=0.75,
                tokens_used=len(risk_analysis.split()),
                model_used=self.model_name,
                success=True
            )
        
        except Exception as e:
            logger.error(f"Erro ao analisar fatores de risco: {str(e)}")
            return LLMResponse(
                content="Erro na análise de fatores de risco.",
                confidence=0.0,
                tokens_used=0,
                model_used=self.model_name,
                success=False,
                error_message=str(e)
            )
    
    def analyze_pdf_content(self, text: str, filename: str) -> LLMResponse:
        """Analisa conteúdo extraído de PDF para análise de crédito"""
        try:
            # Análise simulada do conteúdo do PDF
            analysis_points = []
            
            # Verificar se contém informações financeiras
            financial_keywords = ['receita', 'faturamento', 'lucro', 'prejuízo', 'dívida', 'balanço']
            financial_found = [kw for kw in financial_keywords if kw.lower() in text.lower()]
            
            if financial_found:
                analysis_points.append(f"✅ INFORMAÇÕES FINANCEIRAS IDENTIFICADAS: {', '.join(financial_found)}")
            else:
                analysis_points.append("⚠️ POUCAS INFORMAÇÕES FINANCEIRAS: Documento pode não conter dados suficientes para análise")
            
            # Verificar setor de atuação
            sector_keywords = {
                'Tecnologia': ['software', 'tecnologia', 'sistema', 'desenvolvimento', 'digital'],
                'Varejo': ['varejo', 'loja', 'vendas', 'cliente', 'comércio'],
                'Indústria': ['indústria', 'manufatura', 'produção', 'fábrica'],
                'Serviços': ['serviços', 'consultoria', 'atendimento'],
                'Agronegócio': ['agro', 'agricultura', 'rural', 'fazenda']
            }
            
            identified_sectors = []
            for sector, keywords in sector_keywords.items():
                if any(kw.lower() in text.lower() for kw in keywords):
                    identified_sectors.append(sector)
            
            if identified_sectors:
                analysis_points.append(f"🏢 SETOR IDENTIFICADO: {', '.join(identified_sectors)}")
            
            # Verificar indicadores de risco
            risk_keywords = ['crise', 'dificuldade', 'problema', 'atraso', 'inadimplência']
            risk_found = [kw for kw in risk_keywords if kw.lower() in text.lower()]
            
            if risk_found:
                analysis_points.append(f"🚨 INDICADORES DE RISCO: {', '.join(risk_found)}")
            
            # Verificar indicadores positivos
            positive_keywords = ['crescimento', 'expansão', 'lucro', 'sucesso', 'inovação']
            positive_found = [kw for kw in positive_keywords if kw.lower() in text.lower()]
            
            if positive_found:
                analysis_points.append(f"📈 INDICADORES POSITIVOS: {', '.join(positive_found)}")
            
            # Análise da qualidade do documento
            text_length = len(text)
            if text_length < 100:
                analysis_points.append("⚠️ DOCUMENTO MUITO CURTO: Pode não conter informações suficientes")
            elif text_length > 5000:
                analysis_points.append("📄 DOCUMENTO EXTENSO: Contém informações detalhadas")
            
            # Recomendações
            recommendations = []
            if not financial_found:
                recommendations.append("Solicitar demonstrativos financeiros adicionais")
            if not identified_sectors:
                recommendations.append("Clarificar setor de atuação da empresa")
            if risk_found:
                recommendations.append("Investigar mais detalhadamente os riscos identificados")
            
            # Montar resposta final
            financial_status = 'Sim' if financial_found else 'Limitadas'
            sector_status = 'Sim' if identified_sectors else 'Não'
            risk_status = 'Sim' if risk_found else 'Não'
            
            recommendations_text = '\n• '.join([''] + recommendations) if recommendations else '\n• Documento adequado para análise inicial'
            analysis_points_text = '\n'.join(analysis_points)
            
            analysis_content = f"""📋 ANÁLISE DO DOCUMENTO PDF: {filename}

{analysis_points_text}

💡 RECOMENDAÇÕES:{recommendations_text}

📊 RESUMO:
• Tamanho do texto: {text_length} caracteres
• Informações financeiras: {financial_status}
• Setor identificado: {sector_status}
• Indicadores de risco: {risk_status}"""
            
            # Calcular confiança baseada na qualidade das informações
            confidence = 0.5  # Base
            if financial_found:
                confidence += 0.2
            if identified_sectors:
                confidence += 0.1
            if text_length > 500:
                confidence += 0.1
            if not risk_found:
                confidence += 0.1
            
            confidence = min(confidence, 0.9)  # Máximo 90%
            
            return LLMResponse(
                content=analysis_content,
                confidence=confidence,
                tokens_used=len(analysis_content.split()),
                model_used=self.model_name,
                success=True
            )
            
        except Exception as e:
            logger.error(f"Erro ao analisar conteúdo do PDF: {str(e)}")
            return LLMResponse(
                content="Erro na análise do conteúdo do PDF.",
                confidence=0.0,
                tokens_used=0,
                model_used=self.model_name,
                success=False,
                error_message=str(e)
            )

class OpenAIProvider(LLMProvider):
    """Provedor OpenAI (implementação futura)"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.model_name = "gpt-3.5-turbo"
        
        if not self.api_key:
            logger.warning("OpenAI API key não encontrada. Usando modo mock.")
            self._use_mock = True
        else:
            self._use_mock = False
            logger.info("OpenAI Provider inicializado")
    
    def generate_justification(self, analysis_data: Dict[str, Any], 
                             decision: str, metrics: Dict[str, float]) -> LLMResponse:
        if self._use_mock:
            mock_provider = MockLLMProvider()
            return mock_provider.generate_justification(analysis_data, decision, metrics)
        
        # TODO: Implementar integração real com OpenAI
        # Exemplo de prompt que seria usado:
        prompt = f"""
        Você é um especialista em análise de crédito. Baseado nos dados abaixo, 
        gere uma justificativa profissional para a decisão de crédito.
        
        Dados da empresa: {json.dumps(analysis_data, indent=2)}
        Decisão: {decision}
        Métricas financeiras: {json.dumps(metrics, indent=2)}
        
        Forneça uma justificativa clara, objetiva e profissional.
        """
        
        # Por enquanto, retorna mock
        mock_provider = MockLLMProvider()
        return mock_provider.generate_justification(analysis_data, decision, metrics)
    
    def generate_recommendations(self, analysis_data: Dict[str, Any], 
                               current_score: float) -> LLMResponse:
        if self._use_mock:
            mock_provider = MockLLMProvider()
            return mock_provider.generate_recommendations(analysis_data, current_score)
        
        # TODO: Implementar integração real com OpenAI
        mock_provider = MockLLMProvider()
        return mock_provider.generate_recommendations(analysis_data, current_score)
    
    def analyze_risk_factors(self, company_data: Dict[str, Any]) -> LLMResponse:
        if self._use_mock:
            mock_provider = MockLLMProvider()
            return mock_provider.analyze_risk_factors(company_data)
        
        # TODO: Implementar integração real com OpenAI
        mock_provider = MockLLMProvider()
        return mock_provider.analyze_risk_factors(company_data)

class HuggingFaceProvider(LLMProvider):
    """Provedor Hugging Face (implementação futura)"""
    
    def __init__(self, model_name: str = "microsoft/DialoGPT-medium"):
        self.model_name = model_name
        logger.info(f"HuggingFace Provider inicializado com modelo {model_name}")
        
        # Por enquanto, usar mock
        self._use_mock = True
    
    def generate_justification(self, analysis_data: Dict[str, Any], 
                             decision: str, metrics: Dict[str, float]) -> LLMResponse:
        # TODO: Implementar integração real com Hugging Face
        mock_provider = MockLLMProvider()
        return mock_provider.generate_justification(analysis_data, decision, metrics)
    
    def generate_recommendations(self, analysis_data: Dict[str, Any], 
                               current_score: float) -> LLMResponse:
        # TODO: Implementar integração real com Hugging Face
        mock_provider = MockLLMProvider()
        return mock_provider.generate_recommendations(analysis_data, current_score)
    
    def analyze_risk_factors(self, company_data: Dict[str, Any]) -> LLMResponse:
        # TODO: Implementar integração real com Hugging Face
        mock_provider = MockLLMProvider()
        return mock_provider.analyze_risk_factors(company_data)

class LLMIntegrationService:
    """Serviço principal de integração com LLM"""
    
    def __init__(self, provider_type: str = "mock", **kwargs):
        self.provider = self._create_provider(provider_type, **kwargs)
        logger.info(f"LLM Integration Service inicializado com provider: {provider_type}")
    
    def _create_provider(self, provider_type: str, **kwargs) -> LLMProvider:
        """Factory method para criar provedores"""
        if provider_type.lower() == "openai":
            return OpenAIProvider(**kwargs)
        elif provider_type.lower() == "huggingface":
            return HuggingFaceProvider(**kwargs)
        elif provider_type.lower() == "mock":
            return MockLLMProvider()
        else:
            logger.warning(f"Provedor desconhecido: {provider_type}. Usando mock.")
            return MockLLMProvider()
    
    def enhance_analysis_with_llm(self, analysis_data: Dict[str, Any], 
                                 decision: str, metrics: Dict[str, float]) -> Dict[str, Any]:
        """Enriquece análise com insights do LLM"""
        try:
            # Gerar justificativa inteligente
            justification_response = self.provider.generate_justification(
                analysis_data, decision, metrics
            )
            
            # Gerar recomendações
            recommendations_response = self.provider.generate_recommendations(
                analysis_data, analysis_data.get('score_credito', 0)
            )
            
            # Analisar fatores de risco
            risk_analysis_response = self.provider.analyze_risk_factors(analysis_data)
            
            return {
                "llm_justification": {
                    "content": justification_response.content,
                    "confidence": justification_response.confidence,
                    "success": justification_response.success
                },
                "llm_recommendations": {
                    "content": recommendations_response.content,
                    "confidence": recommendations_response.confidence,
                    "success": recommendations_response.success
                },
                "llm_risk_analysis": {
                    "content": risk_analysis_response.content,
                    "confidence": risk_analysis_response.confidence,
                    "success": risk_analysis_response.success
                },
                "total_tokens_used": (
                    justification_response.tokens_used + 
                    recommendations_response.tokens_used + 
                    risk_analysis_response.tokens_used
                ),
                "model_used": justification_response.model_used
            }
        
        except Exception as e:
            logger.error(f"Erro ao enriquecer análise com LLM: {str(e)}")
            return {
                "llm_justification": {"content": "Erro na geração de justificativa", "confidence": 0.0, "success": False},
                "llm_recommendations": {"content": "Erro na geração de recomendações", "confidence": 0.0, "success": False},
                "llm_risk_analysis": {"content": "Erro na análise de risco", "confidence": 0.0, "success": False},
                "total_tokens_used": 0,
                "model_used": "error",
                "error": str(e)
            }
    
    def generate_scenario_insights(self, scenario_results: List[Dict[str, Any]]) -> LLMResponse:
        """Gera insights sobre resultados de simulação"""
        try:
            # Preparar dados para análise
            scenario_summary = {
                "total_scenarios": len(scenario_results),
                "scenarios": [{
                    "name": result.get("scenario_name", "Unknown"),
                    "score_change": result.get("impact_summary", {}).get("score_change", 0),
                    "decision_changed": result.get("decision_changed", False)
                } for result in scenario_results]
            }
            
            # Gerar insights (usando mock por enquanto)
            insights = [
                "Análise dos cenários simulados:",
                f"• Total de {len(scenario_results)} cenários avaliados"
            ]
            
            positive_scenarios = [s for s in scenario_results if s.get("impact_summary", {}).get("score_change", 0) > 0]
            if positive_scenarios:
                insights.append(f"• {len(positive_scenarios)} cenários apresentaram melhoria no score")
            
            decision_changes = [s for s in scenario_results if s.get("decision_changed", False)]
            if decision_changes:
                insights.append(f"• {len(decision_changes)} cenários resultaram em mudança de decisão")
            
            insights_text = "\n".join(insights)
            
            return LLMResponse(
                content=insights_text,
                confidence=0.80,
                tokens_used=len(insights_text.split()),
                model_used=self.provider.model_name if hasattr(self.provider, 'model_name') else "unknown",
                success=True
            )
        
        except Exception as e:
            logger.error(f"Erro ao gerar insights de cenário: {str(e)}")
            return LLMResponse(
                content="Erro na geração de insights.",
                confidence=0.0,
                tokens_used=0,
                model_used="error",
                success=False,
                error_message=str(e)
            )

# Instância global do serviço
llm_service = LLMIntegrationService(provider_type="mock")

# Função de conveniência para uso direto
def enhance_credit_analysis(analysis_data: Dict[str, Any], decision: str, 
                          metrics: Dict[str, float]) -> Dict[str, Any]:
    """Função de conveniência para enriquecer análise de crédito"""
    return llm_service.enhance_analysis_with_llm(analysis_data, decision, metrics)