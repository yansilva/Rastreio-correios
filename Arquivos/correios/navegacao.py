"""Menu de abas (`<nav class="nav-tabs">`) das páginas do painel. Única fonte da ordem e dos rótulos.

Regra da contagem de atrasados: a aba "Atrasados" aparece em todas as páginas, na mesma posição.
O número ao lado do rótulo só aparece quando a página recebe a contagem e ela é maior que zero
(Zero Is Calm). Páginas que não recebem a contagem mostram a aba sem número.
"""

import json
import logging
import os

from correios.cards import urgencia_atraso
from correios.icons import icone

logger = logging.getLogger("correios.navegacao")

# Contagem de atrasados gravada pelo painel, para a página de Frete (que roda sem os dados do Tiny/CSV)
CONTAGEM_ARQUIVO = "atrasados_contagem.json"

# Ordem única do menu: (chave, arquivo, rótulo, ícone)
ABAS = (
    ("painel", "relatorio_rastreio.html", "Painel", "bar-chart"),
    ("atrasados", "pedidos_atrasados.html", "Atrasados", "clock"),
    ("entregues", "entregues_semana.html", "Entregues", "check-circle"),
    ("frete", "opcoes_frete.html", "Opções de Frete", "package"),
)

CHAVES = tuple(chave for chave, *_ in ABAS)


def ferramentas_html(com_consulta: bool) -> str:
    """Bloco de botões do cabeçalho: tema e, quando `com_consulta`, o de consulta (só no painel).

    Vem logo depois da navegação no HTML (ordem do Tab: título, abas, ferramentas).
    """
    tema = (
        '<div class="header-tools">\n'
        '                <button id="btnTheme" class="btn-theme">\n'
        '            <svg class="icon icon-sun" aria-hidden="true" focusable="false"><use href="#i-sun"></use></svg>'
        '<svg class="icon icon-moon" aria-hidden="true" focusable="false"><use href="#i-moon"></use></svg>'
        '<span id="btnThemeText">Escuro</span>\n'
        "        </button>\n"
    )
    if not com_consulta:
        return tema + "            </div>"
    consulta = (
        '                <button id="btnUpdate" class="btn-action btn-update" aria-label="Consultar Tiny e Correios" '
        'title="Consulta o Tiny e os Correios agora (pode levar alguns minutos)">\n'
        '                    <div id="spinner" class="spinner"></div>\n'
        '                    <svg class="icon icon-refresh" aria-hidden="true" focusable="false"><use href="#i-refresh"></use></svg>'
        '<span id="btnUpdateText">Consultar Tiny e Correios</span>\n'
        "                </button>\n"
    )
    return tema + consulta + "            </div>"


NIVEIS_URGENCIA = ("baixa", "media", "alta")


def nivel_urgencia(dias_max_atraso: int) -> str:
    """Nível do atrasado mais grave ('baixa', 'media' ou 'alta', pela escala de urgencia_atraso); '' sem atraso."""
    if dias_max_atraso <= 0:
        return ""
    return urgencia_atraso(dias_max_atraso)[0].removeprefix("urgencia-")


def salvar_contagem_atrasados(pasta: str, total: int, urgencia: str = "") -> None:
    """Grava a contagem de atrasados que o painel mostra e o nível do mais grave (mesma fonte das outras abas)."""
    dados: dict[str, int | str] = {"atrasados": total}
    if urgencia in NIVEIS_URGENCIA:
        dados["urgencia"] = urgencia
    try:
        with open(os.path.join(pasta, CONTAGEM_ARQUIVO), mode="w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo)
    except OSError as exc:
        logger.warning("Não foi possível gravar a contagem de atrasados (%s).", exc)


def _ler_dados_da_contagem(pasta: str) -> dict:
    try:
        with open(os.path.join(pasta, CONTAGEM_ARQUIVO), encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def ler_contagem_atrasados(pasta: str) -> int | None:
    """Última contagem gravada pelo painel; None quando não existe ou é inválida (a aba sai sem número)."""
    valor = _ler_dados_da_contagem(pasta).get("atrasados")
    if isinstance(valor, bool) or not isinstance(valor, int):
        return None
    return valor


def ler_urgencia_atrasados(pasta: str) -> str:
    """Nível gravado junto da contagem; '' em arquivo antigo (só com 'atrasados') ou inválido: a bolha sai sem atributo."""
    valor = _ler_dados_da_contagem(pasta).get("urgencia")
    return valor if valor in NIVEIS_URGENCIA else ""


def nav_html(ativa: str, atrasados: int | None = None, urgencia: str = "") -> str:
    """Devolve o `<nav>` completo, com a aba `ativa` marcada como página atual.

    `atrasados` é a contagem de pedidos atrasados, quando a página a conhece; `urgencia` é o nível do mais grave
    (data-urgencia da bolha, a mesma cor do chip da faixa do painel).
    """
    if ativa not in CHAVES:
        raise ValueError(f"Aba desconhecida: {ativa!r}. Use uma de {CHAVES}.")

    itens = []
    for chave, arquivo, rotulo, nome_icone in ABAS:
        if chave == ativa:
            classe, marcacao = "nav-tab active", ' aria-current="page"'
        else:
            classe, marcacao = "nav-tab", ""
        contagem = ""
        if chave == "atrasados" and atrasados:
            attr = f' data-urgencia="{urgencia}"' if urgencia in NIVEIS_URGENCIA else ""
            contagem = f' <span class="atrasados-count"{attr}>{atrasados}</span>'
        itens.append(f'            <a href="{arquivo}" class="{classe}"{marcacao}>{icone(nome_icone)} {rotulo}{contagem}</a>')

    corpo = "\n".join(itens)
    return f'<nav class="nav-tabs" aria-label="Navegação do painel">\n{corpo}\n        </nav>'
