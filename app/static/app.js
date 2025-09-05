const API_URL = 'http://localhost:8000';

function showTab(tabName) {
    const abas = document.querySelectorAll('.tab-content');
    for (let i = 0; i < abas.length; i++) {
        abas[i].classList.remove('active');
    }
    
    const botoes = document.querySelectorAll('.tab');
    for (let i = 0; i < botoes.length; i++) {
        botoes[i].classList.remove('active');
    }
    
    document.getElementById(tabName).classList.add('active');
    event.target.classList.add('active');
}

function mostrarCarregando(onde) {
    document.getElementById(onde).innerHTML = '<p>Carregando...</p>';
}

function mostrarErro(onde, mensagem) {
    document.getElementById(onde).innerHTML = '<p style="color: red;">Erro: ' + mensagem + '</p>';
}

function formatarDinheiro(valor) {
    return 'R$ ' + valor.toFixed(2).replace('.', ',');
}

function formatarPorcentagem(valor) {
    return valor.toFixed(2) + '%';
}

function getClasseDecisao(decisao) {
    if (decisao.toLowerCase().includes('aprovado')) {
        return 'approved';
    } else if (decisao.toLowerCase().includes('rejeitado')) {
        return 'rejected';
    } else {
        return 'review';
    }
}

// Mostrar resultado da análise
function mostrarResultadoAnalise(dados) {
    const analise = dados.analysis;
    
    let html = '<div class="result-card">';
    html += '<h3>Resultado - ' + analise.empresa + '</h3>';
    
    html += '<div class="decision ' + getClasseDecisao(analise.decisao) + '">';
    html += analise.decisao.toUpperCase();
    html += '</div>';
    
    html += '<p><strong>Score:</strong> ' + analise.score_credito.toFixed(2) + '</p>';
    html += '<p><strong>Risco:</strong> ' + analise.nivel_risco + '</p>';
    html += '<p><strong>Confiança:</strong> ' + formatarPorcentagem(analise.confianca) + '</p>';
    
    html += '<h4>Justificativa</h4>';
    html += '<p>' + analise.justificativa + '</p>';
    
    html += '<h4>Recomendações</h4>';
    html += '<ul>';
    for (let i = 0; i < analise.recomendacoes.length; i++) {
        html += '<li>' + analise.recomendacoes[i] + '</li>';
    }
    html += '</ul>';
    
    html += '</div>';
    return html;
}

// Mostrar resultado da simulação
function mostrarResultadoSimulacao(dados) {
    const resultado = dados.simulation_result;
    
    let html = '<div class="result-card">';
    html += '<h3>Simulação - ' + resultado.empresa + '</h3>';
    
    html += '<div class="decision ' + getClasseDecisao(resultado.decisao_final) + '">';
    html += resultado.decisao_final.toUpperCase();
    html += '</div>';
    
    html += '<p><strong>Receita Ajustada:</strong> ' + formatarDinheiro(resultado.receita_ajustada) + '</p>';
    html += '<p><strong>Dívida Ajustada:</strong> ' + formatarDinheiro(resultado.divida_ajustada) + '</p>';
    html += '<p><strong>Score Novo:</strong> ' + resultado.score_ajustado.toFixed(2) + '</p>';
    html += '<p><strong>Score Original:</strong> ' + resultado.score_original.toFixed(2) + '</p>';
    
    html += '<h4>Justificativa</h4>';
    html += '<p>' + resultado.justificativa + '</p>';
    
    html += '</div>';
    return html;
}

// Fazer análise de crédito
function analisarCredito() {
    // Pegar dados do formulário
    const empresa = document.getElementById('empresa').value;
    const receita = parseFloat(document.getElementById('receita_anual').value);
    const divida = parseFloat(document.getElementById('divida_total').value);
    const patrimonio = parseFloat(document.getElementById('patrimonio_liquido').value);
    const setor = document.getElementById('setor').value;
    const rating = document.getElementById('rating_atual').value;
    
    // Verificar se tem dados
    if (!empresa || !receita || !divida || !patrimonio) {
        mostrarErro('analysisResult', 'Preencha todos os campos');
        return;
    }
    
    mostrarCarregando('analysisResult');
    
    // Preparar dados
    const dados = {
        empresa: empresa,
        receita: receita,
        divida: divida,
        prazo_pagamento: 30, // Valor padrão
        setor: setor,
        rating: rating
    };
    
    // Fazer requisição
    fetch(API_URL + '/analyze', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(dados)
    })
    .then(function(response) {
        if (!response.ok) {
            throw new Error('Erro na análise');
        }
        return response.json();
    })
    .then(function(resultado) {
        document.getElementById('analysisResult').innerHTML = mostrarResultadoAnalise(resultado);
    })
    .catch(function(erro) {
        mostrarErro('analysisResult', erro.message);
    });
}

// Event listeners
document.addEventListener('DOMContentLoaded', function() {
    // Formulário de análise
    document.getElementById('analysisForm').addEventListener('submit', function(e) {
        e.preventDefault();
        analisarCredito();
    });
    
    // Formulário de simulação
    document.getElementById('simulationForm').addEventListener('submit', function(e) {
        e.preventDefault();
        simularCenario();
    });
    
    // Formulário de upload
    document.getElementById('uploadForm').addEventListener('submit', function(e) {
        e.preventDefault();
        fazerUpload();
    });

});

// Fazer simulação
function simularCenario() {
    // Pegar dados do formulário
    const empresa = document.getElementById('empresa_sim').value;
    const receita = parseFloat(document.getElementById('receita_anual_sim').value);
    const divida = parseFloat(document.getElementById('divida_total_sim').value);
    const patrimonio = parseFloat(document.getElementById('patrimonio_liquido_sim').value);
    const setor = document.getElementById('setor_sim').value;
    const rating = document.getElementById('rating_atual_sim').value;
    const ajusteReceita = parseFloat(document.getElementById('ajuste_receita').value) / 100;
    const ajusteDivida = parseFloat(document.getElementById('ajuste_divida').value) / 100;
    
    // Verificar se tem dados
    if (!empresa || !receita || !divida || !patrimonio) {
        mostrarErro('simulationResult', 'Preencha todos os campos');
        return;
    }
    
    mostrarCarregando('simulationResult');
    
    // Preparar dados
    const dados = {
        company_data: {
            empresa: empresa,
            receita: receita,
            divida: divida,
            prazo_pagamento: 30, // Valor padrão
            setor: setor,
            rating: rating
        },
        receita_adjustment: ajusteReceita,
        divida_adjustment: ajusteDivida,
        prazo_adjustment: 0
    };
    
    // Fazer requisição
    fetch(API_URL + '/simulate', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(dados)
    })
    .then(function(response) {
        if (!response.ok) {
            throw new Error('Erro na simulação');
        }
        return response.json();
    })
    .then(function(resultado) {
        document.getElementById('simulationResult').innerHTML = mostrarResultadoSimulacao(resultado);
    })
    .catch(function(erro) {
        mostrarErro('simulationResult', erro.message);
    });
}

// Fazer upload de múltiplos arquivos
function fazerUpload() {
    const fileInput = document.getElementById('file');
    if (!fileInput || !fileInput.files || fileInput.files.length === 0) {
        mostrarErro('uploadResult', 'Escolha pelo menos um arquivo');
        return;
    }
    
    const arquivos = Array.from(fileInput.files);
    mostrarCarregando('uploadResult');
    
    let resultadosHtml = '<div class="result-card">';
    resultadosHtml += '<h3>📁 Processamento de Múltiplos Arquivos</h3>';
    resultadosHtml += '<p><strong>Total de arquivos:</strong> ' + arquivos.length + '</p>';
    resultadosHtml += '</div>';
    
    // Processar cada arquivo sequencialmente
    processarArquivos(arquivos, 0, resultadosHtml);
}

// Função para processar arquivos sequencialmente
function processarArquivos(arquivos, indice, resultadosHtml) {
    if (indice >= arquivos.length) {
        document.getElementById('uploadResult').innerHTML = resultadosHtml;
        return;
    }
    
    const arquivo = arquivos[indice];
    const formData = new FormData();
    formData.append('file', arquivo);
    
    // Fazer upload do arquivo atual
    fetch(API_URL + '/ingest', {
        method: 'POST',
        body: formData
    })
    .then(function(response) {
        if (!response.ok) {
            throw new Error('Erro no upload do arquivo: ' + arquivo.name);
        }
        return response.json();
    })
    .then(function(resultado) {
        // Adicionar resultado do arquivo atual
        let html = '<div class="result-card" style="margin-top: 15px;">';
        html += '<h4>✅ Arquivo ' + (indice + 1) + '/' + arquivos.length + ': ' + arquivo.name + '</h4>';
        html += '<p><strong>Tamanho:</strong> ' + formatarTamanhoArquivo(arquivo.size) + '</p>';
        html += '<p><strong>Mensagem:</strong> ' + resultado.message + '</p>';
        html += '<p><strong>Total de linhas:</strong> ' + resultado.data_info.rows + '</p>';
        
        if (resultado.data_info.validation) {
            html += '<h5>Validação:</h5>';
            html += '<p>' + JSON.stringify(resultado.data_info.validation) + '</p>';
        }
        
        if (resultado.data_info.summary) {
            html += '<h5>Resumo dos dados:</h5>';
            html += '<p>' + JSON.stringify(resultado.data_info.summary) + '</p>';
        }
        
        html += '</div>';
        resultadosHtml += html;
        
        // Processar próximo arquivo
        processarArquivos(arquivos, indice + 1, resultadosHtml);
    })
    .catch(function(erro) {
        // Adicionar erro do arquivo atual
        let html = '<div class="result-card" style="margin-top: 15px; background: #f5e8e8; border-color: #d8a8a8;">';
        html += '<h4>❌ Erro no arquivo ' + (indice + 1) + '/' + arquivos.length + ': ' + arquivo.name + '</h4>';
        html += '<p><strong>Tamanho:</strong> ' + formatarTamanhoArquivo(arquivo.size) + '</p>';
        html += '<p><strong>Erro:</strong> ' + erro.message + '</p>';
        html += '</div>';
        resultadosHtml += html;
        
        // Continuar com próximo arquivo mesmo com erro
        processarArquivos(arquivos, indice + 1, resultadosHtml);
    });
}

// Função para formatar tamanho do arquivo
function formatarTamanhoArquivo(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Testar se a API está funcionando
function testarAPI() {
    fetch(API_URL + '/health')
    .then(function(response) {
        if (response.ok) {
            console.log('✅ API está funcionando');
        } else {
            console.log('⚠️ API com problemas');
        }
    })
    .catch(function(error) {
        console.log('❌ API não está acessível:', error);
    });
}

// Variáveis globais para importação
let dadosImportados = [];
let statusItens = {};

// Função para lidar com importação de arquivo
function handleFileImport(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = function(e) {
        const content = e.target.result;
        const contentBase64 = btoa(unescape(encodeURIComponent(content)));
        
        // Detectar formato
        let format;
        if (file.name.toLowerCase().endsWith('.xml')) {
            format = 'xml';
        } else if (file.name.toLowerCase().endsWith('.xlsx')) {
            format = 'excel';
        } else {
            format = 'json';
        }
        
        // Fazer upload
        mostrarCarregando('importResults');
        document.getElementById('importResults').style.display = 'block';
        document.getElementById('importError').style.display = 'none';
        
        fetch(API_URL + '/import/parse', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                format: format,
                content_base64: contentBase64
            })
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Erro ao processar arquivo');
            }
            return response.json();
        })
        .then(data => {
            dadosImportados = data.items;
            inicializarStatusItens();
            mostrarResultadosImportacao(data);
            criarTabelaRevisao();
        })
        .catch(error => {
            document.getElementById('importError').textContent = 'Erro: ' + error.message;
            document.getElementById('importError').style.display = 'block';
            document.getElementById('importResults').style.display = 'none';
        });
    };
    
    reader.readAsText(file);
}

// Inicializar status dos itens
function inicializarStatusItens() {
    statusItens = {};
    dadosImportados.forEach(item => {
        statusItens[item.id] = item.status_aprovacao || 'pendente';
    });
}

// Mostrar resultados da importação
function mostrarResultadosImportacao(data) {
    let html = '<div class="result-card">';
    html += '<h4>Resumo da Importação</h4>';
    html += '<p><strong>Total de itens:</strong> ' + data.total_importados + '</p>';
    
    if (data.erros && data.erros.length > 0) {
        html += '<p><strong>Erros:</strong> ' + data.erros.length + '</p>';
        html += '<ul>';
        data.erros.forEach(erro => {
            html += '<li style="color: #dc3545;">' + erro + '</li>';
        });
        html += '</ul>';
    }
    
    if (data.avisos && data.avisos.length > 0) {
        html += '<p><strong>Avisos:</strong> ' + data.avisos.length + '</p>';
        html += '<ul>';
        data.avisos.forEach(aviso => {
            html += '<li style="color: #856404;">' + aviso + '</li>';
        });
        html += '</ul>';
    }
    
    html += '</div>';
    document.getElementById('importSummary').innerHTML = html;
}

// Criar tabela de revisão
function criarTabelaRevisao() {
    let html = '<table class="review-table">';
    html += '<thead>';
    html += '<tr>';
    html += '<th class="checkbox-cell">Status</th>';
    html += '<th>ID</th>';
    html += '<th>Empresa</th>';
    html += '<th>Receita</th>';
    html += '<th>Dívida</th>';
    html += '<th>Setor</th>';
    html += '<th>Prazo</th>';
    html += '<th>Ações</th>';
    html += '</tr>';
    html += '</thead>';
    html += '<tbody>';
    
    dadosImportados.forEach(item => {
        const status = statusItens[item.id];
        html += '<tr>';
        html += '<td class="checkbox-cell">';
        html += '<span class="status-badge status-' + status + '">' + getStatusLabel(status) + '</span>';
        html += '</td>';
        html += '<td>' + item.id + '</td>';
        html += '<td>' + item.empresa + '</td>';
        html += '<td>' + formatarDinheiro(item.receita) + '</td>';
        html += '<td>' + formatarDinheiro(item.divida) + '</td>';
        html += '<td>' + item.setor + '</td>';
        html += '<td>' + item.prazo_pagamento + ' dias</td>';
        html += '<td class="action-buttons">';
        html += '<button class="btn-small btn-approve" onclick="alterarStatus(\'' + item.id + '\', \'aprovado\')">✅</button>';
        html += '<button class="btn-small btn-reject" onclick="alterarStatus(\'' + item.id + '\', \'rejeitado\')">❌</button>';
        html += '</td>';
        html += '</tr>';
    });
    
    html += '</tbody>';
    html += '</table>';
    
    document.getElementById('reviewTable').innerHTML = html;
}

// Obter label do status
function getStatusLabel(status) {
    switch(status) {
        case 'aprovado': return 'Aprovado';
        case 'rejeitado': return 'Rejeitado';
        case 'pendente': return 'Pendente';
        default: return 'Pendente';
    }
}

// Alterar status de um item
function alterarStatus(itemId, novoStatus) {
    statusItens[itemId] = novoStatus;
    
    // Atualizar o item nos dados importados
    const item = dadosImportados.find(i => i.id === itemId);
    if (item) {
        item.status_aprovacao = novoStatus;
    }
    
    criarTabelaRevisao();
}

// Aprovar todos os itens
function aprovarTodos() {
    dadosImportados.forEach(item => {
        statusItens[item.id] = 'aprovado';
        item.status_aprovacao = 'aprovado';
    });
    criarTabelaRevisao();
}

// Rejeitar todos os itens
function rejeitarTodos() {
    dadosImportados.forEach(item => {
        statusItens[item.id] = 'rejeitado';
        item.status_aprovacao = 'rejeitado';
    });
    criarTabelaRevisao();
}

// Exportar dados aprovados
function exportarDados() {
    const format = document.getElementById('exportFormat').value;
    const itensAprovados = dadosImportados.filter(item => item.status_aprovacao === 'aprovado');
    
    if (itensAprovados.length === 0) {
        alert('Nenhum item aprovado para exportar!');
        return;
    }
    
    fetch(API_URL + '/import/export', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            format: format,
            items: itensAprovados,
            apenas_aprovados: true
        })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Erro ao exportar dados');
        }
        return response.json();
    })
    .then(data => {
        // Fazer download do arquivo
        downloadBase64(data.filename, data.mime_type, data.content_base64);
        alert('Exportação concluída! ' + data.total_exportados + ' itens exportados.');
    })
    .catch(error => {
        alert('Erro ao exportar: ' + error.message);
    });
}

// Função para download de arquivo base64
function downloadBase64(filename, mimeType, base64Data) {
    const byteCharacters = atob(base64Data);
    const byteNumbers = new Array(byteCharacters.length);
    for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
    }
    const byteArray = new Uint8Array(byteNumbers);
    const blob = new Blob([byteArray], { type: mimeType });
    
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// Event listener para análise de PDF
document.getElementById('pdfAnalysisForm').addEventListener('submit', function(e) {
    e.preventDefault();
    analisarPDF();
});

// Event listener para análise de documento JSON/XML
document.getElementById('documentAnalysisForm').addEventListener('submit', function(e) {
    e.preventDefault();
    analisarDocumento();
});

// Event listener para simulação com documento JSON/XML
document.getElementById('documentSimulationForm').addEventListener('submit', function(e) {
    e.preventDefault();
    simularComDocumento();
});

// Função para analisar PDF
function analisarPDF() {
    const fileInput = document.getElementById('pdfFile');
    const file = fileInput.files[0];
    
    if (!file) {
        mostrarErro('pdfAnalysisResult', 'Selecione um arquivo PDF');
        return;
    }
    
    if (file.type !== 'application/pdf') {
        mostrarErro('pdfAnalysisResult', 'Arquivo deve ser um PDF');
        return;
    }
    
    mostrarCarregando('pdfAnalysisResult');
    
    const formData = new FormData();
    formData.append('file', file);
    
    fetch(API_URL + '/analyze/pdf', {
        method: 'POST',
        body: formData
    })
    .then(function(response) {
        if (!response.ok) {
            throw new Error('Erro na análise do PDF');
        }
        return response.json();
    })
    .then(function(resultado) {
        mostrarResultadoPDF(resultado);
    })
    .catch(function(error) {
        console.error('Erro:', error);
        mostrarErro('pdfAnalysisResult', 'Erro ao analisar PDF: ' + error.message);
    });
}

// Função para mostrar resultado da análise de PDF
function mostrarResultadoPDF(resultado) {
    let html = '<div class="result-card">';
    
    if (resultado.success) {
        html += '<h3>✅ Análise Concluída</h3>';
        html += '<div class="analysis-content">';
        html += '<pre style="white-space: pre-wrap; font-family: inherit; background: #f8f9fa; padding: 15px; border-radius: 5px; border-left: 4px solid #28a745;">';
        html += resultado.analysis || 'Análise não disponível';
        html += '</pre>';
        html += '</div>';
        
        if (resultado.confidence) {
            html += '<div class="confidence-meter">';
            html += '<label>Confiança da Análise:</label>';
            html += '<div class="confidence-bar">';
            html += '<div class="confidence-fill" style="width: ' + (resultado.confidence * 100) + '%"></div>';
            html += '</div>';
            html += '<span>' + Math.round(resultado.confidence * 100) + '%</span>';
            html += '</div>';
        }
    } else {
        html += '<h3>❌ Erro na Análise</h3>';
        html += '<p class="error">' + (resultado.error || 'Erro desconhecido') + '</p>';
    }
    
    html += '</div>';
    
    document.getElementById('pdfAnalysisResult').innerHTML = html;
}

// Função para analisar documento JSON/XML
function analisarDocumento() {
    const fileInput = document.getElementById('documentFile');
    const file = fileInput.files[0];
    
    if (!file) {
        mostrarErro('documentAnalysisResult', 'Selecione um arquivo JSON, XML ou Excel');
        return;
    }
    
    if (!file.name.toLowerCase().endsWith('.json') && !file.name.toLowerCase().endsWith('.xml') && !file.name.toLowerCase().endsWith('.xlsx')) {
        mostrarErro('documentAnalysisResult', 'Arquivo deve ser JSON, XML ou Excel (.xlsx)');
        return;
    }
    
    mostrarCarregando('documentAnalysisResult');
    
    const formData = new FormData();
    formData.append('file', file);
    
    fetch(API_URL + '/analyze/document', {
        method: 'POST',
        body: formData
    })
    .then(function(response) {
        if (!response.ok) {
            throw new Error('Erro na análise do documento');
        }
        return response.json();
    })
    .then(function(resultado) {
        mostrarResultadoDocumento(resultado, 'documentAnalysisResult');
    })
    .catch(function(error) {
        console.error('Erro:', error);
        mostrarErro('documentAnalysisResult', 'Erro ao analisar documento: ' + error.message);
    });
}

// Função para simular com documento JSON/XML
function simularComDocumento() {
    const fileInput = document.getElementById('simulationDocumentFile');
    const file = fileInput.files[0];
    
    if (!file) {
        mostrarErro('documentSimulationResult', 'Selecione um arquivo JSON, XML ou Excel');
        return;
    }
    
    if (!file.name.toLowerCase().endsWith('.json') && !file.name.toLowerCase().endsWith('.xml') && !file.name.toLowerCase().endsWith('.xlsx')) {
        mostrarErro('documentSimulationResult', 'Arquivo deve ser JSON, XML ou Excel (.xlsx)');
        return;
    }
    
    mostrarCarregando('documentSimulationResult');
    
    const formData = new FormData();
    formData.append('file', file);
    
    fetch(API_URL + '/simulate/document', {
        method: 'POST',
        body: formData
    })
    .then(function(response) {
        if (!response.ok) {
            throw new Error('Erro na simulação com documento');
        }
        return response.json();
    })
    .then(function(resultado) {
        mostrarResultadoSimulacaoDocumento(resultado);
    })
    .catch(function(error) {
        console.error('Erro:', error);
        mostrarErro('documentSimulationResult', 'Erro ao simular com documento: ' + error.message);
    });
}

// Função para mostrar resultado da análise de documento
function mostrarResultadoDocumento(resultado, elementId) {
    let html = '<div class="result-card">';
    
    if (resultado.success) {
        html += '<h3>✅ Análise Concluída - ' + resultado.filename + '</h3>';
        
        // Mostrar resumo dos dados extraídos
        if (resultado.data_summary) {
            html += '<div class="data-summary">';
            html += '<h4>📊 Dados Extraídos:</h4>';
            html += '<pre style="background: #f8f9fa; padding: 10px; border-radius: 5px; border-left: 4px solid #007bff;">';
            html += resultado.data_summary;
            html += '</pre>';
            html += '</div>';
        }
        
        // Mostrar resultado da análise
        if (resultado.analysis) {
            html += '<div class="analysis-result">';
            html += '<h4>🎯 Resultado da Análise:</h4>';
            html += '<div class="analysis-details">';
            html += '<p><strong>Score de Crédito:</strong> ' + resultado.analysis.score_credito + '</p>';
            html += '<p><strong>Nível de Risco:</strong> <span class="risk-' + resultado.analysis.nivel_risco.toLowerCase() + '">' + resultado.analysis.nivel_risco + '</span></p>';
            html += '<p><strong>Decisão:</strong> <span class="decision-' + resultado.analysis.decisao.toLowerCase() + '">' + resultado.analysis.decisao + '</span></p>';
            html += '<p><strong>Justificativa:</strong> ' + resultado.analysis.justificativa + '</p>';
            
            if (resultado.analysis.recomendacoes && resultado.analysis.recomendacoes.length > 0) {
                html += '<div class="recommendations">';
                html += '<h5>💡 Recomendações:</h5>';
                html += '<ul>';
                resultado.analysis.recomendacoes.forEach(function(rec) {
                    html += '<li>' + rec + '</li>';
                });
                html += '</ul>';
                html += '</div>';
            }
            html += '</div>';
            html += '</div>';
        }
        
        // Mostrar avisos se houver
        if (resultado.warnings && resultado.warnings.length > 0) {
            html += '<div class="warnings">';
            html += '<h4>⚠️ Avisos:</h4>';
            html += '<ul>';
            resultado.warnings.forEach(function(warning) {
                html += '<li>' + warning + '</li>';
            });
            html += '</ul>';
            html += '</div>';
        }
    } else {
        html += '<h3>❌ Erro na Análise</h3>';
        html += '<p class="error">' + (resultado.error || 'Erro desconhecido') + '</p>';
        
        if (resultado.warnings && resultado.warnings.length > 0) {
            html += '<div class="warnings">';
            html += '<h4>⚠️ Avisos:</h4>';
            html += '<ul>';
            resultado.warnings.forEach(function(warning) {
                html += '<li>' + warning + '</li>';
            });
            html += '</ul>';
            html += '</div>';
        }
    }
    
    html += '</div>';
    
    document.getElementById(elementId).innerHTML = html;
}

// Função para mostrar resultado da simulação com documento
function mostrarResultadoSimulacaoDocumento(resultado) {
    let html = '<div class="result-card">';
    
    if (resultado.success) {
        html += '<h3>✅ Simulação Concluída - ' + resultado.filename + '</h3>';
        
        // Mostrar dados base
        if (resultado.base_data) {
            html += '<div class="base-data">';
            html += '<h4>📊 Dados Base:</h4>';
            html += '<p><strong>Empresa:</strong> ' + resultado.base_data.empresa + '</p>';
            html += '<p><strong>Receita:</strong> R$ ' + Number(resultado.base_data.receita).toLocaleString('pt-BR', {minimumFractionDigits: 2}) + '</p>';
            html += '<p><strong>Dívida:</strong> R$ ' + Number(resultado.base_data.divida).toLocaleString('pt-BR', {minimumFractionDigits: 2}) + '</p>';
            html += '<p><strong>Setor:</strong> ' + resultado.base_data.setor + '</p>';
            html += '</div>';
        }
        
        // Mostrar cenários
        if (resultado.scenarios && resultado.scenarios.length > 0) {
            html += '<div class="scenarios">';
            html += '<h4>🎯 Cenários Simulados:</h4>';
            
            resultado.scenarios.forEach(function(scenario) {
                html += '<div class="scenario-card" style="margin: 10px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px;">';
                html += '<h5>' + scenario.scenario_name + '</h5>';
                html += '<p><strong>Variação Receita:</strong> ' + scenario.receita_variation + '%</p>';
                html += '<p><strong>Variação Dívida:</strong> ' + scenario.divida_variation + '%</p>';
                html += '<p><strong>Nova Receita:</strong> R$ ' + Number(scenario.new_receita).toLocaleString('pt-BR', {minimumFractionDigits: 2}) + '</p>';
                html += '<p><strong>Nova Dívida:</strong> R$ ' + Number(scenario.new_divida).toLocaleString('pt-BR', {minimumFractionDigits: 2}) + '</p>';
                html += '<p><strong>Score:</strong> ' + scenario.score_credito + '</p>';
                html += '<p><strong>Risco:</strong> <span class="risk-' + scenario.nivel_risco.toLowerCase() + '">' + scenario.nivel_risco + '</span></p>';
                html += '<p><strong>Decisão:</strong> <span class="decision-' + scenario.decisao.toLowerCase() + '">' + scenario.decisao + '</span></p>';
                html += '<p><strong>Justificativa:</strong> ' + scenario.justificativa + '</p>';
                html += '</div>';
            });
            
            html += '</div>';
        }
        
        // Mostrar avisos se houver
        if (resultado.warnings && resultado.warnings.length > 0) {
            html += '<div class="warnings">';
            html += '<h4>⚠️ Avisos:</h4>';
            html += '<ul>';
            resultado.warnings.forEach(function(warning) {
                html += '<li>' + warning + '</li>';
            });
            html += '</ul>';
            html += '</div>';
        }
    } else {
        html += '<h3>❌ Erro na Simulação</h3>';
        html += '<p class="error">' + (resultado.error || 'Erro desconhecido') + '</p>';
    }
    
    html += '</div>';
    
    document.getElementById('documentSimulationResult').innerHTML = html;
}

// Testar API quando a página carregar
testarAPI();