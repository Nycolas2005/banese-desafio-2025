import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Union
import logging
from dataclasses import dataclass, asdict
from copy import deepcopy
from .analyzer import CreditAnalyzer, CreditAnalysis, RiskLevel, CreditDecision

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ScenarioParameters:
    receita_adjustment: float = 0.0
    divida_adjustment: float = 0.0
    prazo_adjustment: int = 0
    rating_change: Optional[str] = None
    setor_change: Optional[str] = None
    
    def __post_init__(self):
        if not -1.0 <= self.receita_adjustment <= 1.0:
            raise ValueError("Ajuste de receita deve estar entre -100% e +100%")
        if not -1.0 <= self.divida_adjustment <= 1.0:
            raise ValueError("Ajuste de dívida deve estar entre -100% e +100%")
        if abs(self.prazo_adjustment) > 365:
            raise ValueError("Ajuste de prazo não pode exceder 365 dias")

@dataclass
class SimulationResult:
    scenario_name: str
    original_analysis: CreditAnalysis
    simulated_analysis: CreditAnalysis
    parameters_used: ScenarioParameters
    impact_summary: Dict[str, Any]
    decision_changed: bool
    risk_level_changed: bool

class CreditSimulator:
    
    def __init__(self):
        self.analyzer = CreditAnalyzer()
        self.predefined_scenarios = self._create_predefined_scenarios()
    
    def simulate_scenario(self, company_data: pd.Series, parameters: ScenarioParameters, 
                         scenario_name: str = "Cenário Personalizado") -> SimulationResult:
        """Simula um cenário específico para uma empresa"""
        logger.info(f"Simulando cenário '{scenario_name}' para empresa {company_data.get('empresa', 'N/A')}")
        
        # Análise original
        original_analysis = self.analyzer.analyze_company(company_data)
        
        # Aplicar ajustes aos dados
        modified_data = self._apply_scenario_parameters(company_data, parameters)
        
        # Análise com dados modificados
        simulated_analysis = self.analyzer.analyze_company(modified_data)
        
        # Calcular impactos
        impact_summary = self._calculate_impact_summary(original_analysis, simulated_analysis)
        
        # Verificar mudanças significativas
        decision_changed = original_analysis.decisao != simulated_analysis.decisao
        risk_level_changed = original_analysis.nivel_risco != simulated_analysis.nivel_risco
        
        return SimulationResult(
            scenario_name=scenario_name,
            original_analysis=original_analysis,
            simulated_analysis=simulated_analysis,
            parameters_used=parameters,
            impact_summary=impact_summary,
            decision_changed=decision_changed,
            risk_level_changed=risk_level_changed
        )
    
    def simulate_multiple_scenarios(self, company_data: pd.Series, 
                                  scenarios: Dict[str, ScenarioParameters]) -> List[SimulationResult]:
        """Simula múltiplos cenários para uma empresa"""
        results = []
        
        for scenario_name, parameters in scenarios.items():
            try:
                result = self.simulate_scenario(company_data, parameters, scenario_name)
                results.append(result)
            except Exception as e:
                logger.error(f"Erro ao simular cenário '{scenario_name}': {str(e)}")
                continue
        
        return results
    
    def simulate_predefined_scenarios(self, company_data: pd.Series) -> List[SimulationResult]:
        """Simula cenários pré-definidos comuns"""
        return self.simulate_multiple_scenarios(company_data, self.predefined_scenarios)
    
    def simulate_stress_test(self, company_data: pd.Series) -> Dict[str, SimulationResult]:
        """Executa teste de estresse com cenários adversos"""
        stress_scenarios = {
            "Crise Econômica": ScenarioParameters(
                receita_adjustment=-0.3,  # -30% receita
                divida_adjustment=0.2,    # +20% dívida
                prazo_adjustment=15       # +15 dias prazo
            ),
            "Recessão Severa": ScenarioParameters(
                receita_adjustment=-0.5,  # -50% receita
                divida_adjustment=0.4,    # +40% dívida
                prazo_adjustment=30       # +30 dias prazo
            ),
            "Cenário Catastrófico": ScenarioParameters(
                receita_adjustment=-0.7,  # -70% receita
                divida_adjustment=0.6,    # +60% dívida
                prazo_adjustment=60       # +60 dias prazo
            )
        }
        
        results = {}
        for name, params in stress_scenarios.items():
            try:
                result = self.simulate_scenario(company_data, params, name)
                results[name] = result
            except Exception as e:
                logger.error(f"Erro no teste de estresse '{name}': {str(e)}")
                continue
        
        return results
    
    def simulate_optimization_scenarios(self, company_data: pd.Series) -> List[SimulationResult]:
        """Simula cenários de otimização para melhorar o score"""
        optimization_scenarios = {
            "Redução de Dívida 20%": ScenarioParameters(divida_adjustment=-0.2),
            "Redução de Dívida 40%": ScenarioParameters(divida_adjustment=-0.4),
            "Aumento de Receita 15%": ScenarioParameters(receita_adjustment=0.15),
            "Aumento de Receita 30%": ScenarioParameters(receita_adjustment=0.3),
            "Redução Prazo Pagamento": ScenarioParameters(prazo_adjustment=-15),
            "Melhoria Combinada": ScenarioParameters(
                receita_adjustment=0.1,
                divida_adjustment=-0.15,
                prazo_adjustment=-10
            )
        }
        
        return self.simulate_multiple_scenarios(company_data, optimization_scenarios)
    
    def find_approval_threshold(self, company_data: pd.Series, 
                              parameter_type: str = "receita") -> Optional[Dict[str, Any]]:
        """Encontra o threshold mínimo para aprovação de crédito"""
        logger.info(f"Buscando threshold de aprovação para {parameter_type}")
        
        original_analysis = self.analyzer.analyze_company(company_data)
        
        # Se já está aprovado, retornar situação atual
        if original_analysis.decisao in [CreditDecision.APROVAR, CreditDecision.APROVAR_COM_RESTRICOES]:
            return {
                "already_approved": True,
                "current_decision": original_analysis.decisao.value,
                "current_score": original_analysis.score_credito
            }
        
        # Buscar threshold
        if parameter_type == "receita":
            return self._find_receita_threshold(company_data)
        elif parameter_type == "divida":
            return self._find_divida_threshold(company_data)
        else:
            raise ValueError(f"Tipo de parâmetro não suportado: {parameter_type}")
    
    def _apply_scenario_parameters(self, data: pd.Series, parameters: ScenarioParameters) -> pd.Series:
        """Aplica parâmetros de cenário aos dados da empresa"""
        modified_data = data.copy()
        
        # Ajustar receita
        if parameters.receita_adjustment != 0:
            current_receita = modified_data.get('receita', 0)
            new_receita = current_receita * (1 + parameters.receita_adjustment)
            modified_data['receita'] = max(0, new_receita)  # Não permitir receita negativa
        
        # Ajustar dívida
        if parameters.divida_adjustment != 0:
            current_divida = modified_data.get('divida', 0)
            new_divida = current_divida * (1 + parameters.divida_adjustment)
            modified_data['divida'] = max(0, new_divida)  # Não permitir dívida negativa
        
        # Ajustar prazo
        if parameters.prazo_adjustment != 0:
            current_prazo = modified_data.get('prazo_pagamento', 30)
            new_prazo = current_prazo + parameters.prazo_adjustment
            modified_data['prazo_pagamento'] = max(1, new_prazo)  # Mínimo 1 dia
        
        # Alterar rating
        if parameters.rating_change:
            modified_data['rating'] = parameters.rating_change
        
        # Alterar setor
        if parameters.setor_change:
            modified_data['setor'] = parameters.setor_change
        
        return modified_data
    
    def _calculate_impact_summary(self, original: CreditAnalysis, simulated: CreditAnalysis) -> Dict[str, Any]:
        """Calcula resumo dos impactos da simulação"""
        return {
            "score_change": simulated.score_credito - original.score_credito,
            "score_change_percent": ((simulated.score_credito - original.score_credito) / original.score_credito * 100) if original.score_credito > 0 else 0,
            "confidence_change": simulated.confianca - original.confianca,
            "decision_impact": {
                "from": original.decisao.value,
                "to": simulated.decisao.value,
                "improved": self._is_decision_improvement(original.decisao, simulated.decisao)
            },
            "risk_impact": {
                "from": original.nivel_risco.value,
                "to": simulated.nivel_risco.value,
                "improved": self._is_risk_improvement(original.nivel_risco, simulated.nivel_risco)
            },
            "key_metrics_changes": {
                metric: simulated.metricas_financeiras.get(metric, 0) - original.metricas_financeiras.get(metric, 0)
                for metric in ['indice_endividamento', 'capacidade_pagamento', 'saude_financeira']
            }
        }
    
    def _is_decision_improvement(self, original: CreditDecision, simulated: CreditDecision) -> bool:
        """Verifica se houve melhoria na decisão de crédito"""
        decision_hierarchy = {
            CreditDecision.NEGAR: 0,
            CreditDecision.REVISAR_MANUALMENTE: 1,
            CreditDecision.APROVAR_COM_RESTRICOES: 2,
            CreditDecision.APROVAR: 3
        }
        return decision_hierarchy.get(simulated, 0) > decision_hierarchy.get(original, 0)
    
    def _is_risk_improvement(self, original: RiskLevel, simulated: RiskLevel) -> bool:
        """Verifica se houve melhoria no nível de risco"""
        risk_hierarchy = {
            RiskLevel.MUITO_ALTO: 0,
            RiskLevel.ALTO: 1,
            RiskLevel.MEDIO: 2,
            RiskLevel.BAIXO: 3,
            RiskLevel.MUITO_BAIXO: 4
        }
        return risk_hierarchy.get(simulated, 0) > risk_hierarchy.get(original, 0)
    
    def _find_receita_threshold(self, company_data: pd.Series) -> Dict[str, Any]:
        """Encontra threshold mínimo de receita para aprovação"""
        current_receita = company_data.get('receita', 0)
        
        # Testar incrementos de 10% até encontrar aprovação
        for increment in np.arange(0.1, 3.0, 0.1):  # Até 300% de aumento
            test_params = ScenarioParameters(receita_adjustment=increment)
            result = self.simulate_scenario(company_data, test_params, "Teste Threshold")
            
            if result.simulated_analysis.decisao in [CreditDecision.APROVAR, CreditDecision.APROVAR_COM_RESTRICOES]:
                required_receita = current_receita * (1 + increment)
                return {
                    "threshold_found": True,
                    "required_receita": required_receita,
                    "current_receita": current_receita,
                    "increase_needed": increment * 100,  # Em percentual
                    "new_decision": result.simulated_analysis.decisao.value,
                    "new_score": result.simulated_analysis.score_credito
                }
        
        return {
            "threshold_found": False,
            "message": "Threshold não encontrado dentro dos limites testados"
        }
    
    def _find_divida_threshold(self, company_data: pd.Series) -> Dict[str, Any]:
        """Encontra threshold máximo de redução de dívida para aprovação"""
        current_divida = company_data.get('divida', 0)
        
        # Testar reduções de 10% até encontrar aprovação
        for reduction in np.arange(-0.1, -1.0, -0.1):  # Até 100% de redução
            test_params = ScenarioParameters(divida_adjustment=reduction)
            result = self.simulate_scenario(company_data, test_params, "Teste Threshold")
            
            if result.simulated_analysis.decisao in [CreditDecision.APROVAR, CreditDecision.APROVAR_COM_RESTRICOES]:
                required_divida = current_divida * (1 + reduction)
                return {
                    "threshold_found": True,
                    "required_divida": required_divida,
                    "current_divida": current_divida,
                    "reduction_needed": abs(reduction) * 100,  # Em percentual
                    "new_decision": result.simulated_analysis.decisao.value,
                    "new_score": result.simulated_analysis.score_credito
                }
        
        return {
            "threshold_found": False,
            "message": "Threshold não encontrado dentro dos limites testados"
        }
    
    def _create_predefined_scenarios(self) -> Dict[str, ScenarioParameters]:
        """Cria cenários pré-definidos comuns"""
        return {
            "Crescimento Moderado": ScenarioParameters(
                receita_adjustment=0.15,
                divida_adjustment=-0.05
            ),
            "Crescimento Acelerado": ScenarioParameters(
                receita_adjustment=0.30,
                divida_adjustment=-0.10
            ),
            "Contração Econômica": ScenarioParameters(
                receita_adjustment=-0.15,
                divida_adjustment=0.10,
                prazo_adjustment=10
            ),
            "Reestruturação Financeira": ScenarioParameters(
                divida_adjustment=-0.25,
                prazo_adjustment=-5
            ),
            "Melhoria de Rating": ScenarioParameters(
                rating_change="A"
            ),
            "Mudança de Setor (Tecnologia)": ScenarioParameters(
                setor_change="tecnologia"
            )
        }
    
    def generate_scenario_report(self, results: List[SimulationResult]) -> Dict[str, Any]:
        """Gera relatório consolidado das simulações"""
        if not results:
            return {"error": "Nenhum resultado de simulação fornecido"}
        
        # Estatísticas gerais
        total_scenarios = len(results)
        decisions_improved = sum(1 for r in results if r.impact_summary["decision_impact"]["improved"])
        risks_improved = sum(1 for r in results if r.impact_summary["risk_impact"]["improved"])
        
        # Melhor cenário (maior score)
        best_scenario = max(results, key=lambda r: r.simulated_analysis.score_credito)
        
        # Pior cenário (menor score)
        worst_scenario = min(results, key=lambda r: r.simulated_analysis.score_credito)
        
        # Mudanças de score
        score_changes = [r.impact_summary["score_change"] for r in results]
        
        return {
            "summary": {
                "total_scenarios": total_scenarios,
                "decisions_improved": decisions_improved,
                "risks_improved": risks_improved,
                "improvement_rate": f"{(decisions_improved/total_scenarios)*100:.1f}%"
            },
            "best_scenario": {
                "name": best_scenario.scenario_name,
                "score": best_scenario.simulated_analysis.score_credito,
                "decision": best_scenario.simulated_analysis.decisao.value,
                "parameters": asdict(best_scenario.parameters_used)
            },
            "worst_scenario": {
                "name": worst_scenario.scenario_name,
                "score": worst_scenario.simulated_analysis.score_credito,
                "decision": worst_scenario.simulated_analysis.decisao.value
            },
            "score_statistics": {
                "max_improvement": max(score_changes) if score_changes else 0,
                "max_deterioration": min(score_changes) if score_changes else 0,
                "average_change": np.mean(score_changes) if score_changes else 0
            },
            "scenarios_detail": [
                {
                    "name": r.scenario_name,
                    "score_change": r.impact_summary["score_change"],
                    "decision_changed": r.decision_changed,
                    "risk_changed": r.risk_level_changed,
                    "final_decision": r.simulated_analysis.decisao.value
                }
                for r in results
            ]
        }