"""26ª crítica, fase 2: estado vazio padrão nas páginas e 'Aviso' na célula Status de Atrasados."""
import os
import re
import sys
import unittest
from datetime import datetime

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402
from correios.cards import estado_vazio_html  # noqa: E402
from correios.pagina_entregues import montar_html_entregues  # noqa: E402

AGORA = datetime(2026, 11, 12, 10, 0)


class TestEstadoVazioHtml(unittest.TestCase):
    def test_estrutura_padrao_sem_acao(self):
        html = estado_vazio_html("Título", "Texto")
        self.assertEqual(
            html,
            '<div class="empty-state"><span class="empty-icon"><svg class="icon icon-inbox" aria-hidden="true" '
            'focusable="false"><use href="#i-inbox"></use></svg></span><h2 class="empty-titulo">Título</h2>'
            '<p class="empty-texto">Texto</p></div>',
        )
        self.assertNotIn("empty-acoes", html)
        self.assertNotIn("role=", html)
        self.assertNotIn("emoji", html)

    def test_noticia_boa_usa_check_e_classe_ok(self):
        html = estado_vazio_html("Ok", "Tudo certo", ok=True)
        self.assertIn('class="empty-state empty-state-ok"', html)
        self.assertIn("icon-check-circle", html)
        self.assertNotIn("icon-inbox", html)

    def test_acao_so_entra_com_destino_e_rotulo(self):
        html = estado_vazio_html("T", "x", acao_href="relatorio_rastreio.html", acao_rotulo="Ver o painel")
        self.assertIn('<div class="empty-acoes"><a class="btn-limpar" href="relatorio_rastreio.html">Ver o painel</a></div>', html)
        self.assertNotIn("empty-acoes", estado_vazio_html("T", "x", acao_href="a.html"))
        self.assertNotIn("empty-acoes", estado_vazio_html("T", "x", acao_rotulo="Ir"))

    def test_tudo_escapado(self):
        html = estado_vazio_html("<b>T</b>", 'a "<i>"', acao_href='x"><script>', acao_rotulo="<u>")
        self.assertNotIn("<b>", html)
        self.assertNotIn("<i>", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("<u>", html)


class TestEstadoVazioNasPaginas(unittest.TestCase):
    def test_painel_sem_pedidos(self):
        self.assertIn('<h2 class="empty-titulo">Nenhum pedido em acompanhamento</h2>', consulta_correios.LISTA_VAZIA_HTML)
        self.assertIn("icon-inbox", consulta_correios.LISTA_VAZIA_HTML)
        self.assertNotIn("empty-acoes", consulta_correios.LISTA_VAZIA_HTML)
        self.assertNotIn("emoji", consulta_correios.LISTA_VAZIA_HTML)

    def test_atrasados_vazio_e_boa_noticia_com_acao_para_o_painel(self):
        html = consulta_correios.montar_pagina_atrasados([], AGORA)
        self.assertIn('<div class="empty-state empty-state-ok">', html)
        self.assertIn('<h2 class="empty-titulo">Nada atrasado</h2>', html)
        self.assertIn('<p class="empty-texto">Nenhum pedido está há mais de 3 dias em trânsito.</p>', html)
        self.assertIn('<a class="btn-limpar" href="relatorio_rastreio.html">Ver o painel</a>', html)
        self.assertNotIn("emoji", html)
        self.assertNotIn("btn-link", html)

    def test_entregues_vazio_segue_a_semana_e_nao_tem_acao(self):
        html = montar_html_entregues({"entregas": {}, "acompanhados": {}}, AGORA, dados_em=AGORA)
        self.assertEqual(html.count('<h2 class="empty-titulo">Nenhuma entrega nesta semana</h2>'), 1)
        self.assertEqual(html.count('<h2 class="empty-titulo">Nenhuma entrega na semana anterior</h2>'), 1)
        self.assertEqual(html.count("Entregas aparecem aqui quando os Correios confirmam a entrega."), 2)
        self.assertNotIn("empty-acoes", html)
        self.assertNotIn('class="emoji"', html)


class TestAvisoNoStatusDeAtrasados(unittest.TestCase):
    @staticmethod
    def _item(aviso="", evento="Objeto em trânsito"):
        return {
            "pedido": "43475", "cliente": "Ana", "rastreio": "AB123456789BR", "situacao_tiny": "Enviado",
            "data_postagem": "01/12/2026", "dias_transito": 5, "ultimo_evento": evento,
            "ultimo_local": "São Paulo", "status": "aguardando_retirada", "aviso": aviso,
            "retirada_local": {"bairro": "CENTRO", "cidade": "CAMPINAS", "uf": "SP", "tipo": "Agência"},
        }

    def _celula_status(self, **kw):
        linha = consulta_correios._linha_de_atrasado(self._item(**kw), tem_cliente=True, tem_status=True)
        return re.search(r'<td data-label="Status">.*?</td>', linha, re.S).group(0)

    def test_aviso_vem_depois_do_selo_e_da_retirada_curta(self):
        celula = self._celula_status(aviso="Entrega pode levar mais tempo")
        self.assertLess(celula.index("badge-yellow"), celula.index("retirada-curta"))
        self.assertLess(celula.index("retirada-curta"), celula.index("badge-aviso-status"))
        self.assertIn(
            '<span class="badge badge-purple badge-aviso badge-aviso-status" '
            'title="Aviso dos Correios: Entrega pode levar mais tempo">Aviso</span>'
            '<span class="sr-only status-aviso-sr"> Aviso dos Correios: Entrega pode levar mais tempo</span>',
            celula,
        )

    def test_aviso_igual_ao_ultimo_evento_tambem_aparece_no_status(self):
        texto = "Tentativa de entrega não efetuada"
        self.assertIn("badge-aviso-status", self._celula_status(aviso=texto, evento=texto))

    def test_sem_aviso_nao_ha_selo_no_status(self):
        celula = self._celula_status()
        self.assertNotIn("badge-aviso", celula)
        self.assertNotIn("status-aviso-sr", celula)

    def test_texto_do_aviso_e_escapado(self):
        celula = self._celula_status(aviso='<b>"x"</b>')
        self.assertNotIn("<b>", celula)
        self.assertIn("&lt;b&gt;&quot;x&quot;&lt;/b&gt;", celula)


if __name__ == "__main__":
    unittest.main()
