"""Página "Entregues": as entregas da semana atual e da anterior, lidas do histórico local.

As funções de histórico vêm de `historico_entregas`. Esta função só monta o HTML; a gravação
fica em `gerar_pagina_entregues`.
"""

import os
import time
from datetime import datetime, timedelta
from html import escape

from correios import atraso_estados, recuperacao
from correios.cache import gravar_texto
from correios.cards import estado_vazio_html
from correios.historico_entregas import _inicio_semana, dias_ate_entrega, entregas_da_semana, resumo
from correios.icons import ICON_SPRITE
from correios.navegacao import ferramentas_html, nav_html
from correios.nomes import nome_para_exibir

ARQUIVO_ENTREGUES = "entregues_semana.html"

# Acima deste número de dias, o tempo de entrega recebe o tom de aviso (o mesmo de atrasados)
LIMITE_DIAS_AVISO = 7


def _intervalo_semana(agora: datetime, deslocamento: int):
    """Segunda e domingo da semana de `agora`, deslocada em semanas."""
    segunda = _inicio_semana(agora, deslocamento)
    return segunda, segunda + timedelta(days=6)


def _texto(valor: str | None) -> str:
    """Texto escapado; vazio vira traço."""
    return escape(valor) if valor else "—"


def _nome_html(cliente: str | None) -> str:
    """Nome do cliente sem o CPF/CNPJ do Tiny (o dado guardado não muda)."""
    nome = nome_para_exibir(cliente)
    return f'<span class="entregues-nome" title="{escape(nome, quote=True)}">{_texto(nome)}</span>'


def _fmt_data(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return escape(iso)


def _fmt_dias(valor: float) -> str:
    return f"{valor:.1f}".replace(".", ",")


def _dias_texto(valor: float) -> str:
    """"1,0 dia" / "2,0 dias": abaixo de 2 é singular, pelo número que aparece (1,96 vira "2,0 dias").
    O espaço não separável impede a quebra entre o número e a palavra."""
    unidade = "dia" if round(valor, 1) < 2 else "dias"
    return f"{_fmt_dias(valor)}&nbsp;{unidade}"


def _celula_dias(item: dict) -> str:
    dias = dias_ate_entrega(item)
    if dias is None:
        return "—"
    # Espaço não separável: "1,9 dias" não quebra no celular
    texto = _dias_texto(dias)
    if dias > LIMITE_DIAS_AVISO:
        return f'<span class="dias-badge urgencia-baixa">{texto}</span>'
    return texto


def _celula_prazo(item: dict) -> str:
    """"Fora do prazo": o selo com os dias além da data prevista, "No prazo" ou o traço sem data prevista."""
    alem = atraso_estados.dias_alem_do_prazo(item)
    if alem is None:
        return '<span class="prazo-sem" aria-hidden="true">—</span><span class="sr-only">sem data prevista</span>'
    if alem <= 0:
        return '<span class="prazo-ok">No prazo</span>'
    prevista = datetime.fromisoformat(item["dt_prevista"])
    chegada = datetime.fromisoformat(item["chegada_em"])
    titulo = escape(f"Previsto para {prevista:%d/%m/%Y} · chegou em {chegada:%d/%m/%Y}", quote=True)
    unidade = "dia" if alem == 1 else "dias"
    return (
        f'<span class="selo-prazo" title="{titulo}">+{alem}&nbsp;{unidade}</span>'
        '<span class="sr-only"> além da data prevista pelos Correios</span>'
    )


def _contagem_fora_do_prazo(itens: list[dict]) -> str:
    """Linha do cartão "Entregues": quantas chegaram depois da data prevista, sobre o total da semana.
    Entregas sem data prevista não contam como fora do prazo (mas entram no total)."""
    fora = 0
    for item in itens:
        alem = atraso_estados.dias_alem_do_prazo(item)
        if alem is not None and alem > 0:
            fora += 1
    if not fora:
        return "Nenhuma fora do prazo"
    percentual = (fora * 200 + len(itens)) // (len(itens) * 2)
    return f"{fora} fora do prazo ({percentual}%)"


def _resumo_html(itens: list[dict]) -> str:
    info = resumo(itens)
    media = "—" if info["media_dias"] is None else _fmt_dias(info["media_dias"])
    mais = info["mais_demorado"]
    if mais is None:
        numero_mais, rotulo_mais = "—", "Mais demorado"
    else:
        numero_mais = f"#{escape(mais['pedido'])}"
        # Espaços não separáveis: o "·" não fica no início da linha quando o rótulo quebra
        # Só o número e "dias" ficam juntos: a quebra pode acontecer depois de "Mais demorado" (cabe em 375px)
        rotulo_mais = f"Mais demorado · {_dias_texto(dias_ate_entrega(mais))}"
    return f"""
            <div class="summary">
                <div class="summary-card">
                    <div class="summary-number">{info["total"]}</div>
                    <div class="summary-label">Entregues</div>
                    <div class="summary-sub">{_contagem_fora_do_prazo(itens)}</div>
                </div>
                <div class="summary-card">
                    <div class="summary-number">{media}</div>
                    <div class="summary-label">Média de dias até a entrega</div>
                </div>
                <div class="summary-card">
                    <div class="summary-number">{numero_mais}</div>
                    <div class="summary-label">{rotulo_mais}</div>
                </div>
            </div>"""


def _linhas_html(itens: list[dict]) -> str:
    linhas = ""
    for item in itens:
        rastreio = escape(item["rastreio"], quote=True)
        linhas += f"""
                    <tr role="row">
                        <td role="cell" data-label="Pedido"><strong>#{escape(item["pedido"])}</strong></td>
                        <td role="cell" data-label="Cliente">{_nome_html(item.get("cliente"))}</td>
                        <td role="cell" data-label="Rastreio"><span class="entregues-rastreio">{rastreio}</span><button type="button" class="btn-copy" data-copy="{rastreio}" aria-label="Copiar rastreio {rastreio}">Copiar rastreio</button></td>
                        <td role="cell" data-label="Cidade" class="col-secundaria">{_texto(item.get("cidade"))}</td>
                        <td role="cell" data-label="Postado em" class="col-secundaria">{_fmt_data(item.get("postado_em"))}</td>
                        <td role="cell" data-label="Entregue em">{_fmt_data(item.get("entregue_em"))}</td>
                        <td role="cell" data-label="Fora do prazo">{_celula_prazo(item)}</td>
                        <td role="cell" data-label="Dias até entregar">{_celula_dias(item)}</td>
                    </tr>"""
    return linhas


def _secao_html(indice: int, titulo: str, itens: list[dict]) -> str:
    """Uma semana: resumo e tabela, ou o estado vazio. Só a semana escolhida fica visível."""
    oculta = "" if indice == 0 else " hidden"
    # Texto que o leitor de tela anuncia ao trocar de semana
    quantidade = "nenhuma entrega" if not itens else ("1 entrega" if len(itens) == 1 else f"{len(itens)} entregas")
    anuncio = f"{'Esta semana' if indice == 0 else 'Semana anterior'}: {quantidade}"
    if not itens:
        # O texto segue a semana mostrada
        vazio = "Nenhuma entrega nesta semana" if indice == 0 else "Nenhuma entrega na semana anterior"
        corpo = f"""
            <div class="table-wrapper">
                {estado_vazio_html(vazio, "Entregas aparecem aqui quando os Correios confirmam a entrega.")}
            </div>"""
    else:
        corpo = f"""{_resumo_html(itens)}
            <div class="table-wrapper">
                <table role="table">
                    <caption class="sr-only">{titulo}</caption>
                    <thead role="rowgroup">
                        <tr role="row">
                            <th role="columnheader" scope="col">Pedido</th>
                            <th role="columnheader" scope="col">Cliente</th>
                            <th role="columnheader" scope="col">Rastreio</th>
                            <th role="columnheader" scope="col" class="col-secundaria">Cidade</th>
                            <th role="columnheader" scope="col" class="col-secundaria">Postado em</th>
                            <th role="columnheader" scope="col">Entregue em</th>
                            <th role="columnheader" scope="col">Fora do prazo</th>
                            <th role="columnheader" scope="col">Dias até entregar</th>
                        </tr>
                    </thead>
                    <tbody role="rowgroup">{_linhas_html(itens)}
                    </tbody>
                </table>
            </div>"""
    return f"""
        <section class="entregues-painel" data-painel-semana="{indice}" data-anuncio="{escape(anuncio, quote=True)}" aria-labelledby="titulo-semana-{indice}"{oculta}>
            <h2 id="titulo-semana-{indice}" class="entregues-titulo">{titulo}</h2>{corpo}
        </section>"""


def _linha_estado_html(estado: atraso_estados.EstadoAtraso) -> str:
    """Uma linha da tabela de estados; a recorrente ganha a classe, a barra e o selo."""
    uf = escape(estado.uf)
    classe = ' class="estado-recorrente"' if estado.recorrente else ""
    selo = ' <span class="selo-recorrente">Recorrente</span>' if estado.recorrente else ""
    # Negrito só nos recorrentes: o peso separa quem merece atenção dos demais
    nome_uf = f"<strong>{uf}</strong>" if estado.recorrente else uf
    media = "—" if estado.media_dias_alem is None else _dias_texto(estado.media_dias_alem)
    return f"""
                    <tr role="row"{classe}>
                        <td role="cell" data-label="Estado">{nome_uf}{selo}</td>
                        <td role="cell" data-label="Entregas">{estado.entregas}</td>
                        <td role="cell" data-label="Fora do prazo">{estado.atrasadas} ({estado.percentual}%)</td>
                        <td role="cell" data-label="Atraso médio">{media}</td>
                    </tr>"""


def _frase_principal_html(avaliados: list[atraso_estados.EstadoAtraso]) -> str:
    """Resposta da seção: quais estados são recorrentes, na ordem da tabela."""
    ufs = [f"<strong>{escape(e.uf)}</strong>" for e in avaliados if e.recorrente]
    if not ufs:
        texto = f"Nenhum estado com atraso recorrente nos últimos {atraso_estados.JANELA_DIAS} dias."
        if any(e.atrasadas for e in avaliados):
            texto += " Ainda há entregas fora do prazo; veja a tabela."
    else:
        lista = ufs[0] if len(ufs) == 1 else f"{', '.join(ufs[:-1])} e&nbsp;{ufs[-1]}"
        rotulo = "1 estado" if len(ufs) == 1 else f"{len(ufs)} estados"
        texto = f"{rotulo} com atraso recorrente: {lista}"
    return f'<p class="estados-resumo-principal">{texto}</p>'


def _regra_texto() -> str:
    """A regra de "recorrente", montada com as constantes (nunca com números escritos aqui)."""
    return (
        f"Um estado é recorrente quando tem, nos últimos {atraso_estados.JANELA_DIAS} dias, "
        f"{atraso_estados.MINIMO_ENTREGAS} ou mais entregas, {atraso_estados.MINIMO_ATRASADAS} ou mais "
        f"fora do prazo e pelo menos {atraso_estados.PERCENTUAL_MINIMO}% fora do prazo."
    )


def _secao_estados_html(historico: dict, agora: datetime) -> str:
    """Seção "Estados com atraso recorrente", acima do seletor de semana. Aceita histórico sem `recuperacao`."""
    resumo_estados = atraso_estados.resumo_por_estado((historico.get("entregas") or {}).values(), agora)
    meta = (
        f"Últimos {atraso_estados.JANELA_DIAS} dias · fora do prazo: chegou depois da data prevista pelos Correios"
    )
    if resumo_estados.desde:
        meta += f" · Dados desde {resumo_estados.desde:%d/%m/%Y}"

    notas_recuperacao = ""
    andamento = recuperacao.progresso(historico)
    if andamento:
        notas_recuperacao = f'<p class="estados-nota">Recuperando entregas anteriores: {andamento[0]} de {andamento[1]}</p>'

    notas_demais = []
    if resumo_estados.poucas:
        lista = ", ".join(f"{escape(uf)} ({qtd})" for uf, qtd in resumo_estados.poucas)
        notas_demais.append(f'<p class="estados-nota">Poucas entregas para avaliar: {lista}</p>')
    if resumo_estados.fora_da_conta:
        n = resumo_estados.fora_da_conta
        frase = "1 entrega sem data prevista ou estado ficou" if n == 1 else f"{n} entregas sem data prevista ou estado ficaram"
        notas_demais.append(f'<p class="estados-nota">{frase} fora da conta.</p>')

    if resumo_estados.avaliados:
        linhas = "".join(_linha_estado_html(estado) for estado in resumo_estados.avaliados)
        # O resumo vem antes da tabela: o leitor de tela ouve a resposta e a regra antes do detalhe
        todas = ([notas_recuperacao] if notas_recuperacao else []) + notas_demais
        notas = "".join(f"\n                    {n}" for n in todas)
        return f"""<section class="estados-atraso" aria-labelledby="titulo-estados">
            <h2 id="titulo-estados">Estados com atraso recorrente</h2>
            <p class="estados-meta">{meta}</p>
            <div class="estados-corpo">
                <div class="estados-resumo">
                    {_frase_principal_html(resumo_estados.avaliados)}
                    <p class="estados-regra">{_regra_texto()}</p>{notas}
                </div>
                <div class="table-wrapper">
                    <table role="table" class="estados-tabela">
                        <caption class="sr-only">Entregas fora do prazo por estado, últimos {atraso_estados.JANELA_DIAS} dias</caption>
                        <thead role="rowgroup">
                            <tr role="row">
                                <th role="columnheader" scope="col">Estado</th>
                                <th role="columnheader" scope="col">Entregas</th>
                                <th role="columnheader" scope="col">Fora do prazo</th>
                                <th role="columnheader" scope="col">Atraso médio</th>
                            </tr>
                        </thead>
                        <tbody role="rowgroup">{linhas}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>"""

    vazio = estado_vazio_html(
        "Ainda não há entregas suficientes por estado",
        "Os números aparecem conforme as entregas acontecem. "
        f"Um estado entra na conta a partir de {atraso_estados.MINIMO_ENTREGAS} entregas nos últimos "
        f"{atraso_estados.JANELA_DIAS} dias.",
    )
    antes = f"\n            {notas_recuperacao}" if notas_recuperacao else ""
    depois = "".join(f"\n            {n}" for n in notas_demais)
    return f"""<section class="estados-atraso" aria-labelledby="titulo-estados">
            <h2 id="titulo-estados">Estados com atraso recorrente</h2>
            <p class="estados-meta">{meta}</p>{antes}
            {vazio}{depois}
        </section>"""


def montar_html_entregues(
    historico: dict, agora: datetime, *, dados_em: datetime, atrasados: int | None = None, urgencia: str = ""
) -> str:
    """HTML completo da página Entregues, com as semanas atual e anterior. Não faz I/O.

    `agora` define as semanas; `dados_em` é a hora dos dados consultados (a mesma do painel) e aparece em "Dados de".
    `atrasados` é a contagem de atrasados que o menu mostra; sem ela, a aba aparece sem número.
    """
    semana_atual = entregas_da_semana(historico, agora, 0)
    semana_anterior = entregas_da_semana(historico, agora, -1)

    seg_atual, dom_atual = _intervalo_semana(agora, 0)
    seg_anterior, dom_anterior = _intervalo_semana(agora, -1)
    rotulo_atual = f'Esta semana <span class="intervalo">({seg_atual:%d/%m}–{dom_atual:%d/%m})</span>'
    titulo_atual = f"Entregas desta semana ({seg_atual:%d/%m}–{dom_atual:%d/%m})"
    titulo_anterior = f"Entregas da semana anterior ({seg_anterior:%d/%m}–{dom_anterior:%d/%m})"
    versao = int(time.time())

    return f"""<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Entregues — Rastreio Correios</title>
    <link rel="stylesheet" href="web/css/main.css?v={versao}">
    <link rel="stylesheet" href="web/css/components.css?v={versao}">
</head>
<body>
    {ICON_SPRITE}
    <a class="skip-link" href="#conteudo">Pular para as entregas</a>
    <div id="toast" class="toast" role="status" aria-live="polite"></div>
    <div class="container">
        <header>
            <div class="header-main">
                <h1><svg class="icon icon-check-circle" aria-hidden="true" focusable="false"><use href="#i-check-circle"></use></svg> Entregues</h1>
                <div class="meta">Pedidos entregues por semana · Dados de {dados_em:%d/%m %H:%M}</div>
            </div>
        </header>
        {nav_html('entregues', atrasados, urgencia)}
{ferramentas_html(False)}

        <main id="conteudo" tabindex="-1">
            {_secao_estados_html(historico, agora)}
            <div class="entregues-seletor" role="group" aria-label="Escolher semana">
                <button type="button" data-semana="0" aria-pressed="true">{rotulo_atual}</button>
                <button type="button" data-semana="1" aria-pressed="false">Semana anterior</button>
            </div>
            <p id="entregues-anuncio" class="sr-only" role="status" aria-live="polite"></p>
            {_secao_html(0, titulo_atual, semana_atual)}
            {_secao_html(1, titulo_anterior, semana_anterior)}
        </main>
    </div>

    <script src="web/js/app.js?v={versao}"></script>
    <script src="web/js/entregues.js?v={versao}"></script>
</body>
</html>"""


def gerar_pagina_entregues(
    historico: dict, agora: datetime, destino: str, *, dados_em: datetime, atrasados: int | None = None,
    urgencia: str = "",
) -> str:
    """Grava `entregues_semana.html` na pasta `destino` e devolve o caminho do arquivo."""
    caminho = os.path.join(destino, ARQUIVO_ENTREGUES)
    gravar_texto(
        caminho, montar_html_entregues(historico, agora, dados_em=dados_em, atrasados=atrasados, urgencia=urgencia)
    )
    return caminho
