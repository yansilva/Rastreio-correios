"""Endereço da agência de retirada: caixa de título, cartão e linha de Atrasados."""
import os
import re
import sys
import unittest

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402
from correios.cards import montar_card_pedido  # noqa: E402
from correios.retirada import caixa_de_titulo, endereco_inteiro  # noqa: E402

LOCAL = {
    "tipo": "Agência dos Correios", "logradouro": "AVENIDA FRANCISCO GLICERIO", "numero": "889",
    "complemento": "QUADRA 4", "bairro": "CENTRO", "cidade": "CAMPINAS", "uf": "SP", "cep": "13012970",
}


def _cartao(local, tokens="em_transito aguardando_retirada"):
    return montar_card_pedido(
        tokens=tokens, selo="Aguardando retirada", classe_selo="badge-yellow", situacao_tiny="Enviado",
        eventos_html=["<div class='event'></div>"], numero_txt="43530", numero="43530", rastreio="AB123BR",
        retirada_local=local,
    )


class TestCaixaDeTitulo(unittest.TestCase):
    def test_primeira_letra_maiuscula_e_palavras_menores_em_minuscula(self):
        self.assertEqual(caixa_de_titulo("RUA DOS BANDEIRANTES"), "Rua dos Bandeirantes")
        self.assertEqual(caixa_de_titulo("PRAÇA DA SE"), "Praça da Se")
        self.assertEqual(caixa_de_titulo("VILA DAS FLORES E JARDINS"), "Vila das Flores e Jardins")
        self.assertEqual(caixa_de_titulo("AVENIDA DO ESTADO"), "Avenida do Estado")

    def test_palavra_menor_na_primeira_posicao_fica_maiuscula(self):
        self.assertEqual(caixa_de_titulo("DE LOURDES"), "De Lourdes")

    def test_numeral_romano_digito_barra_e_sigla_ficam_como_vieram(self):
        self.assertEqual(caixa_de_titulo("RUA XV DE NOVEMBRO"), "Rua XV de Novembro")
        self.assertEqual(caixa_de_titulo("S/N"), "S/N")
        self.assertEqual(caixa_de_titulo("QD 4 BL C"), "QD 4 BL C")
        self.assertEqual(caixa_de_titulo("CASA 1A"), "Casa 1A")
        self.assertEqual(caixa_de_titulo("CAMPINAS/SP"), "CAMPINAS/SP")

    def test_nao_inventa_acento(self):
        self.assertEqual(caixa_de_titulo("GLICERIO"), "Glicerio")
        self.assertEqual(caixa_de_titulo("JOSE BONIFACIO"), "Jose Bonifacio")

    def test_com_acento_e_hifen(self):
        self.assertEqual(caixa_de_titulo("SÃO JOÃO D-OESTE"), "São João D-Oeste")

    def test_texto_ja_em_caixa_mista_nao_e_alterado(self):
        self.assertEqual(caixa_de_titulo("Agência dos Correios"), "Agência dos Correios")

    def test_vazio(self):
        self.assertEqual(caixa_de_titulo(""), "")

    def test_nao_altera_o_dado_guardado(self):
        local = dict(LOCAL)
        endereco_inteiro(local)
        _cartao(local)
        self.assertEqual(local, LOCAL)


class TestCartaoComEndereco(unittest.TestCase):
    def test_endereco_completo_segue_o_contrato(self):
        html = _cartao(LOCAL)
        self.assertIn('<p class="order-retirada">', html)
        self.assertIn('<span class="order-retirada-rotulo">Retirar em</span>', html)
        self.assertIn('<span class="order-retirada-nome">Agência dos Correios</span>', html)
        self.assertIn(
            '<span class="order-retirada-logradouro">Avenida Francisco Glicerio, 889, Quadra 4</span>', html
        )
        self.assertIn('<span class="order-retirada-bairro">Centro</span>', html)
        self.assertIn('<span class="order-retirada-cidade">Campinas/SP</span>', html)
        self.assertIn('<span class="order-retirada-cep">CEP <code>13012-970</code></span>', html)
        self.assertIn(
            'class="btn-copy btn-copy-endereco" data-copy-rotulo="Endereço" '
            'data-copy="Agência dos Correios, Avenida Francisco Glicerio, 889, Quadra 4, Centro, Campinas/SP, '
            'CEP 13012-970" aria-label="Copiar endereço da agência">Copiar endereço</button>',
            html,
        )
        self.assertEqual(html.count('class="sep"'), 4)
        self.assertNotIn("style=", html)

    def test_fica_depois_do_header_e_antes_do_aviso(self):
        html = montar_card_pedido(
            tokens="em_transito aguardando_retirada", selo="Aguardando retirada", classe_selo="badge-yellow",
            situacao_tiny="Enviado", eventos_html=["<div></div>"], numero_txt="1", aviso="Aviso qualquer",
            retirada_local=LOCAL,
        )
        self.assertLess(html.index("order-header"), html.index("order-retirada"))
        self.assertLess(html.index("order-retirada"), html.index("order-aviso"))

    def test_sem_complemento_nao_deixa_virgula_sobrando(self):
        html = _cartao({**LOCAL, "complemento": ""})
        self.assertIn('<span class="order-retirada-logradouro">Avenida Francisco Glicerio, 889</span>', html)

    def test_campo_vazio_nao_gera_span_nem_separador(self):
        html = _cartao({**LOCAL, "bairro": ""})
        self.assertNotIn("order-retirada-bairro", html)
        self.assertEqual(html.count('class="sep"'), 3)

    def test_sem_endereco_nada_aparece(self):
        for local in ({}, None, {"tipo": "Agência dos Correios"}):
            with self.subTest(local=local):
                html = _cartao(local)
                self.assertNotIn("order-retirada", html)
                self.assertNotIn("btn-copy-endereco", html)

    def test_so_aparece_com_status_aguardando_retirada(self):
        self.assertNotIn("order-retirada", _cartao(LOCAL, tokens="em_transito"))

    def test_cep_fora_do_formato_sai_como_veio(self):
        self.assertIn("CEP <code>1301</code>", _cartao({**LOCAL, "cep": "1301"}))

    def test_endereco_e_escapado(self):
        html = _cartao({**LOCAL, "logradouro": "RUA <SCRIPT>ALERT(1)</SCRIPT>", "bairro": 'CENTRO" onload="x'})
        self.assertNotIn("<script>", html.lower())
        self.assertNotIn("<SCRIPT>", html)
        self.assertIn("&lt;", html)
        self.assertIn("&quot;", html)
        self.assertNotRegex(html, r'data-copy="[^"]*"[^>]*onload=')


class TestLinhaDeAtrasadosComRetirada(unittest.TestCase):
    @staticmethod
    def _item(status="aguardando_retirada", local=LOCAL):
        return {
            "pedido": "43530", "cliente": "Ana", "rastreio": "AB123456789BR", "situacao_tiny": "Enviado",
            "data_postagem": "01/12/2026", "dias_transito": 5, "ultimo_evento": "Aguardando retirada",
            "ultimo_local": "CAMPINAS/SP", "status": status, "aviso": "", "retirada_local": local,
        }

    def _linha(self, **kw):
        return consulta_correios._linha_de_atrasado(self._item(**kw), tem_cliente=True, tem_status=True)

    def test_status_leva_a_forma_curta_depois_do_selo(self):
        linha = self._linha()
        celula = re.search(r'<td data-label="Status">.*?</td>', linha, re.S).group(0)
        self.assertLess(celula.index("badge-yellow"), celula.index("retirada-curta"))
        self.assertIn("Retirar em Centro, Campinas/SP", celula)
        self.assertIn(
            'title="Agência dos Correios, Avenida Francisco Glicerio, 889, Quadra 4, Centro, Campinas/SP, '
            'CEP 13012-970"',
            celula,
        )
        self.assertIn('<span class="sr-only">: Agência dos Correios, Avenida', celula)

    def test_acoes_tem_copiar_rastreio_e_depois_copiar_endereco(self):
        celula = re.search(r'<td data-label="Ações">.*?</td>', self._linha(), re.S).group(0)
        self.assertLess(celula.index("Copiar rastreio</button>"), celula.index("btn-copy-endereco"))
        self.assertIn('aria-label="Copiar endereço da agência"', celula)

    def test_pedido_que_nao_esta_em_retirada_nao_mostra_endereco(self):
        linha = self._linha(status="em_transito")
        self.assertNotIn("retirada-curta", linha)
        self.assertNotIn("btn-copy-endereco", linha)

    def test_retirada_sem_endereco_nao_mostra_nada(self):
        linha = self._linha(local={})
        self.assertNotIn("retirada-curta", linha)
        self.assertNotIn("btn-copy-endereco", linha)

    def test_so_com_a_cidade_nao_repete_a_cidade_para_o_leitor_de_tela(self):
        linha = self._linha(local={"cidade": "SAO PAULO", "uf": "SP"})
        self.assertIn('<span class="retirada-curta">Retirar em Sao Paulo/SP</span>', linha)
        celula = re.search(r'<td data-label="Status">.*?</td>', linha, re.S).group(0)
        self.assertEqual(celula.count("Sao Paulo/SP"), 1)
        self.assertNotIn("sr-only", celula)
        self.assertNotIn("title=", celula)

    def test_endereco_com_sinal_menor_e_escapado(self):
        linha = self._linha(local={**LOCAL, "bairro": "<B>CENTRO</B>"})
        self.assertNotIn("<B>", linha)
        self.assertIn("&lt;B&gt;", linha)


if __name__ == "__main__":
    unittest.main()
