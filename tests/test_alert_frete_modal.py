"""alert_frete.js: o aviso só conta como visto ao ser fechado; foco volta a quem o tinha; plural certo."""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

from frete.config import FreteConfig  # noqa: E402
from frete.report import FreteReportGenerator  # noqa: E402


def _js(pedidos):
    with tempfile.TemporaryDirectory() as pasta:
        FreteReportGenerator(config=FreteConfig())._gerar_alert_js(pasta, pedidos)
        return Path(pasta, "alert_frete.js").read_text(encoding="utf-8")


def _corpo_da_funcao(js: str, nome: str) -> str:
    """Corpo de `function nome(...) { ... }` (as funções do modal não têm chaves aninhadas além de ifs)."""
    inicio = js.index(f"function {nome}(")
    abre = js.index("{", inicio)
    nivel = 0
    for i in range(abre, len(js)):
        if js[i] == "{":
            nivel += 1
        elif js[i] == "}":
            nivel -= 1
            if nivel == 0:
                return js[abre : i + 1]
    raise AssertionError(f"função {nome} sem fechamento")


class TestGravaSoAoFechar(unittest.TestCase):
    def setUp(self):
        self.js = _js(["43774"])

    def test_chave_so_e_gravada_dentro_de_marcarComoVisto(self):
        self.assertEqual(self.js.count("localStorage.setItem"), 1)
        self.assertIn("localStorage.setItem(cacheKey", _corpo_da_funcao(self.js, "marcarComoVisto"))

    def test_fechar_marca_como_visto_e_esc_passa_por_fechar(self):
        self.assertIn("marcarComoVisto();", _corpo_da_funcao(self.js, "fechar"))
        # Esc e o botão Fechar chamam fechar()
        self.assertRegex(_corpo_da_funcao(self.js, "aoTeclar"), r"Escape[\s\S]*fechar\(\)")
        self.assertIn("btnFechar.addEventListener('click', fechar)", self.js)

    def test_ver_opcoes_marca_como_visto_antes_de_navegar(self):
        trecho = self.js[self.js.index("btnIr.addEventListener('click'") :][:200]
        self.assertLess(trecho.index("marcarComoVisto()"), trecho.index("window.location.href"))

    def test_aparecer_nao_grava_nada(self):
        # Nada de gravação no fluxo principal, fora das duas funções que representam "operador agiu"
        fora = self.js.replace(_corpo_da_funcao(self.js, "marcarComoVisto"), "")
        self.assertNotIn("localStorage.setItem", fora)
        # Só fechar() e o clique em "Ver opções" chamam a gravação
        self.assertEqual(self.js.count("marcarComoVisto();"), 2)

    def test_chave_continua_a_mesma_do_aviso_anterior(self):
        self.assertIn('const cacheKey = "alerta_prazo_v2_"', self.js)


class TestFocoAoFechar(unittest.TestCase):
    def test_sem_elemento_anterior_o_foco_vai_para_o_h1(self):
        fechar = _corpo_da_funcao(_js(["1"]), "fechar")
        self.assertIn("elementoAnterior", fechar)
        self.assertIn("document.querySelector('h1')", fechar)
        self.assertIn("alvo === document.body", fechar)
        self.assertIn("setAttribute('tabindex', '-1')", fechar)
        self.assertIn("alvo.focus()", fechar)


class TestPlural(unittest.TestCase):
    def test_mensagem_no_singular_e_no_plural(self):
        js = _js(["43774"])
        achado = re.search(r"const mensagem = (.*?);\n", js, re.S)
        self.assertIsNotNone(achado)
        self.assertIn('"O pedido " + pedidosComPrazo[0] + " tem prazo de entrega acima de 3 dias úteis."', js)
        self.assertIn('"Os pedidos " + pedidosComPrazo.join(", ") + " têm prazo de entrega acima de 3 dias úteis."', js)
        self.assertIn("pedidosComPrazo.length === 1", js)
        self.assertNotIn("possuem", js)


if __name__ == "__main__":
    unittest.main()
