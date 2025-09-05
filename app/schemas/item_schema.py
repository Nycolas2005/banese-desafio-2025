from pydantic import BaseModel, validator
from typing import List, Optional, Any
from enum import Enum

class StatusAprovacao(str, Enum):
    PENDENTE = "pendente"
    APROVADO = "aprovado"
    REJEITADO = "rejeitado"

class ItemCredito(BaseModel):
    """Modelo para validação de itens de crédito importados"""
    id: str
    empresa: str
    receita: float
    divida: float
    prazo_pagamento: int
    setor: str
    rating: Optional[str] = None
    noticias_recentes: Optional[str] = None
    status_aprovacao: StatusAprovacao = StatusAprovacao.PENDENTE
    observacoes: Optional[str] = None
    
    @validator('receita', 'divida')
    def validar_valores_positivos(cls, v):
        if v < 0:
            raise ValueError('Receita e dívida devem ser valores positivos')
        return v
    
    @validator('prazo_pagamento')
    def validar_prazo(cls, v):
        if v <= 0:
            raise ValueError('Prazo de pagamento deve ser maior que zero')
        return v
    
    @validator('empresa')
    def validar_empresa(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Nome da empresa é obrigatório')
        return v.strip()
    
    @validator('setor')
    def validar_setor(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Setor é obrigatório')
        return v.strip()

class ImportRequest(BaseModel):
    """Modelo para requisição de importação"""
    format: str  # 'json' ou 'xml'
    content_base64: str
    
class ExportRequest(BaseModel):
    """Modelo para requisição de exportação"""
    format: str  # 'json' ou 'xml'
    items: List[ItemCredito]
    apenas_aprovados: bool = True

class ImportResponse(BaseModel):
    """Modelo para resposta de importação"""
    items: List[ItemCredito]
    total_importados: int
    erros: List[str] = []
    avisos: List[str] = []

class ExportResponse(BaseModel):
    """Modelo para resposta de exportação"""
    filename: str
    mime_type: str
    content_base64: str
    total_exportados: int