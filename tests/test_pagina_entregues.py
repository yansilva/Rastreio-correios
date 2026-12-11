"""Testes da página Entregues (entregues_semana.html).

O histórico é montado à mão: a página não depende do módulo de histórico ser executado.
"""

import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_DIR.parent
ARQUIVOS_DIR = PROJECT_ROOT / "Arquivos"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ARQUIVOS_DIR) not in sys.path:
    sys.path.insert(0, str(ARQUIVOS_DIR))

from correios import atraso_estados  # noqa: E402
from correios.pagina_entregues import gerar_pagina_entregues, montar_html_entregues  # noqa: E402
from server.config import ServerConfig  # noqa: E402
from server.handler import RastreioRequestHandler  # noqa: E402

from tests.test_server import DummyHandler  # noqa: E402

# 12/11/2026 é quinta-feira: a semana atual vai de 09/11 a 15/11 e a anterior de 02/11 a 08/11
AGORA = datetime(2026, 11, 12, 10, 0)


def _item(pedido, entregue_em, postado_em="2026-11-07T14:02:00", cliente="Fulano de Tal", cidade="Rio de Janeiro/RJ"):
    rastreio = f"AE{pedido}BR"
    return {
        "pedido": pedido,
        "cliente": cliente,
        "rastreio": rastreio,
        "cidade": cidade,
        "postado_em": postado_em,
        "entregue_em": entregue_em,
        "registrado_em": entregue_em,
    }


def _historico(*itens):
    return {"versao": 1, "acompanhados": {}, "entregas": {i["rastreio"]: i for i in itens}}


def _tabela_atual(html):
    """Trecho da primeira tabela (semana atual), para não pegar a semana anterior."""
    inicio = html.index("<tbody")
    return html[inicio : html.index("</tbody>", inicio)]


class TestMaisDemoradoSemQuebra(unittest.TestCase):
    """O rótulo "Mais demorado · X dias" não pode quebrar com o "·" no início da linha."""

    def test_rotulo_e_dias_ficam_juntos_sem_quebra(self):
        # Postado 09/11 12:24, entregue 11/11 10:00: exatamente 1,9 dias
        historico = _historico(_item("9001", "2026-11-11T10:00:00", postado_em="2026-11-09T12:24:00"))
        html = montar_html_entregues(historico, AGORA, dados_em=AGORA)
        # Mesa Limpa: número e "dias" juntos; a quebra pode vir depois de "Mais demorado"
        self.assertIn("Mais demorado · 1,9&nbsp;dia", html)
        self.assertNotIn("&nbsp;·&nbsp;", html)
        self.assertIn("1,9&nbsp;dia</td>", html)

    def test_intervalo_do_seletor_fica_numa_linha(self):
        html = montar_html_entregues(_historico(), AGORA, dados_em=AGORA)
        self.assertIn('Esta semana <span class="intervalo">(09/11–15/11)</span>', html)


class TestPaginaEntregues(unittest.TestCase):
    def test_pagina_tem_duas_semanas_e_seletor(self):
        html = montar_html_entregues(_historico(_item("42934", "2026-11-11T10:15:00")), AGORA, dados_em=AGORA)
        self.assertIn('Esta semana <span class="intervalo">(09/11–15/11)</span>', html)
        self.assertIn("Semana anterior", html)
        self.assertIn('aria-pressed="true"', html)
        self.assertIn('aria-pressed="false"', html)
        self.assertIn('data-painel-semana="0"', html)
        self.assertIn('data-painel-semana="1"', html)
        self.assertIn('src="web/js/entregues.js', html)

    def test_semana_vazia_sem_zeros(self):
        html = montar_html_entregues(_historico(), AGORA, dados_em=AGORA)
        self.assertIn("Nenhuma entrega nesta semana", html)
        self.assertNotIn(">0<", html)
        self.assertNotIn("Média de dias", html)

    def test_estado_vazio_segue_a_semana_mostrada(self):
        html = montar_html_entregues(_historico(), AGORA, dados_em=AGORA)
        self.assertEqual(html.count("Nenhuma entrega nesta semana"), 1)
        self.assertEqual(html.count("Nenhuma entrega na semana anterior"), 1)
        # Só a semana anterior vazia: o texto vazio dela não aparece na semana atual
        so_atual_vazia = montar_html_entregues(
            _historico(_item("42934", "2026-11-04T10:15:00")), AGORA, dados_em=AGORA
        )
        self.assertEqual(so_atual_vazia.count("Nenhuma entrega nesta semana"), 1)
        self.assertEqual(so_atual_vazia.count("Nenhuma entrega na semana anterior"), 0)

    def test_ordem_mais_recente_primeiro(self):
        historico = _historico(
            _item("1001", "2026-11-09T09:00:00"),
            _item("1002", "2026-11-11T09:00:00"),
            _item("1003", "2026-11-10T09:00:00"),
        )
        tabela = _tabela_atual(montar_html_entregues(historico, AGORA, dados_em=AGORA))
        self.assertLess(tabela.index("#1002"), tabela.index("#1003"))
        self.assertLess(tabela.index("#1003"), tabela.index("#1001"))

    def test_dias_sem_postagem_mostra_traco(self):
        historico = _historico(_item("2001", "2026-11-11T10:00:00", postado_em=None))
        html = montar_html_entregues(historico, AGORA, dados_em=AGORA)
        tabela = _tabela_atual(html)
        self.assertIn('data-label="Dias até entregar">—</td>', tabela)
        # Sem postagem, a média também fica de fora: o cartão mostra traço
        self.assertIn('<div class="summary-number">—</div>', html)

    def test_dias_acima_de_sete_recebem_tom_de_aviso(self):
        historico = _historico(_item("3001", "2026-11-12T08:00:00", postado_em="2026-11-02T08:00:00"))
        tabela = _tabela_atual(montar_html_entregues(historico, AGORA, dados_em=AGORA))
        self.assertIn('class="dias-badge urgencia-baixa"', tabela)

    def test_aba_entregues_no_menu_da_propria_pagina(self):
        html = montar_html_entregues(_historico(), AGORA, dados_em=AGORA)
        self.assertIn('href="entregues_semana.html" class="nav-tab active" aria-current="page"', html)
        self.assertIn('href="relatorio_rastreio.html"', html)
        self.assertIn('href="pedidos_atrasados.html"', html)
        self.assertIn('href="opcoes_frete.html"', html)

    def test_gerar_pagina_grava_arquivo_e_devolve_caminho(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = gerar_pagina_entregues(_historico(_item("4001", "2026-11-11T10:00:00")), AGORA, pasta, dados_em=AGORA)
            self.assertTrue(caminho.endswith("entregues_semana.html"))
            with open(caminho, encoding="utf-8") as f:
                self.assertIn("#4001", f.read())

    def test_escapa_cliente_cidade_e_rastreio(self):
        item = _item("5001", "2026-11-11T10:00:00", cliente='<script>alert("x")</script>', cidade='Vila "Nova"/SP')
        item["rastreio"] = 'AE"5001<b>BR'
        historico = {"versao": 1, "acompanhados": {}, "entregas": {item["rastreio"]: item}}
        html = montar_html_entregues(historico, AGORA, dados_em=AGORA)
        self.assertNotIn("<script>alert", html)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", html)
        self.assertIn("Vila &quot;Nova&quot;/SP", html)
        self.assertIn('data-copy="AE&quot;5001&lt;b&gt;BR"', html)
        self.assertNotIn("<b>BR", html)

    def test_anuncio_da_troca_de_semana(self):
        historico = _historico(_item("6001", "2026-11-11T10:00:00"), _item("6002", "2026-11-10T10:00:00"))
        html = montar_html_entregues(historico, AGORA, dados_em=AGORA)
        self.assertIn('data-anuncio="Esta semana: 2 entregas"', html)
        self.assertIn('data-anuncio="Semana anterior: nenhuma entrega"', html)
        self.assertIn('id="entregues-anuncio" class="sr-only" role="status" aria-live="polite"', html)

    def test_tabela_com_papeis_explicitos(self):
        html = montar_html_entregues(_historico(_item("7001", "2026-11-11T10:00:00")), AGORA, dados_em=AGORA)
        self.assertIn('<table role="table">', html)
        self.assertIn('<tr role="row">', html)
        self.assertIn('<th role="columnheader" scope="col">Pedido</th>', html)
        self.assertIn('<td role="cell" data-label="Pedido">', html)

    def test_botao_copiar_tem_o_mesmo_nome_do_painel(self):
        # WCAG 2.5.3 (Label in Name): o nome acessível começa com o texto visível "Copiar rastreio"
        html = montar_html_entregues(_historico(_item("7002", "2026-11-11T10:00:00")), AGORA, dados_em=AGORA)
        self.assertIn('aria-label="Copiar rastreio AE7002BR"', html)
        self.assertNotIn("Copiar código de rastreio", html)

    def test_botao_de_tema_sem_aria_label(self):
        # O nome acessível é o texto visível ("Escuro"/"Claro"), como pede o WCAG 2.5.3
        html = montar_html_entregues(_historico(), AGORA, dados_em=AGORA)
        self.assertIn('<button id="btnTheme" class="btn-theme">', html)
        self.assertIn('<span id="btnThemeText">Escuro</span>', html)


HOJE = datetime(2026, 12, 10, 10, 0)


def _v2(uf, dia, alem=0, pedido="1"):
    chegada = datetime(2026, 12, dia, 10, 0)
    return {
        "pedido": pedido, "cliente": "", "rastreio": f"AE{uf}{dia}{pedido}BR", "cidade": f"X/{uf}", "uf": uf,
        "postado_em": None, "entregue_em": chegada.isoformat(), "chegada_em": chegada.isoformat(),
        "dt_prevista": (chegada - timedelta(days=alem)).replace(hour=23, minute=59, second=59).isoformat(),
        "servico": "SEDEX", "servico_sigla": "AE", "registrado_em": chegada.isoformat(),
    }


def _hist2(itens, recuperacao=None):
    return {
        "versao": 2, "acompanhados": {}, "entregas": {i["rastreio"]: i for i in itens},
        "recuperacao": recuperacao or {"tentativas": {}, "sem_entrega": [], "feitos": 0, "restantes": 0},
    }


def _secao(html):
    return html[html.index('<section class="estados-atraso"'):html.index("</section>") + 10]


class TestSecaoEstados(unittest.TestCase):
    def test_no_topo_com_recorrente_destacado(self):
        itens = [_v2("DF", d, 2 if d <= 3 else 0, str(d)) for d in range(1, 8)] + [
            _v2("RJ", d, 1 if d == 1 else 0, str(d)) for d in range(1, 7)
        ]
        html = montar_html_entregues(_hist2(itens), HOJE, dados_em=HOJE)
        self.assertLess(html.index('class="estados-atraso"'), html.index('class="entregues-seletor"'))
        secao = _secao(html)
        self.assertIn('<tr role="row" class="estado-recorrente">', secao)
        self.assertIn('<strong>DF</strong> <span class="selo-recorrente">Recorrente</span>', secao)
        self.assertIn('data-label="Fora do prazo">3 (43%)<', secao)
        self.assertIn('data-label="Atraso médio">2,0&nbsp;dias<', secao)
        self.assertEqual(secao.count("selo-recorrente"), 1)
        self.assertLess(secao.index(">DF<"), secao.index(">RJ<"))
        self.assertIn("Dados desde 01/12/2026", secao)
        self.assertIn("fora do prazo: chegou depois da data prevista pelos Correios", secao)

    def test_vazio_poucas_e_fora_da_conta(self):
        sem_prevista = {**_v2("SP", 2, pedido="9"), "dt_prevista": None}
        uf_estranha = {**_v2("SP", 3, pedido="8"), "uf": "<b>x", "cidade": "<b>x"}
        html = montar_html_entregues(_hist2([_v2("PE", 1), sem_prevista, uf_estranha]), HOJE, dados_em=HOJE)
        secao = _secao(html)
        self.assertIn("Ainda não há entregas suficientes por estado", secao)
        self.assertIn("Poucas entregas para avaliar: PE (1)", secao)
        self.assertIn("2 entregas sem data prevista ou estado ficaram fora da conta.", secao)
        self.assertNotIn("<b>x", html)

    def test_uma_entrega_fora_da_conta_no_singular(self):
        sem_prevista = {**_v2("SP", 2, pedido="9"), "dt_prevista": None}
        secao = _secao(montar_html_entregues(_hist2([sem_prevista]), HOJE, dados_em=HOJE))
        self.assertIn("1 entrega sem data prevista ou estado ficou fora da conta.", secao)

    def test_recuperando(self):
        andamento = {"tentativas": {}, "sem_entrega": [], "feitos": 80, "restantes": 240}
        html = montar_html_entregues(_hist2([], andamento), HOJE, dados_em=HOJE)
        self.assertIn("Recuperando entregas anteriores: 80 de 320", _secao(html))

    def test_sem_data_a_meta_termina_nos_correios(self):
        secao = _secao(montar_html_entregues(_hist2([]), HOJE, dados_em=HOJE))
        self.assertIn("data prevista pelos Correios</p>", secao)
        self.assertNotIn("Dados desde", secao)

    def test_historico_v1_sem_recuperacao(self):
        secao = _secao(montar_html_entregues(_historico(_item("1", "2026-11-11T10:00:00")), AGORA, dados_em=AGORA))
        self.assertIn("Ainda não há entregas suficientes por estado", secao)
        self.assertNotIn("Recuperando", secao)

    @staticmethod
    def _estado(uf, total, atrasadas):
        """`total` entregas em `uf`, as primeiras `atrasadas` com 2 dias além do prazo."""
        return [_v2(uf, d, 2 if d <= atrasadas else 0, f"{uf}{d}") for d in range(1, total + 1)]

    def _principal(self, itens):
        secao = _secao(montar_html_entregues(_hist2(itens), HOJE, dados_em=HOJE))
        inicio = secao.index('<p class="estados-resumo-principal">')
        return secao[inicio:secao.index("</p>", inicio) + 4]

    def test_frase_principal_com_um_dois_e_tres_recorrentes(self):
        um = self._estado("DF", 5, 3)
        dois = um + self._estado("MG", 5, 3)
        tres = dois + self._estado("SP", 5, 3)
        self.assertEqual(
            self._principal(um),
            '<p class="estados-resumo-principal">1 estado com atraso recorrente: <strong>DF</strong></p>',
        )
        self.assertEqual(
            self._principal(dois),
            '<p class="estados-resumo-principal">2 estados com atraso recorrente: <strong>DF</strong> e&nbsp;<strong>MG</strong></p>',
        )
        self.assertEqual(
            self._principal(tres),
            '<p class="estados-resumo-principal">3 estados com atraso recorrente: '
            "<strong>DF</strong>, <strong>MG</strong> e&nbsp;<strong>SP</strong></p>",
        )

    def test_negrito_so_nos_recorrentes(self):
        itens = self._estado("DF", 5, 3) + self._estado("RJ", 5, 0)
        linhas = _secao(montar_html_entregues(_hist2(itens), HOJE, dados_em=HOJE))
        self.assertIn('<td role="cell" data-label="Estado"><strong>DF</strong> <span class="selo-recorrente">', linhas)
        self.assertIn('<td role="cell" data-label="Estado">RJ</td>', linhas)
        self.assertNotIn("<strong>RJ</strong> <span", linhas)

    def test_titulo_da_semana_visivel_e_rotulos_novos(self):
        html = montar_html_entregues(_hist2([_v2("SP", 9)]), HOJE, dados_em=HOJE)
        self.assertIn('<h2 id="titulo-semana-0" class="entregues-titulo">Entregas desta semana', html)
        self.assertIn('<h2 id="titulo-semana-1" class="entregues-titulo">Entregas da semana anterior', html)
        self.assertNotIn('id="titulo-semana-0" class="sr-only"', html)
        self.assertIn("Média de dias até a entrega", html)
        self.assertIn('<th role="columnheader" scope="col">Dias até entregar</th>', html)
        self.assertIn('data-label="Dias até entregar"', html)
        self.assertNotIn('data-label="Dias"', html)

    def _celulas_prazo(self, itens, **kw):
        html = montar_html_entregues(_hist2(itens), HOJE, dados_em=HOJE)
        tabela = html[html.index('data-painel-semana="0"'):html.index('data-painel-semana="1"')]
        return tabela.split('data-label="Fora do prazo">')[1:]

    def test_selo_fora_do_prazo_plural_e_singular(self):
        dois = self._celulas_prazo([_v2("SP", 9, 2, "a")])[0]
        self.assertIn(
            '<span class="selo-prazo" title="Previsto para 07/12/2026 · chegou em 09/12/2026">+2&nbsp;dias</span>', dois
        )
        self.assertIn('<span class="sr-only"> além da data prevista pelos Correios</span>', dois)
        um = self._celulas_prazo([_v2("SP", 9, 1, "b")])[0]
        self.assertIn(">+1&nbsp;dia</span>", um)

    def test_no_prazo_com_zero_e_com_negativo(self):
        for alem in (0, -1):
            celula = self._celulas_prazo([_v2("SP", 9, alem, "c")])[0]
            self.assertTrue(celula.startswith('<span class="prazo-ok">No prazo</span>'), celula[:80])
            self.assertNotIn("selo-prazo", celula.split("</td>")[0])

    def test_sem_data_prevista_traco_e_texto_para_leitor(self):
        sem = {**_v2("SP", 9, pedido="d"), "dt_prevista": None}
        celula = self._celulas_prazo([sem])[0]
        self.assertTrue(
            celula.startswith('<span class="prazo-sem" aria-hidden="true">—</span><span class="sr-only">sem data prevista</span>')
        )

    def test_data_com_html_nao_vira_marcacao(self):
        estranha = {**_v2("SP", 9, pedido="e"), "dt_prevista": "<b>x</b>"}
        html = montar_html_entregues(_hist2([estranha]), HOJE, dados_em=HOJE)
        self.assertNotIn("<b>x", html)

    def test_coluna_na_ordem_certa_nas_duas_semanas(self):
        html = montar_html_entregues(_hist2([_v2("SP", 9, 2, "f"), _v2("SP", 3, 1, "g")]), HOJE, dados_em=HOJE)
        # Sem estado avaliado não há tabela de estados: sobram os dois cabeçalhos das semanas
        self.assertEqual(html.count('scope="col">Fora do prazo</th>'), 2)
        for painel in ("0", "1"):
            trecho = html[html.index(f'data-painel-semana="{painel}"'):]
            cab = trecho[trecho.index("<thead"):trecho.index("</thead>")]
            self.assertLess(cab.index("Entregue em"), cab.index("Fora do prazo"))
            self.assertLess(cab.index("Fora do prazo"), cab.index("Dias até entregar"))
            corpo = trecho[trecho.index("<tbody"):]
            linha = corpo[:corpo.index("</tr>")]
            self.assertLess(linha.index('data-label="Entregue em"'), linha.index('data-label="Fora do prazo"'))
            self.assertLess(linha.index('data-label="Fora do prazo"'), linha.index('data-label="Dias até entregar"'))
            self.assertIn("selo-prazo", linha)

    def _contagem(self, itens, painel="0"):
        html = montar_html_entregues(_hist2(itens), HOJE, dados_em=HOJE)
        trecho = html[html.index(f'data-painel-semana="{painel}"'):]
        inicio = trecho.index('<div class="summary-card">')
        cartao = trecho[inicio:trecho.index("</div>\n                <div", inicio)]
        return cartao

    def test_contagem_no_cartao_entregues(self):
        # 6 entregas esta semana (dias 7 a 9 e mais três no mesmo dia), 1 atrasada: 17%
        itens = [_v2("SP", 7, 1, "h1")] + [_v2("SP", 8, 0, f"h{n}") for n in range(2, 7)]
        cartao = self._contagem(itens)
        self.assertIn('<div class="summary-sub">1 fora do prazo (17%)</div>', cartao)
        plural = self._contagem(itens + [_v2("SP", 9, 3, "h7")])
        self.assertIn("2 fora do prazo (29%)", plural)
        nenhuma = self._contagem([_v2("SP", 8, 0, "i1")])
        self.assertIn('<div class="summary-sub">Nenhuma fora do prazo</div>', nenhuma)

    def test_contagem_na_semana_anterior(self):
        cartao = self._contagem([_v2("SP", 2, 2, "j1"), _v2("SP", 3, 0, "j2")], painel="1")
        self.assertIn("1 fora do prazo (50%)", cartao)

    def test_dias_no_singular_e_no_plural(self):
        from correios.pagina_entregues import _dias_texto

        self.assertEqual(_dias_texto(0.5), "0,5&nbsp;dia")
        self.assertEqual(_dias_texto(1.0), "1,0&nbsp;dia")
        self.assertEqual(_dias_texto(1.5), "1,5&nbsp;dia")
        self.assertEqual(_dias_texto(1.9), "1,9&nbsp;dia")
        self.assertEqual(_dias_texto(2.0), "2,0&nbsp;dias")
        self.assertEqual(_dias_texto(9.0), "9,0&nbsp;dias")
        # 1,96 aparece como "2,0": o plural acompanha o número mostrado
        self.assertEqual(_dias_texto(1.96), "2,0&nbsp;dias")

    def test_nenhum_recorrente_com_e_sem_entregas_fora_do_prazo(self):
        com_atraso = self._principal(self._estado("RJ", 5, 1))
        self.assertIn("Nenhum estado com atraso recorrente nos últimos 90 dias.", com_atraso)
        self.assertIn(" Ainda há entregas fora do prazo; veja a tabela.", com_atraso)
        sem_atraso = self._principal(self._estado("RJ", 5, 0))
        self.assertIn("Nenhum estado com atraso recorrente nos últimos 90 dias.</p>", sem_atraso)
        self.assertNotIn("Ainda há", sem_atraso)

    def test_regra_usa_as_constantes(self):
        secao = _secao(montar_html_entregues(_hist2(self._estado("DF", 5, 3)), HOJE, dados_em=HOJE))
        self.assertIn(
            '<p class="estados-regra">Um estado é recorrente quando tem, nos últimos 90 dias, 5 ou mais entregas, '
            "3 ou mais fora do prazo e pelo menos 20% fora do prazo.</p>",
            secao,
        )
        with (
            mock.patch.object(atraso_estados, "JANELA_DIAS", 60),
            mock.patch.object(atraso_estados, "MINIMO_ENTREGAS", 4),
            mock.patch.object(atraso_estados, "MINIMO_ATRASADAS", 2),
            mock.patch.object(atraso_estados, "PERCENTUAL_MINIMO", 25),
        ):
            trocada = _secao(montar_html_entregues(_hist2(self._estado("DF", 5, 3)), HOJE, dados_em=HOJE))
        self.assertIn(
            "nos últimos 60 dias, 4 ou mais entregas, 2 ou mais fora do prazo e pelo menos 25% fora do prazo.", trocada
        )

    def test_resumo_antes_da_tabela_e_notas_dentro_dele(self):
        itens = self._estado("DF", 5, 3) + [_v2("BA", 1, pedido="b1"), {**_v2("SP", 2, pedido="9"), "dt_prevista": None}]
        andamento = {"tentativas": {}, "sem_entrega": [], "feitos": 80, "restantes": 240}
        secao = _secao(montar_html_entregues(_hist2(itens, andamento), HOJE, dados_em=HOJE))
        self.assertLess(secao.index('class="estados-meta"'), secao.index('class="estados-corpo"'))
        self.assertLess(secao.index('class="estados-corpo"'), secao.index('class="estados-resumo"'))
        self.assertLess(secao.index('class="estados-resumo"'), secao.index('class="table-wrapper"'))
        resumo = secao[secao.index('class="estados-resumo"'):secao.index('class="table-wrapper"')]
        self.assertIn("Recuperando entregas anteriores: 80 de 320", resumo)
        self.assertIn("Poucas entregas para avaliar: BA (1)", resumo)
        self.assertIn("1 entrega sem data prevista ou estado ficou fora da conta.", resumo)
        self.assertLess(resumo.index("Recuperando"), resumo.index("Poucas"))
        self.assertLess(resumo.index("Poucas"), resumo.index("fora da conta"))
        # Depois da tabela não sobra nota nenhuma
        self.assertNotIn("estados-nota", secao[secao.index("</table>"):])

    def test_uf_escapada_no_resumo(self):
        itens = self._estado("<b>x", 5, 3)
        html = montar_html_entregues(_hist2(itens), HOJE, dados_em=HOJE)
        # A UF fora do formato é rejeitada pelo backend; o resumo nunca deixa tag solta
        self.assertNotIn("<b>x", html)

    def test_estado_vazio_sem_corpo_nem_resumo(self):
        secao = _secao(montar_html_entregues(_hist2([_v2("PE", 1)]), HOJE, dados_em=HOJE))
        self.assertNotIn("estados-corpo", secao)
        self.assertNotIn("estados-resumo", secao)
        self.assertNotIn("estados-regra", secao)
        self.assertIn("Poucas entregas para avaliar: PE (1)", secao)

    def test_semanas_continuam_iguais(self):
        html = montar_html_entregues(_hist2([_v2("SP", 9)]), HOJE, dados_em=HOJE)
        self.assertIn('data-painel-semana="0"', html)
        self.assertIn('data-painel-semana="1"', html)


class TestServidorEntregues(unittest.TestCase):
    """A página é servida de uma pasta temporária, sem depender do arquivo gerado na raiz do projeto."""

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        base = Path(pasta.name)
        (base / "entregues_semana.html").write_text("<!DOCTYPE html><title>Entregues</title>", encoding="utf-8")
        anterior = RastreioRequestHandler.server_config
        RastreioRequestHandler.server_config = ServerConfig(base_dir=base, cooldown_seconds=10)
        self.addCleanup(setattr, RastreioRequestHandler, "server_config", anterior)

    def test_servidor_serve_entregues_semana(self):
        handler = DummyHandler(b"", "GET", "/entregues_semana.html")
        handler.do_GET()
        self.assertIn("HTTP/1.0 200", handler.wfile.getvalue().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
