# Assistente de Análise de Crédito

Sistema para análise automatizada de crédito empresarial com FastAPI.

## Funcionalidades

- Análise de crédito automatizada
- Suporte para JSON, XML e Excel
- Simulação de cenários
- Análise de documentos PDF
- Interface web
- API RESTful
- Integração com LLM

## Pré-requisitos

- Python 3.8+
- pip

## Instalação

1. Clone o repositório
```bash
git clone <url-do-repositorio>
cd assistente-credito
```

2. Instale as dependências
```bash
pip install -r requirements.txt
```

3. Execute o servidor
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

4. Acesse a aplicação
- Interface Web: http://localhost:8000
- Documentação da API: http://localhost:8000/docs

## Estrutura do Projeto

```
assistente-credito/
├── app/
│   ├── api/
│   │   └── routes.py          # Rotas da API
│   ├── services/
│   │   ├── analyzer.py        # Lógica de análise de crédito
│   │   ├── dataloader.py      # Carregamento de dados
│   │   ├── simulator.py       # Simulação de cenários
│   │   └── llm_integration.py # Integração com LLM
│   ├── utils/
│   │   └── credit_data_utils.py # Utilitários para dados
│   ├── static/
│   │   ├── index.html         # Interface web
│   │   └── app.js            # JavaScript frontend
│   └── main.py               # Aplicação principal
├── tests/                    # Testes automatizados
├── requirements.txt          # Dependências
└── README.md                # Este arquivo
```

## Como Usar

### Análise Individual

1. Acesse http://localhost:8000
2. Insira os dados da empresa na aba "Análise Individual"
3. Clique em "Analisar"

### Upload de Arquivos

1. Selecione arquivos JSON, XML ou Excel
2. Faça o upload e visualize os resultados

### Simulação de Cenários

1. Configure os parâmetros de ajuste
2. Execute a simulação

### Análise de PDF

1. Faça upload de documentos PDF
2. Visualize a análise automática

## API Endpoints

### Análise de Crédito
```http
POST /analyze
Content-Type: application/json

{
  "empresa": "Nome da Empresa",
  "receita_anual": 1000000,
  "divida_total": 200000,
  "prazo_pagamento": 30,
  "rating": "A",
  "setor": "Tecnologia"
}
```

### Upload de Arquivo
```http
POST /upload
Content-Type: multipart/form-data

file: [arquivo.json|arquivo.xml|arquivo.xlsx]
```

### Simulação
```http
POST /simulate
Content-Type: application/json

{
  "dados_empresa": {...},
  "cenario": {
    "receita_adjustment": 0.1,
    "divida_adjustment": -0.2,
    "prazo_adjustment": 15
  }
}
```

## Critérios de Análise

### Métricas
- Índice de Liquidez: Receita / Dívida
- Score de Prazo: Baseado no prazo de pagamento
- Score de Rating: Conversão de rating para pontuação
- Multiplicador de Setor: Ajuste baseado no risco setorial

### Decisões
- Aprovado: Score ≥ 70
- Em Revisão: Score entre 50-69
- Rejeitado: Score < 50

### Níveis de Risco
- Baixo: Score ≥ 80
- Médio: Score 60-79
- Alto: Score 40-59
- Muito Alto: Score < 40

## Testes

```bash
python -m pytest tests/
```

## Desenvolvimento

### Adicionando Novos Formatos

1. Implemente a lógica em `credit_data_utils.py`
2. Adicione suporte em `dataloader.py`
3. Atualize as rotas em `routes.py`

### Personalizando Critérios

Modifique os pesos em `analyzer.py`:

```python
rating_weights = {
    'AAA': 1.0, 'AA': 0.95, 'A': 0.9,
    'BBB': 0.8, 'BB': 0.7, 'B': 0.6,
    'CCC': 0.4, 'CC': 0.3, 'C': 0.2, 'D': 0.1
}
```

## Exemplos de Dados

### JSON
```json
{
  "empresa": "Tech Solutions Ltda",
  "receita_anual": 5000000,
  "divida_total": 800000,
  "prazo_pagamento": 45,
  "rating": "A",
  "setor": "Tecnologia"
}
```

### XML
```xml
<empresa>
  <nome>Tech Solutions Ltda</nome>
  <receita_anual>5000000</receita_anual>
  <divida_total>800000</divida_total>
  <prazo_pagamento>45</prazo_pagamento>
  <rating>A</rating>
  <setor>Tecnologia</setor>
</empresa>
```

## Contribuição

1. Faça um fork do projeto
2. Crie uma branch para sua feature
3. Commit suas mudanças
4. Push para a branch
5. Abra um Pull Request

## Licença

Este projeto está sob a licença MIT.

## Suporte

1. Verifique a documentação da API em `/docs`
2. Consulte os logs do servidor
3. Abra uma issue no repositório