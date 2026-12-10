"""Endereço da agência de retirada: caixa de título e marcação (cartão e página Atrasados).

O dado guardado (`ObjetoRastreio.retirada_local`) vem dos Correios em caixa-alta e nunca é alterado: a conversão
acontece só na hora de montar o HTML. Tudo que entra na marcação sai escapado.
"""
import re
from html import escape

from .icons import icone

PALAVRAS_MENORES = {"de", "da", "do", "das", "dos", "e"}
_ROMANO = re.compile(r"^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$")
_VOGAIS = set("AEIOUÁÀÂÃÉÊÍÓÔÕÚaeiouáàâãéêíóôõú")
_SEP = '<span class="sep" aria-hidden="true"> · </span>'


def _formatar_palavra(palavra: str, primeira: bool) -> str:
    if not palavra:
        return palavra
    # Fica como veio: com dígito ou barra (S/N, 1A), numeral romano (XV) e sigla de até 2 letras sem vogal (QD, BL)
    if any(c.isdigit() or c == "/" for c in palavra):
        return palavra
    letras = [c for c in palavra if c.isalpha()]
    if not letras:
        return palavra
    if palavra.lower() in PALAVRAS_MENORES:
        return palavra.capitalize() if primeira else palavra.lower()
    if _ROMANO.match(palavra) and len(letras) > 1:
        return palavra
    if len(letras) <= 2 and not any(c in _VOGAIS for c in letras):
        return palavra
    return "-".join(parte[:1].upper() + parte[1:].lower() for parte in palavra.split("-"))


def caixa_de_titulo(texto: str) -> str:
    """Converte texto em caixa-alta para caixa de título, sem inventar acentos. Texto já em caixa mista fica como veio."""
    texto = (texto or "").strip()
    if not texto or texto != texto.upper():
        return texto
    palavras = texto.split(" ")
    return " ".join(_formatar_palavra(p, i == 0) for i, p in enumerate(palavras))


def _cep(valor: str) -> str:
    digitos = re.sub(r"\D", "", valor or "")
    return f"{digitos[:5]}-{digitos[5:]}" if len(digitos) == 8 else (valor or "").strip()


def partes_do_endereco(local: dict[str, str] | None) -> dict[str, str]:
    """Campos prontos para exibir (caixa de título aplicada). Vazio se o local não traz endereço."""
    local = local or {}
    logradouro = ", ".join(
        p
        for p in (
            caixa_de_titulo(str(local.get("logradouro", ""))),
            str(local.get("numero", "")).strip(),
            caixa_de_titulo(str(local.get("complemento", ""))),
        )
        if p
    )
    cidade = caixa_de_titulo(str(local.get("cidade", "")))
    uf = str(local.get("uf", "")).strip()
    cidade_uf = f"{cidade}/{uf}" if cidade and uf else cidade or uf
    partes = {
        "nome": str(local.get("tipo", "")).strip(),
        "logradouro": logradouro,
        "bairro": caixa_de_titulo(str(local.get("bairro", ""))),
        "cidade": cidade_uf,
        "cep": _cep(str(local.get("cep", ""))),
    }
    # Só o nome do local não é endereço
    if not any(partes[k] for k in ("logradouro", "bairro", "cidade", "cep")):
        return {}
    return partes


def endereco_inteiro(local: dict[str, str] | None) -> str:
    """Endereço numa linha, separado por vírgulas e com o CEP (vai no data-copy e no title)."""
    p = partes_do_endereco(local)
    if not p:
        return ""
    campos = [p["nome"], p["logradouro"], p["bairro"], p["cidade"], f"CEP {p['cep']}" if p["cep"] else ""]
    return ", ".join(c for c in campos if c)


def botao_copiar_endereco(local: dict[str, str] | None) -> str:
    inteiro = endereco_inteiro(local)
    if not inteiro:
        return ""
    return (
        '<button type="button" class="btn-copy btn-copy-endereco" data-copy-rotulo="Endereço" '
        f'data-copy="{escape(inteiro, quote=True)}" aria-label="Copiar endereço da agência">Copiar endereço</button>'
    )


def retirada_html(local: dict[str, str] | None) -> str:
    """Linha do cartão (contrato do DESIGN.md, 'Endereço de retirada'); vazia sem endereço."""
    p = partes_do_endereco(local)
    if not p:
        return ""
    blocos = []
    for chave, classe in (
        ("nome", "order-retirada-nome"),
        ("logradouro", "order-retirada-logradouro"),
        ("bairro", "order-retirada-bairro"),
        ("cidade", "order-retirada-cidade"),
    ):
        if p[chave]:
            blocos.append(f'<span class="{classe}">{escape(p[chave])}</span>')
    if p["cep"]:
        blocos.append(f'<span class="order-retirada-cep">CEP <code>{escape(p["cep"])}</code></span>')
    return (
        f'<p class="order-retirada">{icone("building")}'
        '<span class="order-retirada-rotulo">Retirar em</span> '
        f'<span class="order-retirada-endereco">{_SEP.join(blocos)}</span>'
        f"{botao_copiar_endereco(local)}</p>"
    )


def retirada_curta_html(local: dict[str, str] | None) -> str:
    """Forma curta da célula Status em Atrasados: 'Retirar em Bairro, Cidade/UF', com o endereço inteiro no title."""
    p = partes_do_endereco(local)
    if not p:
        return ""
    curta = ", ".join(c for c in (p["bairro"], p["cidade"]) if c)
    if not curta:
        return ""
    inteiro = endereco_inteiro(local)
    if inteiro == curta:
        # Sem endereço além do que já está no texto curto (só a cidade): title e .sr-only repetiriam a cidade
        return f'<span class="retirada-curta">Retirar em {escape(curta)}</span>'
    return (
        f'<span class="retirada-curta" title="{escape(inteiro, quote=True)}">Retirar em {escape(curta)}'
        f'<span class="sr-only">: {escape(inteiro)}</span></span>'
    )
