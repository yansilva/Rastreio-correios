"""consulta_frete.processar: quais pedidos entram na página de Frete e quais ficam ocultos, sem alerta."""
import io
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_raiz, "Arquivos"))

import consulta_frete  # noqa: E402


def _opcao(codigo="03220"):
    return SimpleNamespace(
        codigo=codigo, nome="SEDEX", disponivel=True, prazo_dias=2, preco_formatado="R$ 29,90",
        to_dict=lambda: {"disponivel": True, "preco": 29.9, "preco_fmt": "R$ 29,90", "prazo": 2},
    )


def _pedido(numero):
    return {"id": f"id{numero}", "numero": numero, "situacao": "Aberto", "nome_cliente": "Ana", "valor": 100}


class _Base(unittest.TestCase):
    """Tudo simulado: nenhuma API é chamada e nenhuma página real é gravada."""

    def _processar(self, pedidos, enderecos):
        """`enderecos`: id do pedido -> (cep, destino, metodo_envio), como obter_cep_destino devolve."""
        self.relatorio = MagicMock()
        self.servico = MagicMock()
        self.servico.consultar_opcoes.return_value = [_opcao()]
        with (
            patch.object(consulta_frete, "CorreiosClient"),
            patch.object(consulta_frete, "FreteClient"),
            patch.object(consulta_frete, "FreteService", return_value=self.servico),
            patch.object(consulta_frete, "FreteReportGenerator", return_value=self.relatorio),
            patch.object(consulta_frete, "buscar_pedidos_abertos", return_value=pedidos),
            patch.object(consulta_frete, "obter_cep_destino", side_effect=lambda pid: enderecos[pid]),
            patch.object(consulta_frete, "ler_contagem_atrasados", return_value=None),
            patch.object(consulta_frete, "ler_urgencia_atrasados", return_value=""),
            patch.object(consulta_frete.time, "sleep"),
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            consulta_frete.processar()
        return self.relatorio.gerar_html.call_args.args[0]


class TestPedidosOcultosNoFrete(_Base):
    def test_formas_de_envio_da_plataforma_ficam_ocultas_e_sem_alerta(self):
        for metodo in (
            "MOTOBOY  ",
            " RETIRADA ",
            "MERCADO ENVIOS  ",
            "SHOPEE XPRESS  ",
            " M ",  # o Tiny marca Mercado Envios com "M" isolado na forma_envio
            "FRETE M PROPRIO",
        ):
            with self.subTest(metodo=metodo):
                enviados = self._processar([_pedido("1")], {"id1": ("01001000", "São Paulo/SP", metodo)})
                self.assertEqual(enviados, [])
                self.servico.consultar_opcoes.assert_not_called()  # sem consulta de frete, logo sem alerta

    def test_pedido_normal_entra_com_os_servicos(self):
        enviados = self._processar([_pedido("2")], {"id2": ("01001000", "São Paulo/SP", "SEDEX  ")})
        self.assertEqual([p["numero"] for p in enviados], ["2"])
        self.assertEqual(enviados[0]["cep_destino"], "01001000")
        self.assertEqual(enviados[0]["destino_label"], "São Paulo/SP")
        self.assertIn("03220", enviados[0]["servicos"])
        self.servico.consultar_opcoes.assert_called_once_with("01001000")

    def test_letra_m_dentro_de_outra_palavra_nao_oculta(self):
        enviados = self._processar([_pedido("3")], {"id3": ("01001000", "São Paulo/SP", "SEDEX MAXI  ")})
        self.assertEqual([p["numero"] for p in enviados], ["3"])

    def test_pedido_sem_cep_e_pulado(self):
        enviados = self._processar([_pedido("4")], {"id4": (None, "", "")})
        self.assertEqual(enviados, [])
        self.servico.consultar_opcoes.assert_not_called()

    def test_cep_curto_tambem_e_pulado(self):
        enviados = self._processar([_pedido("5")], {"id5": ("0100", "São Paulo/SP", "SEDEX  ")})
        self.assertEqual(enviados, [])

    def test_mistura_so_o_normal_entra(self):
        enviados = self._processar(
            [_pedido("10"), _pedido("11"), _pedido("12"), _pedido("13")],
            {
                "id10": ("01001000", "SP/SP", "MOTOBOY  "),
                "id11": ("20040020", "Rio/RJ", "PAC  "),
                "id12": (None, "", ""),
                "id13": ("30130010", "BH/MG", "SHOPEE  "),
            },
        )
        self.assertEqual([p["numero"] for p in enviados], ["11"])


class TestPaginaVaziaEErros(_Base):
    def test_sem_pedidos_gera_a_pagina_vazia(self):
        enviados = self._processar([], {})
        self.assertEqual(enviados, [])
        self.relatorio.gerar_html.assert_called_once()

    def test_erro_do_tiny_mantem_a_pagina_anterior(self):
        relatorio = MagicMock()
        with (
            patch.object(consulta_frete, "CorreiosClient"),
            patch.object(consulta_frete, "FreteClient"),
            patch.object(consulta_frete, "FreteService"),
            patch.object(consulta_frete, "FreteReportGenerator", return_value=relatorio),
            patch.object(consulta_frete, "buscar_pedidos_abertos", side_effect=consulta_frete.ErroTiny("API fora")),
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            consulta_frete.processar()
        relatorio.gerar_html.assert_not_called()


class TestObterCepDestino(unittest.TestCase):
    def _obter(self, pedido, status="OK"):
        cliente = MagicMock()
        cliente.obter_pedido.return_value = {"retorno": {"status": status, "pedido": pedido}}
        with patch.object(consulta_frete, "_cliente_tiny", return_value=cliente), patch("sys.stdout", new_callable=io.StringIO):
            return consulta_frete.obter_cep_destino("1")

    def test_endereco_de_entrega_e_a_forma_de_envio_em_maiusculas(self):
        cep, destino, metodo = self._obter({
            "forma_frete": "Sedex", "forma_envio": "Motoboy", "frete_por": "",
            "endereco_entrega": {"cep": "01.001-000", "cidade": "São Paulo", "uf": "SP"},
        })
        self.assertEqual((cep, destino), ("01001000", "São Paulo/SP"))
        self.assertIn("MOTOBOY", metodo)
        self.assertIn("SEDEX", metodo)

    def test_sem_endereco_de_entrega_usa_o_do_cliente(self):
        cep, destino, _ = self._obter({"cliente": {"cep": "20040-020", "cidade": "Rio", "uf": "RJ"}})
        self.assertEqual((cep, destino), ("20040020", "Rio/RJ"))

    def test_sem_nenhum_cep_ou_com_erro_devolve_vazio(self):
        self.assertEqual(self._obter({}), (None, "", ""))
        self.assertEqual(self._obter({}, status="Erro"), (None, "", ""))

    def test_excecao_na_consulta_devolve_vazio(self):
        cliente = MagicMock()
        cliente.obter_pedido.side_effect = RuntimeError("timeout")
        with patch.object(consulta_frete, "_cliente_tiny", return_value=cliente), patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(consulta_frete.obter_cep_destino("1"), (None, "", ""))


if __name__ == "__main__":
    unittest.main()
