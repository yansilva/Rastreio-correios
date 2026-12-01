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
    <style>
        :root {{
            --color-primary: #2563eb;
            --color-primary-hover: #1d4ed8;
            --color-primary-light: #eff6ff;
            --color-link: #2563eb;
            --color-bg: #f8fafc;
            --color-surface: #ffffff;
            --color-surface-hover: #f1f5f9;
            --color-header-bg: #f1f5f9;
            --color-border: #e2e8f0;
            --color-text-main: #0f172a;
            --color-text-muted: #475569;
            --color-text-subtle: #64748b;
            --color-success: #15803d;
            --color-success-bg: #dcfce7;
            --color-success-border: #bbf7d0;
            --color-warning: #b45309;
            --color-warning-bg: #fef3c7;
            --color-warning-border: #fde68a;
            --color-success-text: #166534;
            --color-warning-text: #92400e;
            --color-border-strong: #64748b;
            --color-badge-fg: #1d4ed8;
            --color-badge-bg: #eff6ff;
            --color-badge-border: #bfdbfe;
            --radius-sm: 6px;
            --radius-md: 10px;
            --radius-lg: 16px;
            --radius-full: 9999px;
            --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
            --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.08), 0 2px 4px -2px rgba(0, 0, 0, 0.05);
            --transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        }}
        [data-theme="dark"] {{
            --color-bg: #0b0f19;
            --color-surface: #151c2c;
            --color-surface-hover: #1e283d;
            --color-header-bg: #192237;
            --color-border: #26334d;
            --color-text-main: #f8fafc;
            --color-text-muted: #b6c2d2;
            --color-text-subtle: #94a3b8;
            --color-primary-light: #1e293b;
            --color-link: #93c5fd;
            --color-success: #4ade80;
            --color-success-bg: rgba(22, 163, 74, 0.15);
            --color-success-border: rgba(74, 222, 128, 0.35);
            --color-warning: #fbbf24;
            --color-warning-bg: rgba(217, 119, 6, 0.15);
            --color-warning-border: rgba(251, 191, 36, 0.35);
            --color-success-text: #4ade80;
            --color-warning-text: #fbbf24;
            --color-badge-fg: #93c5fd;
            --color-badge-bg: rgba(37, 99, 235, 0.18);
            --color-badge-border: rgba(147, 197, 253, 0.35);
        }}
        *, *::before, *::after {{ box-sizing: border-box; }}
        body {{
            font-family: var(--font-sans);
            background: var(--color-bg);
            color: var(--color-text-main);
            margin: 0;
            padding: 24px 20px 48px;
            line-height: 1.6;
            transition: background-color 0.3s ease, color 0.3s ease;
        }}
        .container {{ max-width: 1040px; margin: 0 auto; position: relative; }}
        .skip-link {{
            position: absolute;
            left: 12px;
            top: -60px;
            z-index: 2000;
            padding: 10px 16px;
            min-height: 44px;
            display: inline-flex;
            align-items: center;
            font-weight: 600;
            color: #ffffff;
            background: var(--color-primary);
            border-radius: var(--radius-md);
            text-decoration: none;
        }}
        .skip-link:focus {{ top: 12px; }}
        .skip-link:focus-visible {{ outline: 2px solid #ffffff; outline-offset: 2px; }}
        #conteudo:focus {{ outline: none; }}
        header {{ position: relative; text-align: left; margin-bottom: 30px; }}
        h1 {{
            margin: 0;
            font-size: 1.75rem;
            font-weight: 600;
            letter-spacing: -0.025em;
            color: var(--color-primary);
        }}
        [data-theme="dark"] h1 {{ color: var(--color-link); }}
        .meta {{ color: var(--color-text-muted); margin-top: 8px; font-size: 0.875rem; }}
        /* Textos curtos só para o celular: o desktop mostra a frase completa */
        .so-cel {{ display: none; }}
        .config-info {{
            display: inline-block;
            margin-top: 10px;
            padding: 6px 16px;
            background: var(--color-header-bg);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-md);
            font-size: 0.875rem;
            color: var(--color-text-muted);
        }}

        /* Ícones SVG (sprite inline): traço fino, cor herdada do texto */
        .icon {{
            width: 1.1em;
            height: 1.1em;
            flex-shrink: 0;
            fill: none;
            stroke: currentColor;
            stroke-width: 1.75;
            stroke-linecap: round;
            stroke-linejoin: round;
            vertical-align: -0.18em;
        }}
        h1 .icon {{ width: 0.95em; height: 0.95em; margin-right: 4px; }}

        /* Navegação por abas: mesmo markup e estilo do painel (.nav-tabs/.nav-tab) */
        .nav-tabs {{
            display: flex;
            justify-content: flex-start;
            gap: 10px;
            margin: 18px 0 16px 0;
            flex-wrap: wrap;
        }}
        .nav-tab {{
            padding: 0 12px;
            min-height: 40px;
            border-radius: 0;
            text-decoration: none;
            font-weight: 600;
            font-size: 0.875rem;
            color: var(--color-text-muted);
            background: var(--color-surface);
            border: 1px solid var(--color-border);
            transition: var(--transition);
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }}
        .nav-tab:hover {{ color: var(--color-link); border-color: var(--color-primary); }}
        /* Aba atual: estado neutro de "selecionado" com sublinhado azul de 2px; sem brilho */
        .nav-tab.active {{
            position: relative;
            background: var(--color-surface-hover);
            color: var(--color-text-main);
            border-color: var(--color-border);
        }}
        .nav-tab.active::after {{
            content: "";
            position: absolute;
            left: 14px;
            right: 14px;
            bottom: -1px;
            height: 2px;
            background: var(--color-link);
        }}
        .nav-tab.active:hover {{ color: var(--color-text-main); border-color: var(--color-border); }}

        /* Ferramentas do cabeçalho: no celular, o tema fica no canto superior direito (absoluto em .container) */
        .header-tools {{ position: absolute; top: 0; right: 0; }}
        /* Mesmo cabeçalho das outras páginas (ver components.css): a ordem do Tab é título → abas → ferramentas.
           De 641 a 1099px, o tema fica numa linha abaixo das abas, à direita; a partir de 1100px, na linha das abas.
           A margem de baixo do header desta página é 30px (as outras, 18px): a navegação usa 30px no topo */
        @media (min-width: 641px) and (max-width: 1099px) {{
            .container {{ display: grid; grid-template-columns: minmax(0, 1fr); }}
            .container > header {{ grid-row: 1; grid-column: 1; margin-bottom: 0; }}
            .container > .nav-tabs {{ grid-row: 2; grid-column: 1; margin: 30px 0 0 0; }}
            .container > .header-tools {{ grid-row: 3; grid-column: 1; justify-self: end; position: static; display: flex; margin: 10px 0 16px 0; }}
        }}
        @media (min-width: 1100px) {{
            .container {{ display: grid; grid-template-columns: minmax(0, 1fr); }}
            .container > header {{ grid-row: 1; grid-column: 1; margin-bottom: 0; }}
            .container > .nav-tabs {{ grid-row: 2; grid-column: 1; justify-self: start; width: calc(100% - 400px); margin: 30px 0 16px 0; }}
            .container > .header-tools {{ grid-row: 2; grid-column: 1; justify-self: end; align-self: center; position: static; display: flex; margin: 30px 0 16px 0; }}
        }}
        .btn-theme, .btn-limpar {{
            background: var(--color-surface);
            color: var(--color-text-main);
            border: 1px solid var(--color-border-strong);
            padding: 10px 18px;
            min-height: 44px;
            font: inherit;
            font-weight: 600;
            font-size: 0.875rem;
            border-radius: var(--radius-full);
            cursor: pointer;
            box-shadow: var(--shadow-sm);
            display: inline-flex;
            align-items: center;
            gap: 8px;
            transition: var(--transition);
        }}
        .btn-theme:hover, .btn-limpar:hover {{
            background: var(--color-surface-hover);
            border-color: var(--color-primary);
            color: var(--color-primary);
        }}
        [data-theme="dark"] .btn-theme:hover, [data-theme="dark"] .btn-limpar:hover {{ color: var(--color-link); }}
        .btn-theme:active, .btn-limpar:active {{ transform: scale(0.97); }}
        /* Mostra o tema de destino: lua/"Escuro" no claro, sol/"Claro" no escuro */
        .btn-theme .icon-sun, .btn-theme .tema-claro {{ display: none; }}
        [data-theme="dark"] .btn-theme .icon-sun, [data-theme="dark"] .btn-theme .tema-claro {{ display: inline-block; }}
        [data-theme="dark"] .btn-theme .icon-moon, [data-theme="dark"] .btn-theme .tema-escuro {{ display: none; }}

        .nav-tab:focus-visible, .btn-theme:focus-visible, .btn-limpar:focus-visible {{
            outline: 2px solid var(--color-primary);
            outline-offset: 3px;
        }}
        [data-theme="dark"] .nav-tab:focus-visible, [data-theme="dark"] .btn-theme:focus-visible,
        [data-theme="dark"] .btn-limpar:focus-visible {{ outline-color: var(--color-link); }}

        /* Filter Bar */
        .filter-bar {{
            display: flex;
            align-items: center;
            gap: 16px;
            background: var(--color-surface);
            padding: 16px 24px;
            border-radius: var(--radius-lg);
            border: 1px solid var(--color-border);
            margin-bottom: 24px;
            box-shadow: var(--shadow-sm);
            flex-wrap: wrap;
        }}
        .filter-group {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .filter-group label {{
            font-size: 0.875rem;
            font-weight: 600;
            color: var(--color-text-muted);
        }}
        .filter-group input {{
            padding: 8px 12px;
            border: 1px solid var(--color-border-strong);
            border-radius: var(--radius-md);
            background: var(--color-bg);
            color: var(--color-text-main);
            font: inherit;
            font-size: 1rem;
            min-height: 44px;
            width: 150px;
            min-width: 140px;
            transition: border-color 0.2s, box-shadow 0.2s;
        }}
        .filter-group input::placeholder {{ color: var(--color-text-subtle); }}
        .filter-group input:focus-visible {{
            outline: none;
            border-color: var(--color-primary);
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.25);
        }}
        .filter-count {{
            margin-left: auto;
            font-size: 0.875rem;
            color: var(--color-text-muted);
            font-weight: 600;
        }}
        .filter-aviso {{
            flex-basis: 100%;
            margin: 0;
            padding: 6px 12px;
            font-size: 0.875rem;
            font-weight: 600;
            color: var(--color-warning-text);
            background: var(--color-warning-bg);
            border: 1px solid var(--color-warning-border);
            border-radius: var(--radius-sm);
        }}
        .filter-aviso:empty {{ display: none; }}

        /* Busca: mesmo campo do painel (.search-input), na primeira linha da barra de filtros */
        .filter-bar .search-wrapper {{ position: relative; flex-basis: 100%; }}
        .search-icon {{
            position: absolute;
            left: 16px;
            top: 50%;
            transform: translateY(-50%);
            color: var(--color-text-subtle);
            font-size: 1rem;
            pointer-events: none;
        }}
        .search-input {{
            width: 100%;
            height: 40px;
            padding: 10px 14px 10px 44px;
            font-size: 1rem;
            font-family: inherit;
            border: 1px solid var(--color-border-strong);
            border-radius: var(--radius-md);
            background: var(--color-surface);
            color: var(--color-text-main);
            outline: none;
            transition: var(--transition);
            box-shadow: var(--shadow-sm);
        }}
        .search-input::placeholder {{ color: var(--color-text-subtle); }}
        .search-input:focus {{
            border-color: var(--color-primary);
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
        }}
        .search-input:focus-visible {{
            outline: 2px solid var(--color-primary);
            outline-offset: 2px;
        }}

        /* Summary Cards */
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 16px;
            margin-bottom: 30px;
        }}
        .summary-card {{
            background: var(--color-surface);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-md);
            padding: 14px 16px;
            box-shadow: var(--shadow-sm);
            text-align: center;
            animation: fadeIn 0.4s ease forwards;
        }}
        .summary-card:nth-child(2) {{ animation-delay: 0.1s; }}
        .summary-number {{ font-size: 1.75rem; font-weight: 600; line-height: 1.1; }}
        .summary-label {{ font-size: 0.75rem; color: var(--color-text-muted); font-weight: 600; margin-top: 6px; }}
        .num-blue {{ color: var(--color-primary); }}
        [data-theme="dark"] .num-blue {{ color: var(--color-link); }}
        .num-neutral {{ color: var(--color-text-main); }}
        .summary-link {{ color: inherit; text-decoration: underline; text-decoration-color: var(--color-border-strong); text-underline-offset: 3px; }}
        .summary-link:hover {{ color: var(--color-link); }}
        .summary-link:focus-visible {{ outline: 2px solid var(--color-primary); outline-offset: 3px; border-radius: var(--radius-sm); }}

        /* Pedido Cards */
        .pedido-card {{
            background: var(--color-surface);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-md);
            margin-bottom: 20px;
            overflow: hidden;
            box-shadow: var(--shadow-md);
            animation: fadeIn 0.4s ease forwards;
            scroll-margin-top: 16px; /* destino do link "Menor frete do lote" não fica sob a navegação */
        }}
        /* Cartão alvo do link "Menor frete do lote": destaque visível */
        .pedido-card:target {{ box-shadow: 0 0 0 2px var(--color-primary), var(--shadow-md); }}
        .pedido-card:focus-visible {{ outline: 2px solid var(--color-primary); outline-offset: 3px; }}
        .pedido-header {{
            padding: 16px 24px;
            background: var(--color-header-bg);
            border-bottom: 1px solid var(--color-border);
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
        }}
        .pedido-left {{ display: flex; flex-direction: column; gap: 4px; }}
        .pedido-linha {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; }}
        .pedido-numero {{ font-weight: 600; font-size: 1.25rem; }}
        .pedido-valor {{ font-size: 1rem; font-weight: 600; color: var(--color-text-main); }}
        .pedido-cliente {{ color: var(--color-text-muted); font-size: 0.875rem; }}
        .pedido-right {{ display: flex; flex-direction: column; align-items: flex-end; gap: 4px; }}
        .pedido-badge {{
            background: var(--color-badge-bg);
            color: var(--color-badge-fg);
            border: 1px solid var(--color-badge-border);
            padding: 2px 10px;
            border-radius: var(--radius-sm);
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: none;
            letter-spacing: 0.05em;
        }}
        .pedido-destino {{
            color: var(--color-text-muted);
            font-size: 0.875rem;
        }}

        /* Serviços Grid */
        /* Base (celular abaixo de 360px): uma coluna; 2 colunas de 360px, e linhas no desktop (ver @media 641px) */
        .servicos-grid {{
            display: grid;
            grid-template-columns: 1fr;
            gap: 12px;
            padding: 18px 24px;
        }}
        .servico-card {{
            border: 1px solid var(--color-border);
            border-radius: var(--radius-md);
            padding: 16px;
            text-align: center;
            transition: var(--transition);
        }}
        .servico-card.disponivel {{
            background: var(--color-surface);
            border-color: var(--color-border);
        }}
        .servicos-indisponiveis {{
            margin: 0;
            padding: 0 24px 16px;
            font-size: 0.875rem;
            color: var(--color-text-muted);
        }}
        .servicos-grid + .servicos-indisponiveis {{ padding-top: 0; }}
        .pedido-header + .servicos-indisponiveis {{ padding-top: 16px; }}
        .servico-nome {{
            font-weight: 600;
            font-size: 1rem;
            margin-bottom: 8px;
            color: var(--color-text-main);
        }}
        .servico-preco {{
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--color-text-main);
            margin-bottom: 4px;
        }}
        .servico-selos {{
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 6px;
            margin-top: 10px;
        }}
        .servico-selo {{
            display: inline-flex;
            align-items: center;
            gap: 4px;
            background: var(--color-badge-bg);
            color: var(--color-badge-fg);
            border: 1px solid var(--color-badge-border);
            padding: 2px 8px;
            border-radius: var(--radius-sm);
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: none;
            letter-spacing: 0;
        }}
        /* Selo com ícone: etiqueta = mais barato, raio = mais rápido (cor do texto, sem verde) */
        .servico-selo .icon {{ width: 0.95em; height: 0.95em; vertical-align: 0; }}
        .prazos-aviso {{ margin: -12px 0 14px; font-size: 0.875rem; color: var(--color-text-muted); }}
        .servico-prazo {{
            font-size: 0.875rem;
            color: var(--color-text-muted);
            font-weight: 500;
        }}
        .servico-msg-prazo {{
            font-size: 0.8125rem;
            color: var(--color-text-muted);
            margin-top: 8px;
            padding: 6px 10px;
            background: var(--color-surface-hover);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-sm);
            text-align: left;
            word-break: break-word;
            line-height: 1.4;
        }}

        .empty-state {{
            text-align: center;
            padding: 60px 20px;
            color: var(--color-text-muted);
            background: var(--color-surface);
            border: 1px solid var(--color-border);
            border-radius: var(--radius-lg);
        }}
        .empty-state .empty-icon {{ font-size: 1.75rem; margin-bottom: 10px; line-height: 1; }}
        .empty-state h2 {{ margin: 0 0 6px; font-size: 1.25rem; color: var(--color-text-main); }}
        .empty-state p {{ margin: 0 0 16px; }}
        .empty-state.filtro-vazio {{ padding: 32px 20px; }}
        .empty-state.filtro-vazio p {{ margin: 0 0 16px; font-size: 1rem; color: var(--color-text-main); }}
        .empty-state .empty-icon .icon {{ width: 1em; height: 1em; color: var(--color-text-subtle); }}

        @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}

        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration: 0.01ms !important;
                transition-duration: 0.01ms !important;
            }}
            .btn-theme:active, .btn-limpar:active {{ transform: none; }}
        }}

        @media (max-width: 640px) {{
            body {{ padding: 12px 12px 24px; }}
            /* Título em uma linha (1.25rem, DESIGN.md); o tema fica no canto, na mesma linha do título */
            header {{ margin-bottom: 14px; text-align: left; }}
            h1 {{ display: flex; align-items: center; min-height: 44px; padding-right: 52px; font-size: 1.25rem; line-height: 1.6; }}
            .so-desk {{ display: none; }}
            .so-cel {{ display: inline; }}
            .meta {{ margin-top: 2px; font-size: 0.8125rem; line-height: 1.4; }}
            .config-info {{ margin-top: 6px; padding: 4px 12px; font-size: 0.8125rem; }}
            /* Nav igual à do painel (lote A): faixa de 44px, uma linha, fixa ao rolar, fundo sólido */
            .nav-tabs {{
                position: sticky; top: 0; z-index: 20;
                flex-wrap: nowrap; gap: 6px; margin: 10px 0 16px 0; padding: 0;
                background: var(--color-surface);
            }}
            .nav-tab {{ flex: 1 1 auto; justify-content: center; min-height: 44px; min-width: 0; padding: 0 10px; font-size: 0.8125rem; white-space: nowrap; }}
            .nav-tab .icon {{ display: none; }}
            .summary {{ grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); gap: 8px; margin-bottom: 14px; }}
            .summary-card {{ min-width: 0; padding: 8px 10px; }}
            .summary-number {{ font-size: 1.25rem; white-space: nowrap; }}
            .summary-label {{ font-size: 0.75rem; margin-top: 2px; }}
            .servicos-indisponiveis {{ padding: 0 16px 12px; }}
            .filter-bar {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 8px 10px;
                padding: 10px;
                margin-bottom: 12px;
            }}
            /* Tema só com ícone no celular (rótulo continua no aria-label): o título não cruza o botão */
            .btn-theme {{ width: 44px; padding: 0; justify-content: center; position: relative; }}
            /* Só o ícone aparece; o rótulo visível fica fora da tela (sr-only), para o nome acessível continuar sendo "Claro"/"Escuro" (WCAG 4.1.2) */
            [data-theme] .btn-theme span {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
            .search-input {{ min-height: 44px; padding: 10px 14px 10px 44px; }}
            .search-icon {{ left: 14px; }}
            .filter-group {{ flex-direction: column; align-items: stretch; gap: 2px; min-width: 0; }}
            .filter-group label {{ font-size: 0.8125rem; line-height: 1.3; }}
            .filter-group input {{ width: 100%; min-width: 0; }}
            .filter-bar .search-wrapper {{ grid-column: 1 / -1; }}
            .filter-count, .filter-aviso {{ grid-column: 1 / -1; margin-left: 0; text-align: center; }}
            .filter-count:empty {{ display: none; }}
            .pedido-card {{ margin-bottom: 14px; scroll-margin-top: 72px; }}
            .pedido-header {{ flex-direction: column; align-items: flex-start; padding: 12px 16px; gap: 6px; }}
            .pedido-right {{ align-items: flex-start; }}
            .servicos-grid {{ padding: 12px 16px; gap: 8px; }}
            .servico-card {{ padding: 12px; }}
            .servico-nome {{ margin-bottom: 4px; }}
        }}
        /* Celular a partir de 360px: serviços lado a lado (2 colunas); abaixo disso, uma coluna */
        @media (min-width: 360px) and (max-width: 640px) {{
            .servicos-grid {{ grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); }}
            .servico-card {{ min-width: 0; }}
            /* Serviço com aviso ocupa a linha inteira: o aviso não fica numa coluna estreita */
            .servico-card:has(.servico-msg-prazo) {{ grid-column: 1 / -1; }}
        }}
        /* Abaixo de 360px: uma coluna */
        @media (max-width: 359px) {{
            .servicos-grid {{ grid-template-columns: 1fr; }}
        }}
        /* Desktop (acima de 640px): cada serviço vira uma linha compacta na largura do cartão.
           Colunas: Serviço | Preço | Prazo | Selos (alinhadas entre as linhas). */
        @media (min-width: 641px) {{
            .servicos-grid {{ display: flex; flex-direction: column; gap: 6px; padding: 10px 24px 4px; }}
            .servico-card.disponivel {{
                display: grid;
                grid-template-columns: minmax(0, 1fr) 120px 150px minmax(0, 1.4fr);
                column-gap: 16px;
                align-items: center;
                min-height: 44px;
                padding: 6px 14px;
                text-align: left;
                border-radius: var(--radius-md);
            }}
            /* Mais barato: realce sutil na borda esquerda, na cor de destaque (sem verde) */
            .servico-nome {{ margin: 0; font-size: 0.875rem; }}
            .servico-preco {{ margin: 0; font-size: 1.25rem; line-height: 1.3; }}
            .servico-prazo {{ white-space: nowrap; }}
            .servico-selos {{ grid-column: 4; grid-row: 1; justify-content: flex-end; flex-wrap: nowrap; margin: 0; }}
            .servico-selo {{ white-space: nowrap; }}
            .servico-msg-prazo {{ grid-column: 1 / -1; margin-top: 4px; }}
            .servicos-indisponiveis {{ padding: 0 24px 14px; }}
        }}
        /* ===== Mesa Limpa (lote C): tokens iguais aos de web/css/main.css; ver DESIGN.md ===== */
        :root {{
            --font-sans: "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif;
            --font-display: "Segoe UI Variable Display", "Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif;
            --font-mono: "Cascadia Mono", "Cascadia Code", ui-monospace, SFMono-Regular, Consolas, monospace;
            --color-primary: #2554d9;
            --color-primary-hover: #1d44b8;
            --color-primary-light: #eef2fd;
            --color-link: #2554d9;
            --color-bg: #f6f7f9;
            --color-surface: #ffffff;
            --color-surface-hover: #f1f3f6;
            --color-header-bg: #f1f3f6;
            --color-border: #e3e6ea;
            --color-border-strong: #7b8594;
            --color-text-main: #101828;
            --color-text-muted: #475467;
            --color-text-subtle: #667085;
            --radius-sm: 6px;
            --radius-md: 8px;
            --radius-lg: 10px;
            --shadow-sm: none;
            --shadow-md: 0 1px 2px rgba(16, 24, 40, 0.06), 0 2px 8px -2px rgba(16, 24, 40, 0.08);
            --motion: 120ms ease-out;
            --transition: color var(--motion), background-color var(--motion), border-color var(--motion), box-shadow var(--motion);
        }}
        [data-theme="dark"] {{
            --color-bg: #0e1116;
            --color-surface: #151a21;
            --color-surface-hover: #1b212a;
            --color-header-bg: #1b212a;
            --color-border: #262d38;
            --color-border-strong: #6b7585;
            --color-text-main: #e8ebf0;
            --color-text-muted: #a3adbb;
            --color-text-subtle: #8a94a3;
            --color-primary: #2f62e6;
            --color-primary-hover: #2552c4;
            --color-primary-light: #1b2333;
            --color-link: #8db0ff;
            --shadow-md: 0 0 0 1px #343c49;
        }}
        body {{ font-family: var(--font-sans); font-size: 0.875rem; line-height: 1.5; }}
        h1, [data-theme="dark"] h1 {{ font-family: var(--font-display); font-size: 1.5rem; font-weight: 600; letter-spacing: -0.01em; color: var(--color-text-main); }}
        .nav-tab {{ height: 40px; padding: 0 12px; border: 0; border-radius: 0; background: transparent; font-weight: 500; font-size: 0.8125rem; color: var(--color-text-muted); }}
        .nav-tab:hover {{ color: var(--color-text-main); background: var(--color-surface-hover); }}
        .nav-tab.active, .nav-tab.active:hover {{ color: var(--color-text-main); font-weight: 600; background: transparent; box-shadow: inset 0 -2px 0 var(--color-primary); }}
        .nav-tab.active::after {{ display: none; }}
        .btn-theme, .btn-limpar {{ border-radius: var(--radius-md); box-shadow: none; transform: none; }}
        .summary-card {{ border-radius: var(--radius-md); box-shadow: none; animation: none; }}
        .summary-card:hover {{ border-color: var(--color-border-strong); box-shadow: var(--shadow-md); transform: none; }}
        .summary-number {{ font-family: var(--font-display); font-size: 1.5rem; font-weight: 600; line-height: 1.1; font-variant-numeric: tabular-nums; }}
        .summary-label {{ font-size: 0.8125rem; font-weight: 500; text-transform: none; letter-spacing: 0; color: var(--color-text-muted); }}
        .rotulo-curto {{ display: none; }}
        .pedido-card {{ border-radius: var(--radius-md); box-shadow: none; animation: none; }}
        /* CEP em monoespaçada (Mesa Limpa): dados de rastreio e endereço ficam com a fonte de código */
        .cep {{ font-family: var(--font-mono); }}
        /* Pesos: no máximo 600 (DESIGN.md, "Hierarchy") */
        strong, b {{ font-weight: 600; }}
        .pedido-card:hover {{ border-color: var(--color-border-strong); box-shadow: var(--shadow-md); }}
        .servico-card {{ border-radius: var(--radius-md); }}
        .servico-preco {{ font-size: 1rem; font-weight: 600; font-variant-numeric: tabular-nums; }}
        @media (max-width: 640px) {{
            h1, [data-theme="dark"] h1 {{ font-size: 1.25rem; }}
            .nav-tab {{ height: 44px; min-height: 44px; padding: 0 10px; }}
            .summary-number {{ font-size: 1.25rem; }}
            .summary-label {{ font-size: 0.75rem; margin-top: 2px; }}
            /* Celular: o rótulo longo sai da tela, mas continua na árvore de acessibilidade (sr-only);
               o curto é o visível e fica com aria-hidden no HTML */
            .rotulo-longo {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
            .rotulo-curto {{ display: inline; }}
            #sumMenorPedido {{ display: none; }}
        }}
    </style>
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
                <button type="button" class="btn-theme" onclick="toggleTheme()">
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
                <input type="search" id="busca" class="search-input" placeholder="Buscar pedido, cliente, cidade ou CEP" data-placeholder-longo="Buscar pedido, cliente, cidade ou CEP" data-placeholder-curto="Pedido, cliente, cidade ou CEP" aria-label="Buscar pedido, cliente, cidade ou CEP" autocomplete="off" oninput="aplicarFiltros()">
            </div>
            <div class="filter-group">
                <label for="valMin">Valor mínimo<span class="so-desk"> do pedido</span> (R$)</label>
                <input type="number" id="valMin" min="0" step="any" inputmode="decimal" placeholder="Sem mínimo" oninput="aplicarFiltros()">
            </div>
            <div class="filter-group">
                <label for="valMax">Valor máximo<span class="so-desk"> do pedido</span> (R$)</label>
                <input type="number" id="valMax" min="0" step="any" inputmode="decimal" placeholder="Sem limite" oninput="aplicarFiltros()">
            </div>
            <span class="filter-count" id="filterCount" aria-live="polite"></span>
            <p class="filter-aviso" id="filterAviso" aria-live="polite"></p>
        </div>

        <main id="conteudo" tabindex="-1">
        {cards_html}
        <div id="filtroVazio" role="status"></div>
        </main>
    </div>

    <script>
        // Lógica de Tema
        function lerTema() {{
            try {{ return localStorage.getItem('theme') || 'light'; }} catch (e) {{ return 'light'; }}
        }}
        function setTheme(theme) {{
            document.documentElement.setAttribute('data-theme', theme);
            try {{ localStorage.setItem('theme', theme); }} catch (e) {{ /* sem persistência */ }}
        }}
        function toggleTheme() {{
            setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
        }}
        setTheme(lerTema());

        // Placeholder da busca: frase curta só no celular, frase completa no desktop (mesma regra do painel)
        (function() {{
            const busca = document.getElementById('busca');
            if (!busca || !window.matchMedia) return;
            const telaPequena = window.matchMedia('(max-width: 640px)');
            const ajustarPlaceholder = function() {{
                const curto = busca.getAttribute('data-placeholder-curto');
                const longo = busca.getAttribute('data-placeholder-longo');
                const texto = telaPequena.matches && curto ? curto : longo;
                if (texto) busca.placeholder = texto;
            }};
            ajustarPlaceholder();
            if (telaPequena.addEventListener) telaPequena.addEventListener('change', ajustarPlaceholder);
        }})();

        // Lógica de Filtro: busca de texto e intervalo de valor, combinados
        function rotuloPedidos(numeros) {{
            if (numeros.length === 1) {{ return 'Pedido #' + numeros[0]; }}
            return 'Pedidos #' + numeros.slice(0, -1).join(', #') + ' e #' + numeros[numeros.length - 1];
        }}
        function normalizarTexto(texto) {{
            return texto.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase();
        }}
        function aplicarFiltros() {{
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

            cards.forEach(card => {{
                const val = parseFloat(card.getAttribute('data-valor')) || 0;
                const casaBusca = !termo || normalizarTexto(card.getAttribute('data-pedido') + ' ' + card.getAttribute('data-busca')).includes(termo);
                // Intervalo invertido: não filtra valor, só avisa
                if (casaBusca && (invertido || (val >= minVal && val <= maxVal))) {{
                    card.style.display = '';
                    visiveis++;
                    const m = parseFloat(card.getAttribute('data-menor'));
                    if (!isNaN(m)) {{
                        if (menor === null || m < menor) {{ menor = m; numerosMenor = [card.getAttribute('data-pedido')]; }}
                        else if (m === menor) {{ numerosMenor.push(card.getAttribute('data-pedido')); }}
                    }}
                    if (card.getAttribute('data-longo') === '1') {{ longos++; }}
                }} else {{
                    card.style.display = 'none';
                }}
            }});

            // Resumo reage ao filtro
            document.getElementById('sumMostrados').textContent = visiveis;
            document.getElementById('sumMenor').textContent = menor === null ? '—'
                : menor.toLocaleString('pt-BR', {{ style: 'currency', currency: 'BRL' }}).replace(/\\s/g, ' ');
            const linkMenor = document.getElementById('sumMenorLink');
            const pedidoMenor = document.getElementById('sumMenorPedido');
            if (linkMenor && pedidoMenor) {{
                if (numerosMenor.length) {{
                    linkMenor.setAttribute('href', '#pedido-' + numerosMenor[0]);
                    pedidoMenor.textContent = ' · ' + rotuloPedidos(numerosMenor);
                }} else {{
                    linkMenor.removeAttribute('href');
                    pedidoMenor.textContent = '';
                }}
            }}
            document.getElementById('sumLongo').textContent = longos;
            const cardLongo = document.getElementById('sumLongoCard');
            if (cardLongo) {{ cardLongo.hidden = longos === 0; }}

            aviso.textContent = invertido ? 'O mínimo é maior que o máximo.' : '';

            if (termo || ((minVal > 0 || maxInput) && !invertido)) {{
                countSpan.textContent = `Mostrando ${{visiveis}} de ${{cards.length}}`;
            }} else {{
                countSpan.textContent = '';
            }}

            if (cards.length > 0 && visiveis === 0) {{
                const mensagem = termo ? 'Nenhum pedido encontrado para esta busca.' : 'Nenhum pedido neste intervalo de valor.';
                vazio.innerHTML = '<div class="empty-state filtro-vazio">' +
                    '<p>' + mensagem + '</p>' +
                    '<button type="button" class="btn-limpar" onclick="limparFiltro()">Limpar filtro</button>' +
                    '</div>';
            }} else {{
                vazio.innerHTML = '';
            }}
        }}
        function limparFiltro() {{
            document.getElementById('busca').value = '';
            document.getElementById('valMin').value = '';
            document.getElementById('valMax').value = '';
            aplicarFiltros();
            document.getElementById('valMin').focus();
        }}

        // Link "Menor frete do lote": depois da rolagem do navegador, o foco vai para o cartão de destino
        document.getElementById('sumMenorLink').addEventListener('click', function () {{
            const id = this.getAttribute('href');
            const alvo = id ? document.querySelector(id) : null;
            if (alvo) {{ alvo.focus({{ preventScroll: true }}); }}
        }});

        // Atalhos: "/" foca a busca (fora de campos de texto) e Esc limpa a busca
        document.addEventListener('keydown', function (e) {{
            const busca = document.getElementById('busca');
            const digitando = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);
            if (e.key === '/' && !digitando && !e.ctrlKey && !e.metaKey && !e.altKey) {{
                e.preventDefault();
                busca.focus();
            }} else if (e.key === 'Escape' && document.activeElement === busca && busca.value) {{
                busca.value = '';
                aplicarFiltros();
            }}
        }});
    </script>
    <script src="alert_frete.js?v={int(time.time())}"></script>
</body>
</html>"""

        # Salva o HTML
        pasta_projeto = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        caminho_html = os.path.join(pasta_projeto, config.relatorio_html)

        with open(caminho_html, mode='w', encoding='utf-8') as f:
            f.write(html_page)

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
        with open(caminho_js, mode='w', encoding='utf-8') as f:
            f.write(js_content)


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
