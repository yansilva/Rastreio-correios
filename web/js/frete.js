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
// Erro de um campo de valor: texto no <p class="campo-erro"> (ligado por aria-describedby) e aria-invalid no campo
function mostrarErroDeCampo(campo, mensagem) {
    const aviso = document.getElementById(campo.id + '-erro');
    if (mensagem) {
        campo.setAttribute('aria-invalid', 'true');
    } else {
        campo.removeAttribute('aria-invalid');
    }
    if (aviso) { aviso.textContent = mensagem; }
}
function formatarReais(valor) {
    return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }).replace(/\s/g, ' ');
}
// Linhas da tabela (PC) pelo número do pedido: o cartão (celular) e a linha são filtrados juntos
function linhasPorPedido() {
    const mapa = {};
    document.querySelectorAll('.frete-tabela tbody tr[data-pedido]').forEach(tr => { mapa[tr.getAttribute('data-pedido')] = tr; });
    return mapa;
}
function aplicarFiltros() {
    const termo = normalizarTexto(document.getElementById('busca').value.trim().replace(/^#/, ''));
    const campoMin = document.getElementById('valMin');
    const campoMax = document.getElementById('valMax');
    const vazio = document.getElementById('filtroVazio');
    const countSpan = document.getElementById('filterCount');

    // Valor inválido (negativo ou mínimo acima do máximo): o filtro com problema é ignorado, a lista não fica vazia por um erro de digitação
    let minVal = parseFloat(campoMin.value);
    let maxVal = campoMax.value === '' ? NaN : parseFloat(campoMax.value);
    let erroMin = '';
    let erroMax = '';
    let maxInvalidaPorMin = false;
    if (!isNaN(minVal) && minVal < 0) { erroMin = 'Use um valor de 0 ou mais.'; minVal = NaN; }
    if (!isNaN(maxVal) && maxVal < 0) { erroMax = 'Use um valor de 0 ou mais.'; maxVal = NaN; }
    if (!isNaN(minVal) && !isNaN(maxVal) && minVal > maxVal) {
        erroMax = 'O valor máximo precisa ser maior que o mínimo (' + formatarReais(minVal) + ').';
        maxInvalidaPorMin = true;
        maxVal = NaN;
    }
    mostrarErroDeCampo(campoMin, erroMin);
    mostrarErroDeCampo(campoMax, erroMax);
    if (maxInvalidaPorMin) { campoMin.setAttribute('aria-invalid', 'true'); }
    const valorMinimo = isNaN(minVal) ? 0 : minVal;
    const valorMaximo = isNaN(maxVal) ? Infinity : maxVal;
    const filtraValor = valorMinimo > 0 || valorMaximo !== Infinity;

    const cards = document.querySelectorAll('.pedido-card');
    const linhas = linhasPorPedido();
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
        const mostra = casaBusca && val >= valorMinimo && val <= valorMaximo;
        const linha = linhas[card.getAttribute('data-pedido')];
        card.style.display = mostra ? '' : 'none';
        if (linha) { linha.style.display = mostra ? '' : 'none'; }
        if (mostra) {
            visiveis++;
            const m = parseFloat(card.getAttribute('data-menor'));
            if (!isNaN(m)) {
                if (menor === null || m < menor) { menor = m; numerosMenor = [card.getAttribute('data-pedido')]; }
                else if (m === menor) { numerosMenor.push(card.getAttribute('data-pedido')); }
            }
            if (card.getAttribute('data-longo') === '1') { longos++; }
        }
    });

    // Resumo reage ao filtro (sempre com os 3 cartões: sem pedido, "0", "—" e "0")
    document.getElementById('sumMostrados').textContent = visiveis;
    // "1 Pedido mostrado" no singular; "0" e "N" no plural
    const rotuloMostrados = document.getElementById('sumMostradosRotulo');
    if (rotuloMostrados) { rotuloMostrados.textContent = visiveis === 1 ? 'Pedido mostrado' : 'Pedidos mostrados'; }
    const rotuloCurto = document.getElementById('sumMostradosCurto');
    if (rotuloCurto) { rotuloCurto.textContent = visiveis === 1 ? 'Pedido' : 'Pedidos'; }
    document.getElementById('sumMenor').textContent = menor === null ? '—' : formatarReais(menor);
    const linkMenor = document.getElementById('sumMenorLink');
    const pedidoMenor = document.getElementById('sumMenorPedido');
    if (linkMenor && pedidoMenor) {
        pedidoMenor.textContent = '';
        pedidoMenor.removeAttribute('title');
        if (numerosMenor.length) {
            linkMenor.setAttribute('href', '#pedido-' + numerosMenor[0]);
            if (numerosMenor.length === 1) {
                pedidoMenor.textContent = ' \u00b7 ' + rotuloPedidos(numerosMenor);
            } else {
                // "6 pedidos" com os números no title e para o leitor de tela
                const lista = rotuloPedidos(numerosMenor).replace(/^Pedidos /, '');
                pedidoMenor.setAttribute('title', 'Pedidos ' + lista);
                pedidoMenor.appendChild(document.createTextNode(' \u00b7 ' + numerosMenor.length + ' pedidos'));
                const sr = document.createElement('span');
                sr.className = 'sr-only';
                sr.textContent = ': ' + lista;
                pedidoMenor.appendChild(sr);
            }
        } else {
            linkMenor.removeAttribute('href');
        }
    }
    document.getElementById('sumLongo').textContent = longos;

    if (termo || filtraValor) {
        countSpan.textContent = `Mostrando ${visiveis} de ${cards.length}`;
    } else {
        countSpan.textContent = '';
    }

    // Sem nenhuma linha visível a tabela some e aparece o estado vazio
    const tabela = document.querySelector('.table-wrapper');
    if (tabela) { tabela.style.display = cards.length > 0 && visiveis === 0 ? 'none' : ''; }
    if (cards.length > 0 && visiveis === 0) {
        // Serve para busca, valor ou os dois juntos
        const mensagem = 'Nenhum pedido encontrado com estes filtros.';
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

// Destaque de um pedido (link "Menor frete do lote" e alerta de prazo): a linha da tabela (PC) ou, no celular (linha
// escondida), o cartão; rola até ele, põe o foco e marca com .is-destacado
function destacarPedido(numero) {
    document.querySelectorAll('.is-destacado').forEach(el => el.classList.remove('is-destacado'));
    const linha = document.getElementById('pedido-' + numero);
    let alvo = linha;
    if (!alvo || alvo.offsetParent === null) {
        const cartoes = document.querySelectorAll('.pedido-card');
        alvo = Array.prototype.find.call(cartoes, c => c.getAttribute('data-pedido') === numero) || alvo;
    }
    if (!alvo || alvo.offsetParent === null) { return false; }
    alvo.classList.add('is-destacado');
    alvo.scrollIntoView({ block: 'center' });
    alvo.focus({ preventScroll: true });
    return true;
}
function numeroDoHash() {
    const m = /^#pedido-(.+)$/.exec(window.location.hash);
    if (!m) { return null; }
    try { return decodeURIComponent(m[1]); } catch (e) { return m[1]; }
}
document.getElementById('sumMenorLink').addEventListener('click', function (e) {
    const id = this.getAttribute('href');
    if (id && destacarPedido(id.replace(/^#pedido-/, ''))) { e.preventDefault(); }
});
// Alerta de prazo: opcoes_frete.html#pedido-N abre já no pedido (e vale também se a página já estava aberta)
window.addEventListener('hashchange', function () {
    const numero = numeroDoHash();
    if (numero) { destacarPedido(numero); }
});
(function () {
    const numero = numeroDoHash();
    if (numero) { destacarPedido(numero); }
})();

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
