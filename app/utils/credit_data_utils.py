import json
import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Optional
import pandas as pd
from pathlib import Path
import io

def extract_credit_data_from_json(file_content: str) -> Dict[str, Any]:
    try:
        data = json.loads(file_content)
        
        if isinstance(data, list) and len(data) > 0:
            data = data[0]
        
        credit_data = {
            'empresa': extract_field(data, ['empresa', 'company', 'nome', 'name', 'razao_social']),
            'receita': extract_numeric_field(data, ['receita', 'revenue', 'receita_anual', 'annual_revenue', 'faturamento']),
            'divida': extract_numeric_field(data, ['divida', 'debt', 'divida_total', 'total_debt', 'passivo']),
            'setor': extract_field(data, ['setor', 'sector', 'industry', 'ramo', 'atividade']),
            'rating': extract_field(data, ['rating', 'classificacao', 'score']),
            'prazo_pagamento': extract_numeric_field(data, ['prazo_pagamento', 'payment_term', 'prazo', 'dias_pagamento'])
        }
        
        credit_data = {k: v for k, v in credit_data.items() if v is not None}
        
        return {
            'success': True,
            'data': credit_data,
            'raw_data': data
        }
        
    except json.JSONDecodeError as e:
        return {
            'success': False,
            'error': f'Erro ao decodificar JSON: {str(e)}',
            'data': None
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Erro ao processar dados JSON: {str(e)}',
            'data': None
        }

def extract_credit_data_from_xml(file_content: str) -> Dict[str, Any]:
    try:
        root = ET.fromstring(file_content)
        
        data = {}
        
        records = root.findall('.//record') or root.findall('.//item') or root.findall('.//empresa')
        if records:
            element = records[0]
        else:
            element = root
        
        data = extract_xml_data_recursive(element)
        
        credit_data = {
            'empresa': extract_field(data, ['empresa', 'company', 'nome', 'name', 'razao_social']),
            'receita': extract_numeric_field(data, ['receita', 'revenue', 'receita_anual', 'annual_revenue', 'faturamento']),
            'divida': extract_numeric_field(data, ['divida', 'debt', 'divida_total', 'total_debt', 'passivo']),
            'setor': extract_field(data, ['setor', 'sector', 'industry', 'ramo', 'atividade']),
            'rating': extract_field(data, ['rating', 'classificacao', 'score']),
            'prazo_pagamento': extract_numeric_field(data, ['prazo_pagamento', 'payment_term', 'prazo', 'dias_pagamento'])
        }
        
        credit_data = {k: v for k, v in credit_data.items() if v is not None}
        
        return {
            'success': True,
            'data': credit_data,
            'raw_data': data
        }
        
    except ET.ParseError as e:
        return {
            'success': False,
            'error': f'Erro ao decodificar XML: {str(e)}',
            'data': None
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Erro ao processar dados XML: {str(e)}',
            'data': None
        }

def extract_credit_data_from_excel(file_content: bytes) -> Dict[str, Any]:
    try:
        excel_file = io.BytesIO(file_content)
        df = pd.read_excel(excel_file, engine='openpyxl')
        
        if df.empty:
            return {
                'success': False,
                'error': 'Arquivo Excel está vazio',
                'data': None
            }
        
        if len(df) > 0:
            first_row = df.iloc[0].to_dict()
            
            if len(df) > 1 and all(isinstance(v, str) for v in first_row.values() if pd.notna(v)):
                first_row = df.iloc[1].to_dict()
        
        data = {k: (v if pd.notna(v) else None) for k, v in first_row.items()}
        credit_data = {
            'empresa': extract_field(data, ['empresa', 'company', 'nome', 'name', 'razao_social', 'razão_social']),
            'receita': extract_numeric_field(data, ['receita', 'revenue', 'receita_anual', 'annual_revenue', 'faturamento']),
            'divida': extract_numeric_field(data, ['divida', 'debt', 'divida_total', 'total_debt', 'passivo', 'dívida']),
            'setor': extract_field(data, ['setor', 'sector', 'industry', 'ramo', 'atividade']),
            'rating': extract_field(data, ['rating', 'classificacao', 'score', 'classificação']),
            'prazo_pagamento': extract_numeric_field(data, ['prazo_pagamento', 'payment_term', 'prazo', 'dias_pagamento'])
        }
        
        # Validação específica para Excel
        validation_result = validate_credit_data(credit_data)
        
        # Aplicar valores padrão para campos obrigatórios ausentes
        if not credit_data.get('empresa'):
            credit_data['empresa'] = f'Empresa da linha {df.index[0] + 1}'
        
        if credit_data.get('prazo_pagamento') is None:
            credit_data['prazo_pagamento'] = 30
            
        if not credit_data.get('setor'):
            credit_data['setor'] = 'Não informado'
        
        # Remover campos None
        credit_data = {k: v for k, v in credit_data.items() if v is not None}
        
        return {
            'success': True,
            'data': credit_data,
            'raw_data': data,
            'total_rows': len(df),
            'validation': validation_result
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': f'Erro ao processar arquivo Excel: {str(e)}',
            'data': None
        }

def extract_xml_data_recursive(element: ET.Element) -> Dict[str, Any]:
    """
    Extrai dados de um elemento XML recursivamente
    """
    data = {}
    
    # Adicionar atributos
    if element.attrib:
        data.update(element.attrib)
    
    # Processar filhos
    for child in element:
        if len(child) == 0:  # Elemento folha
            # Se já existe, converter para lista
            if child.tag in data:
                if not isinstance(data[child.tag], list):
                    data[child.tag] = [data[child.tag]]
                data[child.tag].append(child.text)
            else:
                data[child.tag] = child.text
        else:  # Elemento com filhos
            child_data = extract_xml_data_recursive(child)
            if child.tag in data:
                if not isinstance(data[child.tag], list):
                    data[child.tag] = [data[child.tag]]
                data[child.tag].append(child_data)
            else:
                data[child.tag] = child_data
    
    return data

def extract_field(data: Dict[str, Any], field_names: List[str]) -> Optional[str]:
    for field_name in field_names:
        for key, value in data.items():
            if key.lower() == field_name.lower():
                return str(value) if value is not None else None
    return None

def extract_numeric_field(data: Dict[str, Any], field_names: List[str]) -> Optional[float]:
    for field_name in field_names:
        for key, value in data.items():
            if key.lower() == field_name.lower():
                try:
                    if value is not None:
                        clean_value = str(value).replace(',', '.').replace('R$', '').replace('$', '').strip()
                        clean_value = ''.join(c for c in clean_value if c.isdigit() or c == '.')
                        return float(clean_value) if clean_value else None
                except (ValueError, TypeError):
                    continue
    return None

def validate_credit_data(data: Dict[str, Any]) -> Dict[str, Any]:
    errors = []
    warnings = []
    
    required_fields = ['empresa']
    for field in required_fields:
        if field not in data or not data[field]:
            errors.append(f'Campo obrigatório ausente: {field}')
    
    if 'receita' in data and data['receita'] is not None:
        if data['receita'] < 0:
            errors.append('Receita não pode ser negativa')
    
    if 'divida' in data and data['divida'] is not None:
        if data['divida'] < 0:
            errors.append('Dívida não pode ser negativa')
    
    if 'prazo_pagamento' in data and data['prazo_pagamento'] is not None:
        if data['prazo_pagamento'] <= 0:
            errors.append('Prazo de pagamento deve ser positivo')
    
    if 'receita' not in data or data['receita'] is None:
        warnings.append('Receita não informada - análise pode ser limitada')
    
    if 'setor' not in data or not data['setor']:
        warnings.append('Setor não informado - análise pode ser menos precisa')
    
    return {
        'valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings
    }

def format_credit_data_for_analysis(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Formata dados de crédito para análise
    
    Args:
        data: Dados de crédito extraídos
        
    Returns:
        Dict formatado para análise
    """
    formatted_data = {
        'empresa': data.get('empresa', 'Empresa não informada'),
        'receita': data.get('receita', 0),
        'divida': data.get('divida', 0),
        'setor': data.get('setor', 'Não informado'),
        'rating': data.get('rating', 'Não informado'),
        'prazo_pagamento': data.get('prazo_pagamento', 30)
    }
    
    return formatted_data

def get_data_summary(data: Dict[str, Any]) -> str:
    """
    Gera um resumo dos dados extraídos
    
    Args:
        data: Dados de crédito extraídos
        
    Returns:
        String com resumo dos dados
    """
    summary_parts = []
    
    if 'empresa' in data and data['empresa']:
        summary_parts.append(f"📊 Empresa: {data['empresa']}")
    
    if 'receita' in data and data['receita'] is not None:
        summary_parts.append(f"💰 Receita: R$ {data['receita']:,.2f}")
    
    if 'divida' in data and data['divida'] is not None:
        summary_parts.append(f"📉 Dívida: R$ {data['divida']:,.2f}")
    
    if 'setor' in data and data['setor']:
        summary_parts.append(f"🏢 Setor: {data['setor']}")
    
    if 'rating' in data and data['rating']:
        summary_parts.append(f"⭐ Rating: {data['rating']}")
    
    return '\n'.join(summary_parts) if summary_parts else 'Nenhum dado relevante encontrado'