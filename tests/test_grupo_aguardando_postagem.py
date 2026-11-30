"""Marca data-grupo nos cartões que entram no grupo "aguardando postagem" (brief-agrupar-nao-enviados)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "Arquivos"))

from correios.cards import montar_card_pedido, status_tokens  # noqa: E402
from correios.icons import ICON_SPRITE, ICONES  # noqa: E402

ATRIBUTO = 'data-grupo="aguardando-postagem"'


def _card(categoria="nao_enviado", **extra):
    args = dict(
        numero_txt="1",
        numero="1",
        tokens=status_tokens(categoria),
        selo="Não enviado",
        classe_selo="badge-neutral",
        situacao_tiny="Pronto para envio",
        eventos_html=["<div class='event'>x</div>"],
    )
    args.update(extra)
    return montar_card_pedido(**args)


class TestGrupoAguardandoPostagem(unittest.TestCase):
    def test_nao_enviado_comum_entra_no_grupo(self):
        self.assertIn(ATRIBUTO, _card())

    def test_nao_enviado_com_tiny_enviado_e_etiqueta_recente_entra(self):
        self.assertIn(ATRIBUTO, _card(situacao_tiny="Enviado"))

    def test_sem_postagem_nao_entra(self):
        card = _card(
            chave_descricao="sem_postagem",
            selo="Sem postagem · 5 dias",
            classe_selo="badge-yellow",
            divergencia="Tiny diz 'Enviado', mas os Correios só têm a etiqueta há 5 dias",
        )
        self.assertNotIn("data-grupo", card)

    def test_com_aviso_nao_entra(self):
        self.assertNotIn("data-grupo", _card(aviso="Pode levar mais tempo"))

    def test_com_divergencia_nao_entra(self):
        self.assertNotIn("data-grupo", _card(divergencia="Tiny diz 'Entregue', mas ..."))

    def test_outras_categorias_nao_entram(self):
        casos = {
            "em_transito": {},
            "entregue": {},
            "devolvido": {},
            "retirada": {"tokens": status_tokens("em_transito", retirada=True)},
            "saiu": {"tokens": status_tokens("em_transito", saiu=True)},
            "atrasado": {"tokens": status_tokens("em_transito", atrasado=True)},
        }
        for nome, extra in casos.items():
            with self.subTest(caso=nome):
                categoria = nome if nome in ("em_transito", "entregue", "devolvido") else "em_transito"
                self.assertNotIn("data-grupo", _card(categoria, **extra))

    def test_data_status_continua_igual(self):
        self.assertIn('data-status="nao_enviado"', _card())


class TestIconeChevron(unittest.TestCase):
    def test_chevron_down_no_sprite(self):
        self.assertEqual(ICONES["chevron-down"], '<path d="M6 9l6 6 6-6"/>')
        self.assertIn('id="i-chevron-down"', ICON_SPRITE)


if __name__ == "__main__":
    unittest.main()
