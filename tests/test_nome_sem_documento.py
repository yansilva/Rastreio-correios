"""27ª crítica: o CPF/CNPJ que o Tiny põe antes do nome não aparece; o dado guardado não muda."""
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
from correios.cards import montar_card_pedido  # noqa: E402
from correios.nomes import nome_para_exibir  # noqa: E402
from correios.pagina_entregues import montar_html_entregues  # noqa: E402
from frete.config import FreteConfig  # noqa: E402
from frete.report import FreteReportGenerator  # noqa: E402

AGORA = datetime(2026, 11, 12, 10, 0)


class TestNomeParaExibir(unittest.TestCase):
    def test_formatos_de_documento_no_inicio(self):
        casos = {
            "34.669.925 Erica Ribeiro Ferreira": "Erica Ribeiro Ferreira",  # cortado, como no Tiny
            "123.456.789-09 Erica Ribeiro": "Erica Ribeiro",  # CPF com pontuação
            "12345678909 Erica Ribeiro": "Erica Ribeiro",  # CPF sem pontuação
            "12.345.678/0001-95 Loja Azul": "Loja Azul",  # CNPJ com pontuação
            "12345678000195 Loja Azul": "Loja Azul",  # CNPJ sem pontuação
            "123.456.789-09 - Erica Ribeiro": "Erica Ribeiro",  # hífen com espaços depois
            "12345678909-Erica Ribeiro": "Erica Ribeiro",  # hífen colado
            "  34.669.925   Erica  ": "Erica",
        }
        for entrada, esperado in casos.items():
            with self.subTest(entrada=entrada):
                self.assertEqual(nome_para_exibir(entrada), esperado)

    def test_numero_no_meio_ou_curto_fica(self):
        for nome in ("Loja 2 Irmãos", "Maria 34.669.925 Souza", "2 Irmãos Ltda", "7 Mares", "Erica Ribeiro"):
            with self.subTest(nome=nome):
                self.assertEqual(nome_para_exibir(nome), nome)

    def test_numero_colado_em_letras_nao_e_documento(self):
        self.assertEqual(nome_para_exibir("123456abc Fulano"), "123456abc Fulano")

    def test_nome_que_ficaria_vazio_mostra_o_original(self):
        for nome in ("34.669.925", "123.456.789-09 ", "12345678909 - "):
            with self.subTest(nome=nome):
                self.assertEqual(nome_para_exibir(nome), nome.strip())

    def test_vazio_e_none(self):
        self.assertEqual(nome_para_exibir(""), "")
        self.assertEqual(nome_para_exibir(None), "")


class TestNomeSemDocumentoNasPaginas(unittest.TestCase):
    def test_cartao_mostra_e_guarda_o_nome_limpo_para_a_tabela(self):
        html = montar_card_pedido(
            tokens="em_transito", selo="Em trânsito", classe_selo="badge-blue", situacao_tiny="Enviado", eventos_html=[], numero="1", numero_txt="1", rastreio="AB1BR",
            cliente="34.669.925 Erica Ribeiro Ferreira",
        )
        self.assertIn('<span class="order-client">Erica Ribeiro Ferreira</span>', html)
        self.assertIn('data-cliente="Erica Ribeiro Ferreira"', html)
        # O número só aparece no atributo de busca, nunca como texto visível
        self.assertNotIn("34.669.925", re.sub(r'data-cliente-original="[^"]*"', "", html))

    def test_atributo_original_so_quando_o_nome_mudou_e_escapado(self):
        def cartao(nome):
            return montar_card_pedido(
                tokens="em_transito", selo="Em trânsito", classe_selo="badge-blue", situacao_tiny="Enviado",
                eventos_html=[], numero="1", numero_txt="1", rastreio="AB1BR", cliente=nome,
            )

        self.assertIn('data-cliente-original="34.669.925 Erica Ribeiro"', cartao("34.669.925 Erica Ribeiro"))
        self.assertNotIn("data-cliente-original", cartao("Erica Ribeiro"))
        self.assertNotIn("data-cliente-original", cartao("Loja 2 Irmãos"))
        self.assertIn('data-cliente-original="34.669.925 &lt;b&gt;&quot;x&quot;"', cartao('34.669.925 <b>"x"'))

    def test_cartao_com_loja_2_irmaos_intacto(self):
        html = montar_card_pedido(
            tokens="em_transito", selo="Em trânsito", classe_selo="badge-blue", situacao_tiny="Enviado", eventos_html=[], numero="1", numero_txt="1", rastreio="AB1BR",
            cliente="Loja 2 Irmãos",
        )
        self.assertIn('<span class="order-client">Loja 2 Irmãos</span>', html)

    def test_atrasados(self):
        item = {
            "pedido": "1", "cliente": "34.669.925 Erica Ribeiro", "rastreio": "AB1BR", "situacao_tiny": "Enviado",
            "data_postagem": "01/11/2026", "dias_transito": 5, "ultimo_evento": "x", "ultimo_local": "SP",
            "status": "atrasado", "aviso": "",
        }
        linha = consulta_correios._linha_de_atrasado(item, tem_cliente=True, tem_status=True)
        self.assertIn('<td data-label="Cliente">Erica Ribeiro</td>', linha)
        self.assertEqual(item["cliente"], "34.669.925 Erica Ribeiro")  # o dado não é alterado

    def test_entregues(self):
        dados = {
            "acompanhados": {},
            "entregas": {"AB1BR": {
                "pedido": "1", "cliente": "34.669.925 Erica Ribeiro", "rastreio": "AB1BR", "cidade": "SP",
                "postado_em": "2026-11-09T10:00:00", "entregue_em": "2026-11-10T10:00:00",
                "registrado_em": "2026-11-10T10:00:00",
            }},
        }
        html = montar_html_entregues(dados, AGORA, dados_em=AGORA)
        self.assertIn('title="Erica Ribeiro">Erica Ribeiro</span>', html)
        self.assertNotIn("34.669.925", html)

    def test_frete_texto_visivel_e_busca(self):
        pedido = {
            "numero": "9", "situacao": "Aberto", "nome_cliente": "34.669.925 Erica Ribeiro", "valor": 10.0,
            "cep_destino": "01001000", "destino_label": "São Paulo/SP", "servicos": {},
        }
        gerador = FreteReportGenerator(config=FreteConfig(cep_origem="01000000"))
        import tempfile
        with tempfile.TemporaryDirectory() as pasta:
            gerador.gerar_html([pedido], pasta_saida=pasta)
            html = open(os.path.join(pasta, gerador.config.relatorio_html), encoding="utf-8").read()
        self.assertIn('<span class="pedido-cliente">Erica Ribeiro</span>', html)
        # O número fica só no texto da busca (atributo), nunca visível
        self.assertRegex(html, re.compile(r'data-busca="[^"]*34\.669\.925 Erica Ribeiro'))
        self.assertNotRegex(re.sub(r'data-busca="[^"]*"', "", html), r"34\.669\.925")


if __name__ == "__main__":
    unittest.main()
