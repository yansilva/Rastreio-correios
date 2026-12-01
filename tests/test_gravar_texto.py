"""gravar_texto: grava a página de uma vez (.tmp + os.replace), sem deixar o temporário."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Arquivos"))

from correios.cache import gravar_texto  # noqa: E402


class TestGravarTexto(unittest.TestCase):
    def test_grava_substitui_e_nao_deixa_temporario(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "pagina.html")
            Path(caminho).write_text("velho", encoding="utf-8")
            gravar_texto(caminho, "novo — acentuação")
            self.assertEqual(Path(caminho).read_text(encoding="utf-8"), "novo — acentuação")
            self.assertEqual(os.listdir(pasta), ["pagina.html"])

    def test_falha_definitiva_preserva_a_pagina_anterior_e_nao_deixa_temporario(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "pagina.html")
            Path(caminho).write_text("velho", encoding="utf-8")
            with patch("correios.cache.os.replace", side_effect=OSError("disco")), self.assertRaises(OSError):
                gravar_texto(caminho, "novo")
            self.assertEqual(Path(caminho).read_text(encoding="utf-8"), "velho")
            self.assertEqual(os.listdir(pasta), ["pagina.html"])

    def test_arquivo_preso_no_windows_repete_a_troca_e_consegue(self):
        # WinError 5: a página está aberta em leitura (servidor, antivírus, indexador) por um instante
        real = os.replace
        chamadas = []

        def preso_uma_vez(origem, destino):
            chamadas.append(1)
            if len(chamadas) == 1:
                raise PermissionError(13, "Acesso negado")
            real(origem, destino)

        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "pagina.html")
            Path(caminho).write_text("velho", encoding="utf-8")
            with patch("correios.cache.os.replace", side_effect=preso_uma_vez), patch("correios.cache.time.sleep") as espera:
                gravar_texto(caminho, "novo")
            self.assertEqual(Path(caminho).read_text(encoding="utf-8"), "novo")
            self.assertEqual(os.listdir(pasta), ["pagina.html"])
        self.assertEqual(len(chamadas), 2)
        espera.assert_called_once_with(0.1)

    def test_arquivo_preso_para_sempre_desiste_em_5_tentativas_sem_deixar_temporario(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "pagina.html")
            Path(caminho).write_text("velho", encoding="utf-8")
            with (
                patch("correios.cache.os.replace", side_effect=PermissionError(13, "Acesso negado")) as troca,
                patch("correios.cache.time.sleep"),
                self.assertRaises(PermissionError),
            ):
                gravar_texto(caminho, "novo")
            self.assertEqual(troca.call_count, 5)
            self.assertEqual(Path(caminho).read_text(encoding="utf-8"), "velho")
            self.assertEqual(os.listdir(pasta), ["pagina.html"])


if __name__ == "__main__":
    unittest.main()
