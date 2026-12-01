"""A página de Frete escapa os dados que vêm do Tiny (nome, cidade, situação, número do pedido)."""
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_raiz, "Arquivos"))

from frete import FreteConfig, FreteReportGenerator  # noqa: E402

NOME = "<b>Ana</b> & <script>x</script>"
CIDADE = "<i>Rio</i>"
SITUACAO = "<u>Aberto</u>"
NUMERO = 'A1"><script>y</script>'


def _pedido(numero="1001", situacao="Aberto", nome="Teste", cidade="São Paulo/SP", cep="01001000"):
    return {
        "numero": numero,
        "situacao": situacao,
        "nome_cliente": nome,
        "valor": 150.0,
        "cep_destino": cep,
        "destino_label": cidade,
        "servicos": {
            "03220": {"disponivel": True, "preco": 29.9, "preco_fmt": "R$ 29,90", "prazo": 5, "msg_prazo": None, "erro": None},
        },
    }


def _gerar(pedidos):
    """Gera a página numa pasta temporária; o alert_frete.js real nunca é tocado."""
    with tempfile.TemporaryDirectory() as pasta:
        caminho = os.path.join(pasta, "opcoes_frete.html")
        config = FreteConfig(cep_origem="05617010")
        config.relatorio_html = caminho
        with patch.object(FreteReportGenerator, "_gerar_alert_js"):
            FreteReportGenerator(config=config).gerar_html(pedidos)
        return Path(caminho).read_text(encoding="utf-8")


class TestPaginaDeFreteEscapa(unittest.TestCase):
    def test_nome_e_cidade_sao_escapados(self):
        html = _gerar([_pedido(nome=NOME, cidade=CIDADE), _pedido("1002", situacao=SITUACAO)])
        self.assertIn("&lt;b&gt;Ana&lt;/b&gt; &amp; &lt;script&gt;x&lt;/script&gt;", html)
        self.assertIn("&lt;i&gt;Rio&lt;/i&gt;", html)
        self.assertNotIn("<script>x", html)
        self.assertNotIn("<b>Ana", html)
        self.assertNotIn("<i>Rio", html)

    def test_situacao_diferente_do_lote_e_escapada(self):
        html = _gerar([_pedido("1001"), _pedido("1003"), _pedido("1002", situacao=SITUACAO)])
        self.assertIn("&lt;u&gt;Aberto&lt;/u&gt;", html)
        self.assertNotIn("<u>Aberto", html)

    def test_numero_do_pedido_e_escapado_no_atributo_e_no_texto(self):
        html = _gerar([_pedido(numero=NUMERO)])
        self.assertNotIn("<script>y", html)
        self.assertIn('data-pedido="A1&quot;&gt;&lt;script&gt;y&lt;/script&gt;"', html)
        self.assertIn("Pedido #A1&quot;&gt;&lt;script&gt;y&lt;/script&gt;", html)

    def test_cep_fora_do_padrao_e_escapado(self):
        html = _gerar([_pedido(cep="<s>1</s>")])
        self.assertNotIn("<s>1", html)
        self.assertIn("&lt;s&gt;1&lt;/s&gt;", html)

    def test_dados_comuns_continuam_legiveis(self):
        html = _gerar([_pedido(nome="José d'Ávila", cidade="São Paulo/SP")])
        self.assertIn("São Paulo/SP", html)
        self.assertIn("José d&#x27;Ávila", html)


class TestAlertFreteJs(unittest.TestCase):
    def _js(self, pedidos):
        with tempfile.TemporaryDirectory() as pasta:
            FreteReportGenerator(config=FreteConfig())._gerar_alert_js(pasta, pedidos)
            return Path(pasta, "alert_frete.js").read_text(encoding="utf-8")

    def test_lista_vai_como_json_valido(self):
        pedidos = ["1001", 'x"; alert(1); //']
        js = self._js(pedidos)
        achado = re.search(r"const pedidosComPrazo = (.*);\n", js)
        self.assertIsNotNone(achado)
        self.assertEqual(json.loads(achado.group(1)), pedidos)

    def test_lista_vazia(self):
        self.assertIn("const pedidosComPrazo = [];", self._js([]))


if __name__ == "__main__":
    unittest.main()
