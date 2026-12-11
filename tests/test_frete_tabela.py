"""Frete, 30ª crítica: tabela no PC, aviso único de serviço, selos, molde das outras páginas e erro nos filtros de valor."""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_raiz, "Arquivos"))

from frete import FreteConfig, FreteReportGenerator  # noqa: E402

SEDEX, SEDEX10, SEDEX12 = "03220", "03158", "03140"


def ok(preco, prazo, **extra):
    return {"disponivel": True, "preco": preco, "preco_fmt": f"R$ {preco:.2f}".replace(".", ","),
            "prazo": prazo, "msg_prazo": None, "erro": None, **extra}


def nao(motivo=None):
    return {"disponivel": False, "preco": None, "preco_fmt": None, "prazo": None, "msg_prazo": None,
            "erro": None, "motivo": motivo}


def pedido(numero="1001", servicos=None, nome="Ana Souza", cidade="Rio de Janeiro/RJ", cep="22240110", valor=150.0):
    return {"numero": numero, "situacao": "Aberto", "nome_cliente": nome, "valor": valor, "cep_destino": cep,
            "destino_label": cidade, "servicos": servicos or {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: nao()}}


def gerar(pedidos):
    with tempfile.TemporaryDirectory() as pasta:
        caminho = os.path.join(pasta, "opcoes_frete.html")
        config = FreteConfig(cep_origem="05617010")
        config.relatorio_html = caminho
        with patch.object(FreteReportGenerator, "_gerar_alert_js"):
            FreteReportGenerator(config=config).gerar_html(pedidos)
        return Path(caminho).read_text(encoding="utf-8")


def tabela(html):
    inicio = html.index('<table class="orders-table frete-tabela"')
    return html[inicio:html.index("</table>", inicio)]


def cabecalhos(html):
    cab = tabela(html)
    cab = cab[:cab.index("</thead>")]
    return re.findall(r"<th\s[^>]*>(.*?)</th>", cab, re.S)


def celulas_de_servico(html):
    corpo = tabela(html)
    return re.findall(r'<td class="frete-celula[^"]*"[^>]*>(.*?)</td>', corpo, re.S)


def cartoes(html):
    return html[html.index('<div class="frete-cartoes"'):]


class TestTabela(unittest.TestCase):
    def test_marcacao_basica(self):
        html = gerar([pedido("1001")])
        self.assertIn('<div class="table-wrapper">', html)
        self.assertIn('<caption class="sr-only">Fretes por pedido; preço e prazo de cada serviço</caption>', html)
        self.assertEqual(cabecalhos(html)[:2], ["Pedido", "Destino"])
        self.assertIn('<tr id="pedido-1001" tabindex="-1" data-pedido="1001"', html)
        self.assertIn('<th scope="row"', tabela(html))
        self.assertIn('scope="col"', tabela(html))

    def test_so_colunas_de_servicos_que_atendem_algum_pedido(self):
        html = gerar([
            pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: ok(40.0, 1)}),
            pedido("1002", {SEDEX: ok(31.0, 2), SEDEX10: nao(), SEDEX12: nao("Sem cobertura")}),
        ])
        self.assertEqual(cabecalhos(html), ["Pedido", "Destino", "SEDEX", "SEDEX 12"])
        self.assertNotIn("SEDEX 10</th>", html)

    def test_celula_indisponivel_com_motivo(self):
        html = gerar([
            pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: ok(40.0, 1)}),
            pedido("1002", {SEDEX: ok(31.0, 2), SEDEX10: nao(), SEDEX12: nao("Sem cobertura")}),
        ])
        self.assertIn(
            '<span class="frete-indisp" title="Sem cobertura">Indisponível</span><span class="sr-only">: Sem cobertura</span>',
            html,
        )
        # Sem motivo próprio: o texto padrão
        html = gerar([
            pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: ok(40.0, 1)}),
            pedido("1002", {SEDEX: ok(31.0, 2), SEDEX10: nao(), SEDEX12: nao()}),
        ])
        self.assertIn('title="sem atendimento para esta rota">Indisponível</span>', html)

    def test_celula_com_preco_prazo_e_pedido_com_destino(self):
        html = gerar([pedido("1001", {SEDEX: ok(31.27, 1), SEDEX10: nao(), SEDEX12: nao()}, valor=581.22)])
        celula = celulas_de_servico(html)[0]
        self.assertIn('<span class="frete-preco">R$ 31,27</span>', celula)
        self.assertIn("1 dia útil", celula)
        corpo = tabela(html)
        self.assertIn("#1001", corpo)
        self.assertIn("R$ 581,22", corpo)
        self.assertIn("Ana Souza", corpo)
        self.assertIn("Rio de Janeiro/RJ", corpo)
        self.assertIn("22240-110", corpo)
        self.assertIn('<span class="sr-only">Pedido </span>', corpo)

    def test_cliente_com_titulo_e_sem_documento(self):
        html = gerar([pedido("1001", nome="34.669.925/0001-10 Erica Silva")])
        self.assertIn('title="Erica Silva"', tabela(html))
        # Só a busca (data-busca) enxerga o documento; o que aparece na tela não o mostra
        self.assertNotIn(">34.669.925", tabela(html))
        self.assertNotIn('title="34.669', tabela(html))

    def test_filtros_vao_para_a_linha_e_cartao_nao_repete_o_id(self):
        html = gerar([pedido("1001")])
        linha = re.search(r"<tr id=\"pedido-1001\"[^>]*>", html).group(0)
        for atributo in ("data-busca=", "data-valor=", "data-menor=", "data-longo="):
            self.assertIn(atributo, linha)
        self.assertEqual(html.count('id="pedido-1001"'), 1)
        self.assertIn('class="frete-cartoes"', html)
        self.assertIn('class="pedido-card"', cartoes(html))


class TestSelos(unittest.TestCase):
    def selos(self, servicos):
        html = gerar([pedido("1001", servicos)])
        return [re.sub(r"<[^>]+>", "", s).strip() for s in re.findall(r'<span class="servico-selo[^"]*">.*?</span>', tabela(html), re.S)]

    def test_um_servico_so_nao_tem_selo(self):
        self.assertEqual(self.selos({SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: nao()}), [])

    def test_melhor_opcao_quando_o_mesmo_servico_ganha_nos_dois(self):
        html = gerar([pedido("1001", {SEDEX: ok(30.0, 1), SEDEX10: ok(50.0, 2), SEDEX12: nao()})])
        self.assertEqual(tabela(html).count("Melhor opção"), 1)
        self.assertIn("servico-selo-melhor", tabela(html))
        self.assertNotIn("Mais barato", tabela(html))
        self.assertNotIn("Mais rápido", tabela(html))
        self.assertEqual(cartoes(html).count("Melhor opção"), 1)

    def test_servicos_diferentes_mais_barato_e_mais_rapido(self):
        self.assertEqual(
            sorted(self.selos({SEDEX: ok(20.0, 4), SEDEX10: ok(50.0, 1), SEDEX12: nao()})),
            ["Mais barato", "Mais rápido"],
        )

    def test_empate_de_preco_deixa_o_criterio_sem_selo(self):
        self.assertEqual(self.selos({SEDEX: ok(20.0, 4), SEDEX10: ok(20.0, 2), SEDEX12: nao()}), ["Mais rápido"] * 1)

    def test_empate_de_prazo_deixa_o_criterio_sem_selo(self):
        self.assertEqual(self.selos({SEDEX: ok(20.0, 2), SEDEX10: ok(30.0, 2), SEDEX12: nao()}), ["Mais barato"])

    def test_empate_nos_dois_nao_tem_selo(self):
        self.assertEqual(self.selos({SEDEX: ok(20.0, 2), SEDEX10: ok(20.0, 2), SEDEX12: nao()}), [])


class TestAvisoUnico(unittest.TestCase):
    def aviso(self, pedidos):
        achado = re.search(r'<p class="frete-aviso-servicos">(.*?)</p>', gerar(pedidos), re.S)
        return re.sub(r"<[^>]+>", "", achado.group(1)).strip() if achado else None

    def test_um_servico(self):
        self.assertEqual(
            self.aviso([pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: ok(40.0, 1)})]),
            "SEDEX 10 não atende nenhum pedido deste lote (sem atendimento para estas rotas).",
        )

    def test_dois_servicos(self):
        self.assertEqual(
            self.aviso([pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: nao()})]),
            "SEDEX 10 e SEDEX 12 não atendem nenhum pedido deste lote.",
        )

    def test_sem_aviso_quando_todos_atendem_algum_pedido(self):
        self.assertIsNone(self.aviso([pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: ok(40.0, 1), SEDEX12: nao()}),
                                      pedido("1002", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: ok(35.0, 2)})]))

    def test_cartao_so_cita_excecao_do_pedido(self):
        html = gerar([
            pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: ok(40.0, 1), SEDEX12: nao()}),
            pedido("1002", {SEDEX: ok(30.0, 2), SEDEX10: nao("Sem cobertura"), SEDEX12: nao()}),
        ])
        notas = re.findall(r'<p class="servicos-indisponiveis">(.*?)</p>', cartoes(html))
        self.assertEqual(notas, ["Indisponível: SEDEX 10 (Sem cobertura)"])


class TestMolde(unittest.TestCase):
    def test_aba_e_titulo(self):
        html = gerar([pedido("1001"), pedido("1002")])
        self.assertIn("<title>Frete — Rastreio Correios</title>", html)
        self.assertIn('<h2 class="frete-titulo">2 pedidos em aberto</h2>', html)
        self.assertIn('<h2 class="frete-titulo">1 pedido em aberto</h2>', gerar([pedido("1001")]))

    def test_ordem_da_pagina(self):
        html = gerar([pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: ok(40.0, 1)})])
        posicoes = [html.index(t) for t in ('id="resumo"', 'class="frete-titulo"', 'class="frete-aviso-servicos"',
                                            'class="filter-bar"', '<table class="orders-table')]
        self.assertEqual(posicoes, sorted(posicoes))

    def test_resumo_sempre_com_tres_cartoes(self):
        html = gerar([pedido("1001")])
        self.assertEqual(html.count('class="summary-card"'), 3)
        self.assertNotIn("hidden", re.search(r'<div class="summary-card"[^>]*id="sumLongoCard"[^>]*>|<div class="summary-card" id="sumLongoCard"[^>]*>', html).group(0))

    def test_menor_frete_com_varios_pedidos(self):
        html = gerar([pedido("1002", {SEDEX: ok(11.94, 2), SEDEX10: nao(), SEDEX12: nao()}),
                      pedido("1001", {SEDEX: ok(11.94, 2), SEDEX10: nao(), SEDEX12: nao()}),
                      pedido("1003", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: nao()})])
        self.assertIn('href="#pedido-1002"', html)
        self.assertIn('<span id="sumMenorPedido" title="Pedidos #1002 e #1001"> · 2 pedidos'
                      '<span class="sr-only">: #1002 e #1001</span></span>', html)

    def test_menor_frete_com_um_pedido(self):
        html = gerar([pedido("1002", {SEDEX: ok(11.94, 2), SEDEX10: nao(), SEDEX12: nao()}),
                      pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: nao(), SEDEX12: nao()})])
        self.assertIn('<span id="sumMenorPedido"> · Pedido #1002</span>', html)

    def test_lote_de_um_pedido_mantem_os_tres_cartoes(self):
        self.assertEqual(gerar([pedido("1001")]).count('class="summary-card"'), 3)


class TestEscape(unittest.TestCase):
    def test_nome_cidade_e_motivo_com_html_e_aspas(self):
        html = gerar([
            pedido("1001", {SEDEX: ok(30.0, 2), SEDEX10: nao('<b>"x"</b>'), SEDEX12: ok(40.0, 1)},
                   nome='<script>a("b")</script>', cidade='<i>"Rio"</i>'),
            pedido("1002", {SEDEX: ok(30.0, 2), SEDEX10: ok(35.0, 2), SEDEX12: nao('<u>"y"</u>')}),
        ])
        for cru in ("<script>a", "<i>", "<b>", "<u>"):
            self.assertNotIn(cru, html)
        self.assertIn("&lt;script&gt;a(&quot;b&quot;)&lt;/script&gt;", tabela(html))
        self.assertIn("&lt;i&gt;&quot;Rio&quot;&lt;/i&gt;", tabela(html))
        self.assertIn("&lt;u&gt;&quot;y&quot;&lt;/u&gt;", tabela(html))


class TestCspEFiltros(unittest.TestCase):
    def test_sem_style_inline_nem_handlers(self):
        html = gerar([pedido("1001", {SEDEX: ok(30.0, 1), SEDEX10: ok(50.0, 2), SEDEX12: nao()})])
        self.assertNotIn("<style", html)
        self.assertEqual(re.findall(r"\sstyle\s*=", html), [])
        self.assertEqual(re.findall(r"\son[a-z]+\s*=", html), [])

    def test_mensagens_de_erro_nos_campos_de_valor(self):
        html = gerar([pedido("1001")])
        for campo in ("valMin", "valMax"):
            self.assertIn(f'<p class="campo-erro" id="{campo}-erro" aria-live="polite"></p>', html)
            self.assertIn(f'aria-describedby="{campo}-erro"', html)
        js = (Path(_raiz) / "web" / "js" / "frete.js").read_text(encoding="utf-8")
        self.assertIn("Use um valor de 0 ou mais.", js)
        self.assertIn("O valor máximo precisa ser maior que o mínimo", js)
        self.assertIn("aria-invalid", js)
        self.assertNotIn("filterAviso", html)


class TestCorrecoesDoQA(unittest.TestCase):
    def _alerta(self, pedidos):
        with tempfile.TemporaryDirectory() as pasta:
            FreteReportGenerator(config=FreteConfig())._gerar_alert_js(pasta, pedidos)
            return Path(pasta, "alert_frete.js").read_text(encoding="utf-8")

    def test_alerta_leva_ao_primeiro_pedido_com_prazo_longo(self):
        js = self._alerta(["41774", "41800"])
        # O botão e o clique na notificação abrem a página já no pedido (#pedido-N), não no topo
        self.assertIn("const destino = 'opcoes_frete.html' + '#pedido-' + encodeURIComponent(pedidosComPrazo[0]);", js)
        self.assertEqual(js.count("window.location.href = destino;"), 2)
        self.assertNotIn("window.location.href = 'opcoes_frete.html';", js)
        self.assertNotIn('window.location.href = "opcoes_frete.html";', js)

    def test_frete_js_leva_ate_o_pedido_do_endereco_e_destaca(self):
        js = (Path(_raiz) / "web" / "js" / "frete.js").read_text(encoding="utf-8")
        self.assertIn("hashchange", js)
        self.assertIn("is-destacado", js)
        css = (Path(_raiz) / "web" / "css" / "frete.css").read_text(encoding="utf-8")
        self.assertIn(".pedido-card.is-destacado", css)

    def test_resumo_singular_e_plural(self):
        um = gerar([pedido("1001")])
        self.assertIn('<span class="rotulo-longo" id="sumMostradosRotulo">Pedido mostrado</span>', um)
        dois = gerar([pedido("1001"), pedido("1002")])
        self.assertIn('<span class="rotulo-longo" id="sumMostradosRotulo">Pedidos mostrados</span>', dois)
        js = (Path(_raiz) / "web" / "js" / "frete.js").read_text(encoding="utf-8")
        self.assertIn("sumMostradosRotulo", js)

    def test_estado_vazio_serve_para_busca_e_valor(self):
        js = (Path(_raiz) / "web" / "js" / "frete.js").read_text(encoding="utf-8")
        self.assertIn("Nenhum pedido encontrado com estes filtros.", js)
        self.assertNotIn("Nenhum pedido encontrado para esta busca.", js)
        self.assertNotIn("Nenhum pedido neste intervalo de valor.", js)
        self.assertIn("Limpar filtro", js)


if __name__ == "__main__":
    unittest.main()
