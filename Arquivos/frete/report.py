"""Geração do relatório HTML de opções de frete.

Responsabilidade exclusiva: montar e salvar os arquivos de saída.
NÃO consulta APIs, NÃO decide qual frete recomendar.

O visual segue o DESIGN.md (tokens, rampa de fontes, ícones SVG do sprite) e
mantém compatibilidade com o painel e alert_frete.js.
"""
import html
import json
import logging
import os
import time
from collections import Counter
from typing import Any

from correios.cache import gravar_texto
from correios.icons import ICON_SPRITE, icone
from correios.navegacao import nav_html

from .config import FreteConfig

logger = logging.getLogger("frete.report")

_MOTIVO_PADRAO = "sem atendimento para esta rota"

# Ícones dos selos (traço, mesmo estilo do sprite): etiqueta = mais barato, raio = mais rápido.
# Inline porque o sprite de correios/icons.py não tem esses dois símbolos.
_ICONE_BARATO = (
    '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path d="M20.6 13.4l-7.2 7.2a2 2 0 01-2.8 0L2 12V2h10l8.6 8.6a2 2 0 010 2.8z"/>'
    '<circle cx="7" cy="7" r="1.5"/></svg>'
)
_ICONE_RAPIDO = (
    '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>'
)


def _fmt_prazo(prazo: Any) -> str:
    """Prazo em dias úteis, com plural correto ('1 dia útil', 'N dias úteis')."""
    if not prazo:
        return "Prazo indisponível"
    return f"{prazo} dia útil" if prazo == 1 else f"{prazo} dias úteis"


def _fmt_cep(cep: Any) -> str:
    """CEP no formato 00000-000 quando tem 8 dígitos; qualquer outro valor segue como veio."""
    digitos = "".join(c for c in str(cep or "") if c.isdigit())
    return f"{digitos[:5]}-{digitos[5:]}" if len(digitos) == 8 else str(cep or "—")


def _motivo_indisponivel(info: dict[str, Any]) -> str:
    """Motivo curto de indisponibilidade; ignora textos vazios, genéricos ou longos (erros técnicos)."""
    for chave in ("motivo", "erro"):
        texto = str(info.get(chave) or "").strip()
        # Textos com "indisponível" repetem o rótulo da linha; ficam de fora
        if texto and "indispon" not in texto.lower() and len(texto) <= 60:
            return html.escape(texto)
    return _MOTIVO_PADRAO


def _fmt_brl(valor: float) -> str:
    """Valor em reais no padrão pt-BR (R$ 1.234,56)."""
    return f"R$ {valor:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


def _rotulo_pedidos(numeros: list[str]) -> str:
    """'Pedido #1' ou 'Pedidos #1, #2 e #3' (mesma regra do JS de filtro)."""
    if len(numeros) == 1:
        return f"Pedido #{numeros[0]}"
    return "Pedidos " + ", ".join(f"#{n}" for n in numeros[:-1]) + f" e #{numeros[-1]}"


def _linha_indisponiveis(indisponiveis: list[tuple[str, str]], todos: bool) -> str:
    """Frase única (já escapada) sobre os serviços indisponíveis de um pedido.

    indisponiveis: pares (nome, motivo). Sem motivo próprio, agrupa tudo em 'para este destino'.
    """
    if not indisponiveis:
        return ""
    if todos:
        return "Nenhum serviço disponível para este destino."
    rotulo = "Indisponível" if len(indisponiveis) == 1 else "Indisponíveis"
    motivos = {m for _, m in indisponiveis}
    if len(motivos) == 1:
        nomes = ", ".join(n for n, _ in indisponiveis)
        return f"{rotulo}: {nomes} ({motivos.pop()})"
    partes = ", ".join(f"{n} ({m})" for n, m in indisponiveis)
    return f"{rotulo}: {partes}"


def _ordem_servicos(servicos: dict[str, Any], codigos: list[str]) -> list[str]:
    """Códigos de um pedido na ordem de exibição: disponíveis do mais barato ao mais caro, depois os indisponíveis."""
    disponiveis = [c for c in codigos if servicos.get(c, {}).get("disponivel")]
    com_preco = [c for c in disponiveis if isinstance(servicos[c].get("preco"), (int, float))]
    sem_preco = [c for c in disponiveis if c not in com_preco]
    indisponiveis = [c for c in codigos if c not in disponiveis]
    return sorted(com_preco, key=lambda c: servicos[c]["preco"]) + sem_preco + indisponiveis


def _destaques(servicos: dict[str, Any], codigos: list[str]) -> tuple[str | None, str | None]:
    """Código do serviço mais barato e do mais rápido: um único serviço para cada selo.

    Empate no prazo: o mais rápido é o mais barato entre eles. Empate no preço: o mais barato é
    o de menor prazo. Persistindo o empate, vale a ordem da configuração.
    Só destaca quando há pelo menos duas opções comparáveis; com uma só, o selo seria ruído.
    """
    precos: dict[str, float] = {}
    prazos: dict[str, float] = {}
    for cod in codigos:
        info = servicos.get(cod) or {}
        if not info.get("disponivel"):
            continue
        if isinstance(info.get("preco"), (int, float)):
            precos[cod] = info["preco"]
        if isinstance(info.get("prazo"), (int, float)) and info["prazo"] > 0:
            prazos[cod] = info["prazo"]

    ordem = {cod: i for i, cod in enumerate(codigos)}
    sem_dado = float("inf")
    barato = rapido = None
    if len(precos) >= 2:
        barato = min(precos, key=lambda c: (precos[c], prazos.get(c, sem_dado), ordem[c]))
    if len(prazos) >= 2:
        rapido = min(prazos, key=lambda c: (prazos[c], precos.get(c, sem_dado), ordem[c]))
    return barato, rapido


class FreteReportGenerator:
    """Gera o HTML de opções de frete e o script de alertas."""

    def __init__(self, config: FreteConfig | None = None):
        self.config = config or FreteConfig()

    def gerar_html(
        self,
        pedidos_com_frete: list[dict[str, Any]],
        atrasados: int | None = None,
    ) -> str:
        """Gera e salva a página HTML premium com opções de frete.

        Args:
            pedidos_com_frete: Lista de dicts com dados do pedido e servicos (formato legado).
            atrasados: Contagem de atrasados que o painel mostra, para a aba Atrasados (None: sem número).

        Returns:
            Caminho absoluto do arquivo HTML gerado.
        """
        config = self.config

        data_curta = time.strftime('%d/%m %H:%M')
        # Mesmo esquema das outras páginas: ?v= com o horário da geração, para o navegador não reusar CSS/JS antigos
        versao = int(time.time())
        total_pedidos = len(pedidos_com_frete)
        # Situação repetida em todo o lote não precisa de selo em cada cartão
        situacao_comum = (
            Counter(p.get("situacao") for p in pedidos_com_frete).most_common(1)[0][0] if pedidos_com_frete else None
        )

        total_menores: list[float] = []
        minimos_pedidos: list[tuple[float, str]] = []  # (menor preço do pedido, número do pedido)
        total_longos = 0
        pedidos_com_prazo_longo = []

        # Prazo vazio em todos os serviços do lote: um aviso só no resumo, em vez de repetir em cada cartão
        disponiveis_lote = [i for p in pedidos_com_frete for i in p.get("servicos", {}).values() if i.get("disponivel")]
        sem_prazo_no_lote = bool(disponiveis_lote) and not any(i.get("prazo") for i in disponiveis_lote)
        aviso_prazos_html = (
            '<p class="prazos-aviso">Prazos indisponíveis nesta consulta</p>' if sem_prazo_no_lote else ""
        )

        # Monta os cards de pedido
        cards_html = ""
        for pedido in pedidos_com_frete:
            try:
                valor_float = float(pedido.get('valor', 0))
                valor_fmt = f"R$ {valor_float:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            except Exception:
                valor_float = 0.0
                valor_fmt = "R$ 0,00"

            servicos_pedido = pedido.get("servicos", {})
            cod_barato, cod_rapido = _destaques(servicos_pedido, list(config.servicos.keys()))

            servicos_html = ""
            indisponiveis: list[tuple[str, str]] = []
            precos_pedido: list[float] = []
            prazo_longo = False
            for cod in _ordem_servicos(servicos_pedido, list(config.servicos.keys())):
                nome = config.servicos[cod]
                info = servicos_pedido.get(cod, {"disponivel": False})

                if info["disponivel"]:
                    preco_display = html.escape(str(info.get("preco_fmt") or "—"))
                    prazo_display = _fmt_prazo(info.get("prazo"))
                    prazo_html = "" if sem_prazo_no_lote else (
                        f'<div class="servico-prazo">{icone("clock")} {prazo_display}</div>'
                    )
                    if isinstance(info.get("preco"), (int, float)):
                        precos_pedido.append(float(info["preco"]))
                    if info.get("prazo") and info["prazo"] > 3:
                        prazo_longo = True
                        if str(pedido['numero']) not in pedidos_com_prazo_longo:
                            pedidos_com_prazo_longo.append(str(pedido['numero']))

                    msg_prazo_html = ""
                    if info.get("msg_prazo"):
                        msg = html.escape(str(info["msg_prazo"]))
                        msg_prazo_html = f'\n                    <div class="servico-msg-prazo" title="{msg}">{icone("alert-triangle")} {msg}</div>'

                    selos = ""
                    if cod == cod_barato:
                        selos += f'<span class="servico-selo servico-selo-barato">{_ICONE_BARATO} Mais barato</span>'
                    if cod == cod_rapido:
                        selos += f'<span class="servico-selo servico-selo-rapido">{_ICONE_RAPIDO} Mais rápido</span>'
                    selos_html = f'\n                    <div class="servico-selos">{selos}</div>' if selos else ""

                    servicos_html += f"""
                <div class="servico-card disponivel{' barato' if cod == cod_barato else ''}">
                    <div class="servico-nome">{nome}</div>
                    <div class="servico-preco">{preco_display}</div>
                    {prazo_html}{msg_prazo_html}{selos_html}
                </div>"""
                else:
                    indisponiveis.append((nome, _motivo_indisponivel(info)))

            nota_indisp = _linha_indisponiveis(indisponiveis, todos=not servicos_html)
            nota_html = f'\n            <p class="servicos-indisponiveis">{nota_indisp}</p>' if nota_indisp else ""
            menor_attr = f"{min(precos_pedido)}" if precos_pedido else ""
            grid_html = f"""
            <div class="servicos-grid">
                {servicos_html}
            </div>""" if servicos_html else ""

            # Texto da busca: cliente, cidade e CEP (com e sem hífen); o número do pedido já está em "pedido"
            cep_fmt = _fmt_cep(pedido.get('cep_destino', '—'))
            cep_digitos = "".join(ch for ch in cep_fmt if ch.isdigit())
            texto_busca = html.escape(
                f"{pedido.get('nome_cliente', '')} {pedido.get('destino_label', '')} {cep_fmt} {cep_digitos}",
                quote=True,
            )
            situacao = pedido.get('situacao', '')
            # Pedido, cliente, cidade, situação e CEP vêm do Tiny: tudo que entra no HTML sai escapado
            numero_esc = html.escape(str(pedido['numero']), quote=True)
            situacao_esc = html.escape(str(situacao), quote=True)
            cliente_esc = html.escape(str(pedido.get('nome_cliente', '—')), quote=True)
            destino_esc = html.escape(str(pedido.get('destino_label', '—')), quote=True)
            cep_esc = html.escape(cep_fmt, quote=True)
            badge_html = f'<span class="pedido-badge">{situacao_esc}</span>' if situacao != situacao_comum else ""

            cards_html += f"""
        <div class="pedido-card" id="pedido-{numero_esc}" tabindex="-1" data-pedido="{numero_esc}" data-busca="{texto_busca}" data-valor="{valor_float}" data-menor="{menor_attr}" data-longo="{1 if prazo_longo else 0}">
            <div class="pedido-header">
                <div class="pedido-left">
                    <span class="pedido-linha"><span class="pedido-numero">Pedido #{numero_esc}</span> <span class="pedido-valor">{valor_fmt}</span></span>
                    <span class="pedido-cliente">{cliente_esc}</span>
                </div>
                <div class="pedido-right">
                    {badge_html}
                    <span class="pedido-destino">{icone("map-pin")} {destino_esc} · CEP <span class="cep">{cep_esc}</span></span>
                </div>
            </div>
            {grid_html}{nota_html}
        </div>"""
            total_menores.extend(precos_pedido)
            if precos_pedido:
                minimos_pedidos.append((min(precos_pedido), str(pedido['numero'])))
            total_longos += 1 if prazo_longo else 0

        # Estado vazio
        if not pedidos_com_frete:
            cards_html = f"""
        <div class="empty-state">
            <div class="empty-icon">{icone("inbox")}</div>
            <h2>Nenhum pedido em aberto</h2>
            <p>Todos os pedidos do período já foram enviados ou não possuem CEP de destino.</p>
        </div>"""

        # Menor frete do lote: link para o pedido de origem (no empate, o primeiro é o destino e os demais são citados)
        if minimos_pedidos:
            menor_valor = min(v for v, _ in minimos_pedidos)
            numeros_menor = [n for v, n in minimos_pedidos if v == menor_valor]
            ancora_menor = f' href="#pedido-{html.escape(numeros_menor[0], quote=True)}"'
            pedido_menor_txt = html.escape(f" · {_rotulo_pedidos(numeros_menor)}")
        else:
            ancora_menor = ""
            pedido_menor_txt = ""
        # O número do pedido fica dentro do link: o nome acessível diz de qual pedido é
        rotulo_menor_html = (
            f'<a class="summary-link" id="sumMenorLink"{ancora_menor}>'
            f'<span class="rotulo-longo">Menor frete do lote</span><span class="rotulo-curto" aria-hidden="true">Menor frete</span>'
            f'<span id="sumMenorPedido">{pedido_menor_txt}</span></a>'
        )

        html_page = f"""<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Opções de Frete — Correios</title>
    <link rel="stylesheet" href="web/css/main.css?v={versao}">
    <link rel="stylesheet" href="web/css/frete.css?v={versao}">
</head>
<body>
    {ICON_SPRITE}
    <a class="skip-link" href="#conteudo">Pular para os pedidos</a>
    <div class="container">
        <header>
            <h1>{icone("package")} Opções de Frete Correios</h1>
            <div class="meta"><span class="so-desk">Consulta de serviços disponíveis para pedidos em aberto · </span>Dados de {data_curta}</div>
            <div class="config-info">{icone("package")} Pacote<span class="so-desk"> padrão</span>: {f'{config.peso_gramas/1000:.1f}'.replace('.', ',')} kg · {config.comprimento}x{config.largura}x{config.altura} cm · <span class="so-desk">Origem CEP: </span><span class="so-cel">Origem </span>{_fmt_cep(config.cep_origem)}</div>
        </header>
        {nav_html('frete', atrasados)}
<div class="header-tools">
                <button type="button" class="btn-theme" id="btnTema">
                    {icone("moon")}{icone("sun")}
                    <span class="tema-escuro">Escuro</span><span class="tema-claro">Claro</span>
                </button>
            </div>

        <div class="summary" id="resumo" aria-live="polite">
            <div class="summary-card">
                <div class="summary-number num-blue" id="sumMostrados">{total_pedidos}</div>
                <div class="summary-label"><span class="rotulo-longo">Pedidos mostrados</span><span class="rotulo-curto" aria-hidden="true">Pedidos</span></div>
            </div>
            <div class="summary-card">
                <div class="summary-number num-neutral" id="sumMenor">{_fmt_brl(min(total_menores)) if total_menores else "—"}</div>
                <div class="summary-label">{rotulo_menor_html}</div>
            </div>
            <div class="summary-card" id="sumLongoCard"{"" if total_longos else " hidden"}>
                <div class="summary-number num-neutral" id="sumLongo">{total_longos}</div>
                <div class="summary-label"><span class="rotulo-longo">Com prazo acima de 3 dias</span><span class="rotulo-curto" aria-hidden="true">Prazo &gt; 3 dias</span></div>
            </div>
        </div>

        {aviso_prazos_html}
        <div class="filter-bar">
            <div class="search-wrapper">
                <span class="search-icon" aria-hidden="true">{icone("search")}</span>
                <input type="search" id="busca" class="search-input" placeholder="Buscar pedido, cliente, cidade ou CEP" data-placeholder-longo="Buscar pedido, cliente, cidade ou CEP" data-placeholder-curto="Pedido, cliente, cidade ou CEP" aria-label="Buscar pedido, cliente, cidade ou CEP" autocomplete="off">
            </div>
            <div class="filter-group">
                <label for="valMin">Valor mínimo<span class="so-desk"> do pedido</span> (R$)</label>
                <input type="number" id="valMin" min="0" step="any" inputmode="decimal" placeholder="Sem mínimo">
            </div>
            <div class="filter-group">
                <label for="valMax">Valor máximo<span class="so-desk"> do pedido</span> (R$)</label>
                <input type="number" id="valMax" min="0" step="any" inputmode="decimal" placeholder="Sem limite">
            </div>
            <span class="filter-count" id="filterCount" aria-live="polite"></span>
            <p class="filter-aviso" id="filterAviso" aria-live="polite"></p>
        </div>

        <main id="conteudo" tabindex="-1">
        {cards_html}
        <div id="filtroVazio" role="status"></div>
        </main>
    </div>

    <script src="web/js/frete.js?v={versao}"></script>
    <script src="alert_frete.js?v={versao}"></script>
</body>
</html>"""

        # Salva o HTML
        pasta_projeto = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        caminho_html = os.path.join(pasta_projeto, config.relatorio_html)

        gravar_texto(caminho_html, html_page)

        # Gera o alert_frete.js
        self._gerar_alert_js(pasta_projeto, pedidos_com_prazo_longo)

        logger.info("Relatório de frete salvo em '%s'", caminho_html)
        print(f"\nSucesso! Página de opções de frete salva em '{caminho_html}'.")

        return caminho_html

    def _gerar_alert_js(self, pasta_projeto: str, pedidos_com_prazo_longo: list[str]) -> None:
        """Gera o arquivo alert_frete.js com alertas de prazo longo.

        O modal segue o DESIGN.md (tokens, ícone SVG de traço fino, tema claro/escuro)
        e é injetado por JS em qualquer página, por isso carrega seus próprios estilos.
        """
        # json.dumps: lista JS válida, com aspas e barras dos números de pedido escapadas
        js_content = _ALERT_JS_TEMPLATE.replace("__PEDIDOS__", json.dumps(pedidos_com_prazo_longo))

        caminho_js = os.path.join(pasta_projeto, "alert_frete.js")
        gravar_texto(caminho_js, js_content)


# Modal de aviso de prazo longo (alert_frete.js). Texto bruto: sem f-string, o marcador
# __PEDIDOS__ é trocado pela lista de pedidos. Cores = tokens do DESIGN.md, redefinidos
# localmente porque o script roda em qualquer página.
_ALERT_JS_TEMPLATE = r"""(function() {
    const pedidosComPrazo = __PEDIDOS__;
    if (pedidosComPrazo.length === 0) { return; }

    const cacheKey = "alerta_prazo_v2_" + pedidosComPrazo.join("_");
    let jaAvisado = false;
    try { jaAvisado = !!localStorage.getItem(cacheKey); } catch (e) { jaAvisado = false; }
    if (jaAvisado) { return; }

    const mensagem = "Os pedidos " + pedidosComPrazo.join(", ") +
        " possuem prazos de entrega superiores a 3 dias úteis.";

    // 1. Modal visual (tema atual da pagina, com prefers-color-scheme como reserva)
    let temaEscuro = false;
    try {
        const tema = document.documentElement.getAttribute('data-theme');
        temaEscuro = tema ? tema === 'dark'
            : !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
    } catch (e) { temaEscuro = false; }

    const estilo = document.createElement('style');
    estilo.textContent = [
        '.af-overlay{--af-surface:#ffffff;--af-border:#64748b;--af-text:#0f172a;--af-muted:#475569;',
        '--af-warn:#92400e;--af-warn-bg:#fef3c7;--af-primary:#2563eb;--af-primary-hover:#1d4ed8;',
        '--af-on-primary:#ffffff;--af-hover:#f1f5f9;',
        'position:fixed;inset:0;z-index:99999;display:flex;align-items:center;justify-content:center;',
        'padding:16px;background:rgba(15,23,42,0.55);backdrop-filter:blur(4px);',
        'font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;}',
        '.af-overlay.af-dark{--af-surface:#151c2c;--af-border:#64748b;--af-text:#f8fafc;--af-muted:#b6c2d2;',
        '--af-warn:#fbbf24;--af-warn-bg:rgba(251,191,36,0.15);--af-hover:#192237;}',
        '.af-modal{box-sizing:border-box;width:100%;max-width:420px;max-height:100%;overflow:auto;',
        'padding:28px 24px 24px;text-align:center;background:var(--af-surface);color:var(--af-text);',
        'border:1px solid var(--af-border);border-radius:16px;',
        'box-shadow:0 10px 15px -3px rgba(0,0,0,0.3),0 4px 6px -4px rgba(0,0,0,0.2);}',
        '.af-icon{display:inline-flex;align-items:center;justify-content:center;width:56px;height:56px;',
        'margin-bottom:14px;border-radius:9999px;background:var(--af-warn-bg);color:var(--af-warn);}',
        '.af-icon svg{width:28px;height:28px;fill:none;stroke:currentColor;stroke-width:1.75;',
        'stroke-linecap:round;stroke-linejoin:round;}',
        '.af-title{margin:0 0 8px;font-size:1.25rem;font-weight:600;line-height:1.6;color:var(--af-text);}',
        '.af-text{margin:0 0 22px;font-size:1rem;line-height:1.6;color:var(--af-muted);}',
        '.af-actions{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;}',
        '.af-btn{box-sizing:border-box;min-height:44px;min-width:44px;padding:10px 22px;',
        'border-radius:9999px;font:inherit;font-size:0.875rem;font-weight:600;cursor:pointer;',
        'border:1px solid var(--af-border);background:transparent;color:var(--af-text);}',
        '.af-btn:hover{background:var(--af-hover);}',
        '.af-btn-primary{border-color:var(--af-primary);background:var(--af-primary);color:var(--af-on-primary);}',
        '.af-btn-primary:hover{background:var(--af-primary-hover);border-color:var(--af-primary-hover);}',
        '.af-btn:focus-visible{outline:2px solid var(--af-primary);outline-offset:3px;}',
        '.af-dark .af-btn:focus-visible{outline-color:#93c5fd;}',
        '@media (prefers-reduced-motion:no-preference){',
        '.af-overlay{animation:af-fade 0.18s ease-out;}',
        '.af-modal{animation:af-pop 0.18s ease-out;}}',
        '@keyframes af-fade{from{opacity:0}to{opacity:1}}',
        '@keyframes af-pop{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}'
    ].join('');
    document.head.appendChild(estilo);

    const elementoAnterior = document.activeElement;

    const overlay = document.createElement('div');
    overlay.className = 'af-overlay' + (temaEscuro ? ' af-dark' : '');

    const modal = document.createElement('div');
    modal.className = 'af-modal';
    modal.setAttribute('role', 'dialog');
    modal.setAttribute('aria-modal', 'true');
    modal.setAttribute('aria-labelledby', 'af-titulo');
    modal.setAttribute('aria-describedby', 'af-texto');

    const icon = document.createElement('div');
    icon.className = 'af-icon';
    icon.setAttribute('aria-hidden', 'true');
    icon.innerHTML = '<svg viewBox="0 0 24 24" focusable="false" aria-hidden="true">' +
        '<path d="M12 3.5L2.5 20h19L12 3.5z"/><path d="M12 10v4M12 17h.01"/></svg>';

    const title = document.createElement('h2');
    title.id = 'af-titulo';
    title.className = 'af-title';
    title.textContent = 'Atenção aos prazos';

    const text = document.createElement('p');
    text.id = 'af-texto';
    text.className = 'af-text';
    text.textContent = mensagem;

    const btnWrap = document.createElement('div');
    btnWrap.className = 'af-actions';

    const btnFechar = document.createElement('button');
    btnFechar.type = 'button';
    btnFechar.className = 'af-btn';
    btnFechar.textContent = 'Fechar';

    const btnIr = document.createElement('button');
    btnIr.type = 'button';
    btnIr.className = 'af-btn af-btn-primary';
    btnIr.textContent = 'Ver opções de frete';

    function fechar() {
        document.removeEventListener('keydown', aoTeclar, true);
        if (overlay.parentNode) { overlay.parentNode.removeChild(overlay); }
        if (estilo.parentNode) { estilo.parentNode.removeChild(estilo); }
        if (elementoAnterior && typeof elementoAnterior.focus === 'function' &&
            document.contains(elementoAnterior)) {
            elementoAnterior.focus();
        }
    }

    function aoTeclar(ev) {
        if (ev.key === 'Escape') {
            ev.preventDefault();
            fechar();
        } else if (ev.key === 'Tab') {
            // mantem o foco dentro do dialogo
            const alvos = [btnFechar, btnIr];
            const i = alvos.indexOf(document.activeElement);
            ev.preventDefault();
            if (ev.shiftKey) {
                alvos[i <= 0 ? alvos.length - 1 : i - 1].focus();
            } else {
                alvos[i === -1 || i === alvos.length - 1 ? 0 : i + 1].focus();
            }
        }
    }

    btnFechar.addEventListener('click', fechar);
    btnIr.addEventListener('click', function() {
        window.location.href = 'opcoes_frete.html';
    });

    btnWrap.appendChild(btnFechar);
    btnWrap.appendChild(btnIr);
    modal.appendChild(icon);
    modal.appendChild(title);
    modal.appendChild(text);
    modal.appendChild(btnWrap);
    overlay.appendChild(modal);
    document.body.appendChild(overlay);
    document.addEventListener('keydown', aoTeclar, true);
    btnFechar.focus();

    // 2. Mostrar a Notificacao do Windows / Navegador
    if ("Notification" in window) {
        function showNotif() {
            let n = new Notification("Alerta de Frete: Prazo Longo (>3 dias)", {
                body: mensagem
            });
            n.onclick = function() {
                window.location.href = "opcoes_frete.html";
            };
        }

        try {
            if (Notification.permission === "granted") {
                showNotif();
            } else if (Notification.permission !== "denied") {
                Notification.requestPermission().then(function(p) {
                    if (p === "granted") showNotif();
                });
            }
        } catch (e) { /* notificacao indisponivel */ }
    }

    // Registrar que ja avisamos sobre esse grupo de pedidos
    try { localStorage.setItem(cacheKey, "true"); } catch (e) { /* sem persistencia */ }
})();
"""
