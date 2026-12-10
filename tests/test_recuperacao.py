"""Recuperação em lotes das entregas que o painel não tem (pedidos entregues do Tiny e entradas antigas)."""
import io
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402
import requests  # noqa: E402
from correios import historico_entregas as hist  # noqa: E402
from correios import recuperacao as rec  # noqa: E402
from correios.cache import salvar_cache  # noqa: E402
from correios.exceptions import (  # noqa: E402
    CorreiosAPIError,
    CorreiosAuthError,
    CorreiosConnectionError,
    CorreiosError,
    CorreiosTimeoutError,
)

from tests.test_prazo_correios import rodar_consulta_real  # noqa: E402

AGORA = datetime(2026, 12, 10, 12, 0)


def _bruto_entregue(uf="BA", base=AGORA):
    """Entregue 4 dias antes de `base`, com prazo 6 dias antes (2 dias de atraso) e postagem 9 dias antes."""
    return {"dtPrevista": (base - timedelta(days=6)).replace(hour=23, minute=59, second=59, microsecond=0).isoformat(),
            "tipoPostal": {"categoria": "SEDEX", "sigla": "AE"}, "eventos": [
        {"codigo": "BDE", "tipo": "01", "descricao": "Objeto entregue",
         "dtHrCriado": (base - timedelta(days=4)).replace(microsecond=0).isoformat(),
         "unidade": {"endereco": {"cidade": "SALVADOR", "uf": uf}}},
        {"codigo": "PO", "tipo": "01", "descricao": "Objeto postado",
         "dtHrCriado": (base - timedelta(days=9)).replace(microsecond=0).isoformat()}]}


def _csv(pasta, linhas):
    caminho = os.path.join(pasta, "entregues_tiny.csv")
    Path(caminho).write_text("Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n"
                             + "".join(f"{p},ENTREGUE,{r},Cliente {p}\n" for p, r in linhas), encoding="utf-8")
    return caminho


class TestSelecao(unittest.TestCase):
    def test_ler_csv_ausente_repetido_e_sem_rastreio(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertEqual(rec.ler_entregues_tiny(os.path.join(pasta, "nao.csv")), [])
            caminho = _csv(pasta, [("1", "AE1BR"), ("2", "AE1BR"), ("3", "")])
            self.assertEqual(rec.ler_entregues_tiny(caminho), [rec.Candidato("1", "AE1BR", "Cliente 1")])

    def test_novos_e_incompletos_do_mais_antigo(self):
        historico = hist._estrutura_vazia()
        historico["entregas"]["AE1BR"] = {"pedido": "10", "rastreio": "AE1BR", "entregue_em": "2026-12-01T10:00:00"}
        historico["entregas"]["AE2BR"] = {"pedido": "50", "rastreio": "AE2BR", "cliente": "Ana",
                                          "entregue_em": "2026-12-01T10:00:00", "incompleta": True}
        tiny = [rec.Candidato("10", "AE1BR", ""), rec.Candidato("100", "AE3BR", ""), rec.Candidato("9", "AE4BR", "")]
        escolhidos = rec.selecionar_candidatos(historico, tiny, {"100"})
        self.assertEqual([c.rastreio for c in escolhidos], ["AE4BR", "AE2BR"])
        self.assertEqual(escolhidos[1].cliente, "Ana")

    def test_nao_repete_sem_entrega_nem_esgotados(self):
        historico = hist._estrutura_vazia()
        historico["recuperacao"].update(sem_entrega=["AE5BR"], tentativas={"AE6BR": 3, "AE7BR": 2})
        tiny = [rec.Candidato(str(n), f"AE{n}BR", "") for n in (5, 6, 7)]
        self.assertEqual([c.rastreio for c in rec.selecionar_candidatos(historico, tiny, set())], ["AE7BR"])

    def test_pedido_nao_numerico_vai_no_fim_por_texto(self):
        historico = hist._estrutura_vazia()
        tiny = [rec.Candidato("B-2", "AE1BR", ""), rec.Candidato("30", "AE2BR", ""), rec.Candidato("A-1", "AE3BR", ""),
                rec.Candidato("4", "AE4BR", "")]
        self.assertEqual([c.pedido for c in rec.selecionar_candidatos(historico, tiny, set())], ["4", "30", "A-1", "B-2"])

    def test_progresso_sem_a_chave_recuperacao(self):
        self.assertIsNone(rec.progresso({"entregas": {}}))


class TestExecutar(unittest.TestCase):
    def test_lotes_de_80_e_progresso(self):
        historico, chamadas = hist._estrutura_vazia(), []

        def consultar(r):
            chamadas.append(r)
            return _bruto_entregue()

        with tempfile.TemporaryDirectory() as pasta:
            caminho = _csv(pasta, [(str(n), f"AE{n:09d}BR") for n in range(1, 86)])
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
            self.assertEqual((len(chamadas), rec.progresso(historico)), (80, (80, 85)))
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
        self.assertEqual(len(chamadas), 85)
        self.assertIsNone(rec.progresso(historico))
        self.assertEqual(historico["entregas"]["AE000000001BR"]["uf"], "BA")

    def test_falha_tenta_de_novo_ate_3_vezes(self):
        historico = hist._estrutura_vazia()

        def consultar(r):
            raise CorreiosError("fora do ar")

        with tempfile.TemporaryDirectory() as pasta:
            caminho = _csv(pasta, [("1", "AE1BR")])
            for _ in range(3):
                rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
            self.assertEqual(historico["recuperacao"]["tentativas"]["AE1BR"], 3)
            self.assertEqual(rec.selecionar_candidatos(historico, rec.ler_entregues_tiny(caminho), set()), [])

    def test_queda_geral_nao_queima_tentativas(self):
        erros = {
            "conexao": CorreiosConnectionError("rede"),
            "timeout": CorreiosTimeoutError("lento"),
            "http_503": CorreiosAPIError("x", status_code=503),
            "http_429": CorreiosAPIError("x", status_code=429),
            "requests": requests.ConnectionError("rede"),
        }
        for nome, erro in erros.items():
            with self.subTest(erro=nome):
                historico, chamadas = hist._estrutura_vazia(), []

                def consultar(r, erro=erro, chamadas=chamadas):
                    chamadas.append(r)
                    raise erro

                with tempfile.TemporaryDirectory() as pasta:
                    caminho = _csv(pasta, [(str(n), f"AE{n}BR") for n in range(1, 6)])
                    with patch("sys.stdout", new_callable=io.StringIO) as saida:
                        rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
                    self.assertEqual(len(chamadas), 3)
                    self.assertEqual(historico["recuperacao"]["tentativas"], {})
                    self.assertIn("interrompida (3 falhas seguidas nos Correios)", saida.getvalue())
                    self.assertEqual(rec.progresso(historico), (0, 5))
                    self.assertEqual(historico["recuperacao"]["passageiras"], {"AE1BR": 1, "AE2BR": 1, "AE3BR": 1})
                    # 2ª execução: quem ainda não tinha falhado é consultado antes (fila rotativa)
                    chamadas.clear()
                    with patch("sys.stdout", new_callable=io.StringIO):
                        rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
                        for _ in range(2):
                            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
                    self.assertEqual(chamadas[:3], ["AE4BR", "AE5BR", "AE1BR"])
                    self.assertEqual(historico["recuperacao"]["tentativas"], {})
                    # Nenhum chegou a 10 passageiras: os 5 continuam candidatos
                    self.assertEqual(len(rec.selecionar_candidatos(historico, rec.ler_entregues_tiny(caminho), set())), 5)

    def test_falha_passageira_vai_para_o_fim_da_fila(self):
        historico, chamadas = hist._estrutura_vazia(), []

        def consultar(r):
            chamadas.append(r)
            if r in ("AE1BR", "AE2BR", "AE3BR"):
                raise CorreiosAPIError("x", status_code=500)
            return _bruto_entregue()

        with tempfile.TemporaryDirectory() as pasta, patch("sys.stdout", new_callable=io.StringIO):
            caminho = _csv(pasta, [(str(n), f"AE{n}BR") for n in range(1, 8)])
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
            self.assertEqual(len(chamadas), 3)
            self.assertEqual(historico["recuperacao"]["passageiras"], {"AE1BR": 1, "AE2BR": 1, "AE3BR": 1})
            self.assertEqual(historico["recuperacao"]["tentativas"], {})
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
            self.assertTrue({"AE4BR", "AE5BR", "AE6BR", "AE7BR"} <= set(historico["entregas"]))
            for _ in range(8):
                rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
        self.assertEqual(historico["recuperacao"]["passageiras"], {"AE1BR": 10, "AE2BR": 10, "AE3BR": 10})
        self.assertEqual(historico["recuperacao"]["restantes"], 0)
        self.assertIsNone(rec.progresso(historico))
        self.assertEqual(historico["recuperacao"]["tentativas"], {})

    def test_registro_limpa_as_duas_contas(self):
        historico = hist._estrutura_vazia()
        historico["recuperacao"].update(tentativas={"AE1BR": 2}, passageiras={"AE1BR": 4})
        with tempfile.TemporaryDirectory() as pasta:
            rec.executar(historico, _csv(pasta, [("1", "AE1BR")]), lambda r: _bruto_entregue(), AGORA, set(), pausa=0)
        self.assertEqual((historico["recuperacao"]["tentativas"], historico["recuperacao"]["passageiras"]), ({}, {}))

    def test_defeito_no_comeco_nao_trava_a_fila(self):
        historico = hist._estrutura_vazia()

        def consultar(r):
            if r in ("AE1BR", "AE2BR", "AE3BR"):
                raise CorreiosAPIError("x", status_code=400)
            return _bruto_entregue()

        with tempfile.TemporaryDirectory() as pasta:
            caminho = _csv(pasta, [(str(n), f"AE{n}BR") for n in range(1, 8)])
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
            self.assertEqual(set(historico["entregas"]), {"AE4BR", "AE5BR", "AE6BR", "AE7BR"})
            self.assertEqual(historico["recuperacao"]["tentativas"], {"AE1BR": 1, "AE2BR": 1, "AE3BR": 1})
            for _ in range(2):
                rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
        self.assertEqual(historico["recuperacao"]["restantes"], 0)
        self.assertIsNone(rec.progresso(historico))

    def test_erro_passageiro_isolado_nao_conta(self):
        historico = hist._estrutura_vazia()

        def consultar(r):
            if r == "AE1BR":
                raise CorreiosTimeoutError("lento")
            return _bruto_entregue()

        with tempfile.TemporaryDirectory() as pasta:
            caminho = _csv(pasta, [("1", "AE1BR"), ("2", "AE2BR")])
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
            candidatos = rec.selecionar_candidatos(historico, rec.ler_entregues_tiny(caminho), set())
        self.assertIn("AE2BR", historico["entregas"])
        self.assertEqual(historico["recuperacao"]["tentativas"], {})
        self.assertEqual(historico["recuperacao"]["passageiras"], {"AE1BR": 1})
        self.assertEqual([c.rastreio for c in candidatos], ["AE1BR"])

    def test_classifica_erros(self):
        passageiros = [CorreiosConnectionError("x"), CorreiosTimeoutError("x"), requests.Timeout("x"),
                       CorreiosAPIError("x", status_code=500), CorreiosAPIError("x", status_code=429),
                       CorreiosAPIError("x", status_code=408), CorreiosAPIError("x")]
        defeitos = [CorreiosAPIError("x", status_code=400), CorreiosAPIError("x", status_code=404),
                    CorreiosError("x"), ValueError("x")]
        self.assertTrue(all(rec._erro_passageiro(e) for e in passageiros))
        self.assertFalse(any(rec._erro_passageiro(e) for e in defeitos))

    def test_falhas_isoladas_contam(self):
        historico = hist._estrutura_vazia()

        def consultar(r):
            if r == "AE2BR":
                return _bruto_entregue()
            raise CorreiosError("falhou")

        with tempfile.TemporaryDirectory() as pasta:
            caminho = _csv(pasta, [(str(n), f"AE{n}BR") for n in range(1, 5)])
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
        self.assertEqual(historico["recuperacao"]["tentativas"], {"AE1BR": 1, "AE3BR": 1, "AE4BR": 1})
        self.assertIn("AE2BR", historico["entregas"])

    def test_resposta_vazia_quebra_a_sequencia(self):
        historico = hist._estrutura_vazia()

        chamadas = []

        def consultar(r):
            chamadas.append(r)
            if r == "AE3BR":
                return None
            raise CorreiosConnectionError("rede")

        with tempfile.TemporaryDirectory() as pasta:
            caminho = _csv(pasta, [(str(n), f"AE{n}BR") for n in range(1, 6)])
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
        # passageiro, passageiro, None, passageiro, passageiro: o lote não para e ninguém gasta tentativa
        self.assertEqual(len(chamadas), 5)
        self.assertEqual(historico["recuperacao"]["tentativas"], {})
        self.assertEqual(historico["recuperacao"]["passageiras"], {"AE1BR": 1, "AE2BR": 1, "AE4BR": 1, "AE5BR": 1})
        self.assertEqual(historico["recuperacao"]["sem_entrega"], ["AE3BR"])

    def test_token_recusado_para_sem_derrubar(self):
        historico = hist._estrutura_vazia()

        def consultar(r):
            if r == "AE2BR":
                raise CorreiosAuthError("token")
            return _bruto_entregue()

        with tempfile.TemporaryDirectory() as pasta, patch("sys.stdout", new_callable=io.StringIO) as saida:
            rec.executar(historico, _csv(pasta, [("1", "AE1BR"), ("2", "AE2BR"), ("3", "AE3BR")]), consultar, AGORA, set(), pausa=0)
        self.assertEqual(set(historico["entregas"]), {"AE1BR"})
        self.assertEqual(historico["recuperacao"]["tentativas"], {})
        self.assertIn("token recusado", saida.getvalue())

    def test_sem_entrega_nao_volta(self):
        historico = hist._estrutura_vazia()
        with tempfile.TemporaryDirectory() as pasta:
            rec.executar(historico, _csv(pasta, [("1", "AE1BR")]), lambda r: None, AGORA, set(), pausa=0)
        self.assertEqual((historico["entregas"], historico["recuperacao"]["sem_entrega"]), ({}, ["AE1BR"]))

    def test_sem_csv_completa_as_antigas(self):
        historico = hist._estrutura_vazia()
        historico["entregas"]["AE1BR"] = {"pedido": "1", "rastreio": "AE1BR", "cliente": "Ana",
                                          "entregue_em": "2026-12-06T10:00:00", "incompleta": True}
        rec.executar(historico, "nao_existe.csv", lambda r: _bruto_entregue(), AGORA, set(), pausa=0)
        item = historico["entregas"]["AE1BR"]
        self.assertNotIn("incompleta", item)
        self.assertEqual((item["dt_prevista"], item["cliente"]), ("2026-12-04T23:59:59", "Ana"))

    def test_pausa_entre_as_consultas(self):
        historico = hist._estrutura_vazia()
        with tempfile.TemporaryDirectory() as pasta, patch.object(rec.time, "sleep") as dorme:
            rec.executar(historico, _csv(pasta, [("1", "AE1BR"), ("2", "AE2BR"), ("3", "AE3BR")]),
                         lambda r: _bruto_entregue(), AGORA, set())
        self.assertEqual([c.args for c in dorme.call_args_list], [(0.2,), (0.2,)])


class TestNaConsulta(unittest.TestCase):
    def test_consulta_real_recupera(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "rastreios_tiny.csv").write_text("Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n", encoding="utf-8")
            _csv(pasta, [("7", "AE7BR")])
            self.assertTrue(rodar_consulta_real(pasta, {"AE7BR": _bruto_entregue(base=datetime.now())}))
            self.assertIn("AE7BR", hist.carregar(os.path.join(pasta, hist.ARQUIVO))["entregas"])

    def test_regerar_nao_recupera(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "rastreios_tiny.csv").write_text("Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n", encoding="utf-8")
            _csv(pasta, [("7", "AE7BR")])
            salvar_cache(os.path.join(pasta, "rastreios_cache.json"), {}, datetime.now())
            with (patch.object(consulta_correios, "consultar_objeto", side_effect=AssertionError("chamou a API")),
                  patch("sys.stdout", new_callable=io.StringIO)):
                self.assertIsNot(consulta_correios.processar(usar_cache=True, pasta_dados=pasta, pasta_saida=pasta), False)

    def test_falha_na_recuperacao_nao_derruba_a_consulta(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "rastreios_tiny.csv").write_text("Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n", encoding="utf-8")
            with patch.object(rec, "executar", side_effect=RuntimeError("quebrou")):
                self.assertTrue(rodar_consulta_real(pasta, {}))


if __name__ == "__main__":
    unittest.main()
