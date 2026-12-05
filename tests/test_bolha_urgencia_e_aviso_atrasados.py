"""25ª crítica: data-urgencia na bolha da aba Atrasados (4 páginas) e aviso repetido na linha de Atrasados."""
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime
from unittest.mock import mock_open, patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402
from correios.navegacao import (  # noqa: E402
    CONTAGEM_ARQUIVO,
    ler_contagem_atrasados,
    ler_urgencia_atrasados,
    nav_html,
    nivel_urgencia,
    salvar_contagem_atrasados,
)
from correios.pagina_entregues import montar_html_entregues  # noqa: E402
from frete.config import FreteConfig  # noqa: E402
from frete.report import FreteReportGenerator  # noqa: E402

AGORA = datetime(2026, 12, 4, 12, 0, 0)


def _bolha(html: str) -> str:
    return re.search(r'<span class="atrasados-count"[^>]*>\d+</span>', html).group(0)


def _item(dias=5, aviso="", evento="Objeto em trânsito"):
    return {
        "pedido": "43475", "cliente": "Ana", "rastreio": "AB123456789BR", "situacao_tiny": "Enviado",
        "data_postagem": "01/12/2026", "dias_transito": dias, "ultimo_evento": evento,
        "ultimo_local": "São Paulo", "status": "em_transito", "aviso": aviso,
    }


class TestNivelDeUrgencia(unittest.TestCase):
    def test_escala(self):
        self.assertEqual(nivel_urgencia(0), "")
        self.assertEqual(nivel_urgencia(3), "baixa")
        self.assertEqual(nivel_urgencia(4), "baixa")
        self.assertEqual(nivel_urgencia(5), "media")
        self.assertEqual(nivel_urgencia(6), "media")
        self.assertEqual(nivel_urgencia(7), "alta")


class TestBolhaNasPaginas(unittest.TestCase):
    def test_nav_com_nivel_leva_data_urgencia(self):
        self.assertIn('<span class="atrasados-count" data-urgencia="media">3</span>', nav_html("painel", 3, "media"))

    def test_nav_sem_nivel_ou_com_nivel_invalido_sai_sem_atributo(self):
        for urgencia in ("", "roxa"):
            with self.subTest(urgencia=urgencia):
                self.assertEqual(_bolha(nav_html("painel", 3, urgencia)), '<span class="atrasados-count">3</span>')

    def test_painel_atrasados_e_entregues_levam_o_mesmo_nivel(self):
        painel = nav_html("painel", 2, "alta")
        atrasados = consulta_correios.montar_pagina_atrasados([_item(dias=8), _item(dias=4)], AGORA)
        entregues = montar_html_entregues({"entregas": {}}, AGORA, dados_em=AGORA, atrasados=2, urgencia="alta")
        for html in (painel, atrasados, entregues):
            self.assertIn('data-urgencia="alta"', _bolha(html))

    def test_pagina_atrasados_calcula_o_nivel_pelo_mais_grave(self):
        html = consulta_correios.montar_pagina_atrasados([_item(dias=3), _item(dias=5)], AGORA)
        self.assertIn('data-urgencia="media"', _bolha(html))
        html = consulta_correios.montar_pagina_atrasados([_item(dias=3), _item(dias=4)], AGORA)
        self.assertIn('data-urgencia="baixa"', _bolha(html))

    def test_frete_leva_o_nivel(self):
        gerador = FreteReportGenerator(config=FreteConfig(cep_origem="05617010"))
        with patch("builtins.open", mock_open()) as arquivo, patch("os.replace"):
            gerador.gerar_html([], atrasados=4, urgencia="baixa")
            html = "".join(c.args[0] for c in arquivo().write.call_args_list if c.args)
        self.assertIn('data-urgencia="baixa"', _bolha(html))


class TestContagemComNivel(unittest.TestCase):
    def test_grava_e_le_a_contagem_com_o_nivel(self):
        with tempfile.TemporaryDirectory() as pasta:
            salvar_contagem_atrasados(pasta, 6, "baixa")
            with open(os.path.join(pasta, CONTAGEM_ARQUIVO), encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"atrasados": 6, "urgencia": "baixa"})
            self.assertEqual(ler_contagem_atrasados(pasta), 6)
            self.assertEqual(ler_urgencia_atrasados(pasta), "baixa")

    def test_arquivo_antigo_so_com_atrasados_le_sem_nivel(self):
        with tempfile.TemporaryDirectory() as pasta:
            with open(os.path.join(pasta, CONTAGEM_ARQUIVO), "w", encoding="utf-8") as f:
                json.dump({"atrasados": 4}, f)
            self.assertEqual(ler_contagem_atrasados(pasta), 4)
            self.assertEqual(ler_urgencia_atrasados(pasta), "")
            nav = nav_html("frete", ler_contagem_atrasados(pasta), ler_urgencia_atrasados(pasta))
            self.assertEqual(_bolha(nav), '<span class="atrasados-count">4</span>')

    def test_nivel_invalido_ou_arquivo_ausente_ou_quebrado(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertEqual(ler_urgencia_atrasados(pasta), "")
            caminho = os.path.join(pasta, CONTAGEM_ARQUIVO)
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump({"atrasados": 2, "urgencia": "vermelha"}, f)
            self.assertEqual(ler_urgencia_atrasados(pasta), "")
            with open(caminho, "w", encoding="utf-8") as f:
                f.write("{quebrado")
            self.assertEqual(ler_urgencia_atrasados(pasta), "")

    def test_sem_nivel_grava_so_a_contagem(self):
        with tempfile.TemporaryDirectory() as pasta:
            salvar_contagem_atrasados(pasta, 0)
            with open(os.path.join(pasta, CONTAGEM_ARQUIVO), encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"atrasados": 0})


class TestAvisoRepetidoEmAtrasados(unittest.TestCase):
    @staticmethod
    def _celula_evento(item):
        linha = consulta_correios._linha_de_atrasado(item, tem_cliente=True, tem_status=True)
        return linha, re.search(r'<td data-label="Último Evento".*?</td>', linha, re.S).group(0)

    def test_aviso_igual_ao_ultimo_evento_vira_so_o_selo_curto(self):
        texto = "Tentativa de entrega não efetuada"
        linha, celula = self._celula_evento(_item(aviso=texto, evento=texto))
        self.assertEqual(celula.count(f">{texto}<"), 1)  # o texto visível aparece uma vez só
        self.assertNotIn("order-aviso-texto", celula)
        self.assertIn(f'<span class="badge badge-purple badge-aviso" title="{texto}">Aviso</span>', celula)
        self.assertIn('data-aviso="1"', linha)

    def test_aviso_diferente_do_evento_mantem_o_texto(self):
        linha, celula = self._celula_evento(_item(aviso="Entrega pode levar mais tempo", evento="Objeto em trânsito"))
        self.assertIn('<span class="order-aviso-texto">Entrega pode levar mais tempo</span>', celula)
        self.assertNotIn("badge-aviso", celula)
        self.assertIn('data-aviso="1"', linha)

    def test_sem_aviso_nada_muda(self):
        linha, celula = self._celula_evento(_item())
        self.assertNotIn("badge-aviso", celula)
        self.assertNotIn("order-aviso-texto", celula)
        self.assertNotIn("data-aviso", linha)

    def test_titulo_do_selo_e_escapado(self):
        texto = 'Evento "<b>"'
        _, celula = self._celula_evento(_item(aviso=texto, evento=texto))
        self.assertIn("&lt;b&gt;", celula)
        self.assertNotIn("<b>", celula)


if __name__ == "__main__":
    unittest.main()
