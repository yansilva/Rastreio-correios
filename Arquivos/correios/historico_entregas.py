"""Histórico local dos pedidos entregues, para a aba "Entregues".

O arquivo guarda 180 dias de entregas (versão 2: UF, chegada efetiva, data prevista e serviço, para a estatística
por estado). A página mostra só duas semanas, e o nome do cliente some das entregas mais antigas que isso.
Funções sem rede: o `processar()` é quem decide quando consultar os Correios e chama estas funções.
Semana = segunda a domingo (calendário), igual à semana ISO.
"""
import json
import logging
import math
import os
from datetime import date, datetime, timedelta
from typing import Any

from .models import EventoRastreio, ObjetoRastreio
from .tracking import marcas_do_evento

ARQUIVO = "entregas_historico.json"
VERSAO = 2
DIAS_GUARDA = 180
UFS = frozenset(
    "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()
)
CAMPOS_V2 = frozenset(
    {
        "pedido", "cliente", "rastreio", "cidade", "uf", "postado_em", "entregue_em", "chegada_em",
        "dt_prevista", "servico", "servico_sigla", "registrado_em",
    }
)
# Eventos que contam como a chegada efetiva ao destino: entrega, tentativa sem sucesso ou aviso de retirada
_MARCAS_CHEGADA = frozenset({"entregue", "nao_entregue", "retirada"})

logger = logging.getLogger("correios.historico")


def _recuperacao_vazia() -> dict[str, Any]:
    # tentativas: defeito do rastreio; passageiras: erro da rede ou dos Correios (cada uma com seu limite)
    return {"tentativas": {}, "passageiras": {}, "sem_entrega": [], "feitos": 0, "restantes": 0}


def _estrutura_vazia() -> dict[str, Any]:
    return {"versao": VERSAO, "acompanhados": {}, "entregas": {}, "recuperacao": _recuperacao_vazia()}


def _data(valor: Any) -> datetime | None:
    """Data ISO válida ou None. Nunca levanta exceção."""
    if not isinstance(valor, str):
        return None
    try:
        return datetime.fromisoformat(valor)
    except ValueError:
        return None


def _recuperacao_valida(valor: Any) -> bool:
    return (
        isinstance(valor, dict)
        and isinstance(valor.get("tentativas"), dict)
        and isinstance(valor.get("passageiras", {}), dict)  # ausente nos arquivos anteriores: vira {} sem perder o resto
        and isinstance(valor.get("sem_entrega"), list)
        and isinstance(valor.get("feitos"), int)
        and isinstance(valor.get("restantes"), int)
    )


def carregar(caminho: str) -> dict[str, Any]:
    """Lê o histórico; devolve a estrutura vazia quando o arquivo não existe ou está inválido.

    Entradas de `entregas` sem uma data de entrega válida são descartadas, com aviso no log.
    """
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except FileNotFoundError:
        return _estrutura_vazia()
    except (OSError, ValueError) as exc:
        logger.warning("Histórico de entregas ilegível (%s); começando vazio.", exc)
        return _estrutura_vazia()

    if not isinstance(dados, dict) or not isinstance(dados.get("entregas"), dict):
        logger.warning("Histórico de entregas com formato inesperado; começando vazio.")
        return _estrutura_vazia()
    if not isinstance(dados.get("acompanhados"), dict):
        dados["acompanhados"] = {}

    validas = {
        rastreio: item
        for rastreio, item in dados["entregas"].items()
        if isinstance(item, dict) and _data(item.get("entregue_em")) is not None
    }
    descartadas = len(dados["entregas"]) - len(validas)
    if descartadas:
        logger.warning("Histórico de entregas: %d entrada(s) sem data de entrega válida descartada(s).", descartadas)
    dados["entregas"] = validas
    if dados.get("versao") != VERSAO:
        # Arquivo antigo: as entradas não têm UF, chegada nem prazo; a recuperação completa quando puder
        for item in dados["entregas"].values():
            item["incompleta"] = True
        dados["versao"] = VERSAO
    if _recuperacao_valida(dados.get("recuperacao")):
        dados["recuperacao"].setdefault("passageiras", {})
    else:
        dados["recuperacao"] = _recuperacao_vazia()
    return dados


def salvar(caminho: str, dados: dict[str, Any]) -> None:
    """Grava o histórico de forma atômica (`.tmp` + `os.replace`), como `correios/cache.py`."""
    temporario = f"{caminho}.tmp"
    try:
        with open(temporario, mode="w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        os.replace(temporario, caminho)
    except Exception:
        if os.path.exists(temporario):
            os.remove(temporario)
        raise


def _cidade_entrega(objeto: ObjetoRastreio) -> str:
    """Cidade/UF do evento de entrega; sem ele, a cidade do último evento."""
    for evento in objeto.eventos:
        if "entregue" in marcas_do_evento(evento):
            return evento.local
    return objeto.ultimo_local


def chegada_efetiva(objeto: ObjetoRastreio) -> EventoRastreio | None:
    """Evento mais antigo em que o objeto chegou ao destino: entrega, tentativa sem sucesso ou retirada.

    Eventos desfeitos por um "favor desconsiderar" e eventos sem data válida não contam.
    """
    achado: tuple[datetime, EventoRastreio] | None = None
    for evento in objeto.eventos:
        if evento.desconsiderado or not (marcas_do_evento(evento) & _MARCAS_CHEGADA):
            continue
        quando = _data(evento.dt_hr_criado)
        if quando is not None and (achado is None or quando < achado[0]):
            achado = (quando, evento)
    return achado[1] if achado else None


def _sigla_uf(valor: Any) -> str:
    sigla = str(valor or "").strip().upper()
    return sigla if sigla in UFS else ""


def uf_da_entrega(item: dict[str, Any]) -> str:
    """UF da entrega: o campo `uf` quando é uma sigla válida; senão o trecho depois da última "/" da cidade."""
    uf = _sigla_uf(item.get("uf"))
    if uf:
        return uf
    cidade = str(item.get("cidade") or "")
    return _sigla_uf(cidade.rsplit("/", 1)[1]) if "/" in cidade else ""


def prevista_inicial(anterior: str | None, objeto: ObjetoRastreio) -> str | None:
    """Primeira data prevista: a já guardada (se válida) ou, depois da postagem, a que os Correios informam agora."""
    if _data(anterior) is not None:
        return anterior
    if objeto.is_postado and objeto.dt_prevista is not None:
        return objeto.dt_prevista.isoformat(timespec="seconds")
    return None


def registrar_entrega(
    dados: dict[str, Any],
    objeto: ObjetoRastreio,
    pedido: str,
    cliente: str,
    agora: datetime,
    *,
    dt_prevista: str | None = None,
) -> bool:
    """Registra o objeto se ele estiver entregue e ainda não estiver no histórico.

    Devolve True só quando registra uma entrega nova ou completa uma entrada antiga (`incompleta`), que
    mantém pedido, registro e cliente (se houver). Sem data de entrega, não registra (não há como pôr o
    pedido numa semana). `dt_prevista` (a primeira prevista guardada no acompanhamento) vale mais que a atual.
    """
    if objeto.status_categoria != "entregue" or objeto.data_entrega_dt is None:
        return False
    rastreio = objeto.codigo
    existente = dados["entregas"].get(rastreio)
    if existente is not None and not existente.get("incompleta"):
        return False

    cidade = _cidade_entrega(objeto)
    chegada = chegada_efetiva(objeto)
    if dt_prevista is None and objeto.dt_prevista is not None:
        dt_prevista = objeto.dt_prevista.isoformat(timespec="seconds")
    novo = {
        "pedido": str(pedido),
        "cliente": cliente or "",
        "rastreio": rastreio,
        "cidade": cidade,
        "uf": uf_da_entrega({"uf": chegada.uf if chegada else "", "cidade": cidade}),
        "postado_em": objeto.data_postagem_dt.isoformat(timespec="seconds") if objeto.data_postagem_dt else None,
        "entregue_em": objeto.data_entrega_dt.isoformat(timespec="seconds"),
        "chegada_em": _data_iso(chegada.dt_hr_criado) if chegada else None,
        "dt_prevista": dt_prevista,
        "servico": objeto.servico,
        "servico_sigla": objeto.servico_sigla,
        "registrado_em": agora.isoformat(timespec="seconds"),
    }
    if existente is not None:
        novo["pedido"] = existente.get("pedido") or novo["pedido"]
        novo["registrado_em"] = existente.get("registrado_em") or novo["registrado_em"]
        novo["cliente"] = existente.get("cliente") or novo["cliente"]
    dados["entregas"][rastreio] = novo
    return True


def _data_iso(valor: str) -> str | None:
    quando = _data(valor)
    return quando.isoformat(timespec="seconds") if quando else None


def _inicio_semana(agora: datetime, deslocamento: int = 0) -> date:
    """Segunda-feira da semana de `agora`, deslocada em semanas (0 = atual, -1 = anterior)."""
    hoje = agora.date()
    return hoje - timedelta(days=hoje.weekday()) + timedelta(weeks=deslocamento)


def _data_entrega(item: dict[str, Any]) -> date | None:
    data = _data(item.get("entregue_em"))
    return data.date() if data else None


def podar(dados: dict[str, Any], agora: datetime) -> None:
    """Guarda 180 dias de entregas; fora das duas últimas semanas o nome do cliente é apagado.

    Entradas sem data de entrega válida e as mais antigas que a guarda saem.
    """
    inicio_anterior = _inicio_semana(agora, -1)
    limite = agora.date() - timedelta(days=DIAS_GUARDA)
    mantidas = {}
    for rastreio, item in dados["entregas"].items():
        dia = _data_entrega(item)
        if dia is None or dia < limite:
            continue
        if dia < inicio_anterior:
            item["cliente"] = ""
        mantidas[rastreio] = item
    dados["entregas"] = mantidas


def entregas_da_semana(dados: dict[str, Any], agora: datetime, deslocamento: int = 0) -> list[dict[str, Any]]:
    """Entregas da semana atual (0) ou da anterior (-1), da mais recente para a mais antiga."""
    inicio = _inicio_semana(agora, deslocamento)
    fim = inicio + timedelta(days=6)
    validas = [
        (_data(item["entregue_em"]), item)
        for item in dados["entregas"].values()
        if isinstance(item, dict) and (dia := _data_entrega(item)) is not None and inicio <= dia <= fim
    ]
    validas.sort(key=lambda par: par[0], reverse=True)
    return [dict(item) for _, item in validas]


def _uma_casa(valor: float) -> float:
    """Arredonda para uma casa decimal, metade para cima (2,25 vira 2,3)."""
    return math.floor(valor * 10 + 0.5) / 10


def dias_ate_entrega(item: dict[str, Any]) -> float | None:
    """Dias corridos da postagem até a entrega, com uma casa decimal. None sem data de postagem."""
    postado = _data(item.get("postado_em"))
    entregue = _data(item.get("entregue_em"))
    if postado is None or entregue is None:
        return None
    return _uma_casa((entregue - postado).total_seconds() / 86400)


def resumo(lista: list[dict[str, Any]]) -> dict[str, Any]:
    """Total de entregas, média de dias (sem os que não têm postagem) e o pedido mais demorado."""
    com_dias = [(dias_ate_entrega(item), item) for item in lista]
    com_dias = [(dias, item) for dias, item in com_dias if dias is not None]
    if not com_dias:
        return {"total": len(lista), "media_dias": None, "mais_demorado": None}

    media = _uma_casa(sum(dias for dias, _ in com_dias) / len(com_dias))
    _, mais_demorado = max(com_dias, key=lambda par: par[0])
    return {"total": len(lista), "media_dias": media, "mais_demorado": dict(mais_demorado)}
