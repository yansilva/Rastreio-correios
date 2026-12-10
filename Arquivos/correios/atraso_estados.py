"""Estatística de entregas fora do prazo por estado, a partir do histórico (sem rede e sem I/O).

Uma entrega está "fora do prazo" quando chegou em um dia depois do dia previsto pelos Correios.
"""
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from fractions import Fraction
from typing import Any

from .historico_entregas import _data, _uma_casa, uf_da_entrega

JANELA_DIAS = 90
MINIMO_ENTREGAS = 5
PERCENTUAL_MINIMO = 20
MINIMO_ATRASADAS = 3


@dataclass(frozen=True)
class EstadoAtraso:
    uf: str
    entregas: int
    atrasadas: int
    percentual: int  # inteiro, metade para cima: 3 de 7 = 43
    media_dias_alem: float | None  # só das atrasadas, uma casa; None sem atrasadas
    recorrente: bool


@dataclass(frozen=True)
class ResumoEstados:
    avaliados: list[EstadoAtraso]  # estados com >= MINIMO_ENTREGAS
    poucas: list[tuple[str, int]]  # (uf, entregas) dos demais: mais entregas primeiro, depois UF
    fora_da_conta: int  # na janela, mas sem dt_prevista, chegada_em ou UF
    desde: date | None  # dia de referência mais antigo entre as entregas contadas


def dias_alem_do_prazo(item: dict[str, Any]) -> int | None:
    """Dias entre o dia previsto e o dia da chegada (negativo: antes do prazo). None se faltar uma das datas."""
    chegada = _data(item.get("chegada_em"))
    prevista = _data(item.get("dt_prevista"))
    if chegada is None or prevista is None:
        return None
    return (chegada.date() - prevista.date()).days


def _dia_de_referencia(item: dict[str, Any]) -> date | None:
    quando = _data(item.get("chegada_em")) or _data(item.get("entregue_em"))
    return quando.date() if quando else None


def _percentual(atrasadas: int, entregas: int) -> int:
    """Percentual inteiro, metade para cima, sem ponto flutuante."""
    return (atrasadas * 200 + entregas) // (entregas * 2)


def resumo_por_estado(entregas: Iterable[dict[str, Any]], agora: datetime) -> ResumoEstados:
    """Entregas dos últimos 90 dias agrupadas por UF, com os estados de atraso recorrente à frente."""
    inicio = agora.date() - timedelta(days=JANELA_DIAS)
    por_uf: dict[str, list[int]] = defaultdict(list)
    fora_da_conta = 0
    desde: date | None = None
    for item in entregas:
        dia = _dia_de_referencia(item)
        if dia is None or dia < inicio:
            continue
        uf = uf_da_entrega(item)
        alem = dias_alem_do_prazo(item)
        if not uf or alem is None:
            fora_da_conta += 1
            continue
        por_uf[uf].append(alem)
        desde = dia if desde is None else min(desde, dia)

    avaliados: list[EstadoAtraso] = []
    poucas: list[tuple[str, int]] = []
    for uf, atrasos in por_uf.items():
        total = len(atrasos)
        if total < MINIMO_ENTREGAS:
            poucas.append((uf, total))
            continue
        fora = [dias for dias in atrasos if dias > 0]
        avaliados.append(
            EstadoAtraso(
                uf=uf,
                entregas=total,
                atrasadas=len(fora),
                percentual=_percentual(len(fora), total),
                media_dias_alem=_uma_casa(sum(fora) / len(fora)) if fora else None,
                recorrente=len(fora) >= MINIMO_ATRASADAS and len(fora) * 100 >= PERCENTUAL_MINIMO * total,
            )
        )
    avaliados.sort(key=lambda e: (not e.recorrente, -Fraction(e.atrasadas, e.entregas), e.uf))
    poucas.sort(key=lambda par: (-par[1], par[0]))
    return ResumoEstados(avaliados, poucas, fora_da_conta, desde)
