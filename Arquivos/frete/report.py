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
from correios.nomes import nome_para_exibir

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
_ICONE_ESTRELA = (
    '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path d="M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5-5.9-3.2-5.9 3.2 1.2-6.5L2.5 9.4l6.6-.9z"/></svg>'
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

    Empate no menor preço (ou no menor prazo) entre serviços: aquele critério fica sem selo, porque não
    há "o" mais barato (30ª crítica). Só destaca quando há pelo menos duas opções comparáveis; com uma
    só, o selo seria ruído. O mesmo serviço nos dois critérios vira "Melhor opção" (ver `_selos_html`).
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

    return _vencedor_unico(precos), _vencedor_unico(prazos)


def _vencedor_unico(valores: dict[str, float]) -> str | None:
    """Código com o menor valor, só se houver 2+ opções e o menor não estiver empatado."""
    if len(valores) < 2:
        return None
    menor = min(valores.values())
    empatados = [c for c, v in valores.items() if v == menor]
    return empatados[0] if len(empatados) == 1 else None


def _selos_html(cod: str, cod_barato: str | None, cod_rapido: str | None) -> str:
    """Selos de um serviço: 'Melhor opção' quando ele é o mais barato e o mais rápido; senão um por critério."""
    if cod == cod_barato and cod == cod_rapido:
        return f'<span class="servico-selo servico-selo-melhor">{_ICONE_ESTRELA} Melhor opção</span>'
    selos = ""
    if cod == cod_barato:
        selos += f'<span class="servico-selo servico-selo-barato">{_ICONE_BARATO} Mais barato</span>'
    if cod == cod_rapido:
        selos += f'<span class="servico-selo servico-selo-rapido">{_ICONE_RAPIDO} Mais rápido</span>'
    return selos


def _lista_nomes(nomes: list[str]) -> str:
    """'A', 'A e B', 'A, B e C'."""
    if len(nomes) <= 1:
        return "".join(nomes)
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _aviso_servicos_html(fora_do_lote: list[tuple[str, str]]) -> str:
    """Nota única sobre serviços que não atendem nenhum pedido do lote (pares nome, motivo já escapados)."""
    if not fora_do_lote:
        return ""
    nomes = _lista_nomes([html.escape(n) for n, _ in fora_do_lote])
    if len(fora_do_lote) == 1:
        motivo = fora_do_lote[0][1]
        motivo = "sem atendimento para estas rotas" if motivo == _MOTIVO_PADRAO else motivo
        texto = f"{nomes} não atende nenhum pedido deste lote ({motivo})."
    else:
        texto = f"{nomes} não atendem nenhum pedido deste lote."
    return f'<p class="frete-aviso-servicos">{icone("info")} {texto}</p>'


class FreteReportGenerator:
    """Gera o HTML de opções de frete e o script de alertas."""

    def __init__(self, config: FreteConfig | None = None):
        self.config = config or FreteConfig()

    def gerar_html(
        self,
        pedidos_com_frete: list[dict[str, Any]],
        atrasados: int | None = None,
        urgencia: str = "",
        pasta_saida: str | None = None,
    ) -> str:
        """Gera e salva a página HTML premium com opções de frete.

        Args:
            pedidos_com_frete: Lista de dicts com dados do pedido e servicos (formato legado).
            atrasados: Contagem de atrasados que o painel mostra, para a aba Atrasados (None: sem número).
            urgencia: Nível do atrasado mais grave (baixa, media, alta) para a bolha da aba; '' sem atributo.
            pasta_saida: Pasta onde gravar a página e o alert_frete.js (padrão: raiz do projeto).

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

        # Serviços que não atendem nenhum pedido do lote viram uma nota única (e não uma coluna nem uma linha por pedido)
        codigos_config = list(config.servicos.keys())
        colunas = [
            c for c in codigos_config
            if any((p.get("servicos", {}).get(c) or {}).get("disponivel") for p in pedidos_com_frete)
        ]
        fora_do_lote: list[tuple[str, str]] = []
        if pedidos_com_frete:
            for c in codigos_config:
                if c in colunas:
                    continue
                motivos = [_motivo_indisponivel(p.get("servicos", {}).get(c) or {}) for p in pedidos_com_frete]
                proprio = next((m for m in motivos if m != _MOTIVO_PADRAO), _MOTIVO_PADRAO)
                fora_do_lote.append((config.servicos[c], proprio))
        aviso_servicos_html = _aviso_servicos_html(fora_do_lote)

        # Monta os cards de pedido (celular) e as linhas da tabela (PC)
        cards_html = ""
        linhas_html = ""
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

                    selos = _selos_html(cod, cod_barato, cod_rapido)
                    selos_html =f'\n                    <div class="servico-selos">{selos}</div>' if selos else ""

                    servicos_html += f"""
                <div class="servico-card disponivel{' barato' if cod == cod_barato else ''}">
                    <div class="servico-nome">{nome}</div>
                    <div class="servico-preco">{preco_display}</div>
                    {prazo_html}{msg_prazo_html}{selos_html}
                </div>"""
                elif cod in colunas:
                    # Só a exceção do pedido: o serviço que não atende nenhum pedido do lote está na nota única
                    indisponiveis.append((nome, _motivo_indisponivel(info)))

            nota_indisp = (
                "Nenhum serviço disponível para este destino."
                if not servicos_html
                else _linha_indisponiveis(indisponiveis, todos=False)
            )
            nota_html = f'\n            <p class="servicos-indisponiveis">{nota_indisp}</p>' if nota_indisp else ""
            menor_attr = f"{min(precos_pedido)}" if precos_pedido else ""
            grid_html = f"""
            <div class="servicos-grid">
                {servicos_html}
            </div>""" if servicos_html else ""

            # Texto da busca: cliente, cidade e CEP (com e sem hífen); o número do pedido já está em "pedido"
            cep_fmt = _fmt_cep(pedido.get('cep_destino', '—'))
            cep_digitos = "".join(ch for ch in cep_fmt if ch.isdigit())
            nome_original = str(pedido.get('nome_cliente') or '').strip()
            nome_cliente = nome_para_exibir(nome_original) or '—'
            # Quando o nome mudou, a busca ainda enxerga o original (com o CPF/CNPJ)
            nome_busca = nome_cliente if nome_original in ('', nome_cliente) else f"{nome_cliente} {nome_original}"
            texto_busca = html.escape(
                f"{nome_busca} {pedido.get('destino_label', '')} {cep_fmt} {cep_digitos}",
                quote=True,
            )
            situacao = pedido.get('situacao', '')
            # Pedido, cliente, cidade, situação e CEP vêm do Tiny: tudo que entra no HTML sai escapado
            numero_esc = html.escape(str(pedido['numero']), quote=True)
            situacao_esc = html.escape(str(situacao), quote=True)
            cliente_esc = html.escape(nome_cliente, quote=True)
            destino_esc = html.escape(str(pedido.get('destino_label', '—')), quote=True)
            cep_esc = html.escape(cep_fmt, quote=True)
            badge_html = f'<span class="pedido-badge">{situacao_esc}</span>' if situacao != situacao_comum else ""

            # Linha da tabela (PC): mesmos data-* do cartão; o id do pedido e o foco vão para a linha
            celulas = ""
            for cod in colunas:
                info = servicos_pedido.get(cod) or {"disponivel": False}
                if info.get("disponivel"):
                    prazo_cel = "" if sem_prazo_no_lote else (
                        f'<div class="servico-prazo">{icone("clock")} {_fmt_prazo(info.get("prazo"))}</div>'
                    )
                    selos_cel = _selos_html(cod, cod_barato, cod_rapido)
                    msg_cel = ""
                    if info.get("msg_prazo"):
                        msg = html.escape(str(info["msg_prazo"]), quote=True)
                        msg_cel = f'<span class="sr-only">Aviso: {msg}</span>'
                        prazo_cel = prazo_cel.replace('<div class="servico-prazo">', f'<div class="servico-prazo" title="{msg}">', 1)
                    celulas += (
                        f'<td class="frete-celula"><div class="frete-celula-topo">'
                        f'<span class="frete-preco">{html.escape(str(info.get("preco_fmt") or "—"))}</span>{selos_cel}</div>'
                        f"{prazo_cel}{msg_cel}</td>"
                    )
                else:
                    motivo = _motivo_indisponivel(info)
                    celulas += (
                        f'<td class="frete-celula frete-celula-indisp"><span class="frete-indisp" title="{motivo}">Indisponível</span>'
                        f'<span class="sr-only">: {motivo}</span></td>'
                    )
            cep_curto = html.escape(cep_fmt)
            linhas_html += f"""
                    <tr id="pedido-{numero_esc}" tabindex="-1" data-pedido="{numero_esc}" data-busca="{texto_busca}" data-valor="{valor_float}" data-menor="{menor_attr}" data-longo="{1 if prazo_longo else 0}">
                        <th scope="row" class="frete-pedido"><span class="frete-pedido-linha"><span class="pedido-numero"><span class="sr-only">Pedido </span>#{numero_esc}</span> <span class="pedido-valor">{valor_fmt}</span>{badge_html}</span><span class="frete-cliente" title="{cliente_esc}">{cliente_esc}</span></th>
                        <td class="frete-destino"><span class="frete-cidade">{destino_esc}</span><span class="cep frete-cep">{cep_curto}</span></td>
                        {celulas}
                    </tr>"""

            cards_html += f"""
        <div class="pedido-card" tabindex="-1" data-pedido="{numero_esc}" data-busca="{texto_busca}" data-valor="{valor_float}" data-menor="{menor_attr}" data-longo="{1 if prazo_longo else 0}">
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
            corpo_html = f"""
        <div class="empty-state">
            <div class="empty-icon">{icone("inbox")}</div>
            <h2 class="empty-titulo">Nenhum pedido em aberto</h2>
            <p class="empty-texto">Todos os pedidos do período já foram enviados ou não possuem CEP de destino.</p>
        </div>"""
            titulo_html = ""
        else:
            cabecalho_servicos = "".join(f'<th scope="col">{html.escape(config.servicos[c])}</th>' for c in colunas)
            corpo_html = f"""
        <div class="table-wrapper">
            <table class="orders-table frete-tabela">
                <caption class="sr-only">Fretes por pedido; preço e prazo de cada serviço</caption>
                <thead>
                    <tr>
                        <th scope="col">Pedido</th>
                        <th scope="col">Destino</th>
                        {cabecalho_servicos}
                    </tr>
                </thead>
                <tbody>{linhas_html}
                </tbody>
            </table>
        </div>
        <div class="frete-cartoes">{cards_html}
        </div>"""
            # O título conta o lote inteiro: não muda com o filtro (quem muda é o "Mostrando N de M")
            titulo_html = (
                f'<h2 class="frete-titulo">{total_pedidos} {"pedido" if total_pedidos == 1 else "pedidos"} em aberto</h2>'
            )

        # Menor frete do lote: link para o pedido de origem (no empate, o primeiro é o destino e os demais ficam no title)
        pedido_menor_attr = ""
        if minimos_pedidos:
            menor_valor = min(v for v, _ in minimos_pedidos)
            numeros_menor = [n for v, n in minimos_pedidos if v == menor_valor]
            ancora_menor = f' href="#pedido-{html.escape(numeros_menor[0], quote=True)}"'
            if len(numeros_menor) == 1:
                pedido_menor_txt = html.escape(f" · {_rotulo_pedidos(numeros_menor)}")
            else:
                lista = html.escape(_rotulo_pedidos(numeros_menor)[len("Pedidos "):])
                pedido_menor_attr = f' title="Pedidos {lista}"'
                pedido_menor_txt = f' · {len(numeros_menor)} pedidos<span class="sr-only">: {lista}</span>'
        else:
            ancora_menor = ""
            pedido_menor_txt = ""
        # O número do pedido fica dentro do link: o nome acessível diz de qual pedido é
        rotulo_menor_html = (
            f'<a class="summary-link" id="sumMenorLink"{ancora_menor}>'
            f'<span class="rotulo-longo">Menor frete do lote</span><span class="rotulo-curto" aria-hidden="true">Menor frete</span>'
            f'<span id="sumMenorPedido"{pedido_menor_attr}>{pedido_menor_txt}</span></a>'
        )

        html_page = f"""<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Frete — Rastreio Correios</title>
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
        {nav_html('frete', atrasados, urgencia)}
<div class="header-tools">
                <button type="button" class="btn-theme" id="btnTema">
                    {icone("moon")}{icone("sun")}
                    <span class="tema-escuro">Escuro</span><span class="tema-claro">Claro</span>
                </button>
            </div>

        <div class="summary" id="resumo" aria-live="polite">
            <div class="summary-card">
                <div class="summary-number num-blue" id="sumMostrados">{total_pedidos}</div>
                <div class="summary-label"><span class="rotulo-longo" id="sumMostradosRotulo">{"Pedido mostrado" if total_pedidos == 1 else "Pedidos mostrados"}</span><span class="rotulo-curto" id="sumMostradosCurto" aria-hidden="true">{"Pedido" if total_pedidos == 1 else "Pedidos"}</span></div>
            </div>
            <div class="summary-card">
                <div class="summary-number num-neutral" id="sumMenor">{_fmt_brl(min(total_menores)) if total_menores else "—"}</div>
                <div class="summary-label">{rotulo_menor_html}</div>
            </div>
            <div class="summary-card" id="sumLongoCard">
                <div class="summary-number num-neutral" id="sumLongo">{total_longos}</div>
                <div class="summary-label"><span class="rotulo-longo">Com prazo acima de 3 dias</span><span class="rotulo-curto" aria-hidden="true">Prazo &gt; 3 dias</span></div>
            </div>
        </div>

        {titulo_html}
        {aviso_servicos_html}
        {aviso_prazos_html}
        <div class="filter-bar">
            <div class="search-wrapper">
                <span class="search-icon" aria-hidden="true">{icone("search")}</span>
                <input type="search" id="busca" class="search-input" placeholder="Buscar pedido, cliente, cidade ou CEP" data-placeholder-longo="Buscar pedido, cliente, cidade ou CEP" data-placeholder-curto="Pedido, cliente, cidade ou CEP" aria-label="Buscar pedido, cliente, cidade ou CEP" autocomplete="off">
            </div>
            <div class="filter-group">
                <label for="valMin">Valor mínimo<span class="so-desk"> do pedido</span> (R$)</label>
                <input type="number" id="valMin" min="0" step="any" inputmode="decimal" placeholder="Sem mínimo" aria-describedby="valMin-erro">
                <p class="campo-erro" id="valMin-erro" aria-live="polite"></p>
            </div>
            <div class="filter-group">
                <label for="valMax">Valor máximo<span class="so-desk"> do pedido</span> (R$)</label>
                <input type="number" id="valMax" min="0" step="any" inputmode="decimal" placeholder="Sem limite" aria-describedby="valMax-erro">
                <p class="campo-erro" id="valMax-erro" aria-live="polite"></p>
            </div>
            <span class="filter-count" id="filterCount" aria-live="polite"></span>
        </div>

        <main id="conteudo" tabindex="-1">
        {corpo_html}
        <div id="filtroVazio" role="status"></div>
        </main>
    </div>

    <script src="web/js/frete.js?v={versao}"></script>
    <script src="alert_frete.js?v={versao}"></script>
</body>
</html>"""

        # Salva o HTML
        pasta_projeto = pasta_saida or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
        e é injetado por JS em qualquer página; os estilos (.af-*) estão em web/css/main.css.
        """
        # json.dumps: lista JS válida, com aspas e barras dos números de pedido escapadas
        js_content = _ALERT_JS_TEMPLATE.replace("__PEDIDOS__", json.dumps(pedidos_com_prazo_longo))

        caminho_js = os.path.join(pasta_projeto, "alert_frete.js")
        gravar_texto(caminho_js, js_content)


# Modal de aviso de prazo longo (alert_frete.js). Texto bruto: sem f-string, o marcador
# __PEDIDOS__ é trocado pela lista de pedidos. Os estilos do modal vivem em web/css/main.css.
_ALERT_JS_TEMPLATE = r"""(function() {
    const pedidosComPrazo = __PEDIDOS__;
    if (pedidosComPrazo.length === 0) { return; }

    const cacheKey = "alerta_prazo_v2_" + pedidosComPrazo.join("_");
    let jaAvisado = false;
    try { jaAvisado = !!localStorage.getItem(cacheKey); } catch (e) { jaAvisado = false; }
    if (jaAvisado) { return; }

    // A página de frete abre já no primeiro pedido com prazo longo (linha da tabela no PC, cartão no celular)
    const destino = 'opcoes_frete.html' + '#pedido-' + encodeURIComponent(pedidosComPrazo[0]);

    const mensagem = pedidosComPrazo.length === 1
        ? "O pedido " + pedidosComPrazo[0] + " tem prazo de entrega acima de 3 dias úteis."
        : "Os pedidos " + pedidosComPrazo.join(", ") + " têm prazo de entrega acima de 3 dias úteis.";

    // O aviso só conta como visto quando o operador o fecha (Fechar, Esc ou Ver opções), não quando aparece
    function marcarComoVisto() {
        try { localStorage.setItem(cacheKey, "true"); } catch (e) { /* sem persistencia */ }
    }

    // 1. Modal visual (tema atual da pagina, com prefers-color-scheme como reserva)
    let temaEscuro = false;
    try {
        const tema = document.documentElement.getAttribute('data-theme');
        temaEscuro = tema ? tema === 'dark'
            : !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
    } catch (e) { temaEscuro = false; }

    // Os estilos do modal (.af-*) ficam em web/css/main.css, que todas as páginas carregam (o modal não injeta estilo)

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
        marcarComoVisto();
        document.removeEventListener('keydown', aoTeclar, true);
        if (overlay.parentNode) { overlay.parentNode.removeChild(overlay); }
        // Devolve o foco a quem o tinha; sem ninguém (foco no body), vai para o h1 da página
        let alvo = elementoAnterior;
        if (!alvo || alvo === document.body || typeof alvo.focus !== 'function' || !document.contains(alvo)) {
            alvo = document.querySelector('h1');
            if (alvo && !alvo.hasAttribute('tabindex')) { alvo.setAttribute('tabindex', '-1'); }
        }
        if (alvo) { alvo.focus(); }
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
        marcarComoVisto();
        window.location.href = destino;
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
                window.location.href = destino;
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
})();
"""
