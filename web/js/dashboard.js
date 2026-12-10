/**
 * Busca Instantânea, Filtros por Status e Interações do Dashboard.
 */

var activeStatusFilter = null;
var currentSearchTerm = '';
var initialRenderDone = false;

// Rótulos amigáveis para exibição de filtros
var STATUS_LABELS = {
    'nao_enviado': 'Não enviados',
    'em_transito': 'Em trânsito',
    'saiu_para_entrega': 'Saiu para entrega',
    'entregue': 'Entregues',
    'atrasado': 'Atrasados',
    'aguardando_retirada': 'Aguardando retirada',
    'com_aviso': 'Com aviso',
    'devolvido': 'Devolvidos ao Remetente',
};

function updateClearButton() {
    var btn = document.getElementById('btnClearFilter');
    if (!btn) return;
    if (activeStatusFilter || currentSearchTerm.trim()) {
        btn.classList.add('visible');
    } else {
        btn.classList.remove('visible');
    }
}

// Título do estado vazio que é boa notícia (a única variante verde): nenhum pedido com aviso dos Correios.
// Os demais filtros vazios usam "Nenhum pedido neste filtro" (ver preencherVazio)
var MENSAGENS_VAZIO = {
    'com_aviso': 'Nenhum pedido em aberto com aviso dos Correios.',
};

// Estado vazio padrão (.empty-state, DESIGN.md): ícone, título e a ação "Limpar busca" ou "Limpar filtros". Busca sem resultado nunca é
// verde (não achar não é bom nem ruim); só "nenhum pedido com aviso" é boa notícia. Tudo por textContent/createElement.
function preencherVazio(caixa, termo) {
    var boaNoticia = !termo && activeStatusFilter === 'com_aviso';
    var titulo;
    if (termo) {
        // Mostra o que o operador digitou (com a caixa original), não a versão minúscula usada na comparação
        titulo = 'Nenhum pedido encontrado para “' + (currentSearchTerm.trim() || termo) + '”';
    } else if (boaNoticia) {
        titulo = MENSAGENS_VAZIO.com_aviso;
    } else {
        titulo = 'Nenhum pedido neste filtro';
    }
    var icone = termo ? 'i-search' : (boaNoticia ? 'i-check-circle' : 'i-search');
    while (caixa.firstChild) caixa.removeChild(caixa.firstChild);
    caixa.classList.add('empty-state', 'filtro-vazio');
    caixa.classList.toggle('empty-state-ok', boaNoticia);

    var icoNo = document.createElement('span');
    icoNo.className = 'empty-icon';
    var NS = 'http://www.w3.org/2000/svg';
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('class', 'icon');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    var uso = document.createElementNS(NS, 'use');
    uso.setAttribute('href', '#' + icone);
    svg.appendChild(uso);
    icoNo.appendChild(svg);
    var h = document.createElement('h2');
    h.className = 'empty-titulo';
    h.textContent = titulo;
    caixa.appendChild(icoNo);
    caixa.appendChild(h);

    if (termo || activeStatusFilter) {
        var acoes = document.createElement('div');
        acoes.className = 'empty-acoes';
        var botao = document.createElement('button');
        botao.type = 'button';
        botao.className = 'btn-limpar';
        botao.textContent = termo ? 'Limpar busca' : 'Limpar filtros';
        botao.addEventListener('click', termo ? limparBusca : clearAllFilters);
        acoes.appendChild(botao);
        caixa.appendChild(acoes);
    }
}

function limparBusca() {
    currentSearchTerm = '';
    var campo = document.getElementById('searchInput');
    if (campo) {
        campo.value = '';
        campo.focus();
    }
    salvarFiltro();
    applyFilters();
}

// Visão em tabela: uma linha por pedido visível, ordenável pelos cabeçalhos, com ações por linha
var listaPedidos = null;
var ordemTabela = { chave: 'ordem', dir: 1 };
var COLUNAS_TABELA = [
    { chave: 'pedido', rotulo: 'Pedido' },
    { chave: 'cliente', rotulo: 'Cliente' },
    { chave: 'rastreio', rotulo: 'Rastreio' },
    { chave: 'status', rotulo: 'Status' },
    { chave: 'idade', rotulo: 'Último evento' },
    { chave: 'tiny', rotulo: 'Tiny' },
];

// Visão ativa: o controle segmentado da linha da lista mostra qual está em uso (aria-pressed)
var visaoAtiva = 'cartoes';

function marcarVisao(modo) {
    document.querySelectorAll('.view-switch [data-view]').forEach(function(botao) {
        marcarPressionado(botao, botao.getAttribute('data-view') === modo);
    });
}

function definirVisao(modo) {
    if (!listaPedidos) return;
    visaoAtiva = modo;
    marcarVisao(modo);
    listaPedidos.classList.toggle('is-compact', modo === 'compacta');
    listaPedidos.hidden = modo === 'tabela';
    // Selo "Aviso" só nas visões Compacta e Tabela: na de cartões o aviso já aparece na própria linha
    sincronizarSelosAviso(modo !== 'cartoes');
    // Na tabela a ordem vem dos cabeçalhos: o select "Ordenar por" some para não haver dois controles de ordem
    document.body.classList.toggle('view-tabela', modo === 'tabela');
    // Na compacta o histórico fica escondido (CSS): o controle "Expandir históricos" também some ali
    document.body.classList.toggle('view-compacta', modo === 'compacta');
    var envoltorio = document.getElementById('ordersTableWrap');
    if (modo === 'tabela') {
        if (!envoltorio) {
            envoltorio = document.createElement('div');
            envoltorio.id = 'ordersTableWrap';
            envoltorio.className = 'table-wrapper orders-table-wrap';
            listaPedidos.parentNode.insertBefore(envoltorio, listaPedidos);
        }
        envoltorio.hidden = false;
        atualizarTabela();
    } else if (envoltorio) {
        envoltorio.hidden = true;
    }
    // O grupo "aguardando postagem" existe só nos Cartões e na Compacta
    atualizarGrupoPostagem();
}

function textoDe(elemento) {
    return elemento ? elemento.textContent.replace(/\s+/g, ' ').trim() : '';
}

// Aviso dos Correios: nas visões Compacta e Tabela, o cartão com aviso ganha um selo curto "Aviso" depois do
// selo de status. O texto completo vai no title e num .sr-only (o selo sozinho não diz o que é o aviso).
function criarSeloAviso(texto) {
    var selo = document.createElement('span');
    selo.className = 'badge badge-purple badge-aviso';
    selo.textContent = 'Aviso';
    selo.setAttribute('title', texto);
    var descricao = document.createElement('span');
    descricao.className = 'sr-only';
    descricao.textContent = 'Aviso dos Correios: ' + texto;
    return [selo, descricao];
}

function sincronizarSelosAviso(mostrar) {
    document.querySelectorAll('.order-card[data-aviso="1"]').forEach(function(card) {
        var seloAntigo = card.querySelector('.badge-aviso');
        if (seloAntigo) {
            var descricaoAntiga = seloAntigo.nextElementSibling;
            if (descricaoAntiga && descricaoAntiga.classList.contains('sr-only')) descricaoAntiga.parentNode.removeChild(descricaoAntiga);
            seloAntigo.parentNode.removeChild(seloAntigo);
        }
        var seloStatus = card.querySelector('.badge');
        if (!mostrar || !seloStatus) return;
        // Depois do selo de status e da descrição dele (.sr-only), para a leitura seguir: status, aviso
        var ancora = seloStatus.nextElementSibling;
        if (!(ancora && ancora.classList.contains('sr-only'))) ancora = seloStatus;
        // Se houver a linha de atraso (Saiu para entrega), o aviso vem depois dela: o atraso é mais urgente
        if (ancora.nextElementSibling && ancora.nextElementSibling.classList.contains('order-atraso')) ancora = ancora.nextElementSibling;
        var partes = criarSeloAviso(textoDe(card.querySelector('.order-aviso-texto')));
        ancora.insertAdjacentElement('afterend', partes[0]);
        partes[0].insertAdjacentElement('afterend', partes[1]);
    });
}

// Endereço de retirada: a Tabela mostra só a forma curta ("Retirar em Centro, Campinas/SP"), montada a partir dos spans do
// cartão; o endereço inteiro (data-copy do botão) vai no title e num .sr-only. Sem endereço no cartão, devolve null.
function retiradaDoCartao(card) {
    var bloco = card.querySelector('.order-retirada');
    if (!bloco) return null;
    var bairro = textoDe(bloco.querySelector('.order-retirada-bairro'));
    var cidade = textoDe(bloco.querySelector('.order-retirada-cidade'));
    var partes = [bairro, cidade].filter(Boolean);
    var botao = bloco.querySelector('.btn-copy-endereco');
    var completo = botao ? botao.getAttribute('data-copy') || '' : '';
    if (!partes.length && !completo) return null;
    // Só cidade e UF: a forma curta já diz tudo. Sem title nem .sr-only, para o leitor de tela não ouvir a cidade duas vezes
    if (!bairro) completo = '';
    return { curta: 'Retirar em ' + partes.join(', '), completo: completo };
}

function linhasDaTabela() {
    var linhas = [];
    document.querySelectorAll('.order-card:not(.order-hidden)').forEach(function(card) {
        var dias = parseFloat(card.getAttribute('data-idade'));
        var tiny = textoDe(card.querySelector('.order-tiny-status')).replace(/^Situação no Tiny:\s*/, '');
        var selo = card.querySelector('.badge');
        linhas.push({
            card: card,
            ordem: Number(card.getAttribute('data-ordem')) || 0,
            pedido: parseFloat(card.getAttribute('data-pedido')),
            cliente: card.getAttribute('data-cliente') || '',
            rastreio: card.getAttribute('data-rastreio') || '',
            status: textoDe(selo),
            urgencia: urgenciaDe(card),
            classeSelo: selo ? selo.className : 'badge',
            avisoTexto: card.getAttribute('data-aviso') === '1' ? textoDe(card.querySelector('.order-aviso-texto')) : null,
            // Atraso de "Saiu para entrega": a linha vai abaixo do selo na Tabela (cópia do nó, com ícone e classe de urgência)
            atrasoNo: card.querySelector('.order-atraso') ? card.querySelector('.order-atraso').cloneNode(true) : null,
            retirada: retiradaDoCartao(card),
            idade: isNaN(dias) ? null : dias,
            idadeTexto: textoDe(card.querySelector('.order-age')) || '—',
            tiny: tiny,
        });
    });
    return linhas;
}

// Prioridade do status na ordenação (a mesma ordem de urgência do servidor): quem pede ação vem primeiro
var URGENCIA_STATUS = { aguardando_retirada: 0, atrasado: 1, sem_postagem: 2, em_transito: 3, nao_enviado: 4, devolvido: 5, entregue: 6 };

function urgenciaDe(card) {
    if (/sem postagem/i.test(textoDe(card.querySelector('.badge')))) return URGENCIA_STATUS.sem_postagem;
    var melhor = 99;
    (card.getAttribute('data-status') || '').split(/\s+/).forEach(function(token) {
        if (URGENCIA_STATUS[token] !== undefined && URGENCIA_STATUS[token] < melhor) melhor = URGENCIA_STATUS[token];
    });
    return melhor;
}

function compararLinhas(a, b) {
    var chave = ordemTabela.chave === 'status' ? 'urgencia' : ordemTabela.chave;
    var va = a[chave], vb = b[chave];
    var vazioA = va === null || va === undefined || va === '' || (typeof va === 'number' && isNaN(va));
    var vazioB = vb === null || vb === undefined || vb === '' || (typeof vb === 'number' && isNaN(vb));
    if (vazioA || vazioB) return vazioA === vazioB ? a.ordem - b.ordem : (vazioA ? 1 : -1);
    var resultado = typeof va === 'number' ? va - vb : String(va).localeCompare(String(vb), 'pt-BR', { sensitivity: 'base', numeric: true });
    return (resultado * ordemTabela.dir) || (a.ordem - b.ordem);
}

function ordenarTabelaPor(chave) {
    if (ordemTabela.chave === chave) {
        ordemTabela.dir = -ordemTabela.dir;
    } else {
        ordemTabela = { chave: chave, dir: 1 };
    }
    atualizarTabela();
    // A tabela é reconstruída: o foco volta ao cabeçalho que o teclado acabou de usar
    var cabecalhos = document.querySelectorAll('#ordersTableWrap .th-sort');
    COLUNAS_TABELA.forEach(function(coluna, i) {
        if (coluna.chave === chave && cabecalhos[i]) cabecalhos[i].focus();
    });
}

function verCartao(card) {
    // Não grava a preferência: a visão escolhida pelo operador continua salva
    definirVisao('cartoes');
    // Cartão dentro do grupo recolhido: abre o grupo antes de rolar e focar (grava a preferência como aberto)
    if (getComputedStyle(card).display === 'none' && card.getAttribute('data-grupo') === 'aguardando-postagem') {
        definirGrupoPostagem(true);
        atualizarGrupoPostagem();
    }
    // Rolagem suave só para quem não pediu menos movimento
    var menosMovimento = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    card.scrollIntoView({ block: 'start', behavior: menosMovimento ? 'auto' : 'smooth' });
    // O foco vai para o título do cartão (e não para o cartão inteiro), que é o que o leitor de tela anuncia
    var titulo = card.querySelector('.order-title') || card;
    titulo.setAttribute('tabindex', '-1');
    titulo.focus({ preventScroll: true });
    // Destaque de 1,6 s: anel (classe is-destacado) que some com a transição padrão; com movimento reduzido, some sem transição
    card.classList.add('is-destacado');
    setTimeout(function() { card.classList.remove('is-destacado'); }, 1600);
}

function celula(texto, rotulo) {
    var td = document.createElement('td');
    td.setAttribute('data-label', rotulo);
    td.textContent = texto;
    return td;
}

function botaoDeLinha(rotulo, aoClicar) {
    var botao = document.createElement('button');
    botao.type = 'button';
    botao.className = 'btn-copy';
    botao.textContent = rotulo;
    if (aoClicar) botao.addEventListener('click', aoClicar);  // "Copiar rastreio" é tratado em app.js
    return botao;
}

function atualizarTabela() {
    var envoltorio = document.getElementById('ordersTableWrap');
    if (!envoltorio || envoltorio.hidden) return;
    var linhas = linhasDaTabela().sort(compararLinhas);

    var tabela = document.createElement('table');
    tabela.className = 'orders-table';
    var cabeca = tabela.createTHead().insertRow();
    COLUNAS_TABELA.forEach(function(coluna) {
        var th = document.createElement('th');
        th.scope = 'col';
        // "Último evento" e "Tiny" saem da tela entre 641 e 1023px (CSS), mas continuam para o leitor de tela
        if (coluna.chave === 'idade' || coluna.chave === 'tiny') th.className = 'col-secundaria';
        var ativa = ordemTabela.chave === coluna.chave;
        th.setAttribute('aria-sort', ativa ? (ordemTabela.dir === 1 ? 'ascending' : 'descending') : 'none');
        var botao = document.createElement('button');
        botao.type = 'button';
        botao.className = 'th-sort';
        botao.textContent = coluna.rotulo;
        if (ativa) {
            // O glifo é só visual: o estado já chega a leitores de tela por aria-sort
            var seta = document.createElement('span');
            seta.setAttribute('aria-hidden', 'true');
            seta.textContent = ordemTabela.dir === 1 ? ' ▲' : ' ▼';
            botao.appendChild(seta);
        }
        botao.addEventListener('click', function() { ordenarTabelaPor(coluna.chave); });
        th.appendChild(botao);
        cabeca.appendChild(th);
    });
    var thAcoes = document.createElement('th');
    thAcoes.scope = 'col';
    thAcoes.textContent = 'Ações';
    cabeca.appendChild(thAcoes);

    var corpo = tabela.createTBody();
    if (!linhas.length) {
        var tdVazio = corpo.insertRow().insertCell();
        tdVazio.colSpan = COLUNAS_TABELA.length + 1;
        // O td não é a caixa: a caixa (.empty-state, role="status") fica dentro dele
        tdVazio.className = 'empty-cell';
        var caixaVazia = document.createElement('div');
        caixaVazia.className = 'empty-state';
        caixaVazia.setAttribute('role', 'status');
        tdVazio.appendChild(caixaVazia);
        preencherVazio(caixaVazia, currentSearchTerm.toLowerCase().trim());
    }
    linhas.forEach(function(l) {
        var tr = corpo.insertRow();
        tr.appendChild(celula(isNaN(l.pedido) ? '—' : '#' + l.pedido, 'Pedido'));
        tr.appendChild(celula(l.cliente || '—', 'Cliente'));
        // O nome fica num span com 2 linhas no máximo (o td continua célula de tabela); o title traz o nome completo
        var tdCliente = tr.lastChild;
        var nomeCliente = document.createElement('span');
        nomeCliente.className = 'cliente-nome';
        nomeCliente.textContent = l.cliente || '—';
        tdCliente.textContent = '';
        tdCliente.appendChild(nomeCliente);
        if (l.cliente) { tdCliente.setAttribute('title', l.cliente); }
        tr.appendChild(celula(l.rastreio || '—', 'Rastreio'));
        var tdStatus = document.createElement('td');
        tdStatus.setAttribute('data-label', 'Status');
        var selo = document.createElement('span');
        selo.className = l.classeSelo;
        selo.textContent = l.status || '—';
        tdStatus.appendChild(selo);
        if (l.atrasoNo) {
            // Linha própria abaixo do selo: o atraso aparece aqui, sem trocar o selo de status
            var linhaAtraso = document.createElement('div');
            linhaAtraso.appendChild(l.atrasoNo);
            tdStatus.appendChild(linhaAtraso);
        }
        if (l.retirada) {
            var retirada = document.createElement('span');
            retirada.className = 'retirada-curta';
            if (l.retirada.completo) { retirada.setAttribute('title', l.retirada.completo); }
            retirada.textContent = l.retirada.curta;
            if (l.retirada.completo) {
                var leitura = document.createElement('span');
                leitura.className = 'sr-only';
                leitura.textContent = ': ' + l.retirada.completo;
                retirada.appendChild(leitura);
            }
            tdStatus.appendChild(retirada);
        }
        // O aviso vem depois do atraso, que é mais urgente
        if (l.avisoTexto !== null) {
            criarSeloAviso(l.avisoTexto).forEach(function(no) { tdStatus.appendChild(no); });
        }
        tr.appendChild(tdStatus);
        tr.appendChild(celula(l.idadeTexto.replace(/^Último evento\s*/, '') || '—', 'Último evento'));
        tr.lastChild.className = 'col-secundaria';
        tr.appendChild(celula(l.tiny || '—', 'Tiny'));
        tr.lastChild.className = 'col-secundaria';

        var tdAcoes = document.createElement('td');
        tdAcoes.setAttribute('data-label', 'Ações');
        tdAcoes.className = 'orders-table-actions';
        if (l.rastreio) {
            var copiar = botaoDeLinha('Copiar rastreio', null);
            copiar.setAttribute('data-copy', l.rastreio);
            // O nome acessível começa com o texto visível (WCAG 2.5.3, Label in Name)
            copiar.setAttribute('aria-label', 'Copiar rastreio ' + l.rastreio);
            tdAcoes.appendChild(copiar);
        }
        // Botão só com ícone: o nome acessível diz qual pedido e o title mostra o texto ao passar o mouse
        var ver = document.createElement('button');
        ver.type = 'button';
        ver.className = 'btn-ver-cartao';
        ver.title = 'Ver cartão';
        ver.setAttribute('aria-label', isNaN(l.pedido) ? 'Ver cartão' : 'Ver cartão do pedido #' + l.pedido);
        var icone = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        icone.setAttribute('class', 'icon icon-card');
        icone.setAttribute('aria-hidden', 'true');
        icone.setAttribute('focusable', 'false');
        var simbolo = document.createElementNS('http://www.w3.org/2000/svg', 'use');
        simbolo.setAttribute('href', '#i-card');
        icone.appendChild(simbolo);
        ver.appendChild(icone);
        ver.addEventListener('click', function() { verCartao(l.card); });
        tdAcoes.appendChild(ver);
        tr.appendChild(tdAcoes);
    });

    while (envoltorio.firstChild) envoltorio.removeChild(envoltorio.firstChild);
    envoltorio.appendChild(tabela);
}

function marcarPressionado(elemento, ativo) {
    elemento.classList.toggle('active', ativo);
    elemento.setAttribute('aria-pressed', ativo ? 'true' : 'false');
}

// Texto que a busca enxerga: como textContent, mas sem os .sr-only (descrição do selo para leitor de tela).
// Sem isso, buscar "trânsito" acharia cartões só pela descrição que nenhum operador vê.
function textoDeBusca(no) {
    if (no.nodeType === Node.TEXT_NODE) return no.nodeValue;
    // O texto dos botões de copiar ("Copiar rastreio", "Copiar endereço") também não conta: só os dados do pedido
    if (no.nodeType !== Node.ELEMENT_NODE || no.classList.contains('sr-only') || no.classList.contains('btn-copy')) return '';
    var texto = '';
    for (var i = 0; i < no.childNodes.length; i++) texto += textoDeBusca(no.childNodes[i]);
    return texto;
}

function applyFilters() {
    var cards = document.querySelectorAll('.order-card');
    var term = currentSearchTerm.toLowerCase().trim();
    var visibleCount = 0;

    cards.forEach(function(card) {
        var cardStatus = card.getAttribute('data-status') || '';
        // O nome original do cliente (com CPF/CNPJ), quando difere do mostrado, também entra na busca
        var cardText = (textoDeBusca(card) + ' ' + (card.getAttribute('data-cliente-original') || '')).toLowerCase();

        // Condição 1: Filtro de status
        // data-status aceita várias categorias separadas por espaço (ex.: "em_transito atrasado")
        var matchesStatus = !activeStatusFilter || cardStatus.split(/\s+/).indexOf(activeStatusFilter) !== -1;

        // Condição 2: Busca por texto (número, cliente, código, cidade)
        // Busca só de números (CPF/CNPJ, pedido): "34669925" acha "34.669.925", ignorando pontos, traços e barras
        var matchesSearch = !term || cardText.includes(term) ||
            (/^[\d.\-\/\s]+$/.test(term) && term.replace(/\D/g, '').length >= 3 && cardText.replace(/[.\-\/]/g, '').includes(term.replace(/[.\-\/\s]/g, '')));

        if (matchesStatus && matchesSearch) {
            if (card.classList.contains('order-hidden')) {
                card.classList.remove('order-hidden');
                // Anima só quando o cartão reaparece por ação do usuário, nunca na carga da página
                if (initialRenderDone) {
                    card.classList.remove('is-entering');
                    void card.offsetWidth;
                    card.classList.add('is-entering');
                }
            }
            visibleCount++;
        } else {
            card.classList.add('order-hidden');
        }
    });

    // Atualiza contador na interface — texto curto e natural
    var countDisplay = document.getElementById('filterCount');
    if (countDisplay) {
        var total = cards.length;
        if (activeStatusFilter || term) {
            countDisplay.textContent = visibleCount + ' de ' + total + ' pedidos';
        } else {
            countDisplay.textContent = total + ' pedidos';
        }
    }

    // Estado vazio quando a busca ou o filtro não encontra nenhum pedido
    var noResults = document.getElementById('noResults');
    if (cards.length && visibleCount === 0) {
        if (!noResults) {
            noResults = document.createElement('div');
            noResults.id = 'noResults';
            noResults.className = 'empty-state';
            noResults.setAttribute('role', 'status');
            cards[0].parentNode.insertBefore(noResults, cards[0]);
        }
        preencherVazio(noResults, term);
        noResults.hidden = false;
    } else if (noResults) {
        noResults.hidden = true;
    }

    // Atualiza classes ativas nos cards de resumo e botões de filtro
    // aria-pressed acompanha a classe: o estado do filtro também chega a leitores de tela
    document.querySelectorAll('.action-chip').forEach(function(el) {
        marcarPressionado(el, !!activeStatusFilter && el.getAttribute('data-filter') === activeStatusFilter);
    });

    document.querySelectorAll('.filter-pill').forEach(function(pill) {
        marcarPressionado(pill, pill.getAttribute('data-filter') === (activeStatusFilter || 'all'));
    });

    // Mostra/esconde botão Limpar
    updateClearButton();
    initialRenderDone = true;
    atualizarGrupoPostagem();
    atualizarTabela();
}

// Filtro e busca sobrevivem à atualização da página (sessionStorage: só nesta aba)
function salvarFiltro() {
    try {
        sessionStorage.setItem('painel.filtro', JSON.stringify({ status: activeStatusFilter, busca: currentSearchTerm }));
    } catch (e) {
        // Sem persistência: o filtro vale só enquanto a página estiver aberta
    }
}

function restaurarFiltro() {
    try {
        var salvo = JSON.parse(sessionStorage.getItem('painel.filtro') || 'null');
        if (!salvo) return;
        var statusValidos = ['nao_enviado', 'em_transito', 'entregue', 'atrasado', 'aguardando_retirada', 'com_aviso', 'saiu_para_entrega', 'devolvido'];
        if (statusValidos.indexOf(salvo.status) !== -1) activeStatusFilter = salvo.status;
        if (typeof salvo.busca === 'string') {
            currentSearchTerm = salvo.busca;
            var campo = document.getElementById('searchInput');
            if (campo) campo.value = salvo.busca;
        }
    } catch (e) {
        // Dado inválido ou storage indisponível: começa sem filtro
    }
}

// Rolagem da faixa de pílulas: só a própria faixa rola (a página fica parada) e só o necessário
// para a pílula aparecer inteira, respeitando as folgas do padding da faixa (4px à esquerda, 28px do fade à direita)
function mostrarPilulaInteira(faixa, pill) {
    var folgaEsq = 4, folgaDir = 28;
    var origem = faixa.getBoundingClientRect().left - faixa.scrollLeft;
    var inicio = pill.getBoundingClientRect().left - origem;
    var fim = inicio + pill.getBoundingClientRect().width;
    var pos = faixa.scrollLeft;
    if (inicio >= pos + folgaEsq && fim <= pos + faixa.clientWidth - folgaDir) return;
    // A rolagem para no início de uma pílula: a mais à esquerda que ainda deixa a ativa inteira.
    // Assim nenhuma pílula aparece cortada na borda esquerda
    var minimo = fim + folgaEsq + folgaDir - faixa.clientWidth;
    var alvo = inicio;
    Array.prototype.slice.call(faixa.querySelectorAll('.filter-pill')).forEach(function(p) {
        var inicioP = p.getBoundingClientRect().left - origem;
        if (inicioP >= minimo && inicioP <= inicio && inicioP < alvo) alvo = inicioP;
    });
    faixa.scrollLeft = Math.max(0, Math.min(alvo - folgaEsq, faixa.scrollWidth - faixa.clientWidth));
}

// O esmaecimento da borda direita só aparece quando há pílulas escondidas
function atualizarFadeFaixa(faixa) {
    faixa.classList.toggle('tem-rolagem', faixa.scrollWidth > faixa.clientWidth + 1);
}

function filterOrders(status) {
    if (status === 'all' || status === null || status === activeStatusFilter) {
        activeStatusFilter = null;
    } else {
        activeStatusFilter = status;
    }
    salvarFiltro();
    applyFilters();

    if (activeStatusFilter) {
        var firstVisible = document.querySelector('.order-card:not(.order-hidden)');
        var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (firstVisible) {
            firstVisible.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
        }
    }
}

// Ordenação: a ordem de urgência vem do servidor; guardamos o índice inicial para poder voltar a ela
function ordenarPedidos(modo) {
    var lista = document.querySelector('.orders-list');
    if (!lista) return;
    var cartoes = Array.prototype.slice.call(lista.querySelectorAll('.order-card'));
    var numero = function(valor) { var n = parseFloat(valor); return isNaN(n) ? null : n; };

    cartoes.sort(function(a, b) {
        var ia = numero(a.getAttribute('data-idade')), ib = numero(b.getAttribute('data-idade'));
        var pa = numero(a.getAttribute('data-pedido')), pb = numero(b.getAttribute('data-pedido'));
        var porOrdem = Number(a.getAttribute('data-ordem')) - Number(b.getAttribute('data-ordem'));
        // Itens sem o dado vão para o fim, nas duas direções
        if (modo === 'recente' || modo === 'antigo') {
            if (ia === null || ib === null) return ia === ib ? porOrdem : (ia === null ? 1 : -1);
            return (modo === 'recente' ? ia - ib : ib - ia) || porOrdem;
        }
        if (modo === 'pedido') {
            if (pa === null || pb === null) return pa === pb ? porOrdem : (pa === null ? 1 : -1);
            return (pb - pa) || porOrdem;
        }
        return porOrdem;
    });

    cartoes.forEach(function(cartao) { lista.appendChild(cartao); });
    atualizarGrupoPostagem();
}

// Grupo "aguardando postagem": na visão padrão (sem filtro, sem busca, ordem por urgência, Cartões ou Compacta) os pedidos
// marcados com data-grupo="aguardando-postagem" viram um cabeçalho recolhível, com 3 ou mais. Os cartões continuam irmãos
// dentro de .orders-list; fechado, a lista ganha .grupo-fechado (classe própria, nunca order-hidden, que é do filtro).
var MINIMO_GRUPO_POSTAGEM = 3;

// Estado aberto/fechado em memória: o localStorage só dá o valor inicial e persiste (se ele falhar, o grupo ainda abre e fecha)
var estadoGrupoPostagem = null;

function grupoPostagemAberto() {
    if (estadoGrupoPostagem === null) estadoGrupoPostagem = lerPreferencia('grupoPostagem') === 'aberto';
    return estadoGrupoPostagem;
}

function definirGrupoPostagem(abrir) {
    estadoGrupoPostagem = abrir;
    gravarPreferencia('grupoPostagem', abrir ? 'aberto' : 'fechado');
}

function criarGrupoPostagem() {
    var grupo = document.createElement('div');
    grupo.className = 'order-group';
    grupo.id = 'grupoPostagem';
    grupo.hidden = true;
    var botao = document.createElement('button');
    botao.type = 'button';
    botao.className = 'order-group-toggle';
    botao.innerHTML =
        '<svg class="icon icon-inbox order-group-icone" aria-hidden="true" focusable="false"><use href="#i-inbox"></use></svg>' +
        '<span class="order-group-texto">' +
            // Celular: título curto visível; o longo fica para o leitor de tela (mesmo padrão dos chips)
            '<span class="order-group-titulo"><strong class="order-group-numero"></strong> <span class="rotulo-longo">pedidos aguardando postagem</span><span class="rotulo-curto" aria-hidden="true">aguardando postagem</span></span>' +
            '<span class="order-group-desc">Etiqueta emitida, ainda sem postagem nos Correios</span>' +
        '</span>' +
        '<span class="order-group-acao"><span class="order-group-rotulo"></span>' +
        '<svg class="icon icon-chevron-down order-group-seta" aria-hidden="true" focusable="false"><use href="#i-chevron-down"></use></svg></span>';
    botao.addEventListener('click', function() {
        definirGrupoPostagem(botao.getAttribute('aria-expanded') !== 'true');
        atualizarGrupoPostagem();
        // O foco fica no botão ao abrir e ao fechar (em navegadores que não focam o botão no clique, e ao fechar com o foco num cartão que some)
        botao.focus();
    });
    grupo.appendChild(botao);
    return grupo;
}

function atualizarGrupoPostagem() {
    var lista = document.querySelector('.orders-list');
    if (!lista) return;
    var cartoes = Array.prototype.slice.call(lista.querySelectorAll(':scope > .order-card[data-grupo="aguardando-postagem"]'));
    var seletorOrdem = document.getElementById('sortSelect');
    var ordem = seletorOrdem ? seletorOrdem.value : 'urgencia';
    var ativo = cartoes.length >= MINIMO_GRUPO_POSTAGEM && !activeStatusFilter && !currentSearchTerm.trim() &&
        ordem === 'urgencia' && visaoAtiva !== 'tabela';
    var grupo = document.getElementById('grupoPostagem');
    if (!ativo) {
        if (grupo) grupo.hidden = true;
        lista.classList.remove('grupo-fechado');
        return;
    }
    if (!grupo) grupo = criarGrupoPostagem();
    // Antes do primeiro cartão do grupo na ordem atual (depois de em trânsito, antes dos encerrados)
    if (grupo.nextElementSibling !== cartoes[0] || grupo.parentNode !== lista) lista.insertBefore(grupo, cartoes[0]);
    var botao = grupo.querySelector('.order-group-toggle');
    var aberto = grupoPostagemAberto();
    grupo.hidden = false;
    grupo.querySelector('.order-group-numero').textContent = String(cartoes.length);
    grupo.querySelector('.order-group-rotulo').textContent = aberto ? 'Ocultar' : 'Mostrar';
    botao.setAttribute('aria-expanded', aberto ? 'true' : 'false');
    // Nome acessível: o texto inteiro, como no brief; o estado (recolhido/expandido) vem do aria-expanded
    botao.setAttribute('aria-label', cartoes.length + ' pedidos aguardando postagem. Etiqueta emitida, ainda sem postagem nos Correios. ' + (aberto ? 'Ocultar' : 'Mostrar'));
    lista.classList.toggle('grupo-fechado', !aberto);
}

// Preferências da tela (ordem e históricos abertos) sobrevivem à atualização da página
function lerPreferencia(chave) {
    try {
        return localStorage.getItem('painel.' + chave);
    } catch (e) {
        return null;
    }
}

function gravarPreferencia(chave, valor) {
    try {
        localStorage.setItem('painel.' + chave, valor);
    } catch (e) {
        // Sem persistência: a escolha vale só para esta página
    }
}

function definirHistoricos(abrir) {
    var botao = document.getElementById('btnToggleHistory');
    document.querySelectorAll('.order-card details.order-history').forEach(function(d) { d.open = abrir; });
    if (botao) botao.textContent = abrir ? 'Recolher históricos' : 'Expandir históricos';
}

function alternarHistoricos() {
    var detalhes = document.querySelectorAll('.order-card:not(.order-hidden) details.order-history');
    if (!detalhes.length) return;
    var abrir = Array.prototype.some.call(detalhes, function(d) { return !d.open; });
    definirHistoricos(abrir);
    gravarPreferencia('historicos', abrir ? 'abertos' : 'recolhidos');
}

function clearAllFilters() {
    activeStatusFilter = null;
    currentSearchTerm = '';
    var searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.value = '';
    }
    salvarFiltro();
    applyFilters();
}

// Inicializa listeners do dashboard
document.addEventListener('DOMContentLoaded', function() {
    // 1. Campo de Busca Instantânea
    var searchInput = document.getElementById('searchInput');
    // Celular: placeholder curto para caber em 360px; o desktop mantém a lista completa (data-placeholder-*)
    if (searchInput && window.matchMedia) {
        var telaPequena = window.matchMedia('(max-width: 640px)');
        var ajustarPlaceholder = function() {
            var curto = searchInput.getAttribute('data-placeholder-curto');
            var longo = searchInput.getAttribute('data-placeholder-longo');
            var texto = telaPequena.matches && curto ? curto : longo;
            // Sem valor nos atributos, mantém o placeholder que já está no HTML (evita o texto "null")
            if (texto) searchInput.placeholder = texto;
        };
        ajustarPlaceholder();
        if (telaPequena.addEventListener) telaPequena.addEventListener('change', ajustarPlaceholder);
    }
    if (searchInput) {
        searchInput.addEventListener('input', function(e) {
            currentSearchTerm = e.target.value;
            salvarFiltro();
            applyFilters();
        });
    }

    // 2. Botão Limpar Filtros
    var clearBtn = document.getElementById('btnClearFilter');
    if (clearBtn) {
        clearBtn.addEventListener('click', clearAllFilters);
    }

    // 3. Os cartões de resumo só informam; quem filtra são a faixa "Precisam de ação" e as pílulas.
    // 3b. Botões da faixa "Precisam de ação" (são <button>: Enter e Espaço já funcionam)
    document.querySelectorAll('.action-chip[data-filter]').forEach(function(chip) {
        chip.addEventListener('click', function() {
            if (chip.getAttribute('aria-disabled') === 'true') return;
            filterOrders(chip.getAttribute('data-filter'));
        });
    });

    // 4. Clique nas Pílulas de Filtro
    document.querySelectorAll('.filter-pill[data-filter]').forEach(function(pill) {
        pill.addEventListener('click', function() {
            if (pill.getAttribute('aria-disabled') === 'true') return;
            var filter = pill.getAttribute('data-filter');
            filterOrders(filter);
        });
    });

    // 5. Ordenação e histórico recolhido/expandido
    document.querySelectorAll('.order-card').forEach(function(cartao, indice) {
        cartao.setAttribute('data-ordem', indice);
    });
    var seletorOrdem = document.getElementById('sortSelect');
    if (seletorOrdem) {
        seletorOrdem.addEventListener('change', function() {
            ordenarPedidos(seletorOrdem.value);
            gravarPreferencia('ordem', seletorOrdem.value);
        });
        // Restaura a ordem escolhida antes da última atualização (só valores que o seletor oferece)
        var ordemSalva = lerPreferencia('ordem');
        var existe = ordemSalva && Array.prototype.some.call(seletorOrdem.options, function(o) { return o.value === ordemSalva; });
        if (existe && ordemSalva !== 'urgencia') {
            seletorOrdem.value = ordemSalva;
            ordenarPedidos(ordemSalva);
        }
    }
    if (lerPreferencia('historicos') === 'abertos') {
        definirHistoricos(true);
    }
    var botaoHistoricos = document.getElementById('btnToggleHistory');
    if (botaoHistoricos) {
        botaoHistoricos.addEventListener('click', alternarHistoricos);
    }

    // 5a. Visão (cartões, compacta ou tabela ordenável), lembrada entre atualizações
    var controleVisao = document.querySelector('.view-switch');
    listaPedidos = document.querySelector('.orders-list');
    if (controleVisao && listaPedidos) {
        var botaoTabela = controleVisao.querySelector('[data-view="tabela"]');
        // No celular a tabela vira uma pilha de campos (7 linhas por pedido) e perde a ordenação: fica indisponível.
        // aria-disabled (e não disabled) mantém o botão focável e tocável, para o motivo chegar a leitores e ao toque.
        var motivoTabela = 'Tabela indisponível no celular';
        var dicaTabela = document.createElement('span');
        dicaTabela.id = 'dicaTabelaCelular';
        dicaTabela.className = 'sr-only';
        dicaTabela.textContent = motivoTabela + '. A preferência é mantida e a tabela volta em tela maior.';
        if (botaoTabela) {
            controleVisao.appendChild(dicaTabela);
            botaoTabela.setAttribute('aria-describedby', dicaTabela.id);
        }
        var consultaCelular = window.matchMedia ? window.matchMedia('(max-width: 640px)') : null;
        var celular = !!(consultaCelular && consultaCelular.matches);
        function ajustarTabelaAoTamanho(pequeno) {
            if (botaoTabela) {
                if (pequeno) {
                    botaoTabela.setAttribute('aria-disabled', 'true');
                    botaoTabela.title = motivoTabela;
                } else {
                    botaoTabela.removeAttribute('aria-disabled');
                    botaoTabela.removeAttribute('title');
                }
            }
            // A tela encolheu (ou o aparelho girou) com a tabela aberta: mostra a compacta, mas NÃO grava a preferência
            if (pequeno && visaoAtiva === 'tabela') definirVisao('compacta');
            // Voltou a tela grande: a tabela reaparece se for a preferência salva
            if (!pequeno && lerPreferencia('visao') === 'tabela' && visaoAtiva !== 'tabela') definirVisao('tabela');
        }
        ajustarTabelaAoTamanho(celular);
        if (consultaCelular && consultaCelular.addEventListener) {
            consultaCelular.addEventListener('change', function(e) { ajustarTabelaAoTamanho(e.matches); });
        }
        controleVisao.querySelectorAll('[data-view]').forEach(function(botao) {
            botao.addEventListener('click', function() {
                if (botao.getAttribute('aria-disabled') === 'true') {
                    showToast(motivoTabela + '.', 'var(--color-warning)', 3000);
                    return;
                }
                var modo = botao.getAttribute('data-view');
                definirVisao(modo);
                gravarPreferencia('visao', modo);
            });
        });
        var visaoSalva = lerPreferencia('visao');
        if (visaoSalva === 'tabela' && celular) visaoSalva = 'compacta';
        definirVisao(visaoSalva === 'compacta' || visaoSalva === 'tabela' ? visaoSalva : 'cartoes');
    }

    // 5c. Contagem nas pílulas e cartões de resumo zerados desativados (um clique ali só esvaziaria a lista)
    var totais = {};
    // Conta todos os cartões: o filtro "Todos" mostra todos, e order-hidden é o estado de filtro, não de dados
    document.querySelectorAll('.order-card').forEach(function(card) {
        (card.getAttribute('data-status') || '').split(/\s+/).forEach(function(t) { if (t) totais[t] = (totais[t] || 0) + 1; });
    });
    document.querySelectorAll('.filter-pill[data-filter]').forEach(function(pill) {
        var filtro = pill.getAttribute('data-filter');
        var n = filtro === 'all' ? document.querySelectorAll('.order-card').length : (totais[filtro] || 0);
        // Espaço de texto antes do contador: o leitor de tela lê "Saiu para entrega 2", não "entrega2". Em flex, o espaço não ocupa largura
        pill.appendChild(document.createTextNode(' '));
        var marca = document.createElement('span');
        marca.className = 'pill-count';
        marca.textContent = String(n);
        pill.appendChild(marca);
    });
    // Pílulas e chips sem pedidos não filtram (a lista só ficaria vazia) nem entram na ordem do Tab; "Todos" fica sempre ativa
    document.querySelectorAll('.filter-pill[data-filter], .action-chip[data-filter]').forEach(function(el) {
        var filtro = el.getAttribute('data-filter');
        if (filtro !== 'all' && !totais[filtro]) {
            el.setAttribute('aria-disabled', 'true');
            el.setAttribute('tabindex', '-1');
            el.title = 'Nenhum pedido neste status';
        }
    });
    // Pílulas ativas primeiro: as zeradas vão para o fim da faixa, onde não escondem o filtro útil
    var faixaPilulas = document.querySelector('.filter-pills');
    if (faixaPilulas) {
        Array.prototype.slice.call(faixaPilulas.querySelectorAll('.filter-pill[aria-disabled="true"]')).forEach(function(pill) {
            faixaPilulas.appendChild(pill);
        });
        // Foco pelo teclado leva a pílula até ficar inteira; clique com o mouse não mexe na posição da faixa
        faixaPilulas.addEventListener('focusin', function(e) {
            if (e.target.classList && e.target.classList.contains('filter-pill') && e.target.matches(':focus-visible')) {
                mostrarPilulaInteira(faixaPilulas, e.target);
            }
        });
    }

    // 5b. O menu Opções (popover no desktop) fecha com Esc ou com um clique fora dele
    var menuOpcoes = document.querySelector('.options-menu');
    if (menuOpcoes) {
        document.addEventListener('click', function(e) {
            if (menuOpcoes.open && !menuOpcoes.contains(e.target)) menuOpcoes.open = false;
        });
        // Esc fecha o menu de qualquer ponto da página; o foco só volta ao botão quando estava dentro dele
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape' && menuOpcoes.open) {
                var estavaDentro = menuOpcoes.contains(document.activeElement);
                menuOpcoes.open = false;
                if (estavaDentro) menuOpcoes.querySelector('summary').focus();
            }
        });
    }

    // 6. Atalho "/" foca a busca (fora de campos de texto); Esc limpa a busca
    document.addEventListener('keydown', function(e) {
        var alvo = e.target;
        var emCampo = alvo && (alvo.tagName === 'INPUT' || alvo.tagName === 'TEXTAREA' || alvo.tagName === 'SELECT' || alvo.isContentEditable);
        if (e.key === '/' && !emCampo && !e.ctrlKey && !e.metaKey && !e.altKey) {
            var busca = document.getElementById('searchInput');
            if (busca) {
                e.preventDefault();
                busca.focus();
                busca.select();
            }
        }
    });
    if (searchInput) {
        searchInput.addEventListener('keydown', function(e) {
            if (e.key === 'Escape' && searchInput.value) {
                searchInput.value = '';
                currentSearchTerm = '';
                salvarFiltro();
                applyFilters();
            }
        });
    }

    // Restaura filtro e busca da sessão antes da primeira renderização
    restaurarFiltro();

    // Aplica contagem inicial
    applyFilters();

    // Depois de marcar a pílula ativa: a faixa começa do início e mostra a ativa inteira
    var faixa = document.querySelector('.filter-pills');
    if (faixa) {
        faixa.scrollLeft = 0;
        var pillAtiva = faixa.querySelector('.filter-pill[aria-pressed="true"]');
        if (pillAtiva) mostrarPilulaInteira(faixa, pillAtiva);
        atualizarFadeFaixa(faixa);
        window.addEventListener('resize', function() { atualizarFadeFaixa(faixa); });
    }
});
