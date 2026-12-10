"""Recuperação em lotes das entregas que o painel não acompanhou.

Duas fontes: os pedidos já entregues no Tiny (`entregues_tiny.csv`) e as entradas antigas do histórico
(`incompleta`, sem UF nem prazo). Cada consulta real recupera até `LOTE` rastreios, com pausa entre as chamadas;
o progresso fica em `historico["recuperacao"]`. Sem rede própria: quem chama passa a função de consulta.

Falhas, de dois tipos, cada um com a própria conta no histórico:
- Erro passageiro (rede, tempo esgotado, HTTP 408, 429 ou 5xx, resposta sem código HTTP): o problema pode não
  ser do rastreio, então não gasta `tentativas`. Soma em `passageiras`, e o rastreio esgota em `MAX_PASSAGEIRAS`
  (10) consultas. `FALHAS_SEGUIDAS_PARA_PARAR` (3) seguidos interrompem o lote.
- Defeito do rastreio (qualquer outro erro, como HTTP 400): soma em `tentativas` e esgota em `MAX_TENTATIVAS` (3).
  O servidor respondeu, então a sequência de erros passageiros é quebrada.
Fila rotativa: os candidatos saem ordenados por (tentativas + passageiras, pedido), então quem já falhou vai para
o fim e nenhum rastreio trava os de trás. Registrar a entrega ou marcar "sem entrega" zera as duas contas.
Uma consulta que responde (mesmo sem dados) também quebra a sequência. Token recusado interrompe o lote.
"""
import csv
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import requests

from . import historico_entregas
from .exceptions import CorreiosAPIError, CorreiosAuthError, CorreiosConnectionError, CorreiosTimeoutError
from .tracking import TrackingService

LOTE = 80
MAX_TENTATIVAS = 3  # defeito do rastreio
MAX_PASSAGEIRAS = 10  # erro passageiro (rede ou Correios): conta própria, com limite maior
FALHAS_SEGUIDAS_PARA_PARAR = 3


def _erro_passageiro(exc: Exception) -> bool:
    """True quando o erro é da rede ou dos Correios, não do rastreio.

    Passageiros: conexão, tempo esgotado, `requests`, HTTP 408, 429 e 5xx, e resposta sem código HTTP (200 com
    HTML ou JSON inválido, como um portal de login). Os demais 4xx e erros inesperados são defeito do rastreio.
    """
    if isinstance(exc, (CorreiosConnectionError, CorreiosTimeoutError, requests.RequestException)):
        return True
    if isinstance(exc, CorreiosAPIError):
        return exc.status_code is None or exc.status_code in (408, 429) or exc.status_code >= 500
    return False


@dataclass(frozen=True)
class Candidato:
    pedido: str
    rastreio: str
    cliente: str


def ler_entregues_tiny(caminho: str) -> list[Candidato]:
    """Candidatos do CSV de entregues do Tiny. Arquivo ausente ou ilegível dá lista vazia; rastreio repetido, o primeiro."""
    try:
        with open(caminho, newline="", encoding="utf-8") as arquivo:
            linhas = list(csv.DictReader(arquivo))
    except (OSError, UnicodeDecodeError, csv.Error):
        return []
    vistos: set[str] = set()
    candidatos: list[Candidato] = []
    for linha in linhas:
        rastreio = (linha.get("Código de Rastreio") or "").strip()
        if not rastreio or rastreio in vistos:
            continue
        vistos.add(rastreio)
        candidatos.append(
            Candidato(
                pedido=(linha.get("Número do Pedido no Tiny") or "").strip(),
                rastreio=rastreio,
                cliente=(linha.get("Cliente") or "").strip(),
            )
        )
    return candidatos


def _recuperacao(historico: dict[str, Any]) -> dict[str, Any]:
    """Bloco `recuperacao` do histórico; cria o padrão quando falta ou está com formato errado."""
    atual = historico.get("recuperacao")
    if not historico_entregas._recuperacao_valida(atual):
        atual = historico_entregas._recuperacao_vazia()
        historico["recuperacao"] = atual
    atual.setdefault("passageiras", {})  # formato anterior: acrescenta sem perder o resto
    return atual


def _ordem(candidato: Candidato) -> tuple[int, int, str]:
    """Pedido numérico crescente; os não numéricos vão no fim, por texto."""
    if candidato.pedido.isdigit():
        return (0, int(candidato.pedido), "")
    return (1, 0, candidato.pedido)


def selecionar_candidatos(historico: dict[str, Any], entregues_tiny: list[Candidato], ignorados: set[str]) -> list[Candidato]:
    """Entradas incompletas do histórico e entregues do Tiny que ainda não estão nele, sem os já resolvidos."""
    estado = _recuperacao(historico)
    sem_entrega = set(estado["sem_entrega"])
    tentativas, passageiras = estado["tentativas"], estado["passageiras"]
    esgotados = {r for r, n in tentativas.items() if n >= MAX_TENTATIVAS}
    esgotados |= {r for r, n in passageiras.items() if n >= MAX_PASSAGEIRAS}
    entregas = historico.get("entregas", {})

    escolhidos: dict[str, Candidato] = {}
    for rastreio, item in entregas.items():
        if item.get("incompleta"):
            escolhidos[rastreio] = Candidato(
                str(item.get("pedido") or ""), item.get("rastreio") or rastreio, str(item.get("cliente") or "")
            )
    for candidato in entregues_tiny:
        if candidato.rastreio not in entregas:
            escolhidos.setdefault(candidato.rastreio, candidato)

    validos = [
        c
        for c in escolhidos.values()
        if c.rastreio not in sem_entrega and c.rastreio not in esgotados and c.pedido not in ignorados
    ]
    # Fila rotativa: quem já falhou (de qualquer tipo) vai para o fim, então nenhum rastreio trava os de trás
    return sorted(validos, key=lambda c: (tentativas.get(c.rastreio, 0) + passageiras.get(c.rastreio, 0), _ordem(c)))


def executar(
    historico: dict[str, Any],
    caminho_csv: str,
    consultar: Callable[[str], dict | None],
    agora: datetime,
    ignorados: set[str],
    *,
    lote: int = LOTE,
    pausa: float = 0.2,
) -> None:
    """Consulta até `lote` candidatos e registra as entregas achadas. Falha de um rastreio não para os demais."""
    estado = _recuperacao(historico)
    entregues = ler_entregues_tiny(caminho_csv)
    resolvidos = 0
    passageiros_seguidos = 0  # erros passageiros (rede, Correios fora) sem uma consulta que respondeu no meio

    for indice, candidato in enumerate(selecionar_candidatos(historico, entregues, ignorados)[:lote]):
        if indice:
            time.sleep(pausa)
        try:
            bruto = consultar(candidato.rastreio)
        except CorreiosAuthError:
            print("Aviso: recuperação de entregas interrompida (token recusado).")
            break
        except Exception as exc:
            if _erro_passageiro(exc):
                # O problema é da rede ou dos Correios, não do rastreio: não gasta tentativa, mas soma na conta
                # própria (esgota em MAX_PASSAGEIRAS) e o rastreio vai para o fim da fila
                total = estado["passageiras"].get(candidato.rastreio, 0) + 1
                estado["passageiras"][candidato.rastreio] = total
                if total >= MAX_PASSAGEIRAS:
                    resolvidos += 1
                passageiros_seguidos += 1
                if passageiros_seguidos >= FALHAS_SEGUIDAS_PARA_PARAR:
                    print(
                        f"Aviso: recuperação de entregas interrompida "
                        f"({FALHAS_SEGUIDAS_PARA_PARAR} falhas seguidas nos Correios)."
                    )
                    break
                continue
            # Defeito do rastreio (o servidor respondeu com erro): conta tentativa na hora
            passageiros_seguidos = 0
            tentativas = estado["tentativas"].get(candidato.rastreio, 0) + 1
            estado["tentativas"][candidato.rastreio] = tentativas
            if tentativas >= MAX_TENTATIVAS:
                resolvidos += 1
            continue
        passageiros_seguidos = 0  # respondeu (inclusive sem dados): quebra a sequência
        objeto = TrackingService.processar_objeto(candidato.rastreio, bruto)
        if objeto.status_categoria == "entregue" and objeto.data_entrega_dt is not None:
            historico_entregas.registrar_entrega(
                historico, objeto, candidato.pedido, candidato.cliente, agora
            )
        elif candidato.rastreio not in estado["sem_entrega"]:
            estado["sem_entrega"].append(candidato.rastreio)
        estado["tentativas"].pop(candidato.rastreio, None)
        estado["passageiras"].pop(candidato.rastreio, None)
        resolvidos += 1

    estado["feitos"] += resolvidos
    estado["restantes"] = len(selecionar_candidatos(historico, entregues, ignorados))
    if estado["restantes"] == 0:
        estado["feitos"] = 0


def progresso(historico: dict[str, Any]) -> tuple[int, int] | None:
    """(feitos, total) enquanto houver o que recuperar; None quando terminou ou não há a chave `recuperacao`."""
    estado = historico.get("recuperacao")
    if not historico_entregas._recuperacao_valida(estado) or estado["restantes"] <= 0:
        return None
    return estado["feitos"], estado["feitos"] + estado["restantes"]
