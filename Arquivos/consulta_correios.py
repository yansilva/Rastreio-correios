import csv
import os
import sys
import time
from datetime import date, datetime
from html import escape

import requests
from dotenv import load_dotenv

# Garante que o diretório Arquivos/ esteja no PYTHONPATH
_dir_atual = os.path.dirname(os.path.abspath(__file__))
if _dir_atual not in sys.path:
    sys.path.insert(0, _dir_atual)

from correios import (
    CorreiosClient,
    CorreiosConfig,
    TrackingService,
    historico_entregas,
    recuperacao,
)
from correios.cache import carregar_cache, gravar_texto, salvar_cache
from correios.cards import (
    PRIORIDADE_STATUS,
    ROTULO_SELO,
    bloco_descricoes_status,
    chave_selo,
    data_curta,
    dias_desde,
    divergencia_tiny,
    esta_encerrado,
    estado_vazio_html,
    faixa_acao,
    linha_atraso,
    montar_card_pedido,
    prioridade,
    selo_status,
    sem_postagem,
    situacao_tiny_visivel,
    status_tokens,
    texto_idade,
    textos_descricao,
    urgencia_atraso,
    zero,
)
from correios.exceptions import CorreiosAuthError, CorreiosError
from correios.icons import ICON_SPRITE
from correios.mensagem_cliente import (
    botao_copiar_mensagem,
    montar_mensagem,
    prazo_html,
    situacao_do_prazo,
)
from correios.models import EventoRastreio
from correios.navegacao import ferramentas_html, nav_html, nivel_urgencia, salvar_contagem_atrasados
from correios.nomes import nome_para_exibir
from correios.pagina_entregues import gerar_pagina_entregues
from correios.retirada import botao_copiar_endereco, retirada_curta_html
from correios.tracking import marcas_do_evento

# Carrega variáveis de ambiente do .env na raiz do projeto ou em Arquivos/
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

# Arquivos
CSV_ENTRADA = "rastreios_tiny.csv"
CSV_ENTREGUES_TINY = "entregues_tiny.csv"  # pedidos já entregues no Tiny (gerado por tiny_rastreio.py)
CACHE_ARQUIVO = "rastreios_cache.json"
RELATORIO_HTML = "relatorio_rastreio.html"

# Lista sem nenhum pedido (CSV só com o cabeçalho): o #noResults do dashboard.js só aparece com filtro
LISTA_VAZIA_HTML = estado_vazio_html(
    "Nenhum pedido em acompanhamento",
    "Os pedidos enviados do Tiny já foram entregues ou ainda não têm rastreio.",
)
RELATORIO_ATRASADOS = "pedidos_atrasados.html"


def _pedidos_ignorados() -> set[str]:
    """Pedidos que ficam fora do painel. Vem de PEDIDOS_IGNORADOS (números separados por vírgula).

    Sem a variável, vale o padrão "39192"; variável vazia não ignora nada.
    """
    bruto = os.environ.get("PEDIDOS_IGNORADOS", "39192")
    return {numero.strip() for numero in bruto.split(",") if numero.strip()}


def obter_token(cliente=None):
    """Obtém token de autenticação nos Correios. Usa o cliente recebido, ou cria um se não houver."""
    client = cliente or CorreiosClient()
    return client.gerar_token()


def consultar_objeto(objeto, token, cliente=None):
    """Consulta dados de rastreamento de um objeto na API dos Correios. Usa o cliente recebido, se houver."""
    client = cliente or CorreiosClient()
    return client.consultar_objeto(objeto, token=token)


def formatar_evento_html(evento, selo_cabecalho=""):
    """HTML de um evento da linha do tempo. `selo_cabecalho` é o selo do cabeçalho do cartão:
    se o selo do evento tiver o mesmo texto, ele não se repete."""
    dt_iso = evento.get("dtHrCriado", "")
    desc = evento.get("descricao", "")
    unidade = evento.get("unidade", {})
    endereco = unidade.get("endereco", {})
    cidade = endereco.get("cidade", "")
    uf = endereco.get("uf", "")
    local = f"{cidade}/{uf}".strip("/")
    # Evento de sistema (ex.: "Etiqueta emitida") vem só com o país: não é um local, então não aparece
    if local == "BR":
        local = ""
    detalhe = evento.get("detalhe", "")

    try:
        dt_obj = datetime.fromisoformat(dt_iso)
        dt_br = dt_obj.strftime("%d/%m/%Y %H:%M")
    except Exception:
        dt_br = escape(str(dt_iso))

    # O selo vem das marcas do código do evento (a mesma regra do status do cartão), não de palavra solta no texto:
    # "Sua entrega ou retirada..." (aviso) e "prazo de retirada encerrado" (não entregue) não são retirada
    marcas = marcas_do_evento(EventoRastreio.de_dicionario(evento))
    status_class = ""
    texto_badge = ""
    classe_badge = ""

    if "retirada" in marcas:
        status_class = "status-warning"
        texto_badge, classe_badge = "Aguardando retirada", "badge-yellow"
    elif "devolvido" in marcas:
        status_class = "status-devolvido"
        texto_badge, classe_badge = "Devolvido ao remetente", "badge-purple"
    elif "CANCELADA" in desc.upper() or "CANCELADA" in detalhe.upper():
        # "Entrega cancelada" não tem código no mapa de marcas: fica a checagem pelo texto
        status_class = "status-warning"
        texto_badge, classe_badge = "Entrega cancelada", "badge-yellow"
    elif "postado" in marcas:
        # Verde é "entregue" (One Meaning Per Color): postagem é etapa de trânsito, então azul
        texto_badge, classe_badge = "Postado", "badge-blue"

    # O selo do evento some quando repete o do cabeçalho (ex.: "Aguardando retirada" nos dois)
    badge = ""
    if texto_badge and texto_badge.casefold() != selo_cabecalho.casefold():
        badge = f'<span class="badge {classe_badge}">{texto_badge}</span>'

    # Textos vindos dos Correios saem escapados: "<" e "&" não quebram a página
    detalhe_html = f'<div class="event-detail">{escape(detalhe)}</div>' if detalhe else ""
    local_html = f" - <strong>{escape(local)}</strong>" if local else ""

    return f"""
    <div class="event {status_class}">
        <div class="event-header">
            <span class="event-date">{dt_br}</span>
            {badge}
        </div>
        <div class="event-desc">{escape(desc)}{local_html}</div>
        {detalhe_html}
    </div>
    """


_PASTA_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")


def _versao_assets() -> int:
    """Versão do cache dos CSS/JS: muda quando qualquer arquivo de web/ muda, então o navegador não reusa o CSS antigo."""
    return int(
        max(
            (os.path.getmtime(os.path.join(raiz, nome)) for raiz, _, nomes in os.walk(_PASTA_WEB) for nome in nomes),
            default=0,
        )
    )


def montar_dashboard(
    *,
    atrasados: int,
    retiradas: int,
    avisos: int,
    nao_enviados: int,
    em_transito: int,
    entregues: int,
    devolvidos: int,
    dias_max_atraso: int = 0,
) -> str:
    """Faixa de ação e cartões de resumo do painel."""
    return f"""
        {faixa_acao(atrasados, retiradas, avisos, dias_max_atraso)}
        <div class="dashboard">
            <div class="dash-card{zero(nao_enviados)}">
                <div class="dash-icon dash-icon-slate"><svg class="icon icon-inbox" aria-hidden="true" focusable="false"><use href="#i-inbox"></use></svg></div>
                <div class="dash-info">
                    <span class="dash-number dash-number-slate">{nao_enviados}</span>
                    <span class="dash-label">Não enviados</span>
                </div>
            </div>
            <div class="dash-card{zero(em_transito)}">
                <div class="dash-icon dash-icon-blue"><svg class="icon icon-truck" aria-hidden="true" focusable="false"><use href="#i-truck"></use></svg></div>
                <div class="dash-info">
                    <span class="dash-number dash-number-blue">{em_transito}</span>
                    <span class="dash-label">Em trânsito</span>
                </div>
            </div>
            <div class="dash-card{zero(entregues)}">
                <div class="dash-icon dash-icon-green"><svg class="icon icon-check-circle" aria-hidden="true" focusable="false"><use href="#i-check-circle"></use></svg></div>
                <div class="dash-info">
                    <span class="dash-number dash-number-green">{entregues}</span>
                    <span class="dash-label">Entregues hoje</span>
                </div>
            </div>

            <div class="dash-card{zero(devolvidos)}">
                <div class="dash-icon dash-icon-purple"><svg class="icon icon-undo" aria-hidden="true" focusable="false"><use href="#i-undo"></use></svg></div>
                <div class="dash-info">
                    <span class="dash-number dash-number-purple">{devolvidos}</span>
                    <span class="dash-label">Devolvidos</span>
                </div>
            </div>
        </div>
        """


def _status_do_atrasado(objeto, status_do_atraso: str) -> str:
    """Status mostrado na tabela de Atrasados, na mesma precedência do selo do painel: retirada, saiu, o resto."""
    if objeto.is_retirada and status_do_atraso != "devolvido":
        return "aguardando_retirada"
    if objeto.saiu_para_entrega:
        return "saiu_para_entrega"
    return status_do_atraso


def _linha_de_atrasado(item: dict, tem_cliente: bool, tem_status: bool, hoje: date | None = None) -> str:
    """Linha da tabela de atrasados. Tudo que vem do Tiny e dos Correios sai escapado.

    `hoje` é a data dos dados (nunca o relógio): sem ela, o prazo dos Correios fica sem data.
    """
    dias = item["dias_transito"]
    # A cor de urgência vai no badge de dias; o rótulo (Crítico, Alto, Atenção) fica no próprio texto
    urgencia_class, urgencia_rotulo = urgencia_atraso(dias)

    # Mesmo rótulo e mesma cor de selo do painel; a célula fica visível no celular (diz se espera retirada)
    status_label, classe_selo = ROTULO_SELO.get(item["status"], (str(item["status"]), "badge-neutral"))
    td_cliente = f'<td data-label="Cliente">{escape(nome_para_exibir(item.get("cliente", "")))}</td>' if tem_cliente else ""
    # Retirada: forma curta do endereço depois do selo e botão de copiar o endereço na coluna Ações
    em_retirada = item["status"] == "aguardando_retirada"
    local_retirada = item.get("retirada_local") if em_retirada else None
    # O Aviso também vai na célula Status (a célula Último Evento some no celular): selo curto e texto para o leitor de tela
    aviso_status = ""
    if item.get("aviso"):
        aviso_txt = escape(str(item["aviso"]), quote=True)
        aviso_status = (
            f'<span class="badge badge-purple badge-aviso badge-aviso-status" title="Aviso dos Correios: {aviso_txt}">'
            f'Aviso</span><span class="sr-only status-aviso-sr"> Aviso dos Correios: {aviso_txt}</span>'
        )
    td_status = (
        f'<td data-label="Status"><span class="badge {classe_selo}">{escape(status_label)}</span>'
        f"{retirada_curta_html(local_retirada)}{aviso_status}</td>"
        if tem_status
        else ""
    )
    evento_completo = escape(str(item["ultimo_evento"]), quote=True)

    # Mesmo contrato do cartão: data-aviso="1" na linha e .order-aviso-texto na célula do evento
    attr_aviso = ' data-aviso="1"' if item.get("aviso") else ""
    aviso_html = ""
    if item.get("aviso"):
        aviso_txt = str(item["aviso"])
        if aviso_txt.strip().casefold() in str(item["ultimo_evento"]).casefold():
            # O aviso é o próprio último evento: o texto já está na célula, então só o selo curto (como na Tabela)
            aviso_html = (
                f'<span class="badge badge-purple badge-aviso" title="{escape(aviso_txt, quote=True)}">Aviso</span>'
            )
        else:
            aviso_html = f'<span class="order-aviso-texto">{escape(aviso_txt)}</span>'
    # Prazo dos Correios: a primeira data prevista que o painel guardou, contra a data dos dados
    prazo = situacao_do_prazo(item.get("dt_prevista") if hoje else None, hoje or date.min)
    mensagem = montar_mensagem(
        cliente=item.get("cliente", ""),
        pedido=str(item["pedido"]),
        rastreio=str(item["rastreio"]),
        ultimo_evento=str(item["ultimo_evento"]),
        ultimo_local=str(item["ultimo_local"]),
        prazo=prazo,
        retirada_local=local_retirada,
        em_retirada=em_retirada,
    )
    # A data da postagem saiu da tabela: vai no title e no texto só para o leitor de tela, junto dos dias
    postagem = escape(str(item["data_postagem"]), quote=True)
    local_evento = escape(str(item["ultimo_local"]))
    return f"""
            <tr class="{urgencia_class}"{attr_aviso}>
                <td data-label="Pedido"><strong>#{escape(str(item["pedido"]))}</strong></td>
                {td_cliente}
                <td data-label="Rastreio"><code>{escape(str(item["rastreio"]))}</code></td>
                <td data-label="Dias" title="Postado em {postagem}"><span class="dias-badge {urgencia_class}">{dias} dias · {urgencia_rotulo}</span><span class="sr-only">, postado em {postagem}</span></td>
                <td data-label="Prazo dos Correios">{prazo_html(prazo)}</td>
                <td data-label="Último Evento" class="col-secundaria" title="{evento_completo}"><span class="evento-texto">{escape(str(item["ultimo_evento"]))}</span>{aviso_html}<span class="evento-local" aria-hidden="true">{local_evento}</span></td>
                <td data-label="Local" class="col-secundaria">{escape(str(item["ultimo_local"]))}</td>
                {td_status}
                <td data-label="Ações"><button type="button" class="btn-copy" data-copy="{escape(str(item["rastreio"]), quote=True)}" aria-label="Copiar rastreio {escape(str(item["rastreio"]), quote=True)}">Copiar rastreio</button>{botao_copiar_mensagem(mensagem, str(item["pedido"]))}{botao_copiar_endereco(local_retirada)}</td>
            </tr>
            """


def montar_pagina_atrasados(atrasados_data: list[dict], momento_dados: datetime) -> str:
    """Página de pedidos atrasados (já ordenados do mais atrasado ao menos): resumo por urgência e tabela."""
    # "Dados de" mostra a hora dos dados consultados, a mesma do painel (não a hora desta geração)
    data_curta_atrasados = momento_dados.strftime("%d/%m %H:%M")
    total_atrasados = len(atrasados_data)

    # Calcula contagens por urgência
    niveis = [urgencia_atraso(x["dias_transito"])[1] for x in atrasados_data]
    criticos = niveis.count("Crítico")
    altos = niveis.count("Alto")
    atencao = niveis.count("Atenção")

    # A coluna Cliente só aparece quando o CSV do Tiny trouxe o nome (campo novo, vazio em CSVs antigos)
    tem_cliente = any(x.get("cliente") for x in atrasados_data)
    th_cliente = '<th scope="col">Cliente</th>' if tem_cliente else ""
    # A coluna Status só aparece quando há mistura de status (hoje todos são "Em trânsito")
    tem_status = len({x["status"] for x in atrasados_data}) > 1
    th_status = '<th scope="col">Status</th>' if tem_status else ""
    hoje = momento_dados.date()
    rows_html = "".join(_linha_de_atrasado(item, tem_cliente, tem_status, hoje) for item in atrasados_data)
    prazos = [situacao_do_prazo(item.get("dt_prevista"), hoje).tipo for item in atrasados_data]
    fora_do_prazo = prazos.count("atrasou")
    titulo_tabela = f"{total_atrasados} {'pedido há' if total_atrasados == 1 else 'pedidos há'} mais de 3 dias em trânsito"
    if prazos and any(p != "sem_data" for p in prazos):
        titulo_tabela += f" · {fora_do_prazo or 'nenhum'} fora do prazo dos Correios"

    if total_atrasados > 0:
        tabela_conteudo = f"""
        <h2 class="atrasados-titulo">{titulo_tabela}</h2>
        <div class="table-wrapper">
            <table>
                <caption class="sr-only">Pedidos com mais de 3 dias em trânsito</caption>
                <thead>
                    <tr>
                        <th scope="col">Pedido</th>
                        {th_cliente}
                        <th scope="col">Rastreio</th>
                        <th scope="col">Dias</th>
                        <th scope="col">Prazo dos Correios</th>
                        <th scope="col" class="col-secundaria">Último Evento</th>
                        <th scope="col" class="col-secundaria">Local</th>
                        {th_status}
                        <th scope="col">Ações</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
        </div>"""
    else:
        vazio = estado_vazio_html(
            "Nada atrasado",
            "Nenhum pedido está há mais de 3 dias em trânsito.",
            ok=True,
            acao_href=RELATORIO_HTML,
            acao_rotulo="Ver o painel",
        )
        tabela_conteudo = f"""
        <div class="table-wrapper">
            {vazio}
        </div>"""

    # Sem atrasos não há o que somar: só a mensagem calma, sem quatro zeros
    resumo_html = ""
    if total_atrasados > 0:
        resumo_html = f"""<div class="summary">
            <div class="summary-card{zero(total_atrasados)}">
                <div class="summary-number num-total">{total_atrasados}</div>
                <div class="summary-label">Total atrasados</div>
            </div>
            <div class="summary-card{zero(criticos)}">
                <div class="summary-number num-critico">{criticos}</div>
                <div class="summary-label">Crítico (7+ dias)</div>
            </div>
            <div class="summary-card{zero(altos)}">
                <div class="summary-number num-alto">{altos}</div>
                <div class="summary-label">Alto (5-6 dias)</div>
            </div>
            <div class="summary-card{zero(atencao)}">
                <div class="summary-number num-atencao">{atencao}</div>
                <div class="summary-label">Atenção (4 dias)</div>
            </div>
        </div>"""

    versao_cache = _versao_assets()
    return f"""<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Atrasados — Rastreio Correios</title>
    <link rel="stylesheet" href="web/css/main.css?v={versao_cache}">
    <link rel="stylesheet" href="web/css/components.css?v={versao_cache}">
</head>
<body class="pagina-atrasados">
    {ICON_SPRITE}
    <a class="skip-link" href="#conteudo">Pular para os pedidos</a>
    <div class="container">
        <header>
            <div class="header-main">
                <h1><svg class="icon icon-clock" aria-hidden="true" focusable="false"><use href="#i-clock"></use></svg> Pedidos Atrasados</h1>
                <div class="meta">Atrasado aqui: mais de 3 dias desde a postagem · Dados de {data_curta_atrasados}</div>
            </div>
        </header>
        {nav_html('atrasados', total_atrasados, nivel_urgencia(max((i["dias_transito"] for i in atrasados_data), default=0)))}
{ferramentas_html(False)}

        <main id="conteudo" tabindex="-1">
        {resumo_html}
        {tabela_conteudo}
        </main>
    </div>

    <script src="web/js/app.js?v={versao_cache}"></script>
    <script src="alert_frete.js?v={versao_cache}"></script>
</body>
</html>"""


def processar(usar_cache=False, pasta_dados=None, pasta_saida=None):
    """Gera os relatórios HTML. Com `usar_cache=True` reaproveita o último retorno dos Correios, sem rede.

    `pasta_dados` (CSV, cache, histórico e contagem) e `pasta_saida` (as páginas) só mudam de lugar para a
    demonstração; sem eles valem `Arquivos/` e a raiz do projeto, como sempre.
    """
    pasta_dados = pasta_dados or os.path.dirname(os.path.abspath(__file__))
    if not usar_cache:
        config = CorreiosConfig()
        if not config.credenciais_preenchidas():
            print(
                "Erro: Credenciais dos Correios não configuradas. "
                "Verifique ID_CORREIOS, CONTRATO e CODIGO_ACESSO no .env."
            )
            return False

    try:
        # Um só cliente por execução. O cliente guarda o token: as consultas não levam token explícito,
        # usam o guardado e renovam sozinhas se a sessão expirar (inclusive na última consulta)
        cliente_correios = None if usar_cache else CorreiosClient()
        if cliente_correios is not None:
            obter_token(cliente_correios)

        # Cache das respostas dos Correios, na mesma pasta do script
        caminho_cache = os.path.join(pasta_dados, CACHE_ARQUIVO)
        objetos_cache = {}
        objetos_anteriores = {}
        rastreios_com_dado_anterior = 0
        momento_dados = datetime.now()
        if usar_cache:
            carregado = carregar_cache(caminho_cache)
            if carregado is None:
                print("Erro: não há dados em cache. Clique em Consultar Tiny e Correios primeiro.")
                return False
            objetos_cache, momento_dados = carregado
        else:
            # Dado da consulta anterior de cada rastreio: se a consulta de hoje falhar, o painel usa este
            carregado_antes = carregar_cache(caminho_cache)
            if carregado_antes is not None:
                objetos_anteriores = carregado_antes[0]
        data_dados = momento_dados.strftime("%d/%m/%Y %H:%M:%S")
        if usar_cache:
            print(f"Regerando o relatório com os dados consultados em {data_dados} (sem chamar as APIs).")

        # Histórico dos pedidos entregues (aba Entregues), na mesma pasta do script e fora do git
        agora = datetime.now()
        caminho_historico = os.path.join(pasta_dados, historico_entregas.ARQUIVO)
        historico = historico_entregas.carregar(caminho_historico)
        acompanhados_novo = {}

        # Garante que procuramos o CSV na mesma pasta do script
        caminho_csv = os.path.join(pasta_dados, CSV_ENTRADA)
        print(f"Lendo '{caminho_csv}'...")

        vendas = []
        with open(caminho_csv, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                vendas.append(row)

        # CSV sem pedidos (o Tiny devolveu pedidos, mas nenhum passou no filtro): as páginas são regravadas
        # com zero cartões, para o painel não ficar com os pedidos antigos
        if not vendas:
            print("Nenhum registro encontrado no CSV de entrada: as páginas serão regravadas sem pedidos.")

        print(f"\nConsultando {len(vendas)} objetos...")

        html_template = """<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório de Rastreio Correios</title>
    <link rel="stylesheet" href="web/css/main.css?v={versao_cache}">
    <link rel="stylesheet" href="web/css/components.css?v={versao_cache}">
</head>
<body>
    {icon_sprite}
    <a class="skip-link" href="#conteudo">Pular para os pedidos</a>
    <div id="toast" class="toast" role="status" aria-live="polite"></div>

    <div class="container">
        <header>
            <div class="header-main">
                <h1><svg class="icon icon-package" aria-hidden="true" focusable="false"><use href="#i-package"></use></svg> Status de Entregas</h1>
                <div class="meta">
                    <span class="meta-dados" title="Relatório gerado em {data_geracao}">Dados <span class="meta-longo">de </span><time id="dadosEm" datetime="{iso_dados}">{data_dados_curta}</time> <span id="dadosIdade" class="meta-idade"></span></span>
                    <span class="meta-sep" aria-hidden="true">·</span>
                    <span id="next-check"><svg class="icon icon-clock" aria-hidden="true" focusable="false"><use href="#i-clock"></use></svg> <span class="meta-longo">Próxima consulta automática em </span><span class="meta-curto">próxima em </span><strong id="countdown-timer">—</strong></span>
                </div>
            </div>
        </header>
        {nav_painel}
{ferramentas}

        {dashboard}

        <!-- Painel de Controles -->
        <div class="controls-panel">
            <div class="search-row">
                <div class="search-wrapper">
                    <span class="search-icon"><svg class="icon icon-search" aria-hidden="true" focusable="false"><use href="#i-search"></use></svg></span>
                    <input type="text" id="searchInput" class="search-input" placeholder="Pedido, cliente, rastreio ou cidade" data-placeholder-longo="Pedido, cliente, rastreio ou cidade" data-placeholder-curto="Pedido, cliente ou rastreio" aria-label="Buscar pedidos" aria-keyshortcuts="/" title="Atalho: tecla /">
                </div>
                <span id="filterCount" class="filter-count" aria-live="polite"></span>
            </div>
            <div class="filters-row">
                {descricoes_status}
                <div class="filter-pills">
                    <button type="button" class="filter-pill active" data-filter="all">Todos</button>
                    <button type="button" class="filter-pill" data-filter="em_transito" title="{texto_em_transito}" aria-describedby="desc-status-em_transito"><svg class="icon icon-truck" aria-hidden="true" focusable="false"><use href="#i-truck"></use></svg> Em trânsito</button>
                    <button type="button" class="filter-pill" data-filter="saiu_para_entrega" title="{texto_saiu_para_entrega}" aria-describedby="desc-status-saiu_para_entrega"><svg class="icon icon-map-pin" aria-hidden="true" focusable="false"><use href="#i-map-pin"></use></svg> Saiu para entrega</button>
                    <button type="button" class="filter-pill" data-filter="atrasado" title="{texto_atrasado}" aria-describedby="desc-status-atrasado"><svg class="icon icon-clock" aria-hidden="true" focusable="false"><use href="#i-clock"></use></svg> Atrasados</button>
                    <button type="button" class="filter-pill" data-filter="aguardando_retirada" title="{texto_aguardando_retirada}" aria-describedby="desc-status-aguardando_retirada"><svg class="icon icon-building" aria-hidden="true" focusable="false"><use href="#i-building"></use></svg> Aguardando retirada</button>
                    <button type="button" class="filter-pill" data-filter="com_aviso" title="{texto_com_aviso}" aria-describedby="desc-status-com_aviso"><svg class="icon icon-info" aria-hidden="true" focusable="false"><use href="#i-info"></use></svg> Com aviso</button>
                    <button type="button" class="filter-pill" data-filter="entregue" title="{texto_entregue}" aria-describedby="desc-status-entregue"><svg class="icon icon-check-circle" aria-hidden="true" focusable="false"><use href="#i-check-circle"></use></svg> Entregues</button>
                    <button type="button" class="filter-pill" data-filter="nao_enviado" title="{texto_nao_enviado}" aria-describedby="desc-status-nao_enviado"><svg class="icon icon-inbox" aria-hidden="true" focusable="false"><use href="#i-inbox"></use></svg> Não enviados</button>
                    <button type="button" class="filter-pill" data-filter="devolvido" title="{texto_devolvido}" aria-describedby="desc-status-devolvido"><svg class="icon icon-undo" aria-hidden="true" focusable="false"><use href="#i-undo"></use></svg> Devolvidos</button>
                </div>
            </div>
            <div class="list-meta">
                <button type="button" id="btnClearFilter" class="btn-clear-filter" title="Limpar busca e filtros">Limpar filtros</button>
                <div class="view-switch" role="group" aria-label="Visão">
                    <button type="button" class="view-option" data-view="cartoes" aria-pressed="true">Cartões</button>
                    <button type="button" class="view-option" data-view="compacta" aria-pressed="false">Compacta</button>
                    <button type="button" class="view-option" data-view="tabela" aria-pressed="false">Tabela</button>
                </div>
                <details class="options-menu"><summary>Opções</summary><div class="options-panel">
                <details class="status-legend-details"><summary>O que significam os status?</summary><p class="status-legend"><strong>Atrasado:</strong> {texto_atrasado} <strong>Aguardando retirada:</strong> {texto_aguardando_retirada} <strong>Saiu para entrega:</strong> {texto_saiu_para_entrega} Se estiver atrasado, o atraso aparece ao lado do selo. <strong>Com aviso:</strong> {texto_com_aviso}</p></details>
                <div class="list-tools">
                <label class="sort-label" for="sortSelect">Ordenar por</label>
                <select id="sortSelect" class="sort-select">
                    <option value="urgencia">Urgência</option>
                    <option value="recente">Último evento mais recente</option>
                    <option value="antigo">Último evento mais antigo</option>
                    <option value="pedido">Número do pedido</option>
                </select>
                <span class="sort-label">Dados</span>
                <button type="button" id="btnRegenerate" class="btn-link" title="Reconstrói esta página com os dados já consultados às {hora_dados}, sem chamar o Tiny nem os Correios">Recarregar dados salvos de {hora_dados}</button>
                <span class="sort-label">Históricos</span>
                <button type="button" id="btnToggleHistory" class="btn-link">Expandir históricos</button>
            </div>
                </div></details>
            </div>
        </div>

        <!-- Terminal de Logs Visual -->
        <div id="console" class="console-container">
            <div class="console-header">
                <div class="console-dot dot-red"></div>
                <div class="console-dot dot-yellow"></div>
                <div class="console-dot dot-green"></div>
                <span class="console-titulo">Terminal de Atualização (Ao Vivo)</span>
            </div>
            <div id="consoleBody" class="console-body" aria-live="polite"></div>
        </div>

        <!-- Lista de Cards de Pedidos -->
        <main class="orders-list" id="conteudo" tabindex="-1">
            {content}
        </main>
    </div>

    <script src="web/js/app.js?v={versao_cache}"></script>
    <script src="web/js/dashboard.js?v={versao_cache}"></script>
    <script src="web/js/logs.js?v={versao_cache}"></script>
    <script src="alert_frete.js?v={versao_cache}"></script>
</body>
</html>
        """

        orders_html = []
        atrasados_data = []
        entregues_count = 0
        devolvidos_count = 0
        nao_enviados_count = 0
        em_transito_count = 0
        retiradas_count = 0
        avisos_count = 0

        pedidos_ignorados = _pedidos_ignorados()

        for venda in vendas:
            pedido = venda.get("Número do Pedido no Tiny")
            if pedido in pedidos_ignorados:
                continue

            rastreio = venda.get("Código de Rastreio")
            situacao_tiny = venda.get("Situação")
            cliente = (venda.get("Cliente") or "").strip()

            print(f"Processando {pedido}...")
            if usar_cache:
                obj_data = objetos_cache.get(str(rastreio))
            else:
                try:
                    obj_data = consultar_objeto(rastreio, None, cliente_correios)
                    objetos_cache[str(rastreio)] = obj_data
                except CorreiosAuthError:
                    # Token recusado: todos os rastreios falhariam; a consulta inteira falha em vez de mostrar dado velho
                    raise
                except (CorreiosError, requests.RequestException) as exc:
                    # Falha de um rastreio na API dos Correios não derruba a consulta: usa o dado anterior dele
                    print(f"Aviso: consulta do rastreio {rastreio} falhou ({exc}). Usando o dado anterior.")
                    if str(rastreio) in objetos_anteriores:
                        objetos_cache[str(rastreio)] = objetos_anteriores[str(rastreio)]
                        rastreios_com_dado_anterior += 1
                    obj_data = objetos_cache.get(str(rastreio))

            # Processamento e classificação com TrackingService
            obj_classificado = TrackingService.processar_objeto(rastreio, obj_data)
            status_category = obj_classificado.status_categoria
            # A primeira data prevista (depois da postagem) fica guardada: é ela que mede se a entrega atrasou
            prevista = historico_entregas.prevista_inicial(
                historico["acompanhados"].get(str(rastreio), {}).get("dt_prevista"), obj_classificado
            )
            historico_entregas.registrar_entrega(historico, obj_classificado, pedido, cliente, agora, dt_prevista=prevista)
            if rastreio:
                acompanhados_novo[str(rastreio)] = {
                    "pedido": str(pedido),
                    "cliente": cliente,
                    "situacao_tiny": situacao_tiny,
                    "visto_em": agora.isoformat(timespec="seconds"),
                    "dt_prevista": prevista,
                }

            # Pedido que já não precisa aparecer (devolvido à loja, entregue há tempo) some do painel e dos totais
            if TrackingService.deve_ocultar_card(obj_classificado, data_referencia=agora):
                print(f">> Pedido #{pedido} ({rastreio}) — fora do painel ({status_category})")
                if not usar_cache:
                    time.sleep(0.2)
                continue

            # Contabilização de status
            if obj_classificado.is_devolvido:
                devolvidos_count += 1
                print(f">> Pedido #{pedido} ({rastreio}) — Status: DEVOLVIDO AO REMETENTE")
            elif obj_classificado.is_entregue:
                entregues_count += 1
                print(f">> Pedido #{pedido} ({rastreio}) — Status: Entregue")
            elif obj_classificado.is_postado:
                # Quem aguarda retirada também é postado, mas conta só em retiradas_count (faixa e pílula)
                if not obj_classificado.is_retirada:
                    em_transito_count += 1
            else:
                nao_enviados_count += 1

            # Aviso dos Correios (não muda o status): só conta quem ainda está no painel
            aviso = TrackingService.aviso_do_objeto(obj_classificado)
            if aviso:
                avisos_count += 1

            # Verificação de atraso com TrackingService
            atraso = TrackingService.verificar_atraso(obj_classificado, pedido, situacao_tiny)
            if atraso:
                atrasados_data.append(
                    {
                        "pedido": atraso.pedido,
                        "cliente": cliente,
                        "rastreio": atraso.rastreio,
                        "situacao_tiny": atraso.situacao_tiny,
                        "data_postagem": atraso.data_postagem,
                        "dias_transito": atraso.dias_transito,
                        "ultimo_evento": atraso.ultimo_evento,
                        "ultimo_local": atraso.ultimo_local,
                        "status": _status_do_atrasado(obj_classificado, atraso.status),
                        "dt_prevista": prevista,
                        "aviso": aviso,
                        "retirada_local": obj_classificado.retirada_local,
                    }
                )

            oculto = False  # cartões que deveriam ficar ocultos nem chegam aqui

            esta_atrasado = atraso is not None
            if obj_classificado.is_retirada and status_category not in ("entregue", "devolvido"):
                retiradas_count += 1
            dias_atraso = atraso.dias_transito if atraso else 0
            saiu = obj_classificado.saiu_para_entrega
            selo, classe_selo = selo_status(
                status_category,
                retirada=obj_classificado.is_retirada,
                atrasado=esta_atrasado,
                dias_atraso=dias_atraso,
                saiu=saiu,
            )
            ultimo_evento = obj_classificado.eventos[0].dt_hr_criado if obj_classificado.eventos else ""
            # A etiqueta é o evento mais antigo da lista; se o Tiny diz "enviado" e ela tem mais de N dias, avisa
            data_etiqueta = obj_classificado.eventos[-1].dt_hr_criado if obj_classificado.eventos else ""
            dias_etiqueta = dias_desde(data_etiqueta)
            semp = sem_postagem(status_category, situacao_tiny, dias_etiqueta)
            if semp:
                selo = f"Sem postagem · {dias_etiqueta} dias"
                classe_selo = "badge-yellow"
            divergencia = (
                f"Tiny diz '{situacao_tiny}', mas os Correios só têm a etiqueta há {dias_etiqueta} dias"
                if semp
                else divergencia_tiny(status_category, situacao_tiny)
            )

            chave_descricao = "sem_postagem" if semp else chave_selo(
                status_category, retirada=obj_classificado.is_retirada, atrasado=esta_atrasado, saiu=saiu
            )
            # Pedido atrasado cujo selo não é o de atraso (aguardando retirada, saiu para entrega): o atraso vai numa linha ao lado do selo
            atraso_html = linha_atraso(dias_atraso) if esta_atrasado and chave_descricao != "atrasado" else ""
            # Eventos depois do selo do cabeçalho, para o selo do evento não repetir o dele
            events_html = []
            if obj_data and "eventos" in obj_data:
                for evento in obj_data["eventos"]:
                    events_html.append(formatar_evento_html(evento, selo_cabecalho=selo))
            else:
                events_html.append(
                    '<div class="event"><em>Sem informações de rastreio disponíveis nos Correios para este objeto.</em></div>'
                )
            card = montar_card_pedido(
                # Título em partes: número, cliente (campo novo do CSV, quando houver) e código de rastreio
                numero_txt=str(pedido),
                chave_descricao=chave_descricao,
                tokens=status_tokens(
                    status_category, retirada=obj_classificado.is_retirada, atrasado=esta_atrasado, saiu=saiu
                ),
                atraso_html=atraso_html,
                selo=selo,
                classe_selo=classe_selo,
                situacao_tiny=situacao_tiny,
                mostrar_situacao_tiny=situacao_tiny_visivel(status_category, situacao_tiny, divergencia),
                eventos_html=events_html,
                idade=texto_idade(ultimo_evento),
                oculto=oculto,
                encerrado=esta_encerrado(
                    status_category, retirada=obj_classificado.is_retirada, atrasado=esta_atrasado
                ),
                numero=str(pedido),
                idade_dias=dias_desde(ultimo_evento),
                divergencia=divergencia,
                rastreio=str(rastreio or ""),
                cliente=cliente,
                aviso=aviso,
                aviso_data=data_curta(obj_classificado.aviso_data) if aviso else "",
                retirada_local=obj_classificado.retirada_local,
            )
            ordem = (
                PRIORIDADE_STATUS["sem_postagem"]
                if semp
                else prioridade(status_category, retirada=obj_classificado.is_retirada, atrasado=esta_atrasado)
            )
            orders_html.append((ordem, -dias_atraso, card))
            if not usar_cache:
                time.sleep(0.2)

        if rastreios_com_dado_anterior:
            print(f"Aviso: {rastreios_com_dado_anterior} rastreio(s) usaram o dado da consulta anterior.")

        if not usar_cache:
            # Pedido que saiu do Tiny (entregue, por isso fora do CSV) recebe uma última consulta, uma vez só
            for rastreio_saiu, visto in historico["acompanhados"].items():
                if rastreio_saiu in acompanhados_novo:
                    continue
                try:
                    bruto = consultar_objeto(rastreio_saiu, None, cliente_correios)
                    objeto_saiu = TrackingService.processar_objeto(rastreio_saiu, bruto)
                    if historico_entregas.registrar_entrega(
                        historico, objeto_saiu, visto.get("pedido", ""), visto.get("cliente", ""), agora,
                        dt_prevista=historico_entregas.prevista_inicial(visto.get("dt_prevista"), objeto_saiu),
                    ):
                        print(f">> Entrega do rastreio {rastreio_saiu} (pedido #{visto.get('pedido', '')}) registrada.")
                except Exception as exc:
                    print(f"Aviso: não foi possível consultar o rastreio {rastreio_saiu} que saiu do Tiny ({exc}).")
                time.sleep(0.2)
            # Recupera, em lotes, as entregas que o painel não acompanhou (alimenta a estatística por estado)
            try:
                recuperacao.executar(
                    historico,
                    os.path.join(pasta_dados, CSV_ENTREGUES_TINY),
                    lambda r: consultar_objeto(r, None, cliente_correios),
                    agora,
                    pedidos_ignorados,
                )
            except Exception as exc:
                print(f"Aviso: a recuperação de entregas falhou ({exc}).")
            historico["acompanhados"] = acompanhados_novo

            try:
                salvar_cache(caminho_cache, objetos_cache)
            except (OSError, TypeError, ValueError) as exc:
                print(f"Aviso: não foi possível gravar o cache dos Correios ({exc}).")

        # Poda e grava o histórico antes de gerar as páginas: se a geração falhar, a entrega já está salva
        historico_entregas.podar(historico, agora)
        try:
            historico_entregas.salvar(caminho_historico, historico)
        except OSError as exc:
            print(f"Aviso: não foi possível gravar o histórico de entregas ({exc}).")

        # Pedidos que pedem ação primeiro; entre atrasados, os mais antigos antes
        orders_html.sort(key=lambda item: (item[0], item[1]))
        orders_html = [card for _, _, card in orders_html]

        print(f"\nRelatório gerado. Entregues: {entregues_count} | Devolvidos: {devolvidos_count}")

        # Monta o dashboard de resumo
        dias_max_atraso = max((item["dias_transito"] for item in atrasados_data), default=0)
        urgencia_atrasados = nivel_urgencia(dias_max_atraso)
        dashboard_html = montar_dashboard(
            atrasados=len(atrasados_data),
            dias_max_atraso=dias_max_atraso,
            retiradas=retiradas_count,
            avisos=avisos_count,
            nao_enviados=nao_enviados_count,
            em_transito=em_transito_count,
            entregues=entregues_count,
            devolvidos=devolvidos_count,
        )

        final_html = html_template.format(
            icon_sprite=ICON_SPRITE,
            data_geracao=time.strftime("%d/%m/%Y %H:%M:%S"),
            data_dados=data_dados,
            data_dados_curta=momento_dados.strftime("%d/%m %H:%M"),
            iso_dados=momento_dados.isoformat(timespec="seconds"),
            hora_dados=data_dados[11:16],
            dashboard=dashboard_html,
            content="".join(orders_html) or LISTA_VAZIA_HTML,
            nav_painel=nav_html("painel", len(atrasados_data), urgencia_atrasados),
            ferramentas=ferramentas_html(True),
            versao_cache=_versao_assets(),
            descricoes_status=bloco_descricoes_status(),
            **textos_descricao(),
        )

        # Salva o relatório na raiz do projeto (um nível acima de Arquivos/)
        pasta_projeto = pasta_saida or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        caminho_html = os.path.join(pasta_projeto, RELATORIO_HTML)

        gravar_texto(caminho_html, final_html)

        print(f"\nSucesso! Relatório HTML premium salvo em '{caminho_html}'.")

        # ===== GERA PÁGINA DE PEDIDOS ATRASADOS =====
        atrasados_data.sort(key=lambda x: x["dias_transito"], reverse=True)

        total_atrasados = len(atrasados_data)
        # A página de Frete mostra o mesmo número na aba Atrasados
        # Pasta lida no momento da chamada (como o cache), para os testes poderem desviar a gravação
        salvar_contagem_atrasados(pasta_dados, total_atrasados, urgencia_atrasados)

        caminho_atrasados = os.path.join(pasta_projeto, RELATORIO_ATRASADOS)
        gravar_texto(caminho_atrasados, montar_pagina_atrasados(atrasados_data, momento_dados))

        print(
            f"Página de atrasados salva em '{caminho_atrasados}' ({len(atrasados_data)} pedido(s) com mais de 3 dias)."
        )

        # Página da aba Entregues (semana atual e anterior), a partir do histórico já salvo
        try:
            gerar_pagina_entregues(
                historico, agora, pasta_projeto, dados_em=momento_dados, atrasados=len(atrasados_data),
                urgencia=urgencia_atrasados,
            )
        except Exception as exc:
            print(f"Aviso: não foi possível gerar a página Entregues ({exc}).")

        return True

    except Exception as e:
        print(f"Erro no processamento: {e}")
        return False


if __name__ == "__main__":
    processar()
