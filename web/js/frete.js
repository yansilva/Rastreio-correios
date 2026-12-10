/**
 * Página de Frete: tema, busca e filtro de valor, resumo reativo e atalhos de teclado.
 * Carregada no fim do <body> de opcoes_frete.html (os elementos já existem).
 */
// Lógica de Tema
function lerTema() {
    try { return localStorage.getItem('theme') || 'light'; } catch (e) { return 'light'; }
}
function setTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    try { localStorage.setItem('theme', theme); } catch (e) { /* sem persistência */ }
}
function toggleTheme() {
    setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
}
setTheme(lerTema());

// Placeholder da busca: frase curta só no celular, frase completa no desktop (mesma regra do painel)
(function() {
    const busca = document.getElementById('busca');
    if (!busca || !window.matchMedia) return;
    const telaPequena = window.matchMedia('(max-width: 640px)');
    const ajustarPlaceholder = function() {
        const curto = busca.getAttribute('data-placeholder-curto');
        const longo = busca.getAttribute('data-placeholder-longo');
        const texto = telaPequena.matches && curto ? curto : longo;
        if (texto) busca.placeholder = texto;
    };
    ajustarPlaceholder();
    if (telaPequena.addEventListener) telaPequena.addEventListener('change', ajustarPlaceholder);
})();

// Lógica de Filtro: busca de texto e intervalo de valor, combinados
function rotuloPedidos(numeros) {
    if (numeros.length === 1) { return 'Pedido #' + numeros[0]; }
    return 'Pedidos #' + numeros.slice(0, -1).join(', #') + ' e #' + numeros[numeros.length - 1];
}
function normalizarTexto(texto) {
    return texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
}
function aplicarFiltros() {
    const termo = normalizarTexto(document.getElementById('busca').value.trim().replace(/^#/, ''));
    const minVal = parseFloat(document.getElementById('valMin').value) || 0;
    const maxInput = document.getElementById('valMax').value;
    const maxVal = maxInput ? parseFloat(maxInput) : Infinity;
    const aviso = document.getElementById('filterAviso');
    const vazio = document.getElementById('filtroVazio');
    const countSpan = document.getElementById('filterCount');

    const cards = document.querySelectorAll('.pedido-card');
    const invertido = minVal > maxVal;
    let visiveis = 0;
    let menor = null;
    let numerosMenor = [];
    let longos = 0;

    cards.forEach(card => {
        const val = parseFloat(card.getAttribute('data-valor')) || 0;
        const textoCard = normalizarTexto(card.getAttribute('data-pedido') + ' ' + card.getAttribute('data-busca'));
        // Busca só de números (CPF/CNPJ, pedido): compara também sem pontos, traços e barras
        const soNumeros = /^[\d.\-\/\s]+$/.test(termo) && termo.replace(/\D/g, '').length >= 3;
        const casaBusca = !termo || textoCard.includes(termo) ||
            (soNumeros && textoCard.replace(/[.\-\/]/g, '').includes(termo.replace(/[.\-\/\s]/g, '')));
        // Intervalo invertido: não filtra valor, só avisa
        if (casaBusca && (invertido || (val >= minVal && val <= maxVal))) {
            card.style.display = '';
            visiveis++;
            const m = parseFloat(card.getAttribute('data-menor'));
            if (!isNaN(m)) {
                if (menor === null || m < menor) { menor = m; numerosMenor = [card.getAttribute('data-pedido')]; }
                else if (m === menor) { numerosMenor.push(card.getAttribute('data-pedido')); }
            }
            if (card.getAttribute('data-longo') === '1') { longos++; }
        } else {
            card.style.display = 'none';
        }
    });

    // Resumo reage ao filtro
    document.getElementById('sumMostrados').textContent = visiveis;
    document.getElementById('sumMenor').textContent = menor === null ? '—'
        : menor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }).replace(/\s/g, ' ');
    const linkMenor = document.getElementById('sumMenorLink');
    const pedidoMenor = document.getElementById('sumMenorPedido');
    if (linkMenor && pedidoMenor) {
        if (numerosMenor.length) {
            linkMenor.setAttribute('href', '#pedido-' + numerosMenor[0]);
            pedidoMenor.textContent = ' · ' + rotuloPedidos(numerosMenor);
        } else {
            linkMenor.removeAttribute('href');
            pedidoMenor.textContent = '';
        }
    }
    document.getElementById('sumLongo').textContent = longos;
    const cardLongo = document.getElementById('sumLongoCard');
    if (cardLongo) { cardLongo.hidden = longos === 0; }

    aviso.textContent = invertido ? 'O mínimo é maior que o máximo.' : '';

    if (termo || ((minVal > 0 || maxInput) && !invertido)) {
        countSpan.textContent = `Mostrando ${visiveis} de ${cards.length}`;
    } else {
        countSpan.textContent = '';
    }

    if (cards.length > 0 && visiveis === 0) {
        const mensagem = termo ? 'Nenhum pedido encontrado para esta busca.' : 'Nenhum pedido neste intervalo de valor.';
        vazio.innerHTML = '<div class="empty-state filtro-vazio">' +
            '<p>' + mensagem + '</p>' +
            '<button type="button" class="btn-limpar">Limpar filtro</button>' +
            '</div>';
    } else {
        vazio.innerHTML = '';
    }
}
function limparFiltro() {
    document.getElementById('busca').value = '';
    document.getElementById('valMin').value = '';
    document.getElementById('valMax').value = '';
    aplicarFiltros();
    // O foco volta ao campo de busca (o primeiro da barra de filtros)
    document.getElementById('busca').focus();
}

// Link "Menor frete do lote": depois da rolagem do navegador, o foco vai para o cartão de destino
document.getElementById('sumMenorLink').addEventListener('click', function () {
    const id = this.getAttribute('href');
    const alvo = id ? document.querySelector(id) : null;
    if (alvo) { alvo.focus({ preventScroll: true }); }
});

// Atalhos: "/" foca a busca (fora de campos de texto) e Esc limpa a busca
document.addEventListener('keydown', function (e) {
    const busca = document.getElementById('busca');
    const digitando = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);
    if (e.key === '/' && !digitando && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        busca.focus();
    } else if (e.key === 'Escape' && document.activeElement === busca && busca.value) {
        busca.value = '';
        aplicarFiltros();
    }
});

// Eventos ligados aqui (sem atributos on...= no HTML, para a página aceitar script-src 'self')
const botaoTema = document.getElementById('btnTema');
if (botaoTema) { botaoTema.addEventListener('click', toggleTheme); }
['busca', 'valMin', 'valMax'].forEach(id => {
    const campo = document.getElementById(id);
    if (campo) { campo.addEventListener('input', aplicarFiltros); }
});
// "Limpar filtro" é criado por aplicarFiltros: o clique é tratado no contêiner do estado vazio
document.getElementById('filtroVazio').addEventListener('click', function (e) {
    if (e.target.closest('.btn-limpar')) { limparFiltro(); }
});
