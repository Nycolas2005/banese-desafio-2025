from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import pandas as pd
import json
import os
from datetime import datetime
from app.services.dataloader import DataLoader
from app.services.analyzer import CreditAnalyzer
from app.services.simulator import CreditSimulator, ScenarioParameters
from app.services.llm_integration import LLMIntegrationService
from app.schemas.item_schema import ItemCredito, ImportRequest, ExportRequest, ImportResponse, ExportResponse
from app.utils.credit_data_utils import (
    extract_credit_data_from_json, 
    extract_credit_data_from_xml,
    extract_credit_data_from_excel,
    validate_credit_data,
    format_credit_data_for_analysis,
    get_data_summary
)
import base64

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

router = APIRouter()

class CompanyAnalysisRequest(BaseModel):
    empresa: str
    receita: float
    divida: float
    prazo_pagamento: int
    setor: str
    rating: Optional[str] = None
    noticias: Optional[str] = None

class ScenarioRequest(BaseModel):
    company_data: CompanyAnalysisRequest
    receita_adjustment: float = 0.0
    divida_adjustment: float = 0.0
    prazo_adjustment: int = 0
    rating_change: Optional[str] = None
    setor_change: Optional[str] = None

class MultipleScenarioRequest(BaseModel):
    company_data: CompanyAnalysisRequest
    scenarios: Dict[str, Dict[str, Any]]

data_loader = DataLoader()
credit_analyzer = CreditAnalyzer()
credit_simulator = CreditSimulator()
llm_service = LLMIntegrationService(provider_type="mock")

@router.post("/ingest")
async def ingest_file(file: UploadFile = File(...)):
    try:
        loaded_data = data_loader.load_file(file)
        validation_result = data_loader.validate_data(loaded_data)
        cleaned_data = data_loader.clean_data(loaded_data)
        summary = data_loader.generate_summary(cleaned_data)
        
        return {
            "status": "success",
            "message": "Arquivo processado com sucesso",
            "data_info": {
                "rows": len(cleaned_data) if hasattr(cleaned_data, '__len__') else 1,
                "validation": validation_result,
                "summary": summary
            },
            "sample_data": cleaned_data.head().to_dict('records') if hasattr(cleaned_data, 'head') else str(cleaned_data)[:500]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro ao processar arquivo: {str(e)}")

@router.post("/analyze")
async def analyze_company(request: CompanyAnalysisRequest):
    try:
        company_data = pd.Series(request.dict())
        analysis = credit_analyzer.analyze_company(company_data)
        
        return {
            "status": "success",
            "analysis": {
                "empresa": analysis.empresa,
                "score_credito": analysis.score_credito,
                "nivel_risco": analysis.nivel_risco.value,
                "decisao": analysis.decisao.value,
                "justificativa": analysis.justificativa,
                "recomendacoes": analysis.recomendacoes,
                "confianca": analysis.confianca,
                "metricas_financeiras": analysis.metricas_financeiras
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro na análise: {str(e)}")

@router.post("/analyze/pdf")
async def analyze_pdf_document(file: UploadFile = File(...)):
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Apenas arquivos PDF são aceitos")
        
        pdf_content = await file.read()
        
        if not validate_pdf_file(pdf_content):
            raise HTTPException(status_code=400, detail="Arquivo PDF inválido ou corrompido")
        
        extracted_text = extract_text_from_pdf(pdf_content)
        
        if not extracted_text:
            raise HTTPException(status_code=400, detail="Não foi possível extrair texto do PDF")
        
        content_analysis = analyze_pdf_content(extracted_text)
        
        llm_analysis = await llm_service.analyze_pdf_content(
            text=extracted_text,
            filename=file.filename
        )
        
        return {
            "status": "success",
            "pdf_analysis": {
                "filename": file.filename,
                "text_extracted": True,
                "text_length": len(extracted_text),
                "pages_detected": content_analysis.get('pages_detected', 0),
                "has_financial_info": content_analysis.get('has_financial_info', False),
                "identified_sector": content_analysis.get('identified_sector'),
                "keywords_found": content_analysis.get('keywords_found', []),
                "llm_analysis": llm_analysis,
                "extracted_text_preview": extracted_text[:500] + "..." if len(extracted_text) > 500 else extracted_text
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao processar PDF: {str(e)}")

@router.post("/simulate")
async def simulate_scenario(request: ScenarioRequest):
    """Endpoint para simulação de cenário único"""
    try:
        # Converter dados da empresa
        company_data = pd.Series(request.company_data.dict())
        
        # Criar parâmetros de cenário
        scenario_params = ScenarioParameters(
            receita_adjustment=request.receita_adjustment,
            divida_adjustment=request.divida_adjustment,
            prazo_adjustment=request.prazo_adjustment,
            rating_change=request.rating_change,
            setor_change=request.setor_change
        )
        
        # Executar simulação
        result = credit_simulator.simulate_scenario(company_data, scenario_params)
        
        return {
            "status": "success",
            "simulation": {
                "scenario_name": result.scenario_name,
                "original_analysis": {
                    "score": result.original_analysis.score_credito,
                    "decisao": result.original_analysis.decisao.value,
                    "nivel_risco": result.original_analysis.nivel_risco.value
                },
                "simulated_analysis": {
                    "score": result.simulated_analysis.score_credito,
                    "decisao": result.simulated_analysis.decisao.value,
                    "nivel_risco": result.simulated_analysis.nivel_risco.value,
                    "justificativa": result.simulated_analysis.justificativa
                },
                "impact_summary": result.impact_summary,
                "decision_changed": result.decision_changed,
                "risk_level_changed": result.risk_level_changed
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro na simulação: {str(e)}")

@router.post("/simulate/multiple")
async def simulate_multiple_scenarios(request: MultipleScenarioRequest):
    """Endpoint para simulação de múltiplos cenários"""
    try:
        company_data = pd.Series(request.company_data.dict())
        
        # Converter cenários para ScenarioParameters
        scenarios = {}
        for name, params in request.scenarios.items():
            scenarios[name] = ScenarioParameters(**params)
        
        # Executar simulações
        results = credit_simulator.simulate_multiple_scenarios(company_data, scenarios)
        
        # Gerar relatório
        report = credit_simulator.generate_scenario_report(results)
        
        return {
            "status": "success",
            "results": [
                {
                    "scenario_name": r.scenario_name,
                    "original_score": r.original_analysis.score_credito,
                    "simulated_score": r.simulated_analysis.score_credito,
                    "score_change": r.impact_summary["score_change"],
                    "decision_changed": r.decision_changed,
                    "final_decision": r.simulated_analysis.decisao.value
                }
                for r in results
            ],
            "report": report
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro nas simulações: {str(e)}")

@router.post("/simulate/predefined/{company_name}")
async def simulate_predefined_scenarios(company_name: str, request: CompanyAnalysisRequest):
    """Endpoint para simulação de cenários pré-definidos"""
    try:
        company_data = pd.Series(request.dict())
        
        # Executar cenários pré-definidos
        results = credit_simulator.simulate_predefined_scenarios(company_data)
        
        # Gerar relatório
        report = credit_simulator.generate_scenario_report(results)
        
        return {
            "status": "success",
            "company": company_name,
            "predefined_scenarios": [
                {
                    "scenario_name": r.scenario_name,
                    "impact": r.impact_summary,
                    "final_analysis": {
                        "score": r.simulated_analysis.score_credito,
                        "decisao": r.simulated_analysis.decisao.value,
                        "justificativa": r.simulated_analysis.justificativa
                    }
                }
                for r in results
            ],
            "summary_report": report
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro nos cenários pré-definidos: {str(e)}")

@router.post("/stress-test")
async def stress_test(request: CompanyAnalysisRequest):
    """Endpoint para teste de estresse"""
    try:
        company_data = pd.Series(request.dict())
        
        # Executar teste de estresse
        stress_results = credit_simulator.simulate_stress_test(company_data)
        
        return {
            "status": "success",
            "stress_test_results": {
                scenario_name: {
                    "original_score": result.original_analysis.score_credito,
                    "stress_score": result.simulated_analysis.score_credito,
                    "score_impact": result.impact_summary["score_change"],
                    "decision_impact": result.impact_summary["decision_impact"],
                    "risk_impact": result.impact_summary["risk_impact"],
                    "survives_stress": result.simulated_analysis.decisao.value in ["APROVAR", "APROVAR_COM_RESTRICOES"]
                }
                for scenario_name, result in stress_results.items()
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro no teste de estresse: {str(e)}")

@router.post("/optimization")
async def optimization_scenarios(request: CompanyAnalysisRequest):
    """Endpoint para cenários de otimização"""
    try:
        company_data = pd.Series(request.dict())
        
        # Executar cenários de otimização
        optimization_results = credit_simulator.simulate_optimization_scenarios(company_data)
        
        # Gerar relatório
        report = credit_simulator.generate_scenario_report(optimization_results)
        
        return {
            "status": "success",
            "optimization_scenarios": [
                {
                    "scenario_name": r.scenario_name,
                    "parameters_used": {
                        "receita_adjustment": r.parameters_used.receita_adjustment,
                        "divida_adjustment": r.parameters_used.divida_adjustment,
                        "prazo_adjustment": r.parameters_used.prazo_adjustment
                    },
                    "improvement": {
                        "score_change": r.impact_summary["score_change"],
                        "decision_improved": r.impact_summary["decision_impact"]["improved"],
                        "risk_improved": r.impact_summary["risk_impact"]["improved"]
                    },
                    "final_result": {
                        "score": r.simulated_analysis.score_credito,
                        "decisao": r.simulated_analysis.decisao.value
                    }
                }
                for r in optimization_results
            ],
            "best_optimization": report["best_scenario"] if "best_scenario" in report else None
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro nos cenários de otimização: {str(e)}")

@router.post("/threshold/{parameter_type}")
async def find_approval_threshold(parameter_type: str, request: CompanyAnalysisRequest):
    """Endpoint para encontrar threshold de aprovação"""
    try:
        if parameter_type not in ["receita", "divida"]:
            raise HTTPException(status_code=400, detail="Tipo de parâmetro deve ser 'receita' ou 'divida'")
        
        company_data = pd.Series(request.dict())
        
        # Encontrar threshold
        threshold_result = credit_simulator.find_approval_threshold(company_data, parameter_type)
        
        return {
            "status": "success",
            "parameter_type": parameter_type,
            "threshold_analysis": threshold_result
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro na busca de threshold: {str(e)}")

@router.get("/batch-analyze")
async def batch_analyze_companies(file: UploadFile = File(...)):
    """Endpoint para análise em lote de múltiplas empresas"""
    try:
        # Carregar arquivo com múltiplas empresas
        companies_data = data_loader.load_file(file)
        
        if not hasattr(companies_data, 'iterrows'):
            raise HTTPException(status_code=400, detail="Arquivo deve conter dados tabulares com múltiplas empresas")
        
        # Analisar cada empresa
        batch_results = credit_analyzer.batch_analyze(companies_data)
        
        return {
            "status": "success",
            "total_companies": len(batch_results),
            "results": [
                {
                    "empresa": analysis.empresa,
                    "score_credito": analysis.score_credito,
                    "decisao": analysis.decisao.value,
                    "nivel_risco": analysis.nivel_risco.value,
                    "confianca": analysis.confianca
                }
                for analysis in batch_results
            ],
            "summary": {
                "aprovadas": sum(1 for a in batch_results if a.decisao.value == "APROVAR"),
                "aprovadas_com_restricoes": sum(1 for a in batch_results if a.decisao.value == "APROVAR_COM_RESTRICOES"),
                "negadas": sum(1 for a in batch_results if a.decisao.value == "NEGAR"),
                "para_revisao": sum(1 for a in batch_results if a.decisao.value == "REVISAR_MANUALMENTE")
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro na análise em lote: {str(e)}")

@router.post("/llm/analyze")
async def llm_enhanced_analysis(request: CompanyAnalysisRequest):
    """Endpoint para análise enriquecida com LLM"""
    try:
        company_data = pd.Series(request.dict())
        
        # Realizar análise completa com LLM
        analysis = credit_analyzer.analyze_company(company_data)
        
        return {
            "status": "success",
            "analysis": {
                "empresa": analysis.empresa,
                "score_credito": analysis.score_credito,
                "nivel_risco": analysis.nivel_risco.value,
                "decisao": analysis.decisao.value,
                "justificativa": analysis.justificativa,
                "recomendacoes": analysis.recomendacoes,
                "confianca": analysis.confianca,
                "metricas_financeiras": analysis.metricas_financeiras,
                "llm_metadata": getattr(analysis, 'llm_metadata', {})
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro na análise com LLM: {str(e)}")

@router.post("/llm/justification")
async def generate_llm_justification(request: CompanyAnalysisRequest, decision: str):
    """Endpoint específico para geração de justificativa com LLM"""
    try:
        company_data = request.dict()
        
        # Calcular métricas básicas
        receita = company_data.get('receita', 0)
        divida = company_data.get('divida', 0)
        basic_metrics = {
            'indice_endividamento': divida / receita if receita > 0 else 1.0,
            'capacidade_pagamento': receita / divida if divida > 0 else 10.0
        }
        
        # Gerar justificativa com LLM
        justification_response = llm_service.provider.generate_justification(
            company_data, decision, basic_metrics
        )
        
        return {
            "status": "success",
            "justification": {
                "content": justification_response.content,
                "confidence": justification_response.confidence,
                "tokens_used": justification_response.tokens_used,
                "model_used": justification_response.model_used,
                "success": justification_response.success
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro na geração de justificativa: {str(e)}")

@router.post("/generate-report")
async def generate_report(file: UploadFile = File(...), format: str = "txt"):
    """Endpoint para gerar relatórios em TXT ou PDF dos dados processados"""
    try:
        # Carregar e processar arquivo
        loaded_data = data_loader.load_file(file)
        validation_result = data_loader.validate_data(loaded_data)
        cleaned_data = data_loader.clean_data(loaded_data)
        summary = data_loader.generate_summary(cleaned_data)
        
        # Preparar informações do relatório
        data_info = {
            "rows": len(cleaned_data) if hasattr(cleaned_data, '__len__') else 1,
            "validation": validation_result,
            "summary": summary,
            "sample_data": cleaned_data.head().to_dict('records') if hasattr(cleaned_data, 'head') else []
        }
        
        # Gerar timestamp para nome do arquivo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format.lower() == "txt":
            # Gerar relatório TXT
            report_content = generate_txt_report(data_info, file.filename)
            report_filename = f"relatorio_credito_{timestamp}.txt"
            report_path = os.path.join("reports", report_filename)
            
            # Criar diretório se não existir
            os.makedirs("reports", exist_ok=True)
            
            # Salvar arquivo
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            return FileResponse(
                path=report_path,
                filename=report_filename,
                media_type='text/plain'
            )
        
        elif format.lower() == "pdf":
            if not PDF_AVAILABLE:
                return {
                    "status": "error",
                    "message": "Geração de PDF requer instalação de bibliotecas adicionais (reportlab)",
                    "txt_alternative": "Use format=txt para gerar relatório em texto",
                    "data_summary": summary
                }
            
            # Gerar relatório PDF
            report_filename = f"relatorio_credito_{timestamp}.pdf"
            report_path = os.path.join("reports", report_filename)
            
            # Criar diretório se não existir
            os.makedirs("reports", exist_ok=True)
            
            # Gerar PDF
            pdf_success = generate_pdf_report(data_info, file.filename, report_path)
            
            if pdf_success:
                return FileResponse(
                    path=report_path,
                    filename=report_filename,
                    media_type='application/pdf'
                )
            else:
                raise HTTPException(status_code=500, detail="Erro ao gerar relatório PDF")
        
        else:
            raise HTTPException(status_code=400, detail="Formato deve ser 'txt' ou 'pdf'")
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro na geração do relatório: {str(e)}")

def generate_txt_report(data_info: dict, filename: str) -> str:
    """Gera relatório em formato TXT"""
    report_lines = [
        f"RELATÓRIO DE ANÁLISE DE DADOS - {filename}",
        "=" * 50,
        f"Data de geração: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
        "",
        "INFORMAÇÕES GERAIS:",
        f"- Total de registros: {data_info.get('rows', 0)}",
        f"- Arquivo processado: {filename}",
        "",
        "VALIDAÇÃO DOS DADOS:"
    ]
    
    validation = data_info.get('validation', {})
    for key, value in validation.items():
        report_lines.append(f"- {key}: {value}")
    
    report_lines.extend([
        "",
        "RESUMO DOS DADOS:"
    ])
    
    summary = data_info.get('summary', {})
    for key, value in summary.items():
        if isinstance(value, dict):
            report_lines.append(f"- {key}:")
            for sub_key, sub_value in value.items():
                report_lines.append(f"  * {sub_key}: {sub_value}")
        else:
            report_lines.append(f"- {key}: {value}")
    
    if 'sample_data' in data_info:
        report_lines.extend([
            "",
            "AMOSTRA DOS DADOS (primeiros 5 registros):",
            "-" * 40
        ])
        
        sample_data = data_info['sample_data']
        if sample_data:
            # Cabeçalhos
            headers = list(sample_data[0].keys())
            report_lines.append(" | ".join(headers))
            report_lines.append("-" * len(" | ".join(headers)))
            
            # Dados
            for row in sample_data[:5]:
                values = [str(row.get(header, '')) for header in headers]
                report_lines.append(" | ".join(values))
    
    return "\n".join(report_lines)

def generate_pdf_report(data_info: dict, filename: str, output_path: str) -> bool:
    """Gera relatório em formato PDF usando ReportLab"""
    if not PDF_AVAILABLE:
        return False
    
    try:
        # Criar documento PDF
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Título
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # Center
        )
        story.append(Paragraph(f"RELATÓRIO DE ANÁLISE DE DADOS - {filename}", title_style))
        story.append(Spacer(1, 12))
        
        # Data de geração
        story.append(Paragraph(f"<b>Data de geração:</b> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", styles['Normal']))
        story.append(Spacer(1, 12))
        
        # Informações gerais
        story.append(Paragraph("<b>INFORMAÇÕES GERAIS</b>", styles['Heading2']))
        story.append(Paragraph(f"Total de registros: {data_info.get('rows', 0)}", styles['Normal']))
        story.append(Paragraph(f"Arquivo processado: {filename}", styles['Normal']))
        story.append(Spacer(1, 12))
        
        # Validação dos dados
        story.append(Paragraph("<b>VALIDAÇÃO DOS DADOS</b>", styles['Heading2']))
        validation = data_info.get('validation', {})
        for key, value in validation.items():
            story.append(Paragraph(f"• {key}: {value}", styles['Normal']))
        story.append(Spacer(1, 12))
        
        # Resumo dos dados
        story.append(Paragraph("<b>RESUMO DOS DADOS</b>", styles['Heading2']))
        summary = data_info.get('summary', {})
        for key, value in summary.items():
            if isinstance(value, dict):
                story.append(Paragraph(f"<b>{key}:</b>", styles['Normal']))
                for sub_key, sub_value in value.items():
                    story.append(Paragraph(f"  • {sub_key}: {sub_value}", styles['Normal']))
            else:
                story.append(Paragraph(f"• {key}: {value}", styles['Normal']))
        story.append(Spacer(1, 12))
        
        # Amostra dos dados
        if 'sample_data' in data_info and data_info['sample_data']:
            story.append(Paragraph("<b>AMOSTRA DOS DADOS (primeiros 5 registros)</b>", styles['Heading2']))
            
            sample_data = data_info['sample_data'][:5]
            if sample_data:
                headers = list(sample_data[0].keys())
                
                # Criar tabela
                table_data = [headers]
                for row in sample_data:
                    table_data.append([str(row.get(header, '')) for header in headers])
                
                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                story.append(table)
        
        # Construir PDF
        doc.build(story)
        return True
        
    except Exception as e:
        print(f"Erro ao gerar PDF: {e}")
        return False

@router.post("/import/parse")
async def parse_imported_file(request: ImportRequest):
    """Endpoint para parsing de arquivos JSON/XML importados"""
    try:
        # Decodificar conteúdo base64
        content = base64.b64decode(request.content_base64).decode('utf-8')
        
        # Validar formato
        if request.format not in ['json', 'xml', 'excel']:
            raise HTTPException(status_code=400, detail="Formato deve ser 'json', 'xml' ou 'excel'")
        
        # Converter para dados estruturados
        if request.format == 'json':
            raw_data = json.loads(content)
        elif request.format == 'xml':
            raw_data = xml_to_json(content)
        else:  # excel
            # Para Excel, usar a função de extração diretamente
            excel_data = extract_credit_data_from_excel(request.content_base64.encode())
            raw_data = [excel_data] if excel_data else []
        
        # Normalizar dados
        normalized_items = normalize_imported_data(raw_data)
        
        # Validar cada item
        validated_items = []
        erros = []
        avisos = []
        
        for i, item_data in enumerate(normalized_items):
            try:
                item = ItemCredito(**item_data)
                validated_items.append(item)
            except Exception as e:
                erros.append(f"Item {i+1}: {str(e)}")
                # Tentar criar item com valores padrão
                try:
                    item_data_safe = {
                        'id': str(i+1),
                        'empresa': item_data.get('empresa', f'Empresa {i+1}'),
                        'receita': max(0, float(item_data.get('receita', 0))),
                        'divida': max(0, float(item_data.get('divida', 0))),
                        'prazo_pagamento': max(1, int(item_data.get('prazo_pagamento', 30))),
                        'setor': item_data.get('setor', 'Não informado') or 'Não informado',
                        'rating': item_data.get('rating'),
                        'noticias_recentes': item_data.get('noticias_recentes'),
                        'status_aprovacao': 'pendente',
                        'observacoes': f"Item com erros corrigidos automaticamente: {str(e)}"
                    }
                    item = ItemCredito(**item_data_safe)
                    validated_items.append(item)
                    avisos.append(f"Item {i+1}: Corrigido automaticamente")
                except Exception:
                    continue
        
        return ImportResponse(
            items=validated_items,
            total_importados=len(validated_items),
            erros=erros,
            avisos=avisos
        )
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Arquivo JSON inválido")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro ao processar arquivo: {str(e)}")

@router.post("/import/export")
async def export_items(request: ExportRequest):
    """Endpoint para exportação de itens em JSON/XML"""
    try:
        # Filtrar itens se necessário
        items_to_export = request.items
        if request.apenas_aprovados:
            items_to_export = [item for item in request.items if item.status_aprovacao == 'aprovado']
        
        if not items_to_export:
            raise HTTPException(status_code=400, detail="Nenhum item para exportar")
        
        # Converter para dicionários
        items_dict = [item.dict() for item in items_to_export]
        
        # Gerar conteúdo baseado no formato
        if request.format == 'json':
            content = json.dumps({"items": items_dict}, indent=2, ensure_ascii=False)
            filename = f"credito_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            mime_type = "application/json"
        elif request.format == 'xml':
            content = json_to_xml({"items": items_dict}, "credito_data")
            filename = f"credito_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xml"
            mime_type = "application/xml"
        else:
            raise HTTPException(status_code=400, detail="Formato deve ser 'json' ou 'xml'")
        
        # Codificar em base64
        content_base64 = base64.b64encode(content.encode('utf-8')).decode('utf-8')
        
        return ExportResponse(
            filename=filename,
            mime_type=mime_type,
            content_base64=content_base64,
            total_exportados=len(items_to_export)
        )
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro ao exportar: {str(e)}")

@router.post("/import/upload")
async def upload_and_parse_file(file: UploadFile = File(...)):
    """Endpoint para upload direto e parsing de arquivos JSON/XML"""
    try:
        # Ler conteúdo do arquivo
        content = await file.read()
        content_str = content.decode('utf-8')
        
        # Detectar formato baseado na extensão ou conteúdo
        format_detected = validate_file_format(file.filename, content_str)
        
        # Codificar em base64
        content_base64 = base64.b64encode(content).decode('utf-8')
        
        # Criar request de importação
        import_request = ImportRequest(
            format=format_detected,
            content_base64=content_base64
        )
        
        # Processar usando o endpoint de parse
        return await parse_imported_file(import_request)
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro ao processar upload: {str(e)}")

@router.post("/analyze/document")
async def analyze_credit_document(file: UploadFile = File(...)):
    """
    Analisa crédito a partir de documento JSON/XML
    """
    try:
        # Validar tipo de arquivo
        if not file.filename.lower().endswith(('.json', '.xml', '.xlsx')):
            return {
                "success": False,
                "error": "Arquivo deve ser JSON, XML ou Excel (.xlsx)"
            }
        
        # Ler conteúdo do arquivo
        content = await file.read()
        
        # Extrair dados baseado no tipo de arquivo
        if file.filename.lower().endswith('.json'):
            file_content = content.decode('utf-8')
            extraction_result = extract_credit_data_from_json(file_content)
        elif file.filename.lower().endswith('.xml'):
            file_content = content.decode('utf-8')
            extraction_result = extract_credit_data_from_xml(file_content)
        else:  # Excel
            try:
                extraction_result = extract_credit_data_from_excel(content)
                
                # Verificar se há avisos de validação
                if extraction_result.get('validation') and extraction_result['validation'].get('warnings'):
                    print(f"Avisos na validação do Excel: {extraction_result['validation']['warnings']}")
                    
            except Exception as e:
                extraction_result = {
                    'success': False,
                    'error': f"Erro inesperado ao processar Excel: {str(e)}"
                }
        
        if not extraction_result['success']:
            return {
                "success": False,
                "error": extraction_result['error']
            }
        
        credit_data = extraction_result['data']
        
        # Validar dados extraídos
        validation_result = validate_credit_data(credit_data)
        
        if not validation_result['valid']:
            return {
                "success": False,
                "error": "Dados inválidos: " + "; ".join(validation_result['errors']),
                "warnings": validation_result['warnings']
            }
        
        # Formatar dados para análise
        formatted_data = format_credit_data_for_analysis(credit_data)
        
        # Converter para o formato esperado pelo analisador
        company_data = pd.Series({
            'empresa': formatted_data['empresa'],
            'receita': formatted_data['receita'],
            'divida': formatted_data['divida'],
            'prazo_pagamento': formatted_data['prazo_pagamento'],
            'setor': formatted_data['setor'],
            'rating': formatted_data['rating']
        })
        
        # Realizar análise de crédito
        analysis = credit_analyzer.analyze_company(company_data)
        
        # Gerar resumo dos dados
        data_summary = get_data_summary(credit_data)
        
        return {
            "success": True,
            "analysis": {
                "empresa": analysis.empresa,
                "score_credito": analysis.score_credito,
                "nivel_risco": analysis.nivel_risco.value,
                "decisao": analysis.decisao.value,
                "justificativa": analysis.justificativa,
                "recomendacoes": analysis.recomendacoes,
                "confianca": analysis.confianca,
                "metricas_financeiras": analysis.metricas_financeiras
            },
            "data_summary": data_summary,
            "extracted_data": credit_data,
            "warnings": validation_result['warnings'],
            "filename": file.filename
        }
        
    except UnicodeDecodeError:
        return {
            "success": False,
            "error": "Erro ao decodificar arquivo. Verifique se o arquivo está em UTF-8."
        }
    except Exception as e:
             return {
                 "success": False,
                 "error": f"Erro interno: {str(e)}"
             }

@router.post("/simulate/document")
async def simulate_scenarios_document(file: UploadFile = File(...)):
    """
    Simula cenários a partir de documento JSON/XML
    """
    try:
        # Validar tipo de arquivo
        if not file.filename.lower().endswith(('.json', '.xml', '.xlsx')):
            return {
                "success": False,
                "error": "Arquivo deve ser JSON, XML ou Excel (.xlsx)"
            }
        
        # Ler conteúdo do arquivo
        content = await file.read()
        
        # Extrair dados baseado no tipo de arquivo
        if file.filename.lower().endswith('.json'):
            file_content = content.decode('utf-8')
            extraction_result = extract_credit_data_from_json(file_content)
        elif file.filename.lower().endswith('.xml'):
            file_content = content.decode('utf-8')
            extraction_result = extract_credit_data_from_xml(file_content)
        else:  # Excel
            try:
                extraction_result = extract_credit_data_from_excel(content)
                
                # Verificar se há avisos de validação
                if extraction_result.get('validation') and extraction_result['validation'].get('warnings'):
                    print(f"Avisos na validação do Excel: {extraction_result['validation']['warnings']}")
                    
            except Exception as e:
                extraction_result = {
                    'success': False,
                    'error': f"Erro inesperado ao processar Excel: {str(e)}"
                }
        
        if not extraction_result['success']:
            return {
                "success": False,
                "error": extraction_result['error']
            }
        
        credit_data = extraction_result['data']
        
        # Validar dados extraídos
        validation_result = validate_credit_data(credit_data)
        
        if not validation_result['valid']:
            return {
                "success": False,
                "error": "Dados inválidos: " + "; ".join(validation_result['errors']),
                "warnings": validation_result['warnings']
            }
        
        # Formatar dados para simulação
        formatted_data = format_credit_data_for_analysis(credit_data)
        
        # Converter para o formato esperado pelo simulador
        base_data = pd.Series({
            'empresa': formatted_data['empresa'],
            'receita': formatted_data['receita'],
            'divida': formatted_data['divida'],
            'prazo_pagamento': formatted_data['prazo_pagamento'],
            'setor': formatted_data['setor'],
            'rating': formatted_data['rating']
        })
        
        # Definir cenários padrão para simulação
        scenarios = [
            {'name': 'Cenário Otimista', 'receita_variation': 20, 'divida_variation': -10},
            {'name': 'Cenário Base', 'receita_variation': 0, 'divida_variation': 0},
            {'name': 'Cenário Pessimista', 'receita_variation': -15, 'divida_variation': 25}
        ]
        
        simulation_results = []
        
        for scenario in scenarios:
            # Aplicar variações
            scenario_data = base_data.copy()
            scenario_data['receita'] *= (1 + scenario['receita_variation'] / 100)
            scenario_data['divida'] *= (1 + scenario['divida_variation'] / 100)
            
            # Realizar análise para o cenário
            analysis = credit_analyzer.analyze_company(scenario_data)
            
            simulation_results.append({
                'scenario_name': scenario['name'],
                'receita_variation': scenario['receita_variation'],
                'divida_variation': scenario['divida_variation'],
                'new_receita': scenario_data['receita'],
                'new_divida': scenario_data['divida'],
                'score_credito': analysis.score_credito,
                'nivel_risco': analysis.nivel_risco.value,
                'decisao': analysis.decisao.value,
                'justificativa': analysis.justificativa
            })
        
        # Gerar resumo dos dados
        data_summary = get_data_summary(credit_data)
        
        return {
            "success": True,
            "base_data": {
                "empresa": formatted_data['empresa'],
                "receita": formatted_data['receita'],
                "divida": formatted_data['divida'],
                "setor": formatted_data['setor']
            },
            "scenarios": simulation_results,
            "data_summary": data_summary,
            "extracted_data": credit_data,
            "warnings": validation_result['warnings'],
            "filename": file.filename
        }
        
    except UnicodeDecodeError:
        return {
            "success": False,
            "error": "Erro ao decodificar arquivo. Verifique se o arquivo está em UTF-8."
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Erro interno: {str(e)}"
        }

@router.get("/health")
async def health_check():
    """Endpoint para verificação de saúde da API"""
    return {
        "status": "healthy",
        "message": "API do Assistente de Crédito funcionando corretamente",
        "services": {
            "dataloader": "active",
            "analyzer": "active",
            "simulator": "active",
            "llm_integration": "active"
        },
        "llm_provider": llm_service.provider.__class__.__name__
    }