"""executar_rastreio.main: orquestra Tiny, Correios e Frete; qualquer etapa que falha devolve False."""
import io
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_raiz, "Arquivos"))

import executar_rastreio  # noqa: E402


class TestExecutarRastreio(unittest.TestCase):
    def setUp(self):
        self.tiny = MagicMock()
        self.tiny.processar.return_value = True
        self.correios = MagicMock()
        self.correios.processar.return_value = True
        self.frete = MagicMock()
        for alvo in (
            patch.object(executar_rastreio, "tiny_rastreio", self.tiny),
            patch.object(executar_rastreio, "consulta_correios", self.correios),
            patch.object(executar_rastreio.importlib, "reload"),
            patch.object(executar_rastreio.os.path, "exists", return_value=True),
            patch.dict(sys.modules, {"consulta_frete": self.frete}),
            patch("sys.stdout", new_callable=io.StringIO),
        ):
            alvo.start()
            self.addCleanup(alvo.stop)

    def test_tiny_devolve_false_aborta_sem_chamar_os_correios(self):
        self.tiny.processar.return_value = False
        self.assertIs(executar_rastreio.main(), False)
        self.correios.processar.assert_not_called()
        self.frete.processar.assert_not_called()

    def test_tiny_com_erro_inesperado_devolve_false(self):
        self.tiny.processar.side_effect = RuntimeError("rede caiu")
        self.assertIs(executar_rastreio.main(), False)
        self.correios.processar.assert_not_called()

    def test_csv_ausente_devolve_false(self):
        with patch.object(executar_rastreio.os.path, "exists", return_value=False):
            self.assertIs(executar_rastreio.main(), False)
        self.correios.processar.assert_not_called()

    def test_correios_devolve_false_nao_consulta_o_frete(self):
        self.correios.processar.return_value = False
        self.assertIs(executar_rastreio.main(), False)
        self.frete.processar.assert_not_called()

    def test_correios_com_erro_inesperado_devolve_false(self):
        self.correios.processar.side_effect = ValueError("quebrou")
        self.assertIs(executar_rastreio.main(), False)
        self.frete.processar.assert_not_called()

    def test_caminho_feliz_devolve_true_e_consulta_o_frete(self):
        self.assertIs(executar_rastreio.main(), True)
        self.tiny.processar.assert_called_once_with()
        self.correios.processar.assert_called_once_with()
        self.frete.processar.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
