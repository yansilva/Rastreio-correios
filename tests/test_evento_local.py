"""Local do evento no histórico: o país sozinho ("BR") não vira local em negrito."""
import os
import sys
import unittest

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_arquivos = os.path.join(_raiz, "Arquivos")
for _caminho in (_raiz, _arquivos):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402


def _evento(endereco):
    return {
        "dtHrCriado": "2026-11-23T10:00:00",
        "descricao": "Etiqueta emitida",
        "unidade": {"tipo": "INTERFACE DO SISTEMA", "endereco": endereco},
    }


class TestLocalDoEvento(unittest.TestCase):
    def test_local_so_com_pais_e_omitido(self):
        html = consulta_correios.formatar_evento_html(_evento({"uf": "BR"}))
        self.assertIn('<div class="event-desc">Etiqueta emitida</div>', html)
        self.assertNotIn("<strong>", html)
        self.assertNotIn("BR", html)

    def test_local_com_cidade_continua_em_negrito(self):
        html = consulta_correios.formatar_evento_html(_evento({"cidade": "Palmas", "uf": "TO"}))
        self.assertIn("<strong>Palmas/TO</strong>", html)

    def test_evento_sem_endereco_nao_mostra_local(self):
        html = consulta_correios.formatar_evento_html({"dtHrCriado": "2026-11-23T10:00:00", "descricao": "Objeto postado"})
        self.assertNotIn("<strong>", html)
        self.assertIn('<div class="event-desc">Objeto postado</div>', html)


if __name__ == "__main__":
    unittest.main()
