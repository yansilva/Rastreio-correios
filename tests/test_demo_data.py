"""Demonstração: dados fictícios passam pelo mesmo `processar` do painel real, sem tocar nos dados reais."""
import io
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import demo_data  # noqa: E402

ARQUIVOS_REAIS = ("rastreios_cache.json", "entregas_historico.json", "atrasados_contagem.json", "rastreios_tiny.csv")

# Pedido da demo → marca esperada em data-status
CASOS = {
    "41732": "atrasado",
    "41728": "aguardando_retirada",
    "41733": "saiu_para_entrega",
    "41755": "entregue",
    "41695": "nao_enviado",
    "41719": "devolvido",
    "41745": "com_aviso",
}


def _gerar(pasta):
    with patch("sys.stdout", new_callable=io.StringIO):
        return demo_data.gerar_dados_demonstracao(pasta)


def _cartoes(html):
    cartoes = {}
    for bloco in re.split(r'(?=<div class="order-card)', html)[1:]:
        cartoes[re.search(r'data-pedido="([^"]+)"', bloco).group(1)] = bloco
    return cartoes


def _estado(arquivo):
    caminho = Path(_raiz, "Arquivos", arquivo)
    if not caminho.exists():
        return None
    estatistica = caminho.stat()
    return estatistica.st_mtime_ns, estatistica.st_size


class TestDemonstracaoGeraOsCasos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._pasta = tempfile.TemporaryDirectory()
        cls.caminhos = _gerar(cls._pasta.name)
        cls.html = Path(cls.caminhos["relatorio"]).read_text(encoding="utf-8")
        cls.atrasados = Path(cls.caminhos["atrasados"]).read_text(encoding="utf-8")
        cls.cartoes = _cartoes(cls.html)

    @classmethod
    def tearDownClass(cls):
        cls._pasta.cleanup()

    def test_cobre_os_sete_casos_do_painel(self):
        for pedido, marca in CASOS.items():
            with self.subTest(pedido=pedido, marca=marca):
                self.assertIn(pedido, self.cartoes)
                self.assertIn(marca, re.search(r'data-status="([^"]*)"', self.cartoes[pedido]).group(1).split())

    def test_tem_a_pilula_com_aviso_e_a_faixa_do_painel_real(self):
        self.assertIn('data-filter="com_aviso"', self.html)
        self.assertIn('data-filter="saiu_para_entrega"', self.html)
        self.assertIn('class="order-aviso"', self.cartoes["41745"])

    def test_pagina_de_atrasados_lista_o_atrasado(self):
        self.assertIn("41732", self.atrasados)

    def test_paginas_se_identificam_como_demonstracao(self):
        self.assertIn("Modo Demonstração", self.html)
        self.assertIn("Modo Demonstração", self.atrasados)
        entregues = Path(self.caminhos["relatorio"]).with_name("entregues_semana.html").read_text(encoding="utf-8")
        self.assertIn("Modo Demonstração", entregues)
        # O restante do cabeçalho continua o do painel real
        self.assertIn('id="dadosEm"', self.html)

    def test_gera_o_alert_frete_para_a_pagina_carregar(self):
        self.assertTrue(Path(self.caminhos["alert"]).is_file())

    def test_nao_deixa_arquivo_temporario_na_saida(self):
        self.assertEqual([n for n in os.listdir(self._pasta.name) if n.endswith(".tmp")], [])


class TestDemonstracaoNaoTocaNosDadosReais(unittest.TestCase):
    def test_os_quatro_arquivos_reais_ficam_intactos(self):
        antes = {nome: _estado(nome) for nome in ARQUIVOS_REAIS}
        with tempfile.TemporaryDirectory() as pasta:
            _gerar(pasta)
        self.assertEqual({nome: _estado(nome) for nome in ARQUIVOS_REAIS}, antes)

    def test_nao_grava_nenhum_dado_na_pasta_de_saida_alem_das_paginas(self):
        with tempfile.TemporaryDirectory() as pasta:
            _gerar(pasta)
            self.assertFalse(Path(pasta, "Arquivos").exists())


class TestDemonstracaoSemPastaNaRaiz(unittest.TestCase):
    def test_recusa_a_raiz_quando_existe_qualquer_dado_real(self):
        for arquivo in ("rastreios_cache.json", "rastreios_tiny.csv", "entregas_historico.json"):
            with self.subTest(arquivo=arquivo), tempfile.TemporaryDirectory() as raiz:
                Path(raiz, "Arquivos").mkdir()
                Path(raiz, "Arquivos", arquivo).write_text("{}", encoding="utf-8")
                with patch.object(demo_data, "BASE_DIR", Path(raiz)), self.assertRaises(RuntimeError) as erro:
                    demo_data.gerar_dados_demonstracao()
                self.assertIn("pasta", str(erro.exception).lower())
                self.assertFalse(Path(raiz, "relatorio_rastreio.html").exists())

    def test_grava_na_raiz_quando_nao_ha_dado_real(self):
        with tempfile.TemporaryDirectory() as raiz:
            Path(raiz, "Arquivos").mkdir()
            with patch.object(demo_data, "BASE_DIR", Path(raiz)), patch("sys.stdout", new_callable=io.StringIO):
                caminhos = demo_data.gerar_dados_demonstracao()
            self.assertTrue(Path(caminhos["relatorio"]).is_file())
            self.assertEqual(Path(caminhos["relatorio"]).parent, Path(raiz))


if __name__ == "__main__":
    unittest.main()
