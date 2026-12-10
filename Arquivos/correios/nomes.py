"""Nome do cliente para exibição: o Tiny às vezes põe o CPF/CNPJ (inteiro ou cortado) antes do nome."""
import re

_DOCUMENTO_NO_INICIO = re.compile(r"\s*(\d[\d.\-/]*)")
_MIN_DIGITOS = 6  # CPF/CNPJ cortado ainda tem vários dígitos; "2 Irmãos" ou "7 Mares" não são documento


def nome_para_exibir(nome: str | None) -> str:
    """Tira o número de documento que abre o nome. O dado guardado não muda; só o que aparece.

    Só mexe em número no começo (com ou sem pontuação, seguido de espaço ou hífen); números no meio ficam.
    Se sobrar nome vazio, devolve o original.
    """
    original = (nome or "").strip()
    achado = _DOCUMENTO_NO_INICIO.match(original)
    if not achado:
        return original
    documento, resto = achado.group(1), original[achado.end():]
    if sum(c.isdigit() for c in documento) < _MIN_DIGITOS:
        return original
    # Depois do número tem de vir espaço, fim ou o próprio hífen que o separa do nome
    if resto and not resto[0].isspace() and not documento.endswith("-"):
        return original
    limpo = resto.lstrip(" \t-–:")
    return limpo or original
