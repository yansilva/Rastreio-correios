"""Demonstração: dados fictícios passam pelo mesmo `processar` do painel real, sem tocar nos dados reais."""
import io
import os
import re
import sys
import tempfile
import unittest
from datetime import datetime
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

    def test_atrasado_no_nivel_alto_e_atrasado_com_aviso(self):
        self.assertIn("atrasado", re.search(r'data-status="([^"]*)"', self.cartoes["41738"]).group(1).split())
        linhas = re.findall(r"<tr[^>]*>.*?</tr>", self.atrasados, re.S)
        linha_alto = next(linha for linha in linhas if "41738" in linha)
        self.assertIn("6 dias · Alto", linha_alto)
        linha_aviso = next(linha for linha in linhas if "41741" in linha)
        self.assertIn('data-aviso="1"', linha_aviso)
        self.assertIn("atrasado", re.search(r'data-status="([^"]*)"', self.cartoes["41741"]).group(1).split())
        self.assertIn("com_aviso", re.search(r'data-status="([^"]*)"', self.cartoes["41741"]).group(1).split())
        # O nível mais grave da demo (8 dias) vai na bolha da aba e no chip
        self.assertIn('data-urgencia="alta"', self.html)

    def test_tem_pedido_sem_postagem(self):
        self.assertIn("Sem postagem", self.cartoes["41699"])

    def test_retirada_tem_o_endereco_completo_com_cep(self):
        cartao = self.cartoes["41728"]
        self.assertIn('<span class="order-retirada-nome">Agência dos Correios</span>', cartao)
        self.assertIn("Rua das Acacias, 100, Loja 2", cartao)
        self.assertIn('<span class="order-retirada-cep">CEP <code>01000-000</code></span>', cartao)
        self.assertIn("btn-copy-endereco", cartao)

    def test_entregues_tem_a_semana_anterior(self):
        entregues = Path(self.caminhos["entregues"]).read_text(encoding="utf-8")
        self.assertIn("Helena Duarte", entregues)
        self.assertNotIn("Nenhuma entrega na semana anterior", entregues)

    def test_pagina_de_frete_e_alert_de_verdade_com_prazo_longo(self):
        frete = Path(self.caminhos["frete"]).read_text(encoding="utf-8")
        self.assertIn("Pedido #41774", frete)
        self.assertIn('<script src="alert_frete.js?v=', frete)
        alerta = Path(self.caminhos["alert"]).read_text(encoding="utf-8")
        self.assertIn('const pedidosComPrazo = ["41774"];', alerta)
        self.assertIn("marcarComoVisto", alerta)
        self.assertIn('data-urgencia="alta"', frete)

    def test_frete_da_demo_tem_os_casos_da_30a_critica(self):
        frete = Path(self.caminhos["frete"]).read_text(encoding="utf-8")
        self.assertIn("SEDEX 12 não atende nenhum pedido deste lote", frete)  # nota única
        self.assertIn("Melhor opção", frete)
        self.assertIn("Mais barato", frete)
        self.assertIn("Mais rápido", frete)
        self.assertIn("Indisponível</span>", frete)  # exceção do pedido 41774 (SEDEX 10)
        self.assertIn('<h2 class="frete-titulo">4 pedidos em aberto</h2>', frete)

    def test_demo_mostra_estados_com_atraso(self):
        html = Path(self.caminhos["entregues"]).read_text(encoding="utf-8")
        secao = html[html.index('<section class="estados-atraso"'):]
        self.assertIn('<strong>BA</strong> <span class="selo-recorrente">Recorrente</span>', secao)
        # MG está na tabela, mas sem negrito: só os recorrentes ganham o destaque
        self.assertIn('data-label="Estado">MG</td>', secao)
        self.assertIn("Poucas entregas para avaliar: PE (2)", secao)

    def test_numeros_dos_estados_da_demo(self):
        from correios import atraso_estados, historico_entregas

        # A pasta de dados da demo é temporária e some depois; gero a mesma coisa aqui para ler o histórico final
        with tempfile.TemporaryDirectory() as dados_dir, tempfile.TemporaryDirectory() as saida:
            demo_data._gravar_dados_ficticios(dados_dir, datetime.now())
            with patch("sys.stdout", new_callable=io.StringIO):
                demo_data.consulta_correios.processar(usar_cache=True, pasta_dados=dados_dir, pasta_saida=saida)
            dados = historico_entregas.carregar(os.path.join(dados_dir, historico_entregas.ARQUIVO))
        self.assertEqual(dados["versao"], 2)
        resumo = atraso_estados.resumo_por_estado(dados["entregas"].values(), datetime.now())
        por_uf = {e.uf: e for e in resumo.avaliados}
        self.assertEqual((por_uf["BA"].entregas, por_uf["BA"].atrasadas, por_uf["BA"].percentual, por_uf["BA"].recorrente),
                         (6, 3, 50, True))
        self.assertEqual((por_uf["MG"].entregas, por_uf["MG"].atrasadas, por_uf["MG"].percentual, por_uf["MG"].recorrente),
                         (6, 1, 17, False))
        self.assertEqual(dict(resumo.poucas)["PE"], 2)
        self.assertEqual(resumo.fora_da_conta, 0)

    def test_todas_as_paginas_levam_data_demo_no_body(self):
        for chave in ("relatorio", "atrasados", "entregues", "frete"):
            with self.subTest(pagina=chave):
                html = Path(self.caminhos[chave]).read_text(encoding="utf-8")
                # Sem o ">" final: o Atrasados também leva class="pagina-atrasados" no body
                self.assertEqual(html.count('<body data-demo="1"'), 1)
                self.assertEqual(len(re.findall(r"<body[\s>]", html)), 1)

    def test_nao_deixa_arquivo_temporario_na_saida(self):
        self.assertEqual([n for n in os.listdir(self._pasta.name) if n.endswith(".tmp")], [])


class TestDemonstracaoNaoTocaNosDadosReais(unittest.TestCase):
    def test_os_quatro_arquivos_reais_ficam_intactos(self):
        antes = {nome: _estado(nome) for nome in ARQUIVOS_REAIS}
        with tempfile.TemporaryDirectory() as pasta:
            _gerar(pasta)
        self.assertEqual({nome: _estado(nome) for nome in ARQUIVOS_REAIS}, antes)

    def test_paginas_e_alert_reais_da_raiz_ficam_intactos(self):
        reais = ("opcoes_frete.html", "alert_frete.js", "relatorio_rastreio.html", "pedidos_atrasados.html",
                 "entregues_semana.html")

        def estado(nome):
            caminho = Path(_raiz, nome)
            return (caminho.stat().st_mtime_ns, caminho.stat().st_size) if caminho.exists() else None

        antes = {nome: estado(nome) for nome in reais}
        with tempfile.TemporaryDirectory() as pasta:
            _gerar(pasta)
        self.assertEqual({nome: estado(nome) for nome in reais}, antes)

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
