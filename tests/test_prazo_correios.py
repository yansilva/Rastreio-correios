"""Prazo prometido pelos Correios: leitura no objeto rastreado e primeira data prevista no fluxo da consulta."""
import io
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_arquivos = os.path.join(_raiz, "Arquivos")
for _caminho in (_raiz, _arquivos):
    if _caminho not in sys.path:
        sys.path.insert(0, _caminho)

import consulta_correios  # noqa: E402
from correios import historico_entregas as hist  # noqa: E402
from correios.tracking import TrackingService  # noqa: E402


def rodar_consulta_real(pasta: str, respostas: dict) -> bool:
    """Roda `processar(usar_cache=False)` só dentro de `pasta`, com dublês no lugar de rede e pausas.

    `respostas` mapeia rastreio -> payload bruto dos Correios (ou None). Nada é gravado fora de `pasta`.
    """
    config = MagicMock()
    config.return_value.credenciais_preenchidas.return_value = True
    with (
        patch.object(consulta_correios, "CorreiosConfig", config),
        patch.object(consulta_correios, "CorreiosClient", MagicMock()),
        patch.object(consulta_correios, "obter_token", MagicMock()),
        patch.object(consulta_correios.time, "sleep", MagicMock()),
        patch.object(consulta_correios, "consultar_objeto", lambda rastreio, token=None, cliente=None: respostas.get(rastreio)),
        patch("sys.stdout", new_callable=io.StringIO),
    ):
        return consulta_correios.processar(usar_cache=False, pasta_dados=pasta, pasta_saida=pasta)


class TestPrazoDoObjeto(unittest.TestCase):
    def test_le_data_prevista_e_servico(self):
        dados = {
            "dtPrevista": "2026-12-16T23:59:59",
            "tipoPostal": {"categoria": "SEDEX", "sigla": "AE", "descricao": "SEDEX CONTRATO"},
            "eventos": [{"codigo": "PO", "tipo": "01", "descricao": "Objeto postado", "dtHrCriado": "2026-12-10T10:00:00"}],
        }
        objeto = TrackingService.processar_objeto("AE1BR", dados)
        self.assertEqual(objeto.dt_prevista, datetime(2026, 12, 16, 23, 59, 59))
        self.assertEqual((objeto.servico, objeto.servico_sigla), ("SEDEX", "AE"))

    def test_prazo_ausente_ou_invalido_fica_vazio(self):
        evento = {"codigo": "PO", "tipo": "01", "descricao": "Objeto postado", "dtHrCriado": "2026-12-10T10:00:00"}
        for prevista in (None, "", "amanhã", 123):
            for tipo in (None, "SEDEX", {}):
                objeto = TrackingService.processar_objeto(
                    "AE1BR", {"dtPrevista": prevista, "tipoPostal": tipo, "eventos": [evento]}
                )
                self.assertIsNone(objeto.dt_prevista)
                self.assertEqual((objeto.servico, objeto.servico_sigla), ("", ""))


class TestPrimeiraPrevistaNaConsulta(unittest.TestCase):
    def test_acompanhado_guarda_a_primeira_data_prevista(self):
        agora = datetime.now().replace(microsecond=0)
        em_transito = {"dtPrevista": "2030-01-09T23:59:59", "eventos": [
            {"codigo": "PO", "tipo": "01", "descricao": "Objeto postado", "dtHrCriado": (agora - timedelta(days=1)).isoformat()}]}
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "rastreios_tiny.csv").write_text(
                "Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n1,Enviado,AE1BR,Fulano\n", encoding="utf-8")
            hist.salvar(os.path.join(pasta, hist.ARQUIVO), {**hist._estrutura_vazia(), "acompanhados": {
                "AE1BR": {"pedido": "1", "cliente": "Fulano", "situacao_tiny": "Enviado", "dt_prevista": "2030-01-05T23:59:59"}}})
            self.assertTrue(rodar_consulta_real(pasta, {"AE1BR": em_transito}))
            salvo = hist.carregar(os.path.join(pasta, hist.ARQUIVO))
        self.assertEqual(salvo["acompanhados"]["AE1BR"]["dt_prevista"], "2030-01-05T23:59:59")

    def test_entrega_usa_a_primeira_data_prevista(self):
        agora = datetime.now().replace(microsecond=0)
        entregue = {"dtPrevista": "2030-01-09T23:59:59", "eventos": [
            {"codigo": "BDE", "tipo": "01", "descricao": "Objeto entregue", "dtHrCriado": (agora - timedelta(hours=2)).isoformat(),
             "unidade": {"endereco": {"cidade": "SALVADOR", "uf": "BA"}}},
            {"codigo": "PO", "tipo": "01", "descricao": "Objeto postado", "dtHrCriado": (agora - timedelta(days=3)).isoformat()}]}
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "rastreios_tiny.csv").write_text(
                "Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n1,Enviado,AE1BR,Fulano\n", encoding="utf-8")
            hist.salvar(os.path.join(pasta, hist.ARQUIVO), {**hist._estrutura_vazia(), "acompanhados": {
                "AE1BR": {"pedido": "1", "cliente": "Fulano", "situacao_tiny": "Enviado", "dt_prevista": "2030-01-05T23:59:59"}}})
            self.assertTrue(rodar_consulta_real(pasta, {"AE1BR": entregue}))
            item = hist.carregar(os.path.join(pasta, hist.ARQUIVO))["entregas"]["AE1BR"]
        self.assertEqual((item["dt_prevista"], item["uf"]), ("2030-01-05T23:59:59", "BA"))


if __name__ == "__main__":
    unittest.main()
