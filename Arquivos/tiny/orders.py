"""Serviço de gerenciamento e regras de negócio de pedidos do Tiny ERP."""
import csv
import logging
import os

from .client import TinyClient
from .config import TinyConfig
from .models import PedidoTiny

logger = logging.getLogger("tiny.orders")


class TinyOrderService:
    """Aplica as regras de negócio de pedidos, filtragens e exportação de relatórios."""

    def __init__(self, client: TinyClient | None = None, config: TinyConfig | None = None):
        self.config = config or TinyConfig()
        self._client = client

    @property
    def client(self) -> TinyClient:
        """Obtém o cliente HTTP sob demanda."""
        if self._client is None:
            self._client = TinyClient(config=self.config)
        return self._client

    @staticmethod
    def filtrar_pedidos_para_rastreio(pedidos: list[PedidoTiny]) -> list[PedidoTiny]:
        """
        Filtra os pedidos relevantes para rastreamento nos Correios:
        1. Possui código de rastreamento preenchido.
        2. Situação diferente de 'ENTREGUE' e 'CANCELADO' (case insensitive).
        3. Código de rastreamento iniciando com 'A' (padrão Correios PAC/SEDEX).
        """
        pedidos_filtrados: list[PedidoTiny] = []
        for p in pedidos:
            rastreio = (p.codigo_rastreamento or "").strip()
            situacao = (p.situacao or "").strip().upper()

            if rastreio and situacao not in ["ENTREGUE", "CANCELADO"] and rastreio.startswith("A"):
                pedidos_filtrados.append(p)

        logger.info(
            "Filtragem concluída: %d pedidos mantidos de um total de %d",
            len(pedidos_filtrados),
            len(pedidos),
        )
        return pedidos_filtrados

    @staticmethod
    def filtrar_entregues_para_recuperacao(pedidos: list[PedidoTiny]) -> list[PedidoTiny]:
        """Pedidos 'ENTREGUE' (sem diferenciar maiúsculas) com rastreio dos Correios (começa com 'A', sem espaços).

        O painel não acompanha esses pedidos; a recuperação consulta a entrega deles para a estatística por estado.
        """
        return [
            p
            for p in pedidos
            if (p.situacao or "").strip().upper() == "ENTREGUE" and (p.codigo_rastreamento or "").strip().startswith("A")
        ]

    def exportar_entregues_csv(self, pedidos: list[PedidoTiny], caminho_saida: str) -> tuple[str, int]:
        """Grava os pedidos entregues (mesmas 4 colunas de `exportar_csv`), com cada rastreio uma vez só.

        A gravação é atômica (`.tmp` + `os.replace`) e o rastreio sai sem espaços.
        """
        vistos: set[str] = set()
        linhas: list[list[str]] = []
        for p in self.filtrar_entregues_para_recuperacao(pedidos):
            rastreio = (p.codigo_rastreamento or "").strip()
            if rastreio in vistos:
                continue
            vistos.add(rastreio)
            linhas.append([p.numero, p.situacao, rastreio, p.cliente])

        os.makedirs(os.path.dirname(os.path.abspath(caminho_saida)), exist_ok=True)
        temporario = f"{caminho_saida}.tmp"
        try:
            with open(temporario, mode="w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Número do Pedido no Tiny", "Situação", "Código de Rastreio", "Cliente"])
                writer.writerows(linhas)
            os.replace(temporario, caminho_saida)
        except Exception:
            if os.path.exists(temporario):
                os.remove(temporario)
            raise
        logger.info("Lista de entregues gerada em '%s' com %d registros.", caminho_saida, len(linhas))
        return caminho_saida, len(linhas)

    def exportar_csv(
        self,
        pedidos: list[PedidoTiny],
        caminho_saida: str | None = None,
    ) -> tuple[str, int]:
        """
        Exporta a lista de pedidos filtrados para o arquivo CSV de compatibilidade.
        
        Mantém as três colunas originais ('Número do Pedido no Tiny', 'Situação', 'Código de Rastreio')
        e acrescenta 'Cliente' ao final, para quem lê o CSV por posição.
        """
        if not caminho_saida:
            pasta_arquivos = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            caminho_saida = os.path.join(pasta_arquivos, "rastreios_tiny.csv")

        # Garante diretório pai existente
        os.makedirs(os.path.dirname(os.path.abspath(caminho_saida)), exist_ok=True)

        pedidos_validos = self.filtrar_pedidos_para_rastreio(pedidos)

        with open(caminho_saida, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["Número do Pedido no Tiny", "Situação", "Código de Rastreio", "Cliente"])

            for p in pedidos_validos:
                writer.writerow([p.numero, p.situacao, p.codigo_rastreamento, p.cliente])

        logger.info("Arquivo CSV gerado com sucesso em '%s' com %d registros.", caminho_saida, len(pedidos_validos))
        return caminho_saida, len(pedidos_validos)
