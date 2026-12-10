"""CSV só com o cabeçalho (nenhum pedido passou no filtro): o painel é regravado com zero cartões."""
import io
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_raiz, "Arquivos"))

import consulta_correios  # noqa: E402
from correios.cache import salvar_cache  # noqa: E402
from correios.tracking import TrackingService  # noqa: E402

CABECALHO = "Número do Pedido no Tiny,Situação,Código de Rastreio\n"


class TestCsvSoComCabecalho(unittest.TestCase):
    def test_processar_regrava_o_painel_sem_cartoes_e_devolve_true(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivos = os.path.join(pasta, "Arquivos")
            os.makedirs(arquivos)
            Path(arquivos, "rastreios_tiny.csv").write_text(CABECALHO, encoding="utf-8")
            salvar_cache(os.path.join(arquivos, "rastreios_cache.json"), {}, datetime.now())
            painel = Path(pasta, "relatorio_rastreio.html")
            atrasados = Path(pasta, "pedidos_atrasados.html")
            painel.write_text('<div class="order-card" data-pedido="999">PAINEL VELHO</div>', encoding="utf-8")
            atrasados.write_text("ATRASADOS VELHO", encoding="utf-8")
            with (
                patch.object(consulta_correios, "__file__", os.path.join(arquivos, "consulta_correios.py")),
                patch.object(TrackingService, "deve_ocultar_card", return_value=False),
                patch("sys.stdout", new_callable=io.StringIO),
            ):
                resultado = consulta_correios.processar(usar_cache=True)
            html_painel = painel.read_text(encoding="utf-8")
            html_atrasados = atrasados.read_text(encoding="utf-8")
            contagem = Path(arquivos, "atrasados_contagem.json").read_text(encoding="utf-8")

        self.assertIs(resultado, True)
        self.assertNotIn("PAINEL VELHO", html_painel)
        self.assertNotIn('class="order-card', html_painel)
        self.assertIn("Status de Entregas", html_painel)
        # Lista vazia tem frase própria (o #noResults do JS só aparece com filtro) e não é um cartão
        self.assertIn("Nenhum pedido em acompanhamento", html_painel)
        self.assertIn("Os pedidos enviados do Tiny já foram entregues ou ainda não têm rastreio.", html_painel)
        self.assertRegex(html_painel, r'(?s)<main class="orders-list".*?class="empty-state">.*?i-inbox')
        self.assertNotIn("emoji", html_painel)
        self.assertNotIn("empty-acoes", html_painel)
        self.assertNotIn("ATRASADOS VELHO", html_atrasados)
        self.assertIn("Nada atrasado", html_atrasados)
        self.assertIn('"atrasados": 0', contagem)


if __name__ == "__main__":
    unittest.main()
