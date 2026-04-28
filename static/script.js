function buscarLocais() {
    // Apanha o que o utilizador digitou e transforma em minúsculas
    let termoBusca = document.getElementById('busca').value.toLowerCase();
    
    // Apanha todos os cartões de doação do ecrã
    let cartoes = document.getElementsByClassName('cartao');
    
    // Passa por cada cartão verificando se o texto bate certo com a pesquisa
    for (let i = 0; i < cartoes.length; i++) {
        let textoCartao = cartoes[i].innerText.toLowerCase();
        
        if (textoCartao.includes(termoBusca)) {
            // Se encontrar, mostra o cartão mantendo o formato flexível
            cartoes[i].style.display = "flex"; 
        } else {
            // Se não encontrar, esconde o cartão
            cartoes[i].style.display = "none";
        }
    }
}

// (Mantenha sua função buscarLocais aqui em cima...)

// --- ACESSIBILIDADE ---

// 1. Modo Escuro
function toggleDarkMode() {
    document.body.classList.toggle('dark-mode');
    const isDark = document.body.classList.contains('dark-mode');
    // Salva a preferência no navegador do usuário
    localStorage.setItem('darkMode', isDark ? 'enabled' : 'disabled');
}

// 2. Tamanho da Fonte (Baixa Visão)
let tamanhoFonteAtual = 100; // Porcentagem base
function alterarTamanhoFonte(acao) {
    if (acao === 'aumentar' && tamanhoFonteAtual < 130) {
        tamanhoFonteAtual += 10;
    } else if (acao === 'diminuir' && tamanhoFonteAtual > 90) {
        tamanhoFonteAtual -= 10;
    } else if (acao === 'normal') {
        tamanhoFonteAtual = 100;
    }
    document.body.style.fontSize = tamanhoFonteAtual + '%';
    localStorage.setItem('tamanhoFonte', tamanhoFonteAtual);
}

// 3. Aplica as preferências salvas assim que a página carrega
document.addEventListener('DOMContentLoaded', () => {
    // Verifica Modo Escuro
    if (localStorage.getItem('darkMode') === 'enabled') {
        document.body.classList.add('dark-mode');
    }
    // Verifica Tamanho da Fonte
    const fonteSalva = localStorage.getItem('tamanhoFonte');
    if (fonteSalva) {
        tamanhoFonteAtual = parseInt(fonteSalva);
        document.body.style.fontSize = tamanhoFonteAtual + '%';
    }
});

// Fica à escuta de cada tecla que o utilizador prime na barra de busca
document.getElementById('busca').addEventListener('keyup', buscarLocais);

// --- API ViaCEP (Busca de Endereço Automática) ---
function buscarCEP(cep) {
    cep = cep.replace(/\D/g, '');
    
    if (cep.length === 8) {
        document.getElementById('rua').value = "Buscando endereço...";
        
        fetch(`https://viacep.com.br/ws/${cep}/json/`)
            .then(response => response.json())
            .then(data => {
                if (!data.erro) {
                    // Preenche apenas os dados da rua, bairro e cidade
                    document.getElementById('rua').value = `${data.logradouro}, ${data.bairro}, ${data.localidade} - ${data.uf}`;
                    
                    // Magia de UX: Joga o teclado do celular direto pro campo de número!
                    document.getElementById('numero').focus();
                } else {
                    document.getElementById('rua').value = "CEP não encontrado.";
                }
            })
            .catch(error => {
                document.getElementById('rua').value = "Erro ao buscar CEP.";
            });
    }
}

// --- MÁSCARA DE TELEFONE AUTOMÁTICA ---
function aplicarMascaraTelefone(input) {
    // 1. Remove tudo o que não for número (letras, espaços, símbolos)
    let valor = input.value.replace(/\D/g, '');
    
    // 2. Coloca os parênteses em volta dos 2 primeiros dígitos (DDD)
    valor = valor.replace(/^(\d{2})(\d)/g, '($1) $2');
    
    // 3. Coloca o hífen antes dos últimos 4 dígitos 
    // (Funciona tanto para fixo com 8 dígitos quanto celular com 9 dígitos)
    valor = valor.replace(/(\d)(\d{4})$/, '$1-$2');
    
    // 4. Devolve o valor formatado para a caixinha de texto
    input.value = valor;
}

// --- CARROSSEL AUTOMÁTICO DAS CAMPANHAS ---
document.addEventListener("DOMContentLoaded", function() {
    let slides = document.querySelectorAll('.slide-campanha');
    
    // Só ativa o carrossel se houver mais de 1 campanha registrada
    if (slides.length > 1) { 
        let indexAtual = 0;
        
        setInterval(() => {
            // 1. Remove a classe 'ativo' da campanha atual para escondê-la
            slides[indexAtual].classList.remove('ativo');
            
            // 2. Calcula qual é o próximo slide (se chegar no final, volta para o 0)
            indexAtual = (indexAtual + 1) % slides.length;
            
            // 3. Adiciona a classe 'ativo' na nova campanha para ela aparecer
            slides[indexAtual].classList.add('ativo');
            
        }, 5000); // 5000 milissegundos = Muda a cada 5 segundos
    }
});