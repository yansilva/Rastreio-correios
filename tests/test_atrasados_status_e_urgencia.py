"""24ª crítica: status da linha de Atrasados (retirada, saiu, trânsito) e data-urgencia do chip de atrasados."""
import os
import re
import sys
import types
import unittest

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _caminho in (_raiz, os.path.join(_raiz, "Arquivos")):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402
from correios.cards import faixa_acao  # noqa: E402


def _item(status: str, dias: int = 5) -> dict:
    return {
        "pedido": "43530", "cliente": "Ana", "rastreio": "AB123456789BR", "situacao_tiny": "Enviado",
        "data_postagem": "01/12/2026", "dias_transito": dias, "ultimo_evento": "Objeto em trânsito",
        "ultimo_local": "São Paulo", "status": status, "aviso": "",
    }


class TestStatusDaLinhaDeAtrasado(unittest.TestCase):
    def _linha(self, status):
        return consulta_correios._linha_de_atrasado(_item(status), tem_cliente=True, tem_status=True)

    def test_retirada_mostra_aguardando_retirada_com_selo_ambar(self):
        self.assertIn('<span class="badge badge-yellow">Aguardando retirada</span>', self._linha("aguardando_retirada"))

    def test_saiu_para_entrega_usa_selo_teal(self):
        self.assertIn('<span class="badge badge-teal">Saiu para entrega</span>', self._linha("saiu_para_entrega"))

    def test_em_transito_usa_selo_azul(self):
        self.assertIn('<span class="badge badge-blue">Em trânsito</span>', self._linha("em_transito"))

    def test_celula_de_status_fica_visivel_no_celular(self):
        linha = self._linha("aguardando_retirada")
        celula = re.search(r'<td data-label="Status"[^>]*>', linha).group(0)
        self.assertNotIn("col-secundaria", celula)

    def test_sem_coluna_de_status_nao_ha_celula(self):
        linha = consulta_correios._linha_de_atrasado(_item("em_transito"), tem_cliente=True, tem_status=False)
        self.assertNotIn('data-label="Status"', linha)


class TestStatusDoAtrasado(unittest.TestCase):
    @staticmethod
    def _objeto(retirada=False, saiu=False):
        return types.SimpleNamespace(is_retirada=retirada, saiu_para_entrega=saiu)

    def test_retirada_vence_saiu_e_trânsito(self):
        f = consulta_correios._status_do_atrasado
        self.assertEqual(f(self._objeto(retirada=True), "em_transito"), "aguardando_retirada")
        self.assertEqual(f(self._objeto(retirada=True, saiu=True), "em_transito"), "aguardando_retirada")
        self.assertEqual(f(self._objeto(saiu=True), "em_transito"), "saiu_para_entrega")
        self.assertEqual(f(self._objeto(), "em_transito"), "em_transito")


class TestChipDeAtrasadosComUrgencia(unittest.TestCase):
    @staticmethod
    def _chip_atrasados(faixa):
        return re.search(r'<button[^>]*data-filter="atrasado"[^>]*>', faixa).group(0)

    def test_so_atencao_da_baixa(self):
        for dias in (3, 4):
            self.assertIn('data-urgencia="baixa"', self._chip_atrasados(faixa_acao(2, 0, 0, dias_max_atraso=dias)))

    def test_com_algum_alto_da_media(self):
        for dias in (5, 6):
            self.assertIn('data-urgencia="media"', self._chip_atrasados(faixa_acao(2, 0, 0, dias_max_atraso=dias)))

    def test_com_algum_critico_da_alta(self):
        for dias in (7, 15):
            self.assertIn('data-urgencia="alta"', self._chip_atrasados(faixa_acao(2, 0, 0, dias_max_atraso=dias)))

    def test_sem_atrasados_nao_ha_data_urgencia(self):
        self.assertNotIn("data-urgencia", faixa_acao(0, 2, 0))
        self.assertNotIn("data-urgencia", faixa_acao(0, 0, 0))

    def test_o_chip_de_retirada_nao_leva_urgencia(self):
        faixa = faixa_acao(1, 2, 0, dias_max_atraso=9)
        chip_retirada = re.search(r'<button[^>]*data-filter="aguardando_retirada"[^>]*>', faixa).group(0)
        self.assertNotIn("data-urgencia", chip_retirada)

    def test_dashboard_repassa_o_pior_nivel(self):
        html = consulta_correios.montar_dashboard(
            atrasados=2, retiradas=0, avisos=0, nao_enviados=0, em_transito=0, entregues=0, devolvidos=0,
            dias_max_atraso=8,
        )
        self.assertIn('data-urgencia="alta"', html)


if __name__ == "__main__":
    unittest.main()
