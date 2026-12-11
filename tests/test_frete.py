"""
Suíte de testes automatizados para a camada de frete.

Todos os testes utilizam mocks (unittest.mock) sem chamadas de rede ou credenciais reais.
Compatível tanto com `pytest` quanto com `python -m unittest`.
"""
import os
import sys
import unittest
from decimal import Decimal
from unittest.mock import MagicMock, patch

import requests

# Garante que a raiz do projeto e o diretório Arquivos estejam no sys.path
_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_arquivos = os.path.join(_raiz, "Arquivos")
if _raiz not in sys.path:
    sys.path.insert(0, _raiz)
if _arquivos not in sys.path:
    sys.path.insert(0, _arquivos)

from correios import CorreiosClient, CorreiosConfig
from frete import (
    FreteAPIError,
    FreteClient,
    FreteConfig,
    FreteConnectionError,
    FreteError,
    FreteReportGenerator,
    FreteService,
    FreteServicoIndisponivelError,
    FreteTimeoutError,
    OpcaoFrete,
    normalizar_cep,
    validar_cep,
    validar_dimensoes,
)

# ============== TESTES DE CEP ==============


class TestValidarCep(unittest.TestCase):
    """Testes da validação e normalização de CEP."""

    def test_cep_valido_sem_hifen(self):
        self.assertTrue(validar_cep("05617010"))

    def test_cep_valido_com_hifen(self):
        self.assertTrue(validar_cep("05617-010"))

    def test_cep_invalido_curto(self):
        self.assertFalse(validar_cep("0561"))

    def test_cep_invalido_letras(self):
        self.assertFalse(validar_cep("abcdefgh"))

    def test_cep_vazio(self):
        self.assertFalse(validar_cep(""))

    def test_cep_none(self):
        self.assertFalse(validar_cep(None))

    def test_cep_todos_zeros(self):
        self.assertFalse(validar_cep("00000000"))

    def test_cep_com_espacos(self):
        self.assertTrue(validar_cep(" 05617010 "))

    def test_normalizar_cep_com_hifen(self):
        self.assertEqual(normalizar_cep("05617-010"), "05617010")

    def test_normalizar_cep_sem_hifen(self):
        self.assertEqual(normalizar_cep("05617010"), "05617010")

    def test_normalizar_cep_invalido_levanta_erro(self):
        with self.assertRaises(ValueError):
            normalizar_cep("abc")

    def test_normalizar_cep_vazio_levanta_erro(self):
        with self.assertRaises(ValueError):
            normalizar_cep("")


# ============== TESTES DE PARÂMETROS ==============


class TestValidarDimensoes(unittest.TestCase):
    """Testes da validação de peso e dimensões."""

    def test_dimensoes_validas(self):
        self.assertTrue(validar_dimensoes(1000, 30, 20, 10))

    def test_peso_zero(self):
        self.assertFalse(validar_dimensoes(0, 30, 20, 10))

    def test_dimensao_negativa(self):
        self.assertFalse(validar_dimensoes(1000, -1, 20, 10))

    def test_largura_zero(self):
        self.assertFalse(validar_dimensoes(1000, 30, 0, 10))

    def test_altura_zero(self):
        self.assertFalse(validar_dimensoes(1000, 30, 20, 0))

    def test_todos_positivos_minimos(self):
        self.assertTrue(validar_dimensoes(1, 1, 1, 1))


# ============== TESTES DE OPCAOFRETE ==============


class TestOpcaoFrete(unittest.TestCase):
    """Testes do modelo OpcaoFrete."""

    def test_preco_formatado(self):
        opcao = OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=True, preco=Decimal("29.90"))
        self.assertEqual(opcao.preco_formatado, "R$ 29,90")

    def test_preco_formatado_milhar(self):
        opcao = OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=True, preco=Decimal("1234.56"))
        self.assertEqual(opcao.preco_formatado, "R$ 1.234,56")

    def test_preco_formatado_none(self):
        opcao = OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=True, preco=None)
        self.assertIsNone(opcao.preco_formatado)

    def test_to_dict_disponivel(self):
        opcao = OpcaoFrete(
            codigo="03220", nome="SEDEX", disponivel=True,
            preco=Decimal("29.90"), prazo_dias=3, msg_prazo="Entrega normal"
        )
        d = opcao.to_dict()
        self.assertTrue(d["disponivel"])
        self.assertAlmostEqual(d["preco"], 29.90)
        self.assertEqual(d["prazo"], 3)
        self.assertEqual(d["preco_fmt"], "R$ 29,90")
        self.assertIsNone(d["erro"])

    def test_to_dict_indisponivel(self):
        opcao = OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=False, erro="Indisponível")
        d = opcao.to_dict()
        self.assertFalse(d["disponivel"])
        self.assertIsNone(d["preco"])
        self.assertIsNone(d["prazo"])
        self.assertEqual(d["erro"], "Indisponível")

    def test_parse_preco_valido(self):
        self.assertEqual(OpcaoFrete.parse_preco("29,90"), Decimal("29.90"))

    def test_parse_preco_com_milhar(self):
        self.assertEqual(OpcaoFrete.parse_preco("1.234,56"), Decimal("1234.56"))

    def test_parse_preco_zero(self):
        self.assertIsNone(OpcaoFrete.parse_preco("0"))

    def test_parse_preco_vazio(self):
        self.assertIsNone(OpcaoFrete.parse_preco(""))

    def test_parse_preco_invalido(self):
        self.assertIsNone(OpcaoFrete.parse_preco("abc"))

    def test_parse_prazo_inteiro(self):
        self.assertEqual(OpcaoFrete.parse_prazo(3), 3)

    def test_parse_prazo_float(self):
        self.assertEqual(OpcaoFrete.parse_prazo(3.0), 3)

    def test_parse_prazo_string(self):
        self.assertEqual(OpcaoFrete.parse_prazo("5"), 5)

    def test_parse_prazo_none(self):
        self.assertIsNone(OpcaoFrete.parse_prazo(None))

    def test_parse_prazo_invalido(self):
        self.assertIsNone(OpcaoFrete.parse_prazo("abc"))

    def test_parse_prazo_zero(self):
        self.assertIsNone(OpcaoFrete.parse_prazo(0))

    def test_parse_prazo_negativo(self):
        self.assertIsNone(OpcaoFrete.parse_prazo(-1))


# ============== TESTES DE CONFIG ==============


class TestFreteConfig(unittest.TestCase):
    """Testes da configuração de frete."""

    def test_valores_padrao(self):
        config = FreteConfig()
        self.assertEqual(config.peso_gramas, 1000)
        self.assertEqual(config.comprimento, 30)
        self.assertEqual(config.largura, 20)
        self.assertEqual(config.altura, 10)
        self.assertEqual(config.tipo_objeto, 2)
        self.assertEqual(config.timeout_segundos, 15.0)
        self.assertIn("03220", config.servicos)

    def test_cep_origem_do_env(self):
        with patch.dict(os.environ, {"CEP_ORIGEM": "01001000"}):
            config = FreteConfig(cep_origem="")
            self.assertEqual(config.cep_origem, "01001000")

    def test_cep_origem_fallback(self):
        with patch.dict(os.environ, {}, clear=True):
            config = FreteConfig(cep_origem="")
            self.assertEqual(config.cep_origem, "05617010")

    def test_repr_nao_expoe_dados_sensiveis(self):
        config = FreteConfig()
        representacao = repr(config)
        self.assertIn("FreteConfig", representacao)
        self.assertIn("peso=1000g", representacao)


# ============== TESTES DO CLIENTE HTTP ==============


class TestFreteClient(unittest.TestCase):
    """Testes da camada de comunicação HTTP (FreteClient)."""

    def _criar_client(self):
        """Helper para criar FreteClient com mocks."""
        correios_config = CorreiosConfig(id_correios="123", contrato="456", codigo_acesso="xyz")
        correios_client = CorreiosClient(config=correios_config)
        correios_client._token = "fake_token_frete"
        frete_config = FreteConfig(cep_origem="05617010")
        return FreteClient(correios_client=correios_client, config=frete_config)

    @patch("requests.get")
    def test_obter_preco_sucesso(self, mock_get):
        """Valida consulta de preço com resposta válida."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"pcFinal": "29,90", "coProduto": "03220"}
        mock_get.return_value = mock_response

        client = self._criar_client()
        resultado = client.obter_preco("01001000", "03220")

        self.assertEqual(resultado["pcFinal"], "29,90")
        mock_get.assert_called_once()
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["params"]["cepOrigem"], "05617010")
        self.assertEqual(kwargs["params"]["cepDestino"], "01001000")
        self.assertEqual(kwargs["timeout"], 15.0)

    @patch("frete.client.requests.get")
    def test_trecho_do_corpo_sem_quebra_sem_token_e_limitado(self, mock_get):
        from frete.exceptions import FreteServicoIndisponivelError

        corpo = 'erro\ncom quebra {"token":"SEGREDO123","authorization":"Bearer ABC.def-9"} ' + "x" * 400
        resposta = MagicMock()
        resposta.status_code = 400
        resposta.text = corpo
        mock_get.return_value = resposta

        with self.assertRaises(FreteServicoIndisponivelError) as ctx:
            self._criar_client().obter_prazo("01001000", "03220")
        mensagem = str(ctx.exception)
        self.assertNotIn("\n", mensagem)
        self.assertNotIn("SEGREDO123", mensagem)
        self.assertNotIn("ABC.def-9", mensagem)
        self.assertIn("***", mensagem)
        self.assertLessEqual(mensagem.count("x"), 200)

    @patch("requests.get")
    def test_obter_prazo_sucesso(self, mock_get):
        """Valida consulta de prazo com resposta válida."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"prazoEntrega": 3, "msgPrazo": "Entrega normal"}
        mock_get.return_value = mock_response

        client = self._criar_client()
        resultado = client.obter_prazo("01001000", "03220")

        self.assertEqual(resultado["prazoEntrega"], 3)
        self.assertEqual(resultado["msgPrazo"], "Entrega normal")

    @patch("requests.get")
    def test_servico_indisponivel_422(self, mock_get):
        """Valida que HTTP 422 levanta FreteServicoIndisponivelError."""
        mock_response = MagicMock()
        mock_response.status_code = 422
        mock_get.return_value = mock_response

        client = self._criar_client()
        with self.assertRaises(FreteServicoIndisponivelError):
            client.obter_preco("01001000", "03220")

    @patch("requests.get")
    def test_servico_indisponivel_400(self, mock_get):
        """Valida que HTTP 400 levanta FreteServicoIndisponivelError."""
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_get.return_value = mock_response

        client = self._criar_client()
        with self.assertRaises(FreteServicoIndisponivelError):
            client.obter_preco("01001000", "03158")

    @patch("requests.get")
    def test_timeout(self, mock_get):
        """Valida que timeout levanta FreteTimeoutError."""
        mock_get.side_effect = requests.exceptions.Timeout("Read timed out")

        client = self._criar_client()
        with self.assertRaises(FreteTimeoutError):
            client.obter_preco("01001000", "03220")

    @patch("requests.get")
    def test_connection_error(self, mock_get):
        """Valida que erro de conexão levanta FreteConnectionError."""
        mock_get.side_effect = requests.exceptions.ConnectionError("Network unreachable")

        client = self._criar_client()
        with self.assertRaises(FreteConnectionError):
            client.obter_preco("01001000", "03220")

    @patch("requests.get")
    def test_http_401_renova_token(self, mock_get):
        """Valida renovação de token após 401."""
        mock_401 = MagicMock()
        mock_401.status_code = 401

        mock_200 = MagicMock()
        mock_200.status_code = 200
        mock_200.json.return_value = {"pcFinal": "15,00"}

        mock_get.side_effect = [mock_401, mock_200]

        client = self._criar_client()
        with patch.object(client.correios_client, "gerar_token", return_value="novo_token"):
            resultado = client.obter_preco("01001000", "03220")
            self.assertEqual(resultado["pcFinal"], "15,00")

    @patch("requests.get")
    def test_http_403(self, mock_get):
        """Valida que HTTP 403 levanta FreteAPIError."""
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_get.return_value = mock_response

        client = self._criar_client()
        with self.assertRaises(FreteAPIError):
            client.obter_preco("01001000", "03220")

    @patch("requests.get")
    def test_http_429(self, mock_get):
        """Valida que HTTP 429 levanta FreteAPIError."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_get.return_value = mock_response

        client = self._criar_client()
        with self.assertRaises(FreteAPIError):
            client.obter_preco("01001000", "03220")

    @patch("requests.get")
    def test_http_500(self, mock_get):
        """Valida que HTTP 500 levanta FreteAPIError com detalhes."""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_get.return_value = mock_response

        client = self._criar_client()
        with self.assertRaises(FreteAPIError) as ctx:
            client.obter_preco("01001000", "03220")
        self.assertEqual(ctx.exception.status_code, 500)

    @patch("requests.get")
    def test_json_invalido(self, mock_get):
        """Valida que JSON inválido levanta FreteAPIError."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_get.return_value = mock_response

        client = self._criar_client()
        with self.assertRaises(FreteAPIError):
            client.obter_preco("01001000", "03220")


# ============== TESTES DO SERVIÇO ==============


class TestFreteService(unittest.TestCase):
    """Testes das regras de negócio de frete (FreteService)."""

    def _criar_service_com_mock(self):
        """Helper que cria FreteService com FreteClient mockado."""
        mock_client = MagicMock(spec=FreteClient)
        config = FreteConfig(cep_origem="05617010")
        service = FreteService(client=mock_client, config=config)
        return service, mock_client

    def test_consultar_opcoes_todas_disponiveis(self):
        """Valida consulta com todos os serviços disponíveis."""
        service, mock_client = self._criar_service_com_mock()

        mock_client.obter_preco.return_value = {"pcFinal": "29,90"}
        mock_client.obter_prazo.return_value = {"prazoEntrega": 3, "msgPrazo": None}

        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)

        self.assertEqual(len(opcoes), 3)  # SEDEX, SEDEX 10, SEDEX 12
        for opcao in opcoes:
            self.assertTrue(opcao.disponivel)
            self.assertEqual(opcao.preco, Decimal("29.90"))
            self.assertEqual(opcao.prazo_dias, 3)

    def test_consultar_opcoes_servico_indisponivel(self):
        """Valida que serviço indisponível é retornado como não disponível."""
        service, mock_client = self._criar_service_com_mock()

        mock_client.obter_preco.side_effect = FreteServicoIndisponivelError("Indisponível")

        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)

        self.assertEqual(len(opcoes), 3)
        for opcao in opcoes:
            self.assertFalse(opcao.disponivel)
            self.assertIsNotNone(opcao.erro)

    def test_prazo_sem_campo_prazoEntrega_registra_o_motivo(self):
        """Resposta 200 sem prazoEntrega: o prazo fica vazio e o motivo (campos recebidos) fica registrado."""
        service, mock_client = self._criar_service_com_mock()
        mock_client.obter_preco.return_value = {"pcFinal": "50,00"}
        mock_client.obter_prazo.return_value = {"prazoEntregaDias": 3, "msgPrazo": "x"}

        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)
        disponiveis = [o for o in opcoes if o.disponivel]
        self.assertTrue(disponiveis)
        for opcao in disponiveis:
            self.assertIsNone(opcao.prazo_dias)
            self.assertIn("prazoEntrega", opcao.prazo_erro)
            self.assertIn("prazoEntregaDias", opcao.prazo_erro)

    def test_prazo_com_erro_http_registra_o_status(self):
        from frete.exceptions import FreteAPIError

        service, mock_client = self._criar_service_com_mock()
        mock_client.obter_preco.return_value = {"pcFinal": "50,00"}
        mock_client.obter_prazo.side_effect = FreteAPIError("Limite de requisições excedido (HTTP 429)", status_code=429)

        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)
        for opcao in [o for o in opcoes if o.disponivel]:
            self.assertIsNone(opcao.prazo_dias)
            self.assertIn("429", opcao.prazo_erro)

    def test_prazo_ok_nao_tem_motivo(self):
        service, mock_client = self._criar_service_com_mock()
        mock_client.obter_preco.return_value = {"pcFinal": "50,00"}
        mock_client.obter_prazo.return_value = {"prazoEntrega": 4}

        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)
        for opcao in [o for o in opcoes if o.disponivel]:
            self.assertEqual(opcao.prazo_dias, 4)
            self.assertIsNone(opcao.prazo_erro)

    @patch("frete.client.requests.get")
    def test_prazo_400_chega_ao_prazo_erro_com_a_causa(self, mock_get):
        """Ponta a ponta: o corpo do 400 dos Correios aparece no motivo do prazo (sem preço quebrado)."""

        def fake_get(url, headers=None, params=None, timeout=None):
            resposta = MagicMock()
            if "prazo" in url:
                resposta.status_code = 400
                resposta.text = '{"msgs":["Serviço sem contrato"]}'
            else:
                resposta.status_code = 200
                resposta.json.return_value = {"pcFinal": "50,00"}
            return resposta

        mock_get.side_effect = fake_get
        correios = MagicMock()
        correios.gerar_token.return_value = "tok"
        config = FreteConfig(cep_origem="05617010")
        service = FreteService(client=FreteClient(correios_client=correios, config=config), config=config)

        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)
        disponiveis = [o for o in opcoes if o.disponivel]
        self.assertTrue(disponiveis)
        for opcao in disponiveis:
            self.assertIsNone(opcao.prazo_dias)
            self.assertIn("Serviço sem contrato", opcao.prazo_erro)

    def test_prazo_sem_campo_prazoEntrega_gera_log_info(self):
        service, mock_client = self._criar_service_com_mock()
        mock_client.obter_preco.return_value = {"pcFinal": "50,00"}
        mock_client.obter_prazo.return_value = {"prazoEntregaDias": 3}
        with self.assertLogs("frete.service", level="INFO") as logs:
            service.consultar_opcoes("01001000", intervalo_segundos=0)
        self.assertTrue(any("prazoEntregaDias" in linha for linha in logs.output))

    def test_resposta_de_prazo_que_nao_e_dict_nao_derruba_a_consulta(self):
        service, mock_client = self._criar_service_com_mock()
        mock_client.obter_preco.return_value = {"pcFinal": "50,00"}
        mock_client.obter_prazo.return_value = [1, 2, 3]
        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)
        for opcao in [o for o in opcoes if o.disponivel]:
            self.assertIsNone(opcao.prazo_dias)
            self.assertIn("list", opcao.prazo_erro)

    def test_to_dict_expoe_o_motivo_do_prazo(self):
        d = OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=True, prazo_erro="HTTP 429").to_dict()
        self.assertEqual(d["prazo_erro"], "HTTP 429")

    def test_consultar_opcoes_prazo_indisponivel(self):
        """Valida que preço disponível mas prazo indisponível ainda retorna opção."""
        service, mock_client = self._criar_service_com_mock()

        mock_client.obter_preco.return_value = {"pcFinal": "50,00"}
        mock_client.obter_prazo.side_effect = FreteServicoIndisponivelError("Prazo indisponível")

        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)

        for opcao in opcoes:
            self.assertTrue(opcao.disponivel)
            self.assertEqual(opcao.preco, Decimal("50.00"))
            self.assertIsNone(opcao.prazo_dias)

    def test_consultar_opcoes_resposta_vazia(self):
        """Valida que resposta vazia de preço retorna preço None mas disponível."""
        service, mock_client = self._criar_service_com_mock()

        mock_client.obter_preco.return_value = {"pcFinal": "0"}
        mock_client.obter_prazo.return_value = {"prazoEntrega": 2}

        opcoes = service.consultar_opcoes("01001000", intervalo_segundos=0)

        for opcao in opcoes:
            self.assertTrue(opcao.disponivel)
            self.assertIsNone(opcao.preco)

    def test_filtrar_disponiveis(self):
        """Valida filtro de opções disponíveis."""
        opcoes = [
            OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=True, preco=Decimal("29.90")),
            OpcaoFrete(codigo="03158", nome="SEDEX 10", disponivel=False, erro="Indisponível"),
            OpcaoFrete(codigo="03140", nome="SEDEX 12", disponivel=True, preco=Decimal("45.00")),
        ]
        resultado = FreteService.filtrar_disponiveis(opcoes)
        self.assertEqual(len(resultado), 2)

    def test_mais_barato(self):
        """Valida seleção da opção mais barata."""
        opcoes = [
            OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=True, preco=Decimal("29.90")),
            OpcaoFrete(codigo="03158", nome="SEDEX 10", disponivel=True, preco=Decimal("45.00")),
            OpcaoFrete(codigo="03140", nome="SEDEX 12", disponivel=True, preco=Decimal("39.00")),
        ]
        resultado = FreteService.mais_barato(opcoes)
        self.assertEqual(resultado.codigo, "03220")
        self.assertEqual(resultado.preco, Decimal("29.90"))

    def test_mais_rapido(self):
        """Valida seleção da opção mais rápida."""
        opcoes = [
            OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=True, prazo_dias=5),
            OpcaoFrete(codigo="03158", nome="SEDEX 10", disponivel=True, prazo_dias=2),
            OpcaoFrete(codigo="03140", nome="SEDEX 12", disponivel=True, prazo_dias=3),
        ]
        resultado = FreteService.mais_rapido(opcoes)
        self.assertEqual(resultado.codigo, "03158")
        self.assertEqual(resultado.prazo_dias, 2)

    def test_mais_barato_lista_vazia(self):
        """Valida que lista vazia retorna None."""
        self.assertIsNone(FreteService.mais_barato([]))

    def test_mais_rapido_lista_vazia(self):
        """Valida que lista vazia retorna None."""
        self.assertIsNone(FreteService.mais_rapido([]))

    def test_mais_barato_sem_disponiveis(self):
        """Valida que lista sem opções disponíveis retorna None."""
        opcoes = [
            OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=False),
        ]
        self.assertIsNone(FreteService.mais_barato(opcoes))

    def test_mais_rapido_sem_prazo(self):
        """Valida que opções sem prazo definido não são consideradas."""
        opcoes = [
            OpcaoFrete(codigo="03220", nome="SEDEX", disponivel=True, prazo_dias=None),
        ]
        self.assertIsNone(FreteService.mais_rapido(opcoes))


# ============== TESTES DO REPORT ==============


class TestFreteReportGenerator(unittest.TestCase):
    """Testes da geração de relatório HTML."""

    def setUp(self):
        # A gravação é atômica (.tmp + os.replace): com open simulado, não há .tmp para renomear
        patcher = patch("os.replace")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_gerar_html_sem_pedidos(self):
        """Valida geração de HTML com lista vazia (estado vazio)."""
        config = FreteConfig(cep_origem="05617010")
        generator = FreteReportGenerator(config=config)

        with patch("builtins.open", unittest.mock.mock_open()) as mock_file:
            caminho = generator.gerar_html([])
            self.assertIn("opcoes_frete.html", caminho)
            # Verifica que o arquivo foi escrito
            mock_file.assert_called()

    def test_gerar_html_com_pedidos(self):
        """Valida geração de HTML com pedidos e serviços."""
        config = FreteConfig(cep_origem="05617010")
        generator = FreteReportGenerator(config=config)

        pedidos = [{
            "numero": "1001",
            "situacao": "Aberto",
            "nome_cliente": "Teste",
            "valor": 150.0,
            "cep_destino": "01001000",
            "destino_label": "São Paulo/SP",
            "servicos": {
                "03220": {"disponivel": True, "preco": 29.9, "preco_fmt": "R$ 29,90", "prazo": 3, "msg_prazo": None, "erro": None},
                "03158": {"disponivel": False, "preco": None, "preco_fmt": None, "prazo": None, "msg_prazo": None, "erro": "Indisponível"},
                "03140": {"disponivel": False, "preco": None, "preco_fmt": None, "prazo": None, "msg_prazo": None, "erro": "Indisponível"},
            }
        }]

        with patch("builtins.open", unittest.mock.mock_open()) as mock_file:
            caminho = generator.gerar_html(pedidos)
            self.assertIn("opcoes_frete.html", caminho)

            # Verifica que o conteúdo HTML foi escrito (pelo menos uma vez)
            handle = mock_file()
            conteudo_escrito = "".join(
                call.args[0] for call in handle.write.call_args_list if call.args
            )
            self.assertIn("Pedido #1001", conteudo_escrito)
            self.assertIn("SEDEX", conteudo_escrito)
            # Ícones SVG do sprite no lugar de emojis; tema no topo; ids usados pelo JS
            self.assertIn('<symbol id="i-clock"', conteudo_escrito)
            self.assertIn('<use href="#i-map-pin">', conteudo_escrito)
            self.assertIn('class="header-tools"', conteudo_escrito)
            self.assertNotIn("position: fixed", conteudo_escrito)
            self.assertNotIn("position: fixed", self._css())
            for emoji in ("📦", "📅", "📍", "⚠️", "🌓", "📭"):
                self.assertNotIn(emoji, conteudo_escrito)
            for ident in ("valMin", "valMax", "filterCount", "data-valor", "busca", "data-busca"):
                self.assertIn(ident, conteudo_escrito)
            # A lógica do filtro vive em web/js/frete.js, que o HTML carrega
            self.assertIn("function aplicarFiltros", self._js())
            self.assertIn('<script src="web/js/frete.js?v=', conteudo_escrito)

    def test_pagina_sem_css_js_nem_handlers_inline(self):
        """CSS e JS saem em arquivos de web/: nada de <style>, <script> sem src nem atributos on...= (permite CSP script-src 'self')."""
        import re
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        self.assertNotIn("<style", html)
        # O alert_frete.js (modal de prazos) também não injeta <style>: os estilos .af-* vivem em web/css/main.css
        self.assertNotIn("createElement('style')", html)
        import pathlib
        main_css = (pathlib.Path(__file__).resolve().parents[1] / "web" / "css" / "main.css").read_text(encoding="utf-8")
        self.assertIn(".af-overlay {", main_css)
        self.assertIn(".sprite-icones {", main_css)
        self.assertEqual(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html), [])
        self.assertEqual(re.findall(r"\son[a-z]+\s*=", html), [])
        self.assertIn('<link rel="stylesheet" href="web/css/main.css?v=', html)
        self.assertIn('<link rel="stylesheet" href="web/css/frete.css?v=', html)
        self.assertIn('<script src="web/js/frete.js?v=', html)
        self.assertIn('<script src="alert_frete.js?v=', html)
        # O JS que cria HTML (estado vazio do filtro) também não pode pôr atributos on...=
        self.assertEqual(re.findall(r"\bon[a-z]+\s*=\s*[\"']", self._js()), [])

    def test_frete_css_nao_repete_tokens_do_main_css(self):
        """Os tokens de cor, raio e sombra vêm do main.css; o frete.css só declara os três tokens de selo que são dele."""
        import re
        css = self._css()
        declarados = set(re.findall(r"(--[a-z0-9-]+)\s*:", css))
        self.assertEqual(declarados, {"--color-badge-fg", "--color-badge-bg", "--color-badge-border"})

    def _renderizar(self, servicos):
        """Gera o HTML em memória (sem tocar nos arquivos da raiz) e o devolve."""
        generator = FreteReportGenerator(config=FreteConfig(cep_origem="05617010"))
        pedido = {
            "numero": "1001", "situacao": "Aberto", "nome_cliente": "Teste", "valor": 150.0,
            "cep_destino": "01001000", "destino_label": "São Paulo/SP", "servicos": servicos,
        }
        with patch("builtins.open", unittest.mock.mock_open()) as mock_file:
            generator.gerar_html([pedido])
            handle = mock_file()
            return "".join(c.args[0] for c in handle.write.call_args_list if c.args)

    @staticmethod
    def _servico(preco, prazo, **extra):
        return {"disponivel": True, "preco": preco, "preco_fmt": f"R$ {preco:.2f}".replace(".", ","),
                "prazo": prazo, "msg_prazo": None, "erro": None, **extra}

    @staticmethod
    def _css():
        """CSS próprio da página de Frete (web/css/frete.css): o HTML só o referencia, não o carrega inline."""
        import pathlib
        return (pathlib.Path(__file__).resolve().parents[1] / "web" / "css" / "frete.css").read_text(encoding="utf-8")

    @staticmethod
    def _js():
        """JS da página de Frete (web/js/frete.js)."""
        import pathlib
        return (pathlib.Path(__file__).resolve().parents[1] / "web" / "js" / "frete.js").read_text(encoding="utf-8")

    @staticmethod
    def _cartoes(html):
        """Só os cartões do celular: a tabela do PC repete os selos e o selo de situação."""
        return html[html.index('<div class="frete-cartoes"'):]

    def _renderizar_pedidos(self, lista_de_servicos):
        """HTML de um lote com um pedido por dicionário de serviços (numeração 1001, 1002...)."""
        generator = FreteReportGenerator(config=FreteConfig(cep_origem="05617010"))
        pedidos = [{
            "numero": str(1001 + i), "situacao": "Aberto", "nome_cliente": "Teste", "valor": 150.0,
            "cep_destino": "01001000", "destino_label": "São Paulo/SP", "servicos": servicos,
        } for i, servicos in enumerate(lista_de_servicos)]
        with patch("builtins.open", unittest.mock.mock_open()) as mock_file:
            generator.gerar_html(pedidos)
            return "".join(c.args[0] for c in mock_file().write.call_args_list if c.args)

    @staticmethod
    def _cards(html):
        """Conteúdo de cada cartão de serviço disponível, na ordem da página (com ou sem a classe 'barato')."""
        import re
        return re.split(r'class="servico-card disponivel[^"]*">', html)[1:]

    def test_prazo_plural_correto(self):
        html = self._renderizar({
            "03220": self._servico(30.0, 1),
            "03158": self._servico(40.0, 2),
            "03140": {"disponivel": False},
        })
        self.assertIn("1 dia útil<", html)
        self.assertNotIn("1 dias úteis", html)
        self.assertIn("2 dias úteis", html)

    def test_selos_mais_barato_e_mais_rapido(self):
        html = self._cartoes(self._renderizar({
            "03220": self._servico(20.0, 4),
            "03158": self._servico(50.0, 1),
            "03140": self._servico(35.0, 2),
        }))
        self.assertEqual(html.count("Mais barato</span>"), 1)
        self.assertEqual(html.count("Mais rápido</span>"), 1)
        self.assertEqual(html.count("servico-selo-barato"), 1)
        self.assertEqual(html.count("servico-selo-rapido"), 1)
        # Cartão disponível é neutro: sem verde de "entregue"
        self.assertNotIn("var(--color-success-bg)", html)
        self.assertNotIn("var(--color-success-text)", html)
        self.assertNotIn("var(--color-success-bg)", self._css())
        self.assertNotIn("var(--color-success-text)", self._css())

    def test_empate_no_prazo_deixa_o_mais_rapido_sem_selo(self):
        # Mesmo prazo: não há "o" mais rápido; só o mais barato leva selo
        html = self._cartoes(self._renderizar({
            "03220": self._servico(31.27, 1),
            "03158": self._servico(54.0, 1),
            "03140": {"disponivel": False},
        }))
        self.assertEqual(html.count("Mais rápido</span>"), 0)
        self.assertEqual(html.count("Mais barato</span>"), 1)
        self.assertEqual(html.count('<div class="servico-selos">'), 1)
        cards = self._cards(html)
        self.assertIn("Mais barato", cards[0])            # SEDEX (R$ 31,27)
        self.assertNotIn("Mais barato", cards[1])         # SEDEX 10 (R$ 54,00)

    def test_empate_no_prazo_com_mais_barato_em_outro_servico(self):
        html = self._cartoes(self._renderizar({
            "03220": self._servico(20.0, 3),
            "03158": self._servico(30.0, 1),
            "03140": self._servico(25.0, 1),
        }))
        self.assertEqual(html.count("Mais barato</span>"), 1)
        self.assertEqual(html.count("Mais rápido</span>"), 0)
        cards = self._cards(html)
        # Ordem por preço: SEDEX (R$ 20,00), SEDEX 12 (R$ 25,00), SEDEX 10 (R$ 30,00)
        self.assertIn("Mais barato", cards[0])
        self.assertNotIn("servico-selo", cards[1])
        self.assertNotIn("servico-selo", cards[2])

    def test_empate_no_preco_deixa_o_mais_barato_sem_selo(self):
        html = self._cartoes(self._renderizar({
            "03220": self._servico(20.0, 4),
            "03158": self._servico(20.0, 2),
            "03140": self._servico(35.0, 5),
        }))
        cards = self._cards(html)
        self.assertEqual(html.count("Mais barato</span>"), 0)
        self.assertEqual(html.count("Mais rápido</span>"), 1)
        self.assertIn("Mais rápido", cards[1])            # SEDEX 10: o único com 2 dias

    def test_selos_com_icone_diferenciado_sem_verde(self):
        html = self._renderizar({
            "03220": self._servico(20.0, 4),
            "03158": self._servico(50.0, 1),
            "03140": self._servico(35.0, 2),
        })
        self.assertIn('<path d="M20.6 13.4', html)        # etiqueta: mais barato
        self.assertIn('<path d="M13 2L3 14h9', html)      # raio: mais rápido
        self.assertNotIn("var(--color-success", html)
        self.assertNotIn("var(--color-success", self._css())

    def test_sem_selo_com_uma_unica_opcao(self):
        html = self._renderizar({
            "03220": self._servico(20.0, 2),
            "03158": {"disponivel": False},
            "03140": {"disponivel": False},
        })
        self.assertNotIn('<span class="servico-selo">', html)

    def test_indisponivel_mostra_motivo(self):
        todos = {"03220": self._servico(20.0, 2), "03158": self._servico(25.0, 2), "03140": self._servico(30.0, 2)}
        html = self._renderizar_pedidos([
            {"03220": self._servico(20.0, 2),
             "03158": {"disponivel": False, "motivo": "Sem cobertura na região"},
             "03140": {"disponivel": False, "erro": "x" * 200}},
            todos,
        ])
        self.assertIn("Sem cobertura na região", html)
        # erro longo (técnico) cai no texto padrão (sem o texto cru)
        self.assertNotIn("x" * 200, html)

    def test_indisponiveis_do_lote_viram_uma_nota_unica(self):
        html = self._renderizar({
            "03220": self._servico(20.0, 2),
            "03158": {"disponivel": False},
            "03140": {"disponivel": False},
        })
        self.assertEqual(html.count('class="servico-card'), 1)
        self.assertEqual(html.count('<p class="servicos-indisponiveis">'), 0)
        self.assertIn("SEDEX 10 e SEDEX 12 não atendem nenhum pedido deste lote.", html)
        self.assertNotIn("servico-card indisponivel", html)

    def test_indisponiveis_agrupados_em_uma_linha(self):
        todos = {"03220": self._servico(20.0, 2), "03158": self._servico(25.0, 2), "03140": self._servico(30.0, 2)}
        html = self._renderizar_pedidos([
            {"03220": self._servico(20.0, 2), "03158": {"disponivel": False}, "03140": {"disponivel": False}},
            todos,
        ])
        self.assertEqual(html.count('<p class="servicos-indisponiveis">'), 1)
        self.assertIn("Indisponíveis: SEDEX 10, SEDEX 12 (sem atendimento para esta rota)", html)

    def test_indisponivel_sem_repetir_a_palavra(self):
        import re
        todos = {"03220": self._servico(20.0, 2), "03158": self._servico(25.0, 2), "03140": self._servico(30.0, 2)}
        html = self._renderizar_pedidos([
            {"03220": self._servico(20.0, 2),
             "03158": {"disponivel": False, "motivo": "Indisponível para esta rota"},
             "03140": {"disponivel": False, "motivo": "Indisponível"}},
            todos,
        ])
        linha = re.search(r'<p class="servicos-indisponiveis">(.*?)</p>', html).group(1)
        self.assertEqual(linha.lower().count("indispon"), 1)
        self.assertEqual(linha, "Indisponíveis: SEDEX 10, SEDEX 12 (sem atendimento para esta rota)")

    def test_indisponivel_unico_formato(self):
        todos = {"03220": self._servico(20.0, 2), "03158": self._servico(25.0, 2), "03140": self._servico(30.0, 2)}
        html = self._renderizar_pedidos([
            {"03220": self._servico(20.0, 2), "03158": {"disponivel": False}, "03140": self._servico(30.0, 3)},
            todos,
        ])
        self.assertIn("Indisponível: SEDEX 10 (sem atendimento para esta rota)", html)

    def test_todos_indisponiveis_frase_unica(self):
        html = self._renderizar({c: {"disponivel": False} for c in ("03220", "03158", "03140")})
        self.assertEqual(html.count('class="servico-card'), 0)
        self.assertIn("Nenhum serviço disponível para este destino.", html)

    def test_resumo_com_menor_frete_e_prazo_longo(self):
        html = self._renderizar({
            "03220": self._servico(34.5, 5),
            "03158": self._servico(48.0, 2),
            "03140": {"disponivel": False},
        })
        self.assertIn("Pedido mostrado", html)  # lote de um pedido: singular
        self.assertIn("Menor frete do lote", html)
        self.assertIn('id="sumMenor">R$ 34,50<', html)
        self.assertIn("Com prazo acima de 3 dias", html)
        self.assertIn('data-menor="34.5" data-longo="1"', html)
        self.assertIn('id="resumo" aria-live="polite"', html)
        self.assertNotIn("Pedidos em Aberto", html)
        self.assertNotIn("Com Opções Disponíveis", html)
        self.assertIn("sumMostrados", html)  # atualizado pelo JS do filtro

    def test_resumo_sem_prazo_longo_mantem_o_cartao(self):
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        # O resumo tem sempre os 3 cartões (30ª crítica): o de prazo longo não some
        self.assertNotIn('id="sumLongoCard" hidden', html)
        self.assertIn('id="sumLongoCard">', html)

    def test_busca_por_pedido_cliente_cidade_e_cep(self):
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        self.assertIn('id="busca"', html)
        self.assertIn('class="search-input"', html)
        # Texto da busca: cliente, cidade, CEP com e sem hífen (o número do pedido vai no data-pedido)
        self.assertIn('data-pedido="1001"', html)
        self.assertIn('data-busca="Teste São Paulo/SP 01001-000 01001000"', html)
        # Atalhos: "/" foca a busca e Esc limpa
        js = self._js()
        self.assertIn("e.key === '/'", js)
        self.assertIn("e.key === 'Escape'", js)

    def test_desktop_linhas_compactas_sem_cartao_estreito(self):
        import re
        css = self._css()
        # Acima de 640px: uma linha por serviço, em coluna, na largura do cartão (sem a grade de 280px)
        # Há mais de um bloco de 641px (cabeçalho e serviços): a regra dos serviços está em um deles
        blocos = "".join(re.findall(r"@media \(min-width: 641px\) \{(.*?)\n\}", css, re.S))
        self.assertTrue(blocos)
        self.assertIn(".servicos-grid { display: flex; flex-direction: column;", blocos)
        self.assertIn("grid-template-columns: minmax(0, 1fr) 120px 150px minmax(0, 1.4fr);", blocos)
        self.assertIn("min-height: 44px;", blocos)
        self.assertNotIn("280px", css)
        # Colunas: serviço, preço, prazo e selos (à direita)
        self.assertIn(".servico-selos { grid-column: 4; grid-row: 1; justify-content: flex-end;", blocos)

    def test_mais_barato_tem_realce_de_linha(self):
        html = self._renderizar({
            "03220": self._servico(20.0, 4),
            "03158": self._servico(50.0, 1),
            "03140": self._servico(35.0, 2),
        })
        self.assertIn('class="servico-card disponivel barato"', html)
        self.assertEqual(html.count("servico-card disponivel barato"), 1)
        # Sem borda lateral de 3px: o selo "Mais barato" já basta (side-tab evitado)
        self.assertNotIn("border-left: 3px solid", html)
        self.assertNotIn("border-left: 3px solid", self._css())
        self.assertNotIn("var(--color-success", html)
        self.assertNotIn("var(--color-success", self._css())

    def test_prazo_vazio_mostra_prazo_indisponivel(self):
        from frete.report import _fmt_prazo
        self.assertEqual(_fmt_prazo(None), "Prazo indisponível")
        self.assertEqual(_fmt_prazo(0), "Prazo indisponível")
        self.assertEqual(_fmt_prazo(1), "1 dia útil")

    def test_servicos_em_duas_colunas_no_celular_continuam(self):
        self.assertIn("grid-template-columns: repeat(auto-fit, minmax(140px, 1fr))", self._css())

    def test_selo_de_situacao_so_quando_difere_do_lote(self):
        generator = FreteReportGenerator(config=FreteConfig(cep_origem="05617010"))
        servico = self._servico(20.0, 2)

        def pedido(numero, situacao):
            return {"numero": numero, "situacao": situacao, "nome_cliente": "Teste", "valor": 150.0,
                    "cep_destino": "01001000", "destino_label": "São Paulo/SP",
                    "servicos": {"03220": servico, "03158": {"disponivel": False}, "03140": {"disponivel": False}}}

        with patch("builtins.open", unittest.mock.mock_open()) as mock_file:
            generator.gerar_html([pedido("1", "Em aberto"), pedido("2", "Em aberto"), pedido("3", "Pago")])
            html = self._cartoes("".join(c.args[0] for c in mock_file().write.call_args_list if c.args))
        # Dois pedidos "Em aberto" (situação comum) não repetem o selo; só o "Pago" tem selo
        self.assertEqual(html.count('<span class="pedido-badge">'), 1)
        self.assertIn('<span class="pedido-badge">Pago</span>', html)

    def test_resumo_mobile_sem_coluna_vazia(self):
        self.assertIn("grid-template-columns: repeat(auto-fit, minmax(0, 1fr))", self._css())

    def test_skip_link_main_e_fonte_do_sistema(self):
        # Mesa Limpa: sem fonte web; a pilha do sistema vem do token --font-sans
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        self.assertIn('<a class="skip-link" href="#conteudo">Pular para os pedidos</a>', html)
        self.assertIn('<main id="conteudo" tabindex="-1">', html)
        css = self._css()
        self.assertIn("font-family: var(--font-sans);", css)
        for texto in (html, css):
            self.assertNotIn("InterVariable", texto)
            self.assertNotIn("@font-face", texto)

    def test_valor_do_pedido_em_destaque(self):
        import re
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        self.assertIn('<span class="pedido-valor">R$ 150,00</span>', html)
        regra = re.search(r"\n\s*\.pedido-valor \{([^}]*)\}", self._css())
        self.assertIsNotNone(regra)
        self.assertIn("font-weight: 600", regra.group(1))
        self.assertIn("font-size: 1rem", regra.group(1))
        self.assertIn("var(--color-text-main)", regra.group(1))

    def test_filtro_valor_estado_vazio_e_aviso(self):
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        js = self._js()
        self.assertIn('id="filtroVazio" role="status"', html)
        self.assertIn("Nenhum pedido encontrado com estes filtros.", js)
        self.assertIn("Limpar filtro", js)
        self.assertIn("limparFiltro", js)
        self.assertIn('<p class="campo-erro" id="valMax-erro" aria-live="polite"></p>', html)
        self.assertIn("O valor máximo precisa ser maior que o mínimo", js)

    def test_rotulos_e_placeholders_do_filtro(self):
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        # No celular o trecho " do pedido" fica oculto; no desktop o rótulo completo aparece
        self.assertIn('Valor mínimo<span class="so-desk"> do pedido</span> (R$)', html)
        self.assertIn('Valor máximo<span class="so-desk"> do pedido</span> (R$)', html)
        self.assertIn('placeholder="Sem mínimo"', html)
        self.assertIn('placeholder="Sem limite"', html)

    def test_celular_titulo_1_25rem_e_placeholder_curto(self):
        import re
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        bloco = re.search(r"@media \(max-width: 640px\) \{(.*?)\n\}", self._css(), re.S)
        self.assertIsNotNone(bloco)
        self.assertRegex(bloco.group(1), r"h1 \{[^}]*font-size: 1\.25rem")
        # Desktop: frase completa; celular: frase curta, escolhida por matchMedia (como o painel)
        self.assertIn('placeholder="Buscar pedido, cliente, cidade ou CEP"', html)
        self.assertIn('data-placeholder-longo="Buscar pedido, cliente, cidade ou CEP"', html)
        self.assertIn('data-placeholder-curto="Pedido, cliente, cidade ou CEP"', html)
        self.assertIn("window.matchMedia('(max-width: 640px)')", self._js())

    def test_abas_de_navegacao_como_o_painel(self):
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        self.assertIn('<nav class="nav-tabs"', html)
        self.assertIn('href="relatorio_rastreio.html" class="nav-tab"', html)
        self.assertIn("Painel</a>", html)
        self.assertIn('class="nav-tab active" aria-current="page"', html)
        self.assertIn("Opções de Frete</a>", html)
        self.assertNotIn("Voltar ao Painel Principal", html)
        self.assertIn('class="btn-theme"', html)

    def test_h1_na_rampa_do_painel(self):
        import re
        html = self._renderizar({"03220": self._servico(20.0, 2)})
        css = self._css()
        regra = re.search(r"\n\s*h1 \{([^}]*)\}", css)
        self.assertIsNotNone(regra)
        self.assertIn("font-size: 1.5rem", regra.group(1))
        self.assertNotIn("2.25rem", regra.group(1))
        self.assertNotIn("3rem", css)

    def test_celular_360px_servicos_em_duas_colunas(self):
        css = self._css()
        self.assertIn("@media (min-width: 360px) and (max-width: 640px)", css)
        self.assertIn("grid-template-columns: repeat(auto-fit, minmax(140px, 1fr))", css)
        # Abaixo de 360px volta para uma coluna, num bloco posterior ao de 2 colunas (vence na cascata)
        bloco_1col = css.index("@media (max-width: 359px)")
        self.assertIn("grid-template-columns: 1fr;", css[bloco_1col:bloco_1col + 120])
        self.assertGreater(bloco_1col, css.index("@media (min-width: 360px) and (max-width: 640px)"))

    def _gerar_com_menores(self, precos):
        """HTML com um pedido por preço mínimo informado (numeração 1001, 1002...)."""
        generator = FreteReportGenerator(config=FreteConfig(cep_origem="05617010"))
        pedidos = [{
            "numero": str(1001 + i), "situacao": "Aberto", "nome_cliente": "Teste", "valor": 150.0,
            "cep_destino": "01001000", "destino_label": "São Paulo/SP",
            "servicos": {"03220": self._servico(preco, 2), "03158": {"disponivel": False}, "03140": {"disponivel": False}},
        } for i, preco in enumerate(precos)]
        with patch("builtins.open", unittest.mock.mock_open()) as mock_file:
            generator.gerar_html(pedidos)
            return "".join(c.args[0] for c in mock_file().write.call_args_list if c.args)

    def test_menor_frete_do_lote_aponta_para_o_pedido(self):
        html = self._gerar_com_menores([30.0, 11.94, 25.0])
        # Número do pedido dentro do link (nome acessível) e cartão focável para receber o foco
        # Mesa Limpa: o rótulo tem versão longa e curta; o curto é só visual (aria-hidden) e o longo fica na árvore
        self.assertIn('<a class="summary-link" id="sumMenorLink" href="#pedido-1002">'
                      '<span class="rotulo-longo">Menor frete do lote</span>'
                      '<span class="rotulo-curto" aria-hidden="true">Menor frete</span>'
                      '<span id="sumMenorPedido"> · Pedido #1002</span></a>', html)
        # Celular: o longo sai da tela (sr-only), nunca display:none; o curto aparece; o número some
        css = self._css()
        self.assertNotIn(".rotulo-longo { display: none", css)
        self.assertIn(".rotulo-longo { position: absolute; width: 1px;", css)
        self.assertIn(".rotulo-curto { display: inline; }", css)
        self.assertIn('id="pedido-1002" tabindex="-1" data-pedido="1002"', html)
        self.assertIn("alvo.focus({ preventScroll: true })", self._js())
        self.assertIn('id="sumMenor">R$ 11,94<', html)

    def test_menor_frete_empatado_cita_todos_os_pedidos(self):
        html = self._gerar_com_menores([11.94, 30.0, 11.94])
        # Âncora vai para o primeiro empatado; o rótulo cita os demais
        self.assertIn('href="#pedido-1001"', html)
        self.assertIn('<span id="sumMenorPedido" title="Pedidos #1001 e #1003"> · 2 pedidos'
                      '<span class="sr-only">: #1001 e #1003</span></span>', html)


# ============== TESTES DE COMPATIBILIDADE ==============


class TestFormatacaoFrete(unittest.TestCase):
    def test_cep_com_oito_digitos_ganha_hifen(self):
        from frete.report import _fmt_cep

        self.assertEqual(_fmt_cep("70386040"), "70386-040")
        self.assertEqual(_fmt_cep("05617-010"), "05617-010")

    def test_cep_invalido_segue_como_veio(self):
        from frete.report import _fmt_cep

        self.assertEqual(_fmt_cep("123"), "123")
        self.assertEqual(_fmt_cep(None), "—")


class TestConsultaFreteRetrocompatibilidade(unittest.TestCase):
    """Testes de compatibilidade do script consulta_frete.py."""

    def test_importacao_modulo(self):
        """Valida que consulta_frete.py pode ser importado sem erro."""
        import consulta_frete
        self.assertTrue(hasattr(consulta_frete, "processar"))
        self.assertTrue(hasattr(consulta_frete, "buscar_pedidos_abertos"))
        self.assertTrue(hasattr(consulta_frete, "obter_cep_destino"))

    def test_funcao_processar_existe(self):
        """Valida que processar() é chamável."""
        import consulta_frete
        self.assertTrue(callable(consulta_frete.processar))


# ============== TESTES DE EXCEÇÕES ==============


class TestChamadasTinyDoFrete(unittest.TestCase):
    """O frete fala com o Tiny pelo TinyClient (timeout, novas tentativas, token mascarado)."""

    TOKEN = {"TOKEN_TINY": "tok_teste_123"}

    @staticmethod
    def _resposta(json_dados, status=200):
        resposta = MagicMock()
        resposta.status_code = status
        resposta.json.return_value = json_dados
        return resposta

    @staticmethod
    def _silencio():
        import io

        return patch("sys.stdout", new_callable=io.StringIO)

    def test_buscar_pedidos_abertos_usa_o_timeout_do_tiny(self):
        import consulta_frete
        resposta = self._resposta({"retorno": {"status": "OK", "pedidos": [], "numero_paginas": 1}})
        with patch.dict(os.environ, self.TOKEN), patch("tiny.client.requests.get", return_value=resposta) as get, self._silencio():
            consulta_frete.buscar_pedidos_abertos()
        self.assertEqual(get.call_args.kwargs.get("timeout"), consulta_frete._frete_config.timeout_segundos)

    def test_cliente_do_frete_tem_timeout_e_tentativas_limitados(self):
        import consulta_frete

        with patch.object(consulta_frete, "TinyClient") as cliente_cls:
            consulta_frete._cliente_tiny()
        config = cliente_cls.call_args.kwargs["config"]
        self.assertEqual(config.timeout_segundos, consulta_frete._frete_config.timeout_segundos)
        self.assertEqual(config.tentativas_conexao, 2)

    def test_buscar_pedidos_abertos_filtra_em_aberto_sem_rastreio(self):
        import consulta_frete

        brutos = [
            {"pedido": {"id": 1, "numero": "1", "situacao": "Aberto", "codigo_rastreamento": ""}},
            {"pedido": {"id": 2, "numero": "2", "situacao": "Aberto", "codigo_rastreamento": "AB123BR"}},
            {"pedido": {"id": 3, "numero": "3", "situacao": "Em aberto", "codigo_rastreamento": ""}},
            {"pedido": {"id": 4, "numero": "4", "situacao": "Enviado", "codigo_rastreamento": ""}},
        ]
        with patch.object(consulta_frete, "TinyClient") as cliente_cls, self._silencio():
            cliente_cls.return_value.pesquisar_todos_pedidos.return_value = brutos
            resultado = consulta_frete.buscar_pedidos_abertos()
        self.assertEqual([p["numero"] for p in resultado], ["1", "3"])

    def test_obter_cep_destino_usa_o_cliente_do_tiny(self):
        import consulta_frete

        with patch.object(consulta_frete, "TinyClient") as cliente_cls, self._silencio():
            cliente_cls.return_value.obter_pedido.return_value = {"retorno": {"status": "NOK"}}
            resultado = consulta_frete.obter_cep_destino(77)
        cliente_cls.return_value.obter_pedido.assert_called_once_with(77)
        self.assertEqual(resultado, (None, "", ""))

    def test_erro_do_tiny_levanta_excecao(self):
        import consulta_frete

        erro = {"retorno": {"status": "Erro", "erros": [{"erro": "Token inválido"}]}}
        with patch.dict(os.environ, self.TOKEN), patch(
            "tiny.client.requests.get", return_value=self._resposta(erro)
        ), self._silencio():
            with self.assertRaises(consulta_frete.ErroTiny):
                consulta_frete.buscar_pedidos_abertos()

    def test_erro_do_tiny_nao_apaga_pagina_de_frete(self):
        import consulta_frete

        erro = {"retorno": {"status": "Erro", "erros": [{"erro": "Token inválido"}]}}
        report = MagicMock()
        with patch.dict(os.environ, self.TOKEN), patch(
            "tiny.client.requests.get", return_value=self._resposta(erro)
        ), patch.object(consulta_frete, "CorreiosClient"), patch.object(consulta_frete, "FreteClient"), patch.object(
            consulta_frete, "FreteService"
        ), patch.object(consulta_frete, "FreteReportGenerator", return_value=report), self._silencio():
            consulta_frete.processar()
        report.gerar_html.assert_not_called()

    def test_timeout_do_tiny_nao_apaga_pagina_de_frete(self):
        import consulta_frete
        from tiny.exceptions import TinyTimeoutError

        report = MagicMock()
        with patch.object(consulta_frete, "TinyClient") as cliente_cls, patch.object(
            consulta_frete, "CorreiosClient"
        ), patch.object(consulta_frete, "FreteClient"), patch.object(consulta_frete, "FreteService"), patch.object(
            consulta_frete, "FreteReportGenerator", return_value=report
        ), self._silencio():
            cliente_cls.return_value.pesquisar_todos_pedidos.side_effect = TinyTimeoutError("demorou")
            consulta_frete.processar()
        report.gerar_html.assert_not_called()

    def test_nao_retornou_registros_gera_pagina_vazia(self):
        import consulta_frete

        vazio = {"retorno": {"status": "Erro", "erros": [{"erro": "A consulta não retornou registros"}]}}
        report = MagicMock()
        with patch.dict(os.environ, self.TOKEN), patch(
            "tiny.client.requests.get", return_value=self._resposta(vazio)
        ), patch.object(consulta_frete, "CorreiosClient"), patch.object(consulta_frete, "FreteClient"), patch.object(
            consulta_frete, "FreteService"
        ), patch.object(consulta_frete, "FreteReportGenerator", return_value=report), patch.object(
            consulta_frete, "ler_contagem_atrasados", return_value=None
        ), patch.object(consulta_frete, "ler_urgencia_atrasados", return_value=""), self._silencio():
            consulta_frete.processar()
        report.gerar_html.assert_called_once_with([], atrasados=None, urgencia="")


class TestFreteExceptions(unittest.TestCase):
    """Testes da hierarquia de exceções."""

    def test_hierarquia_frete_error(self):
        self.assertTrue(issubclass(FreteAPIError, FreteError))
        self.assertTrue(issubclass(FreteConnectionError, FreteError))
        self.assertTrue(issubclass(FreteTimeoutError, FreteError))
        self.assertTrue(issubclass(FreteServicoIndisponivelError, FreteError))

    def test_frete_api_error_atributos(self):
        err = FreteAPIError("teste", status_code=500, detalhes="Internal")
        self.assertEqual(err.status_code, 500)
        self.assertEqual(err.detalhes, "Internal")
        self.assertEqual(str(err), "teste")


if __name__ == "__main__":
    unittest.main()
