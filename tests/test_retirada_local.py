"""Local de retirada: o endereço da unidade do evento que decidiu a retirada (LDI), como veio dos Correios."""
import os
import sys
import unittest

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_arquivos = os.path.join(_raiz, "Arquivos")
for _caminho in (_raiz, _arquivos):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

from correios import ObjetoRastreio, TrackingService  # noqa: E402
from correios.models import EventoRastreio  # noqa: E402

CAMPINAS = {
    "cep": "13012970",
    "logradouro": "AVENIDA FRANCISCO GLICERIO",
    "numero": "889",
    "bairro": "CENTRO",
    "cidade": "CAMPINAS",
    "uf": "SP",
}
BAURU = {
    "cep": "17015970",
    "logradouro": "PRACA DOM PEDRO II",
    "complemento": "QUADRA 4",
    "numero": "55",
    "bairro": "CENTRO",
    "cidade": "BAURU",
    "uf": "SP",
}


def _ldi(endereco=None, data="2026-12-04T10:00:00", unidade_tipo="Agência dos Correios", codigo="LDI", tipo="01"):
    evento = {
        "codigo": codigo,
        "tipo": tipo,
        "descricao": "Objeto aguardando retirada no endereço indicado",
        "dtHrCriado": data,
    }
    if endereco is not None:
        evento["unidade"] = {"tipo": unidade_tipo, "endereco": dict(endereco)}
    return evento


POSTADO = {"codigo": "PO", "tipo": "01", "descricao": "Objeto postado", "dtHrCriado": "2026-12-01T09:00:00"}
TRANSFERENCIA = {
    "codigo": "RO",
    "tipo": "01",
    "descricao": "Objeto em transferência - por favor aguarde",
    "dtHrCriado": "2026-12-04T15:00:00",
}


def _objeto(*eventos):
    """Eventos na ordem da API: o primeiro é o mais recente."""
    return TrackingService.processar_objeto("AE000000051BR", {"eventos": list(eventos)})


class TestLocalDeRetiradaDoLdi(unittest.TestCase):
    def test_campo_existe_e_comeca_vazio(self):
        self.assertEqual(ObjetoRastreio(codigo="AE000000051BR").retirada_local, {})

    def test_ldi_com_endereco_completo(self):
        obj = _objeto(_ldi(BAURU), POSTADO)
        self.assertTrue(obj.is_retirada)
        self.assertEqual(obj.retirada_local, {"tipo": "Agência dos Correios", **BAURU})
        self.assertEqual(obj.retirada_local["complemento"], "QUADRA 4")

    def test_ldi_sem_complemento_nao_traz_a_chave(self):
        obj = _objeto(_ldi(CAMPINAS), POSTADO)
        self.assertEqual(obj.retirada_local, {"tipo": "Agência dos Correios", **CAMPINAS})
        self.assertNotIn("complemento", obj.retirada_local)

    def test_campo_vazio_ou_nulo_do_endereco_nao_entra(self):
        endereco = {**CAMPINAS, "complemento": "", "bairro": None}
        obj = _objeto(_ldi(endereco), POSTADO)
        self.assertNotIn("complemento", obj.retirada_local)
        self.assertNotIn("bairro", obj.retirada_local)
        self.assertEqual(obj.retirada_local["logradouro"], "AVENIDA FRANCISCO GLICERIO")

    def test_ldi_sem_endereco_deixa_o_campo_vazio_sem_erro(self):
        sem_unidade = _ldi(None)
        unidade_sem_endereco = {**_ldi(None), "unidade": {"tipo": "Agência dos Correios"}}
        unidade_nula = {**_ldi(None), "unidade": None}
        endereco_vazio = _ldi({})
        for nome, evento in (
            ("sem unidade", sem_unidade),
            ("unidade sem endereco", unidade_sem_endereco),
            ("unidade nula", unidade_nula),
            ("endereco vazio", endereco_vazio),
        ):
            with self.subTest(caso=nome):
                obj = _objeto(evento, POSTADO)
                self.assertTrue(obj.is_retirada)
                self.assertEqual(obj.retirada_local, {})

    def test_o_local_do_evento_continua_cidade_barra_uf(self):
        obj = _objeto(_ldi(CAMPINAS), POSTADO)
        self.assertEqual(obj.eventos[0].local, "CAMPINAS/SP")
        self.assertEqual(obj.eventos[0].endereco["cep"], "13012970")
        self.assertEqual(obj.eventos[0].unidade_tipo, "Agência dos Correios")

    def test_ldi_03_tambem_vale(self):
        obj = _objeto(_ldi(CAMPINAS, codigo="LDI", tipo="03"), POSTADO)
        self.assertEqual(obj.retirada_local["cidade"], "CAMPINAS")

    def test_retirada_pelo_texto_sem_codigo_tambem_traz_o_endereco(self):
        evento = _ldi(CAMPINAS)
        evento.pop("codigo")
        evento.pop("tipo")
        obj = _objeto(evento, POSTADO)
        self.assertTrue(obj.is_retirada)
        self.assertEqual(obj.retirada_local["logradouro"], "AVENIDA FRANCISCO GLICERIO")


class TestAgenciaMaisRecente(unittest.TestCase):
    def test_duas_retiradas_em_agencias_diferentes_ficam_com_a_mais_recente(self):
        nova = _ldi(BAURU, data="2026-12-05T09:00:00")
        antiga = _ldi(CAMPINAS, data="2026-12-03T09:00:00")
        obj = _objeto(nova, antiga, POSTADO)
        self.assertEqual(obj.retirada_local["cidade"], "BAURU")
        self.assertEqual(obj.retirada_local["numero"], "55")

    def test_aviso_por_cima_da_retirada_nao_muda_a_agencia(self):
        aviso = {
            "codigo": "FC",
            "tipo": "08",
            "descricao": "Sua entrega ou retirada nos Correios pode levar mais tempo do que o previsto",
            "dtHrCriado": "2026-12-05T08:00:00",
            "unidade": {"tipo": "Unidade de Tratamento", "endereco": {"cidade": "SAO PAULO", "uf": "SP"}},
        }
        obj = _objeto(aviso, _ldi(CAMPINAS), POSTADO)
        self.assertTrue(obj.is_retirada)
        self.assertEqual(obj.retirada_local["cidade"], "CAMPINAS")


class TestRetiradaDesfeita(unittest.TestCase):
    def test_transferencia_depois_da_retirada_deixa_o_campo_vazio(self):
        obj = _objeto(TRANSFERENCIA, _ldi(CAMPINAS), POSTADO)
        self.assertFalse(obj.is_retirada)
        self.assertEqual(obj.retirada_local, {})

    def test_nao_entregue_depois_da_retirada_deixa_o_campo_vazio(self):
        nao_entregue = {
            "codigo": "BDE",
            "tipo": "20",
            "descricao": "Objeto não entregue - carteiro não atendido",
            "dtHrCriado": "2026-12-05T10:00:00",
        }
        obj = _objeto(nao_entregue, _ldi(CAMPINAS), POSTADO)
        self.assertFalse(obj.is_retirada)
        self.assertEqual(obj.retirada_local, {})

    def test_favor_desconsiderar_logo_depois_do_ldi_deixa_o_campo_vazio(self):
        # O EST/11 desfaz o LDI imediatamente anterior e conta como status
        est = {
            "codigo": "EST",
            "tipo": "11",
            "descricao": "Favor desconsiderar a informação anterior",
            "dtHrCriado": "2026-12-05T10:00:00",
        }
        obj = _objeto(est, _ldi(CAMPINAS), POSTADO)
        self.assertFalse(obj.is_retirada)
        self.assertEqual(obj.retirada_local, {})

    def test_sem_retirada_o_campo_fica_vazio(self):
        obj = _objeto(TRANSFERENCIA, POSTADO)
        self.assertFalse(obj.is_retirada)
        self.assertEqual(obj.retirada_local, {})


class TestEventoSemUnidade(unittest.TestCase):
    def test_evento_sem_unidade_ou_com_unidade_nula_nao_quebra(self):
        for dados in ({"descricao": "x", "dtHrCriado": "2026-12-04T10:00:00"}, {"descricao": "x", "unidade": None}):
            with self.subTest(dados=dados):
                evento = EventoRastreio.de_dicionario(dados)
                self.assertEqual(evento.endereco, {})
                self.assertEqual(evento.unidade_tipo, "")
                self.assertEqual(evento.local, "")


if __name__ == "__main__":
    unittest.main()
