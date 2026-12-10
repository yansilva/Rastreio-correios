"""Modelos de dados para eventos e status de rastreamento dos Correios."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


def _textos(dados: Any) -> dict[str, str]:
    """Campos de um endereço como vieram dos Correios: só os preenchidos, sempre como texto."""
    if not isinstance(dados, dict):
        return {}
    return {chave: str(valor) for chave, valor in dados.items() if valor not in (None, "")}


@dataclass
class EventoRastreio:
    """Representa um evento individual no ciclo de vida de uma encomenda."""
    dt_hr_criado: str
    descricao: str
    detalhe: str = ""
    cidade: str = ""
    uf: str = ""
    codigo: str = ""
    tipo: str = ""
    # True quando um "Favor desconsiderar" (EST/11) seguinte desfaz este evento: continua na lista, mas não conta
    desconsiderado: bool = False
    # Tipo da unidade do evento (ex.: "Agência dos Correios") e o endereço completo dela, como vieram
    # (logradouro, numero, complemento, bairro, cidade, uf, cep; só os preenchidos). `local` segue "Cidade/UF"
    unidade_tipo: str = ""
    endereco: dict[str, str] = field(default_factory=dict)

    @property
    def local(self) -> str:
        """Formata 'Cidade/UF' de forma consistente."""
        return f"{self.cidade}/{self.uf}".strip("/")

    @classmethod
    def de_dicionario(cls, dados: dict[str, Any]) -> "EventoRastreio":
        """Cria uma instância a partir do payload de evento da API dos Correios."""
        unidade = dados.get("unidade") or {}
        endereco = unidade.get("endereco") or {}
        return cls(
            dt_hr_criado=dados.get("dtHrCriado", ""),
            descricao=dados.get("descricao", ""),
            detalhe=dados.get("detalhe", ""),
            cidade=endereco.get("cidade", ""),
            uf=endereco.get("uf", ""),
            codigo=dados.get("codigo", ""),
            tipo=dados.get("tipo", ""),
            unidade_tipo=str(unidade.get("tipo") or ""),
            endereco=_textos(endereco),
        )


@dataclass
class ObjetoRastreio:
    """Resultado estruturado e classificado do rastreamento de um objeto."""
    codigo: str
    eventos: list[EventoRastreio] = field(default_factory=list)
    status_categoria: str = "nao_enviado"  # 'entregue', 'devolvido', 'em_transito', 'nao_enviado'
    is_entregue: bool = False
    is_devolvido: bool = False
    is_postado: bool = False
    is_retirada: bool = False
    # Onde retirar: o endereço da unidade do evento que decidiu a retirada (o status mais recente com
    # retirada), como veio dos Correios: "tipo" (da unidade, ex.: "Agência dos Correios"), logradouro, numero,
    # complemento (às vezes), bairro, cidade, uf e cep. Vazio quando is_retirada é falso ou o evento não traz endereço
    retirada_local: dict[str, str] = field(default_factory=dict)
    # True quando o evento de status mais recente é "saiu para entrega ao destinatário" (avisos não contam);
    # nunca para entregue ou devolvido. Continua em 'em_transito' (o pedido pode estar atrasado)
    saiu_para_entrega: bool = False
    # Texto do aviso mais recente dos Correios (aviso não muda o status); '' quando não há
    aviso_texto: str = ""
    # Data (ISO, como vem da API) do aviso mais recente; '' quando não há
    aviso_data: str = ""
    data_postagem_dt: datetime | None = None
    data_entrega_dt: datetime | None = None
    data_devolucao_dt: datetime | None = None
    ultimo_evento_desc: str = ""
    ultimo_local: str = ""
    # Data prevista de entrega que os Correios informam (`dtPrevista`); None quando ausente ou inválida
    dt_prevista: datetime | None = None
    # Serviço contratado (`tipoPostal.categoria`, ex.: "SEDEX") e a sigla dele (`tipoPostal.sigla`, ex.: "AE")
    servico: str = ""
    servico_sigla: str = ""


@dataclass
class PedidoAtrasado:
    """Representa um pedido em trânsito com dias decorridos acima do limite."""
    pedido: str
    rastreio: str
    situacao_tiny: str
    data_postagem: str
    dias_transito: int
    urgencia_label: str  # 'CRÍTICO', 'ALTO', 'ATENÇÃO'
    urgencia_class: str  # 'urgencia-alta', 'urgencia-media', 'urgencia-baixa'
    ultimo_evento: str
    ultimo_local: str
    status: str
