"""Atrasados (29ª crítica): coluna "Prazo dos Correios", título da tabela, botão "Copiar mensagem" e a mensagem em si."""
import os
import re
import sys
import unittest
from datetime import date, datetime
from pathlib import Path

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402
from correios import mensagem_cliente  # noqa: E402
from correios.mensagem_cliente import Prazo, montar_mensagem, primeiro_nome, situacao_do_prazo  # noqa: E402

HOJE = date(2026, 12, 11)
MOMENTO = datetime(2026, 12, 11, 10, 48)


def _item(prevista="2026-12-09T23:59:59", **extra):
    base = {
        "pedido": "41234", "cliente": "Ana Souza", "rastreio": "AE123456789BR", "situacao_tiny": "Enviado",
        "data_postagem": "07/12/2026", "dias_transito": 4, "ultimo_evento": "Objeto em transferência - por favor aguarde",
        "ultimo_local": "RIO DE JANEIRO/RJ", "status": "em_transito", "aviso": "", "dt_prevista": prevista,
    }
    base.update(extra)
    return base


def _linha(item, hoje=HOJE):
    return consulta_correios._linha_de_atrasado(item, tem_cliente=True, tem_status=False, hoje=hoje)


class TestPrazoDoPedido(unittest.TestCase):
    def test_mais_dois_dias(self):
        linha = _linha(_item("2026-12-09T23:59:59"))
        self.assertIn(
            '<td data-label="Prazo dos Correios"><span class="selo-prazo" title="Previsto para 09/12/2026">+2&nbsp;dias</span>'
            '<span class="sr-only"> além da data prevista pelos Correios, 09/12/2026</span></td>',
            linha,
        )

    def test_mais_um_dia_no_singular(self):
        self.assertIn(">+1&nbsp;dia</span>", _linha(_item("2026-12-10T23:59:59")))

    def test_vence_hoje(self):
        self.assertIn(
            '<span class="prazo-vence prazo-hoje" title="Previsto para 11/12/2026">vence hoje</span>',
            _linha(_item("2026-12-11T23:59:59")),
        )

    def test_vence_dd_mm(self):
        self.assertIn(
            '<span class="prazo-vence" title="Previsto para 12/12/2026">vence 12/12</span>', _linha(_item("2026-12-12T23:59:59"))
        )

    def test_sem_data_prevista(self):
        for prevista in (None, "lixo"):
            linha = _linha(_item(prevista))
            self.assertIn(
                '<span class="prazo-sem" aria-hidden="true">—</span><span class="sr-only">sem data prevista</span>', linha
            )
        item = _item()
        del item["dt_prevista"]
        self.assertIn("sem data prevista", _linha(item))

    def test_hoje_vem_dos_dados_e_nao_do_relogio(self):
        # A mesma data prevista, duas datas de dados: o resultado muda com `hoje`, e não com o relógio de quem monta
        item = _item("2026-12-09T23:59:59")
        self.assertIn("vence hoje", _linha(item, hoje=date(2026, 12, 9)))
        self.assertIn("+3&nbsp;dias", _linha(item, hoje=date(2026, 12, 12)))
        self.assertNotIn("datetime.now", Path(mensagem_cliente.__file__).read_text(encoding="utf-8"))
        self.assertNotIn("date.today", Path(mensagem_cliente.__file__).read_text(encoding="utf-8"))

    def test_data_da_postagem_no_title_e_para_o_leitor_de_tela(self):
        linha = _linha(_item())
        self.assertIn('<td data-label="Dias" title="Postado em 07/12/2026">', linha)
        self.assertIn('<span class="sr-only">, postado em 07/12/2026</span>', linha)
        self.assertNotIn('data-label="Postagem"', linha)

    def test_situacao_do_prazo(self):
        self.assertEqual(situacao_do_prazo("2026-12-09T10:00:00", HOJE), Prazo("atrasou", 2, date(2026, 12, 9)))
        self.assertEqual(situacao_do_prazo(None, HOJE).tipo, "sem_data")


class TestPrimeiroNome(unittest.TestCase):
    def test_casos(self):
        self.assertEqual(primeiro_nome("Ana Souza"), "Ana")
        self.assertEqual(primeiro_nome("ana souza"), "Ana")  # já em minúsculas: título
        self.assertEqual(primeiro_nome("34.669.925/0001-10 Erica Silva"), "Erica")
        self.assertEqual(primeiro_nome("123.456.789-00 - Maria Lima"), "Maria")

    def test_sem_primeiro_nome(self):
        self.assertEqual(primeiro_nome("MARIA LIMA"), "")  # tudo em maiúsculas: costuma ser empresa
        self.assertEqual(primeiro_nome("Madonna"), "")  # uma palavra só
        self.assertEqual(primeiro_nome("J Silva"), "")  # menos de 2 letras
        self.assertEqual(primeiro_nome("Ana-Maria Souza"), "")  # não é só letras
        self.assertEqual(primeiro_nome("Ana2 Souza"), "")
        self.assertEqual(primeiro_nome(""), "")
        self.assertEqual(primeiro_nome(None), "")


def _msg(**kw):
    base = {
        "cliente": "Ana Souza", "pedido": "41234", "rastreio": "AE123456789BR",
        "ultimo_evento": "Objeto em transferência - por favor aguarde", "ultimo_local": "RIO DE JANEIRO/RJ",
        "prazo": situacao_do_prazo("2026-12-09T23:59:59", HOJE),
    }
    base.update(kw)
    return montar_mensagem(**base)


class TestMensagemParaOCliente(unittest.TestCase):
    def test_atrasou(self):
        self.assertEqual(
            _msg(),
            "Olá, Ana! Seu pedido #41234 está com os Correios e passou 2 dias da data prevista de entrega (09/12). "
            "Último registro: Objeto em transferência - por favor aguarde (Rio de Janeiro/RJ). "
            "Já estamos acompanhando com os Correios e avisamos assim que houver novidade.\nRastreio: AE123456789BR",
        )

    def test_atrasou_um_dia_no_singular(self):
        self.assertIn("passou 1 dia da data prevista", _msg(prazo=situacao_do_prazo("2026-12-10T10:00:00", HOJE)))

    def test_ainda_no_prazo(self):
        self.assertEqual(
            _msg(prazo=situacao_do_prazo("2026-12-12T23:59:59", HOJE)),
            "Olá, Ana! Seu pedido #41234 está a caminho com os Correios, com entrega prevista até 12/12. "
            "Último registro: Objeto em transferência - por favor aguarde (Rio de Janeiro/RJ). Qualquer novidade, avisamos."
            "\nRastreio: AE123456789BR",
        )

    def test_vence_hoje(self):
        texto = _msg(prazo=situacao_do_prazo("2026-12-11T23:59:59", HOJE))
        self.assertIn("com entrega prevista para hoje (11/12).", texto)
        self.assertIn("Qualquer novidade, avisamos.", texto)

    def test_sem_data_prevista(self):
        self.assertEqual(
            _msg(prazo=Prazo("sem_data")),
            "Olá, Ana! Seu pedido #41234 está a caminho com os Correios. "
            "Último registro: Objeto em transferência - por favor aguarde (Rio de Janeiro/RJ). "
            "Estamos acompanhando e avisamos assim que houver novidade.\nRastreio: AE123456789BR",
        )

    def test_retirada_com_endereco(self):
        local = {"tipo": "AGENCIA DOS CORREIOS", "logradouro": "RUA DAS FLORES", "numero": "100", "bairro": "CENTRO",
                 "cidade": "CAMPINAS", "uf": "SP", "cep": "13010000"}
        texto = _msg(em_retirada=True, retirada_local=local)
        self.assertEqual(
            texto,
            "Olá, Ana! Seu pedido #41234 chegou e está esperando por você para retirada nos Correios: "
            "AGENCIA DOS CORREIOS, Rua das Flores, 100, Centro, Campinas/SP. "
            "Leve um documento com foto e o código de rastreio.\nRastreio: AE123456789BR",
        )

    def test_retirada_sem_endereco(self):
        texto = _msg(em_retirada=True, retirada_local=None)
        self.assertIn("para retirada na agência dos Correios indicada no rastreio. Leve um documento", texto)

    def test_sem_nome_e_sem_local(self):
        texto = _msg(cliente="", ultimo_local="")
        self.assertTrue(texto.startswith("Olá! Seu pedido #41234"))
        self.assertIn("Último registro: Objeto em transferência - por favor aguarde. ", texto)
        self.assertNotIn("()", texto)

    def test_nome_com_cpf_e_nome_todo_em_maiusculas(self):
        self.assertTrue(_msg(cliente="34.669.925/0001-10 Erica Silva").startswith("Olá, Erica!"))
        self.assertTrue(_msg(cliente="LOJA ALFA LTDA").startswith("Olá! "))
        self.assertTrue(_msg(cliente="Madonna").startswith("Olá! "))


class TestBotaoCopiarMensagem(unittest.TestCase):
    def test_atributos_e_quebra_de_linha(self):
        linha = _linha(_item())
        self.assertIn('class="btn-copy btn-copy-mensagem"', linha)
        self.assertIn('data-copy-toast="Mensagem copiada"', linha)
        self.assertIn('aria-label="Copiar mensagem para o cliente do pedido #41234"', linha)
        self.assertIn(">Copiar mensagem</button>", linha)
        self.assertIn("&#10;Rastreio: AE123456789BR", linha)
        self.assertNotIn("\nRastreio:", re.search(r'data-copy="([^"]*)"[^>]*data-copy-toast|data-copy-toast="[^"]*" data-copy="([^"]*)"', linha).group(0))

    def test_ordem_dos_botoes_com_retirada(self):
        local = {"tipo": "AGENCIA", "logradouro": "RUA A", "numero": "1", "bairro": "CENTRO", "cidade": "CAMPINAS", "uf": "SP"}
        linha = _linha(_item(status="aguardando_retirada", retirada_local=local))
        self.assertLess(linha.index("Copiar rastreio</button>"), linha.index("Copiar mensagem</button>"))
        self.assertLess(linha.index("Copiar mensagem</button>"), linha.index("Copiar endereço</button>"))
        self.assertIn("para retirada nos Correios:", linha)

    def test_html_e_aspas_escapados(self):
        item = _item(cliente='<b>"Ana"</b> Souza', ultimo_evento='Evento "x" <script>', ultimo_local="A<b>/SP")
        linha = _linha(item)
        self.assertNotIn("<script>", linha)
        self.assertNotIn("<b>", linha)
        texto = re.search(r'data-copy="([^"]*Último registro[^"]*)"', linha).group(1)
        self.assertIn("&lt;script&gt;", texto)
        self.assertIn("&quot;x&quot;", texto)

    def test_endereco_com_html_escapado_na_mensagem(self):
        local = {"tipo": "AG", "logradouro": 'RUA "X" <i>', "numero": "1", "bairro": "B", "cidade": "C", "uf": "SP"}
        linha = _linha(_item(status="aguardando_retirada", retirada_local=local))
        self.assertNotIn("<i>", linha)


class TestPaginaAtrasados(unittest.TestCase):
    def _pagina(self, itens):
        return consulta_correios.montar_pagina_atrasados(itens, MOMENTO)

    def test_titulo_da_aba_corpo_e_subtitulo(self):
        html = self._pagina([_item()])
        self.assertIn("<title>Atrasados — Rastreio Correios</title>", html)
        self.assertIn('<body class="pagina-atrasados">', html)
        self.assertIn("Atrasado aqui: mais de 3 dias desde a postagem · Dados de 11/12 10:48", html)
        self.assertNotIn("Mais de 3 Dias", html)

    def test_ordem_das_colunas_sem_postagem(self):
        html = self._pagina([_item()])
        cabecalho = html[html.index("<thead>"):html.index("</thead>")]
        ordem = re.findall(r"<th[^>]*>([^<]+)</th>", cabecalho)
        self.assertEqual(ordem, ["Pedido", "Cliente", "Rastreio", "Dias", "Prazo dos Correios", "Último Evento", "Local", "Ações"])
        self.assertNotIn("Postagem", cabecalho)
        linha = html[html.index("<tbody>"):]
        rotulos = re.findall(r'<td data-label="([^"]+)"', linha)
        self.assertEqual(rotulos, ["Pedido", "Cliente", "Rastreio", "Dias", "Prazo dos Correios", "Último Evento", "Local", "Ações"])

    def test_titulo_da_tabela_plural_singular_e_nenhum(self):
        dois = self._pagina([_item("2026-12-09T10:00:00"), _item("2026-12-12T10:00:00", pedido="2")])
        self.assertIn('<h2 class="atrasados-titulo">2 pedidos há mais de 3 dias em trânsito · 1 fora do prazo dos Correios</h2>', dois)
        um = self._pagina([_item("2026-12-09T10:00:00")])
        self.assertIn('<h2 class="atrasados-titulo">1 pedido há mais de 3 dias em trânsito · 1 fora do prazo dos Correios</h2>', um)
        nenhum = self._pagina([_item("2026-12-12T10:00:00")])
        self.assertIn("1 pedido há mais de 3 dias em trânsito · nenhum fora do prazo dos Correios</h2>", nenhum)
        sem_datas = self._pagina([_item(None), _item(None, pedido="2")])
        self.assertIn('<h2 class="atrasados-titulo">2 pedidos há mais de 3 dias em trânsito</h2>', sem_datas)

    def test_sem_atrasados_sem_titulo(self):
        html = self._pagina([])
        self.assertNotIn("atrasados-titulo", html)
        self.assertIn("Nada atrasado", html)

    def test_local_na_segunda_linha_do_evento(self):
        html = self._pagina([_item()])
        self.assertIn('<span class="evento-local" aria-hidden="true">RIO DE JANEIRO/RJ</span>', html)


class TestToastDaMensagem(unittest.TestCase):
    def test_app_js_tem_o_atributo_novo(self):
        js = Path(_raiz, "web", "js", "app.js").read_text(encoding="utf-8")
        self.assertIn("data-copy-toast", js)
        self.assertIn("Não foi possível copiar a mensagem. Tente de novo.", js)
        # Sem o atributo, os avisos de antes continuam
        self.assertIn("' copiado'", js)
        self.assertIn("'Copie manualmente: ' + codigo", js)


if __name__ == "__main__":
    unittest.main()
