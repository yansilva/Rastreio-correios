"""Segura a CSP `script-src 'self'`: nenhuma página gerada pode ter script inline, handler on...= ou javascript:."""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402
import demo_data  # noqa: E402

SCRIPT_SEM_SRC = re.compile(r"<script\b(?![^>]*\bsrc\s*=)[^>]*>", re.IGNORECASE)
HANDLER_INLINE = re.compile(r"""\son[a-z]+\s*=""", re.IGNORECASE)
JAVASCRIPT_URL = re.compile(r"javascript:", re.IGNORECASE)
ATRIBUTO_STYLE = re.compile(r"""\sstyle\s*=""", re.IGNORECASE)
TAG_STYLE = re.compile(r"<style\b", re.IGNORECASE)


class TestPaginasSemScriptInline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as pasta, contextlib.redirect_stdout(io.StringIO()):
            demo_data.gerar_dados_demonstracao(pasta)
            cls.paginas = {
                nome: open(os.path.join(pasta, nome), encoding="utf-8").read()
                for nome in ("relatorio_rastreio.html", "pedidos_atrasados.html", "entregues_semana.html",
                             "opcoes_frete.html")
            }

    def test_as_quatro_paginas_foram_geradas_com_conteudo(self):
        self.assertEqual(len(self.paginas), 4)
        for nome, html in self.paginas.items():
            with self.subTest(pagina=nome):
                self.assertIn("<script src=", html)

    def test_nenhuma_pagina_tem_script_sem_src(self):
        for nome, html in self.paginas.items():
            with self.subTest(pagina=nome):
                self.assertEqual(SCRIPT_SEM_SRC.findall(html), [])

    def test_nenhuma_pagina_tem_atributo_on_evento(self):
        for nome, html in self.paginas.items():
            with self.subTest(pagina=nome):
                self.assertEqual(HANDLER_INLINE.findall(html), [])

    def test_nenhuma_pagina_tem_style_inline(self):
        for nome, html in self.paginas.items():
            with self.subTest(pagina=nome):
                self.assertEqual(ATRIBUTO_STYLE.findall(html), [])
                self.assertEqual(TAG_STYLE.findall(html), [])

    def test_nenhuma_pagina_tem_url_javascript(self):
        for nome, html in self.paginas.items():
            with self.subTest(pagina=nome):
                self.assertEqual(JAVASCRIPT_URL.findall(html), [])

    def test_sprite_e_titulo_do_terminal_sem_style_inline(self):
        painel = self.paginas["relatorio_rastreio.html"]
        self.assertIn('class="sprite-icones" width="0" height="0" aria-hidden="true" focusable="false"', painel)
        self.assertNotIn('style="display:none"', painel)
        self.assertIn('<span class="console-titulo">Terminal de Atualização (Ao Vivo)</span>', painel)
        self.assertNotIn("margin-left: 10px", painel)

    def test_atrasados_usa_a_versao_dos_assets_e_o_botao_curto(self):
        atrasados = self.paginas["pedidos_atrasados.html"]
        versoes = set(re.findall(r"\?v=(\d+)", atrasados))
        self.assertEqual(len(versoes), 1)
        self.assertEqual(versoes.pop(), str(consulta_correios._versao_assets()))
        self.assertIn(">Copiar rastreio</button>", atrasados)
        self.assertRegex(atrasados, r'aria-label="Copiar rastreio [A-Z0-9]+"')

    def test_o_detector_pega_o_que_deveria(self):
        self.assertTrue(SCRIPT_SEM_SRC.findall("<script>x()</script>"))
        self.assertFalse(SCRIPT_SEM_SRC.findall('<script src="a.js"></script>'))
        self.assertTrue(HANDLER_INLINE.findall('<button onclick="x()">'))
        self.assertTrue(JAVASCRIPT_URL.findall('<a href="javascript:x()">'))
        self.assertTrue(ATRIBUTO_STYLE.findall('<span style="color:red">'))
        self.assertTrue(TAG_STYLE.findall("<style>a{}</style>"))


if __name__ == "__main__":
    unittest.main()
