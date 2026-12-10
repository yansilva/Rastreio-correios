"""Estatística de entregas fora do prazo por estado (módulo sem rede, a partir do histórico)."""
import os
import sys
import unittest
from datetime import date, datetime, timedelta

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

from correios import atraso_estados  # noqa: E402

AGORA = datetime(2026, 12, 10, 12, 0)


def _e(uf, dia, alem=0, prevista=True):
    chegada = datetime(2026, 12, dia, 10, 0)
    return {"uf": uf, "cidade": f"X/{uf}", "chegada_em": chegada.isoformat(), "entregue_em": chegada.isoformat(),
            "dt_prevista": (chegada - timedelta(days=alem)).replace(hour=23, minute=59, second=59).isoformat() if prevista else None}


def _estado(uf, entregas, atrasadas, alem=2):
    return [_e(uf, 1 + i % 9, alem if i < atrasadas else 0) for i in range(entregas)]


class TestDiasAlemDoPrazo(unittest.TestCase):
    def test_compara_por_dia(self):
        base = {"dt_prevista": "2026-12-16T23:59:59"}
        self.assertEqual(atraso_estados.dias_alem_do_prazo({**base, "chegada_em": "2026-12-16T10:00:00"}), 0)
        self.assertEqual(atraso_estados.dias_alem_do_prazo({**base, "chegada_em": "2026-12-18T08:00:00"}), 2)
        self.assertEqual(atraso_estados.dias_alem_do_prazo({**base, "chegada_em": "2026-12-14T08:00:00"}), -2)
        self.assertIsNone(atraso_estados.dias_alem_do_prazo({"dt_prevista": None, "chegada_em": "2026-12-14T08:00:00"}))
        self.assertIsNone(atraso_estados.dias_alem_do_prazo({"dt_prevista": "x", "chegada_em": "2026-12-14T08:00:00"}))
        self.assertIsNone(atraso_estados.dias_alem_do_prazo({"dt_prevista": "2026-12-16T23:59:59"}))


class TestResumoPorEstado(unittest.TestCase):
    def test_recorrente_exige_5_entregas_20_por_cento_e_3_atrasos(self):
        entregas = (_estado("DF", 7, 3) + _estado("RJ", 5, 1) + _estado("SP", 10, 2)
                    + _estado("MG", 15, 3) + _estado("BA", 16, 3))
        resumo = atraso_estados.resumo_por_estado(entregas, AGORA)
        self.assertEqual([e.uf for e in resumo.avaliados], ["DF", "MG", "RJ", "SP", "BA"])
        self.assertEqual({e.uf for e in resumo.avaliados if e.recorrente}, {"DF", "MG"})
        df = resumo.avaliados[0]
        self.assertEqual((df.entregas, df.atrasadas, df.percentual), (7, 3, 43))

    def test_media_so_das_atrasadas(self):
        entregas = [_e("DF", 1, 1), _e("DF", 2, 2), _e("DF", 3, 4), _e("DF", 4, 0), _e("DF", 5, -2)]
        self.assertEqual(atraso_estados.resumo_por_estado(entregas, AGORA).avaliados[0].media_dias_alem, 2.3)

    def test_sem_atrasadas_media_none(self):
        resumo = atraso_estados.resumo_por_estado([_e("DF", d) for d in range(1, 6)], AGORA)
        self.assertIsNone(resumo.avaliados[0].media_dias_alem)
        self.assertFalse(resumo.avaliados[0].recorrente)

    def test_poucas_entregas_ficam_de_fora_da_avaliacao(self):
        resumo = atraso_estados.resumo_por_estado([_e("PE", 1, 5), _e("BA", 2), _e("BA", 3)], AGORA)
        self.assertEqual(resumo.avaliados, [])
        self.assertEqual(resumo.poucas, [("BA", 2), ("PE", 1)])

    def test_fora_da_conta_e_janela_de_90_dias(self):
        sem_uf = {**_e("", 3), "cidade": "SEM UF"}
        sem_chegada = {**_e("RJ", 4), "chegada_em": None}
        no_limite = {**_e("SP", 1), "chegada_em": "2026-09-11T10:00:00", "entregue_em": "2026-09-11T10:00:00"}
        fora = {**_e("SP", 1), "chegada_em": "2026-09-10T10:00:00", "entregue_em": "2026-09-10T10:00:00"}
        resumo = atraso_estados.resumo_por_estado([_e("SP", 2, prevista=False), sem_uf, sem_chegada, no_limite, fora], AGORA)
        self.assertEqual(resumo.fora_da_conta, 3)
        self.assertEqual(resumo.poucas, [("SP", 1)])
        self.assertEqual(resumo.desde, date(2026, 9, 11))

    def test_sem_entregas(self):
        self.assertEqual(atraso_estados.resumo_por_estado([], AGORA), atraso_estados.ResumoEstados([], [], 0, None))

    def test_chegada_no_proprio_dia_previsto_esta_no_prazo(self):
        entregas = [_e("DF", d, 0) for d in range(1, 6)]
        self.assertEqual(atraso_estados.resumo_por_estado(entregas, AGORA).avaliados[0].atrasadas, 0)


if __name__ == "__main__":
    unittest.main()
