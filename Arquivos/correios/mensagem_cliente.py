"""Prazo dos Correios e mensagem para o cliente, na tabela de pedidos atrasados (sem rede e sem I/O).

"Hoje" é sempre a data dos dados (o momento da consulta), nunca o relógio de quem abre a página: a página é estática.
Os textos seguem o DESIGN.md ("Atrasados: decisões da 29ª crítica"). Tudo que vem do Tiny e dos Correios é escapado
só na hora de entrar no HTML (`prazo_html`, `botao_copiar_mensagem`); a mensagem em si é texto puro.
"""

from dataclasses import dataclass
from datetime import date, datetime
from html import escape

from .nomes import nome_para_exibir
from .retirada import caixa_de_titulo, partes_do_endereco


@dataclass(frozen=True)
class Prazo:
    """Situação do pedido contra a data prevista (a primeira que o painel guardou)."""

    tipo: str  # "atrasou" | "hoje" | "no_prazo" | "sem_data"
    dias: int = 0  # dias além da data prevista (só em "atrasou")
    prevista: date | None = None


def _dia(valor: str | None) -> date | None:
    if not isinstance(valor, str):
        return None
    try:
        return datetime.fromisoformat(valor).date()
    except ValueError:
        return None


def situacao_do_prazo(dt_prevista: str | None, hoje: date) -> Prazo:
    """Compara a data prevista com `hoje`, por dia de calendário."""
    prevista = _dia(dt_prevista)
    if prevista is None:
        return Prazo("sem_data")
    alem = (hoje - prevista).days
    if alem > 0:
        return Prazo("atrasou", alem, prevista)
    if alem == 0:
        return Prazo("hoje", 0, prevista)
    return Prazo("no_prazo", 0, prevista)


def _dias(n: int) -> str:
    return f"{n}&nbsp;dia" if n == 1 else f"{n}&nbsp;dias"


def prazo_html(prazo: Prazo) -> str:
    """Conteúdo da célula "Prazo dos Correios" (a célula em si é escrita por quem chama)."""
    if prazo.tipo == "sem_data" or prazo.prevista is None:
        return '<span class="prazo-sem" aria-hidden="true">—</span><span class="sr-only">sem data prevista</span>'
    completa = f"{prazo.prevista:%d/%m/%Y}"
    if prazo.tipo == "atrasou":
        return (
            f'<span class="selo-prazo" title="Previsto para {completa}">+{_dias(prazo.dias)}</span>'
            f'<span class="sr-only"> além da data prevista pelos Correios, {completa}</span>'
        )
    if prazo.tipo == "hoje":
        return f'<span class="prazo-vence prazo-hoje" title="Previsto para {completa}">vence hoje</span>'
    return f'<span class="prazo-vence" title="Previsto para {completa}">vence {prazo.prevista:%d/%m}</span>'


def primeiro_nome(cliente: str | None) -> str:
    """Primeira palavra do nome (sem CPF/CNPJ) em caixa de título, só quando dá para ter certeza; senão, vazio.

    Exige 2 palavras ou mais, nome que não esteja todo em maiúsculas (costuma ser empresa) e primeira palavra só de letras,
    com 2 ou mais.
    """
    nome = nome_para_exibir(cliente)
    palavras = nome.split()
    if len(palavras) < 2 or nome == nome.upper():
        return ""
    primeira = palavras[0]
    if len(primeira) < 2 or not primeira.isalpha():
        return ""
    return primeira[0].upper() + primeira[1:].lower()


def _dias_texto(n: int) -> str:
    return "1 dia" if n == 1 else f"{n} dias"


def _local_da_retirada(local: dict[str, str] | None) -> str:
    """"Agência dos Correios, Logradouro, Bairro, Cidade/UF" (os campos que existirem); vazio sem endereço."""
    p = partes_do_endereco(local)
    if not p:
        return ""
    return ", ".join(c for c in (p["nome"], p["logradouro"], p["bairro"], p["cidade"]) if c)


def montar_mensagem(
    *,
    cliente: str | None,
    pedido: str,
    rastreio: str,
    ultimo_evento: str,
    ultimo_local: str,
    prazo: Prazo,
    retirada_local: dict[str, str] | None = None,
    em_retirada: bool = False,
) -> str:
    """Mensagem para copiar e mandar ao cliente (texto puro, uma quebra de linha antes de "Rastreio:")."""
    nome = primeiro_nome(cliente)
    saudacao = f"Olá, {nome}!" if nome else "Olá!"
    base = f"{saudacao} Seu pedido #{pedido}"

    if em_retirada:
        endereco = _local_da_retirada(retirada_local)
        onde = f"nos Correios: {endereco}" if endereco else "na agência dos Correios indicada no rastreio"
        corpo = f"{base} chegou e está esperando por você para retirada {onde}. Leve um documento com foto e o código de rastreio."
        return f"{corpo}\nRastreio: {rastreio}"

    evento = (ultimo_evento or "").strip().rstrip(". ")
    # "RIO DE JANEIRO/RJ": a caixa de título vale só para a cidade; a UF fica como veio
    cidade, barra, uf = (ultimo_local or "").strip().rpartition("/")
    local = f"{caixa_de_titulo(cidade)}/{uf.strip()}" if barra and cidade else caixa_de_titulo(ultimo_local or "")
    registro = ""
    if evento:
        registro = f" Último registro: {evento}" + (f" ({local})" if local else "") + "."

    if prazo.tipo == "atrasou" and prazo.prevista:
        corpo = (
            f"{base} está com os Correios e passou {_dias_texto(prazo.dias)} da data prevista de entrega "
            f"({prazo.prevista:%d/%m}).{registro} Já estamos acompanhando com os Correios e avisamos assim que houver novidade."
        )
    elif prazo.tipo == "hoje" and prazo.prevista:
        corpo = (
            f"{base} está a caminho com os Correios, com entrega prevista para hoje ({prazo.prevista:%d/%m})."
            f"{registro} Qualquer novidade, avisamos."
        )
    elif prazo.tipo == "no_prazo" and prazo.prevista:
        corpo = (
            f"{base} está a caminho com os Correios, com entrega prevista até {prazo.prevista:%d/%m}."
            f"{registro} Qualquer novidade, avisamos."
        )
    else:
        corpo = f"{base} está a caminho com os Correios.{registro} Estamos acompanhando e avisamos assim que houver novidade."
    return f"{corpo}\nRastreio: {rastreio}"


def botao_copiar_mensagem(mensagem: str, pedido: str) -> str:
    """Botão "Copiar mensagem": a quebra de linha vai como `&#10;` no data-copy; `data-copy-toast` troca o aviso do app.js."""
    texto = escape(mensagem, quote=True).replace("\n", "&#10;")
    return (
        '<button type="button" class="btn-copy btn-copy-mensagem" data-copy-toast="Mensagem copiada" '
        f'data-copy="{texto}" aria-label="Copiar mensagem para o cliente do pedido #{escape(pedido, quote=True)}">'
        "Copiar mensagem</button>"
    )
