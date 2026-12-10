"""Montagem do HTML dos cartões de pedido do painel (usada pelo relatório real e pela demonstração)."""
import unicodedata
from datetime import datetime
from html import escape

from .icons import icone
from .nomes import nome_para_exibir
from .retirada import retirada_html

# Ordem em que os pedidos aparecem: o que pede ação do operador vem primeiro e os casos encerrados vão ao fim
# Dias com só a etiqueta nos Correios antes de avisar que o pedido "enviado" no Tiny não foi postado
DIAS_SEM_POSTAGEM = 2

ROTULO_SITUACAO_TINY = "Situação no Tiny"

PRIORIDADE_STATUS = {
    "aguardando_retirada": 0,
    "atrasado": 1,
    "sem_postagem": 2,
    "em_transito": 3,
    "nao_enviado": 4,
    "devolvido": 5,
    "entregue": 6,
}

# Explicação curta de cada status em pt-BR: usada no title e na descrição acessível das pílulas e dos selos,
# e na legenda de Opções. Um só lugar, para o texto não divergir.
DESCRICAO_STATUS = {
    "em_transito": "Objeto postado, a caminho do destinatário.",
    "atrasado": "Mais de 3 dias em trânsito desde a postagem.",
    "aguardando_retirada": "Objeto na agência, esperando o destinatário.",
    "sem_postagem": "O Tiny diz enviado, mas os Correios só têm a etiqueta.",
    "nao_enviado": "Pedido ainda não foi postado.",
    "entregue": "Objeto entregue ao destinatário.",
    "devolvido": "Objeto voltou ao remetente.",
    "saiu_para_entrega": "Objeto com o carteiro, a caminho do destinatário.",
    "com_aviso": "Pedidos ainda não entregues com aviso dos Correios",
}


def _normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para comparar a situação do Tiny."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", texto or "") if unicodedata.category(c) != "Mn")
    return sem_acento.lower().strip()


def divergencia_tiny(categoria: str, situacao_tiny: str) -> str:
    """Mensagem quando a situação do Tiny contradiz o status dos Correios ('' quando coerente)."""
    tiny = _normalizar(situacao_tiny)
    if not tiny:
        return ""
    if categoria == "entregue" and tiny != "entregue":
        return f"Entregue nos Correios, mas o Tiny mostra '{situacao_tiny}'"
    if categoria == "devolvido" and tiny in ("enviado", "entregue"):
        return f"Devolvido nos Correios, mas o Tiny mostra '{situacao_tiny}'"
    return ""


def situacao_tiny_concorda(categoria: str, situacao_tiny: str) -> bool:
    """Concordância entre o Tiny e os Correios.

    Entregue concorda com Tiny entregue; em trânsito (inclusive retirada e saiu para entrega) concorda com Tiny enviado.
    Pedido ainda não enviado só destoa quando o Tiny já diz "enviado" ou "entregue" (a linha na tela, porém,
    não aparece para não enviados: ver situacao_tiny_visivel).
    """
    tiny = _normalizar(situacao_tiny)
    if categoria == "entregue":
        return tiny == "entregue"
    if categoria == "nao_enviado":
        return tiny not in ("enviado", "entregue")
    return tiny == "enviado"


def situacao_tiny_visivel(categoria: str, situacao_tiny: str, divergencia: str) -> bool:
    """A linha 'Situação no Tiny' aparece quando diverge, ou quando a regra de divergência já aponta algo.

    Pedido ainda não enviado nunca mostra a linha: o Tiny vira "Enviado" quando a etiqueta é emitida, antes da
    postagem. A divergência de "sem postagem" segue no selo âmbar e no texto de divergência.
    """
    if categoria == "nao_enviado":
        return False
    return bool(divergencia) or not situacao_tiny_concorda(categoria, situacao_tiny)


def sem_postagem(categoria: str, situacao_tiny: str, dias_etiqueta: int | None) -> bool:
    """O Tiny diz 'enviado', mas os Correios só têm a etiqueta há mais de DIAS_SEM_POSTAGEM dias."""
    if categoria != "nao_enviado" or dias_etiqueta is None:
        return False
    tiny = _normalizar(situacao_tiny)
    return tiny in ("enviado", "postado", "em transito") and dias_etiqueta > DIAS_SEM_POSTAGEM


def esta_encerrado(categoria: str, *, retirada: bool = False, atrasado: bool = False) -> bool:
    """Casos já resolvidos: entregues e devolvidos, sem pendência de retirada ou atraso."""
    return categoria in ("entregue", "devolvido") and not retirada and not atrasado


def status_tokens(categoria: str, *, retirada: bool = False, atrasado: bool = False, saiu: bool = False) -> str:
    """Valor de `data-status`: a categoria principal mais as derivadas usadas pelos filtros.

    Quem aguarda retirada troca o token em_transito por aguardando_retirada: assim a pílula
    "Em trânsito" não conta nem mostra o pedido, e ele aparece só em "Aguardando retirada".
    Quem saiu para entrega segue em_transito e ganha o token saiu_para_entrega (aparece também em "Em trânsito").
    """
    if retirada and categoria == "em_transito":
        tokens = ["aguardando_retirada"]
    else:
        tokens = [categoria]
        if retirada and categoria not in ("entregue", "devolvido"):
            tokens.append("aguardando_retirada")
        if saiu and categoria == "em_transito":
            tokens.append("saiu_para_entrega")
    if atrasado:
        tokens.append("atrasado")
    return " ".join(tokens)


def prioridade(categoria: str, *, retirada: bool = False, atrasado: bool = False) -> int:
    """Posição do pedido na lista: menor aparece antes."""
    if categoria in ("entregue", "devolvido"):
        return PRIORIDADE_STATUS[categoria]
    if retirada:
        return PRIORIDADE_STATUS["aguardando_retirada"]
    if atrasado:
        return PRIORIDADE_STATUS["atrasado"]
    return PRIORIDADE_STATUS.get(categoria, PRIORIDADE_STATUS["nao_enviado"])


# Texto e classe de badge de cada chave de chave_selo. O texto de atraso ganha os dias em selo_status.
ROTULO_SELO = {
    "devolvido": ("Devolvido", "badge-purple"),
    "entregue": ("Entregue", "badge-green"),
    "aguardando_retirada": ("Aguardando retirada", "badge-yellow"),
    "atrasado": ("Atrasado", "badge-red"),
    "em_transito": ("Em trânsito", "badge-blue"),
    "saiu_para_entrega": ("Saiu para entrega", "badge-teal"),
    "nao_enviado": ("Não enviado", "badge-neutral"),
}


def urgencia_atraso(dias: int) -> tuple[str, str]:
    """Escala única de urgência de um atraso: (classe de urgência, rótulo).

    Usada pelo selo do painel, pela tabela de Atrasados e pelo relatório: 3–4 dias é atenção
    (âmbar), 5–6 é alto (laranja), 7 ou mais é crítico (vermelho).
    """
    if dias >= 7:
        return "urgencia-alta", "Crítico"
    if dias >= 5:
        return "urgencia-media", "Alto"
    return "urgencia-baixa", "Atenção"


# Classe de badge de cada nível de urgência (mesma cor da tabela de Atrasados)
BADGE_URGENCIA = {"urgencia-alta": "badge-red", "urgencia-media": "badge-orange", "urgencia-baixa": "badge-yellow"}


def linha_atraso(dias: int) -> str:
    """Linha "Atrasado · N dias · Nível" que aparece ao lado do selo "Saiu para entrega" quando o pedido está atrasado.

    A cor é da escala de urgência (mesma do selo de atraso e da tabela); o nível vai em texto (WCAG 1.4.1).
    """
    classe_urgencia, rotulo_urgencia = urgencia_atraso(dias)
    return (
        f'<span class="order-atraso {classe_urgencia}">{icone("clock")}'
        f"Atrasado · {dias} dias · {rotulo_urgencia}</span>"
    )


def selo_status(
    categoria: str,
    *,
    retirada: bool = False,
    atrasado: bool = False,
    dias_atraso: int = 0,
    saiu: bool = False,
) -> tuple[str, str]:
    """Texto e classe de badge do status atual do pedido, para o cabeçalho do cartão."""
    chave = chave_selo(categoria, retirada=retirada, atrasado=atrasado, saiu=saiu)
    texto, classe = ROTULO_SELO[chave]
    if chave == "atrasado":
        classe_urgencia, rotulo_urgencia = urgencia_atraso(dias_atraso)
        # O nível vai em texto, não só na cor (WCAG 1.4.1)
        texto = f"{texto} · {dias_atraso} dias · {rotulo_urgencia}"
        classe = BADGE_URGENCIA[classe_urgencia]
    return texto, classe


def chave_selo(categoria: str, *, retirada: bool = False, atrasado: bool = False, saiu: bool = False) -> str:
    """Chave de DESCRICAO_STATUS para o selo que selo_status devolve.

    Ordem: devolvido/entregue, aguardando retirada, saiu para entrega, atrasado, em trânsito.
    """
    if categoria in ("devolvido", "entregue"):
        return categoria
    if retirada:
        return "aguardando_retirada"
    if saiu and categoria == "em_transito":
        return "saiu_para_entrega"
    if atrasado:
        return "atrasado"
    if categoria == "em_transito":
        return "em_transito"
    return "nao_enviado"


def textos_descricao() -> dict[str, str]:
    """Textos escapados para o template, com chaves `texto_<status>` (ex.: texto_atrasado)."""
    return {f"texto_{chave}": escape(texto, quote=True) for chave, texto in DESCRICAO_STATUS.items()}


def bloco_descricoes_status() -> str:
    """Textos de DESCRICAO_STATUS escondidos visualmente, com id para aria-describedby das pílulas."""
    itens = "".join(
        f'<span id="desc-status-{chave}">{escape(texto)}</span>' for chave, texto in DESCRICAO_STATUS.items()
    )
    # aria-hidden tira o texto do fluxo de leitura; aria-describedby ainda o lê ao focar a pílula
    return f'<div class="sr-only" aria-hidden="true">{itens}</div>'


def data_curta(dt_iso: str) -> str:
    """Dia e mês de uma data ISO, como '22/11' ('' quando a data não é válida)."""
    try:
        return datetime.fromisoformat(dt_iso).strftime("%d/%m")
    except (TypeError, ValueError):
        return ""


def dias_desde(dt_iso: str, agora: datetime | None = None) -> int | None:
    """Dias corridos desde uma data ISO (None quando a data não é válida)."""
    try:
        data = datetime.fromisoformat(dt_iso)
    except (TypeError, ValueError):
        return None
    return ((agora or datetime.now()).date() - data.date()).days


def texto_idade(dt_iso: str, agora: datetime | None = None) -> str:
    """Há quanto tempo ocorreu o último evento ('' quando a data não é válida)."""
    dias = dias_desde(dt_iso, agora)
    if dias is None:
        return ""
    if dias <= 0:
        return "Último evento hoje"
    if dias == 1:
        return "Último evento ontem"
    return f"Último evento há {dias} dias"


def estado_vazio_html(
    titulo: str, texto: str, *, icone_nome: str = "inbox", ok: bool = False, acao_href: str = "", acao_rotulo: str = ""
) -> str:
    """Estado vazio padrão das páginas (DESIGN.md, 26ª crítica). `ok` marca notícia boa (ícone de check, tom de sucesso).

    A ação só entra quando há destino e rótulo. O role="status" é só do vazio de busca/filtro, que vem do JS.
    """
    classe = "empty-state empty-state-ok" if ok else "empty-state"
    acoes = (
        f'<div class="empty-acoes"><a class="btn-limpar" href="{escape(acao_href, quote=True)}">'
        f"{escape(acao_rotulo)}</a></div>"
        if acao_href and acao_rotulo
        else ""
    )
    return (
        f'<div class="{classe}">'
        f'<span class="empty-icon">{icone("check-circle" if ok else icone_nome)}</span>'
        f'<h2 class="empty-titulo">{escape(titulo)}</h2>'
        f'<p class="empty-texto">{escape(texto)}</p>'
        f"{acoes}</div>"
    )


def zero(numero: int) -> str:
    """Classe CSS que apaga a ênfase de um contador zerado (zero não pede atenção)."""
    return " is-zero" if numero == 0 else ""


def faixa_acao(atrasados: int, retiradas: int, avisos: int = 0, dias_max_atraso: int = 0) -> str:
    """Faixa de ação: 'Precisam de ação' com os chips quando há atraso ou retirada; sem isso, uma linha calma.

    Aviso não pede ação: com só aviso, a faixa é a linha calma e o chip "Com aviso" fica ao lado dela.
    O chip de atrasados leva data-urgencia (alta, media ou baixa) do pedido mais atrasado, na escala de urgencia_atraso.
    """

    def chip(
        filtro: str, icone: str, titulo: str, numero: int, rotulo: str, curto: str = "", urgencia: str = ""
    ) -> str:
        # Com rótulo curto, o longo fica num trecho que o CSS esconde no celular (sr-only): o leitor de tela lê o nome completo
        if curto:
            texto = (
                f'<span class="rotulo-longo">{rotulo}</span>'
                f'<span class="rotulo-curto" aria-hidden="true">{curto}</span>'
            )
        else:
            texto = rotulo
        attr_urgencia = f' data-urgencia="{urgencia}"' if urgencia else ""
        return (
            f'<button type="button" class="action-chip{zero(numero)}" data-filter="{filtro}"{attr_urgencia} title="{titulo}">'
            f'<svg class="icon icon-{icone}" aria-hidden="true" focusable="false"><use href="#i-{icone}"></use></svg>'
            f"<strong>{numero}</strong> {texto}</button>"
        )

    chip_aviso = (
        chip("com_aviso", "info", DESCRICAO_STATUS["com_aviso"], avisos, "Com aviso", "Aviso") if avisos > 0 else ""
    )

    if atrasados == 0 and retiradas == 0:
        return (
            '<section class="action-strip action-strip-ok" aria-label="Situação dos pedidos">'
            '<svg class="icon icon-check-circle" aria-hidden="true" focusable="false"><use href="#i-check-circle"></use></svg>'
            # No celular cabe só "Nada atrasado" (o longo fica para o leitor de tela), para o chip de aviso caber na linha
            '<span class="rotulo-longo">Nada atrasado nem aguardando retirada</span>'
            '<span class="rotulo-curto" aria-hidden="true">Nada atrasado</span>'
            + chip_aviso
            + "</section>"
        )

    return (
        '<section class="action-strip" aria-label="Pedidos que precisam de ação">'
        '<span class="action-strip-title">Precisam de ação</span>'
        + chip(
            "atrasado", "clock", DESCRICAO_STATUS["atrasado"], atrasados, "Atrasados",
            urgencia=urgencia_atraso(dias_max_atraso)[0].removeprefix("urgencia-") if atrasados > 0 else "",
        )
        + chip("aguardando_retirada", "building", DESCRICAO_STATUS["aguardando_retirada"], retiradas, "Aguardando retirada", "Retirada")
        + chip_aviso
        + "</section>"
    )


def montar_card_pedido(
    *,
    titulo: str = "",
    tokens: str,
    selo: str,
    classe_selo: str,
    situacao_tiny: str,
    eventos_html: list[str],
    idade: str = "",
    oculto: bool = False,
    encerrado: bool = False,
    numero: str = "",
    idade_dias: int | None = None,
    divergencia: str = "",
    rastreio: str = "",
    cliente: str = "",
    numero_txt: str = "",
    chave_descricao: str = "",
    mostrar_situacao_tiny: bool = True,
    aviso: str = "",
    aviso_data: str = "",
    atraso_html: str = "",
    retirada_local: dict[str, str] | None = None,
) -> str:
    """Cartão de pedido: cabeçalho com status atual, último evento visível e histórico recolhido.

    Com numero_txt, o título sai em partes (número, cliente e código), cada uma num span; sem ele,
    o parâmetro titulo é usado como veio, para quem ainda o passa pronto.
    """
    cliente_original = cliente
    cliente = nome_para_exibir(cliente)  # sem o CPF/CNPJ que o Tiny às vezes põe antes do nome
    classe = "order-card"
    if encerrado:
        classe += " order-closed"
    if oculto:
        classe += " order-hidden"
    idade_html = f'<span class="order-age">{escape(idade)}</span>' if idade else ""
    # Explicação do selo: um sr-only logo depois do selo, para o leitor de tela (span sem foco não anuncia
    # aria-describedby). Sem title no .badge, para não ser lido duas vezes. Fica fora do .badge, porque a
    # coluna Status da tabela copia só o texto do .badge. A busca usa textoDeBusca (dashboard.js), que ignora
    # o .sr-only, então a descrição não entra nela.
    descricao_selo_sr = (
        f'<span class="sr-only">: {escape(DESCRICAO_STATUS[chave_descricao])}</span>' if chave_descricao else ""
    )
    divergencia_html = (
        f'<span class="badge badge-yellow badge-divergencia" title="{escape(divergencia, quote=True)}">Tiny desatualizado</span>'
        if divergencia
        else ""
    )
    tiny_html = (
        f'<span class="order-tiny-status">{ROTULO_SITUACAO_TINY}: {escape(situacao_tiny or "—")}</span>'
        if mostrar_situacao_tiny
        else ""
    )
    # Contrato do aviso (brief do designer, "Contrato de dados"): parágrafo logo depois do .order-header
    aviso_html = ""
    if aviso:
        data_html = f'<time class="order-aviso-data">{escape(aviso_data)}</time>' if aviso_data else ""
        aviso_html = (
            f'<p class="order-aviso">{icone("info")}'
            f'<strong>Aviso dos Correios</strong> <span class="order-aviso-texto">{escape(aviso)}</span>'
            f"{data_html}</p>"
        )
    # Endereço da agência: só com o status "Aguardando retirada" e com endereço no objeto
    retirada_html_ = retirada_html(retirada_local) if "aguardando_retirada" in tokens.split() else ""
    copiar_html = (
        f'<button type="button" class="btn-copy" data-copy="{escape(rastreio, quote=True)}" '
        f'aria-label="Copiar rastreio {escape(rastreio, quote=True)}">Copiar rastreio</button>'
        if rastreio
        else ""
    )
    if numero_txt:
        partes_titulo = [f'<span class="order-num">Pedido Tiny #{escape(numero_txt)}</span>']
        if cliente:
            partes_titulo.append(f'<span class="order-client">{escape(cliente)}</span>')
        if rastreio:
            partes_titulo.append(f'<span class="order-code">{escape(rastreio)}</span>')
        titulo_html = "".join(partes_titulo)
    else:
        titulo_html = escape(titulo)
    tokens_status = f"{tokens} com_aviso" if aviso else tokens
    atributos = f'data-status="{tokens_status}"'
    if rastreio:
        atributos += f' data-rastreio="{escape(rastreio, quote=True)}"'
    if cliente:
        atributos += f' data-cliente="{escape(cliente, quote=True)}"'
        # Só quando o nome mudou: a busca do painel ainda acha o pedido pelo CPF/CNPJ
        if cliente_original.strip() != cliente:
            atributos += f' data-cliente-original="{escape(cliente_original.strip(), quote=True)}"'
    if numero:
        atributos += f' data-pedido="{escape(numero, quote=True)}"'
    if idade_dias is not None:
        atributos += f' data-idade="{idade_dias}"'
    if aviso:
        atributos += ' data-aviso="1"'
    # Grupo "aguardando postagem": não enviado sem aviso e sem divergência (Sem postagem sempre traz divergência)
    if "nao_enviado" in tokens.split() and not aviso and not divergencia and chave_descricao != "sem_postagem":
        atributos += ' data-grupo="aguardando-postagem"'

    historico = ""
    if len(eventos_html) > 1:
        rotulo = f"Ver histórico completo ({len(eventos_html)} eventos)"
        historico = (
            f'<details class="order-history"><summary>{rotulo}</summary>'
            f'{"".join(eventos_html[1:])}</details>'
        )

    return f"""
            <div class="{classe}" {atributos}>
                <div class="order-header">
                    <h2 class="order-title">{titulo_html}</h2>
                    <div class="order-meta">
                        <span class="badge {classe_selo}">{escape(selo)}</span>{descricao_selo_sr}
                        {atraso_html}
                        {divergencia_html}
                        {idade_html}
                        {tiny_html}
                        {copiar_html}
                    </div>
                </div>
                {retirada_html_}
                {aviso_html}
                <div class="events-container">
                    {eventos_html[0] if eventos_html else ""}
                    {historico}
                </div>
            </div>
            """
