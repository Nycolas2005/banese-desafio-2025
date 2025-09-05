import pandas as pd
import xmltodict
import pyarrow.parquet as pq
import io
import numpy as np
from typing import Dict, Any, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataLoader:
    REQUIRED_COLUMNS = ['empresa', 'receita', 'divida', 'prazo_pagamento', 'setor', 'rating']
    NUMERIC_COLUMNS = ['receita', 'divida', 'prazo_pagamento']
    
    def __init__(self):
        self.data_summary = {}
    
    def load_file(self, upload_file) -> pd.DataFrame:
        filename = upload_file.filename.lower()
        content = upload_file.file.read()
        
        logger.info(f"Carregando arquivo: {filename}")
        
        try:
            if filename.endswith(".csv"):
                df = pd.read_csv(io.BytesIO(content))
            elif filename.endswith(".json"):
                df = pd.read_json(io.BytesIO(content))
            elif filename.endswith(".xml"):
                data = xmltodict.parse(content)
                records = data.get("root", {}).get("empresa", [])
                if isinstance(records, dict):
                    records = [records]
                df = pd.DataFrame(records)
            elif filename.endswith(".parquet"):
                table = pq.read_table(io.BytesIO(content))
                df = table.to_pandas()
            else:
                raise ValueError(f"Formato não suportado: {filename}")
            
            df_clean = self._validate_and_clean_data(df)
            self.data_summary = self._generate_data_summary(df_clean)
            
            logger.info(f"Dados carregados com sucesso: {len(df_clean)} registros")
            return df_clean
            
        except Exception as e:
            logger.error(f"Erro ao carregar arquivo {filename}: {str(e)}")
            raise
    
    def _validate_and_clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Valida e limpa os dados carregados"""
        logger.info("Iniciando validação e limpeza dos dados")
        
        # Verificar colunas obrigatórias
        missing_cols = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        if missing_cols:
            logger.warning(f"Colunas ausentes: {missing_cols}")
        
        # Padronizar nomes das colunas
        df.columns = df.columns.str.lower().str.replace(' ', '_')
        
        # Converter colunas numéricas
        for col in self.NUMERIC_COLUMNS:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Remover linhas com dados críticos ausentes
        critical_cols = ['empresa', 'receita', 'divida']
        df_clean = df.dropna(subset=[col for col in critical_cols if col in df.columns])
        
        # Preencher valores ausentes com padrões
        if 'prazo_pagamento' in df_clean.columns:
            df_clean['prazo_pagamento'].fillna(30, inplace=True)
        if 'rating' in df_clean.columns:
            df_clean['rating'].fillna('NR', inplace=True)  # Not Rated
        if 'setor' in df_clean.columns:
            df_clean['setor'].fillna('Outros', inplace=True)
        
        # Calcular métricas derivadas
        if 'receita' in df_clean.columns and 'divida' in df_clean.columns:
            df_clean['indice_endividamento'] = df_clean['divida'] / df_clean['receita']
            df_clean['capacidade_pagamento'] = df_clean['receita'] / (df_clean['divida'] + 1)  # +1 para evitar divisão por zero
        
        logger.info(f"Dados limpos: {len(df_clean)} registros válidos")
        return df_clean
    
    def _generate_data_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Gera resumo estatístico dos dados"""
        summary = {
            'total_records': len(df),
            'columns': list(df.columns),
            'missing_data': df.isnull().sum().to_dict(),
            'data_types': df.dtypes.astype(str).to_dict()
        }
        
        # Estatísticas numéricas
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            summary['numeric_stats'] = df[numeric_cols].describe().to_dict()
        
        # Distribuição categórica
        categorical_cols = df.select_dtypes(include=['object']).columns
        summary['categorical_distribution'] = {}
        for col in categorical_cols:
            if col in df.columns:
                summary['categorical_distribution'][col] = df[col].value_counts().head(10).to_dict()
        
        return summary
    
    def get_data_summary(self) -> Dict[str, Any]:
        """Retorna resumo dos dados carregados"""
        return self.data_summary
    
    def validate_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Valida os dados e retorna resultado da validação"""
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Verificar colunas obrigatórias
        missing_cols = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        if missing_cols:
            validation_result['warnings'].append(f"Colunas ausentes: {missing_cols}")
        
        # Verificar dados nulos em colunas críticas
        critical_cols = ['empresa', 'receita', 'divida']
        for col in critical_cols:
            if col in df.columns and df[col].isnull().any():
                validation_result['errors'].append(f"Valores nulos encontrados na coluna crítica: {col}")
                validation_result['is_valid'] = False
        
        # Verificar tipos de dados
        for col in self.NUMERIC_COLUMNS:
            if col in df.columns:
                non_numeric = pd.to_numeric(df[col], errors='coerce').isnull().sum()
                if non_numeric > 0:
                    validation_result['warnings'].append(f"Valores não numéricos em {col}: {non_numeric} registros")
        
        return validation_result
    
    def clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Limpa e processa os dados"""
        return self._validate_and_clean_data(df)
    
    def generate_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Gera resumo dos dados processados"""
        return self._generate_data_summary(df)

# Função de compatibilidade com código existente
def load_file(upload_file):
    """Função wrapper para manter compatibilidade"""
    loader = DataLoader()
    return loader.load_file(upload_file)
