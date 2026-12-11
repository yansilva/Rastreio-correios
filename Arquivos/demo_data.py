"""Gerador de dados sintéticos de demonstração para portfólio e testes locais.

Permite testar o painel completo (filtros, busca, tema escuro, linha do tempo e relatório de atrasados)
sem credenciais do Tiny ERP nem dos Correios. Os pedidos são fictícios, no formato do Tiny (CSV) e da API
dos Correios (cache); as páginas saem do mesmo `processar` do painel real, então a demo nunca diverge dele.
"""
import csv
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

# Garante que o diretório Arquivos/ esteja no PYTHONPATH (importável fora do script)
_DIR_ARQUIVOS = str(Path(__file__).resolve().parent)
if _DIR_ARQUIVOS not in sys.path:
    sys.path.insert(0, _DIR_ARQUIVOS)

import consulta_correios  # noqa: E402
from correios import historico_entregas  # noqa: E402
from correios.cache import gravar_texto, salvar_cache  # noqa: E402
from correios.navegacao import ler_contagem_atrasados, ler_urgencia_atrasados  # noqa: E402
from correios.pagina_entregues import ARQUIVO_ENTREGUES  # noqa: E402
from frete.config import FreteConfig  # noqa: E402
from frete.report import FreteReportGenerator  # noqa: E402

# Obtém a raiz do projeto
BASE_DIR = Path(__file__).resolve().parent.parent

ARQUIVOS_REAIS = (consulta_correios.CACHE_ARQUIVO, consulta_correios.CSV_ENTRADA, "entregas_historico.json")

ARQUIVO_FRETE = FreteConfig().relatorio_html
_CORPO = re.compile(r"<body(?=[\s>])")

ETIQUETA = (0, "FC", "82", "Etiqueta emitida", "BR", "Aguardando postagem pelo remetente")
# Etiqueta emitida há 4 dias com o Tiny dizendo "enviado": o painel mostra "Sem postagem"
ETIQUETA_ANTIGA = (96, "FC", "82", "Etiqueta emitida", "BR", "Aguardando postagem pelo remetente")
POSTADO = "Objeto postado"
TRANSFERENCIA = "Objeto em transferência - por favor aguarde"
AVISO_PRAZO = "Sua entrega ou retirada nos Correios pode levar mais tempo do que o previsto"

# Agência fictícia (rua, número e CEP inventados) da retirada do pedido 41728
AGENCIA_FICTICIA = {
    "tipo": "Agência dos Correios",
    "endereco": {
        "logradouro": "RUA DAS ACACIAS", "numero": "100", "complemento": "LOJA 2", "bairro": "CENTRO",
        "cidade": "SAO PAULO", "uf": "SP", "cep": "01000000",
    },
}

# Cada pedido: (número, rastreio, cliente, situação no Tiny, eventos do mais novo ao mais antigo).
# Evento: (horas atrás, código, tipo, descrição, "CIDADE/UF", detalhe[, unidade]). Códigos reais da API dos Correios.
PEDIDOS = [
    ("41732", "BR112233445BR", "Roberto Albuquerque", "Enviado", [  # atrasado (8 dias desde a postagem)
        (120, "RO", "01", TRANSFERENCIA, "RECIFE/PE", ""),
        (192, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41738", "BR778899001BR", "Eduardo Prado", "Enviado", [  # atrasado no nível Alto (6 dias desde a postagem)
        (30, "DO", "01", TRANSFERENCIA, "CAMPINAS/SP", ""),
        (144, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41741", "NL556644221BR", "Patrícia Lemos", "Enviado", [  # atrasado com aviso dos Correios (4 dias)
        (2, "FC", "08", AVISO_PRAZO, "CURITIBA/PR", ""),
        (30, "DO", "01", TRANSFERENCIA, "CURITIBA/PR", ""),
        (100, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41699", "AD100000009BR", "Gustavo Pires", "Enviado", [ETIQUETA_ANTIGA]),  # sem postagem
    ("41728", "AD556677889BR", "Juliana Mendes", "Enviado", [  # aguardando retirada
        (20, "LDI", "01", "Objeto aguardando retirada no endereço indicado", "SAO PAULO/SP",
         "Prazo de permanência: 7 dias corridos", AGENCIA_FICTICIA),
        (55, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41733", "AD112233445BR", "Marina Costa", "Enviado", [  # saiu para entrega
        (1, "OEC", "01", "Objeto saiu para entrega ao destinatário", "SAO PAULO/SP",
         "É preciso ter alguém no endereço para receber o carteiro"),
        (40, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41745", "NL987654321BR", "Fernanda Oliveira", "Enviado", [  # com aviso dos Correios
        (2, "FC", "08", "Sua entrega ou retirada nos Correios pode levar mais tempo do que o previsto",
         "BELO HORIZONTE/MG", ""),
        (30, "DO", "01", TRANSFERENCIA, "BELO HORIZONTE/MG", ""),
        (60, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41719", "NL443322110BR", "Paulo Ricardo", "Devolvido", [  # a caminho de volta ao remetente
        (3, "OEC", "09", "Objeto saiu para entrega ao remetente", "RIO DE JANEIRO/RJ",
         "Endereço com numeração inexistente"),
        (100, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41755", "NL123456789BR", "Carlos Eduardo Lima", "Entregue", [  # entregue hoje
        (-1, "BDE", "01", "Objeto entregue ao destinatário", "CURITIBA/PR", ""),
        (30, "DO", "01", TRANSFERENCIA, "SAO PAULO/SP", ""),
        (50, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41710", "BR998877665BR", "Beatriz Martins", "Enviado", [  # entregue, mas o Tiny ainda diz "enviado"
        (-1, "BDE", "01", "Objeto entregue ao destinatário", "FLORIANOPOLIS/SC", ""),
        (40, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41701", "AD332211009BR", "Lucas Silveira", "Enviado", [  # em trânsito
        (3, "DO", "01", TRANSFERENCIA, "BRASILIA/DF", ""),
        (30, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41763", "AD896561063BR", "Mariana Souza", "Enviado", [  # em trânsito
        (5, "DO", "01", TRANSFERENCIA, "RIO DE JANEIRO/RJ", ""),
        (50, "PO", "01", POSTADO, "SAO PAULO/SP", ""),
    ]),
    ("41695", "AD100000001BR", "Camila Nogueira", "Pronto para envio", [ETIQUETA]),  # não enviados
    ("41690", "AD100000002BR", "Thiago Barbosa", "Pronto para envio", [ETIQUETA]),
    ("41685", "AD100000003BR", "Renata Duarte", "Pronto para envio", [ETIQUETA]),
]


def _evento_api(agora: datetime, evento: tuple) -> dict:
    """Evento da demonstração no formato da API dos Correios. Horas negativas = hoje, logo depois da meia-noite."""
    horas, codigo, tipo, descricao, local, detalhe, *resto = evento
    unidade_extra = resto[0] if resto else {}
    if horas < 0:
        # Entrega de hoje: 1 h atrás, sem passar da meia-noite (o painel só mostra entregues do dia)
        quando = max(agora - timedelta(hours=1), agora.replace(hour=0, minute=1, second=0))
    else:
        quando = agora - timedelta(hours=horas)
    cidade, _, uf = local.partition("/")
    unidade = {**unidade_extra, "endereco": {"cidade": cidade, "uf": uf, **unidade_extra.get("endereco", {})}}
    return {
        "codigo": codigo,
        "tipo": tipo,
        "dtHrCriado": quando.replace(microsecond=0).isoformat(),
        "descricao": descricao,
        "detalhe": detalhe,
        "unidade": unidade,
    }


def _entrega_do_historico(
    pedido: str, cliente: str, cidade: str, entregue: datetime, dias_viagem: int, dias_alem: int
) -> dict:
    """Entrega no formato da versão 2. `dias_alem` > 0: chegou esse tanto de dias depois do dia previsto."""
    rastreio = f"BR9{pedido}BR"
    prevista = (entregue - timedelta(days=dias_alem)).replace(hour=23, minute=59, second=59, microsecond=0)
    registrado = entregue.isoformat(timespec="seconds")
    return {
        "pedido": pedido, "cliente": cliente, "rastreio": rastreio, "cidade": cidade,
        "uf": cidade.rpartition("/")[2],
        "postado_em": (entregue - timedelta(days=dias_viagem)).isoformat(timespec="seconds"),
        "entregue_em": registrado, "chegada_em": registrado,
        "dt_prevista": prevista.isoformat(timespec="seconds"),
        "servico": "SEDEX", "servico_sigla": "AE", "registrado_em": registrado,
    }


def _gravar_historico_demo(pasta: str, agora: datetime) -> None:
    """Histórico de entregas da demonstração (versão 2): semana anterior mais o atraso por estado.

    Na seção "Estados com atraso recorrente": BA com 6 entregas e 3 fora do prazo (recorrente), MG com 6 e 1
    (abaixo do limite) e PE com 2 (poucas). As 3 entregas da semana anterior chegam no prazo e contam em SP,
    MG e BA. Os demais pedidos têm de 3 a 7 semanas, fora das duas semanas da aba, então sem nome de cliente.
    """
    segunda_anterior = (agora - timedelta(days=agora.weekday() + 7)).replace(hour=0, minute=0, second=0, microsecond=0)
    entregas = {}
    for pedido, cliente, cidade, dia, hora, dias_viagem in (
        ("41622", "Helena Duarte", "SAO PAULO/SP", 1, 10, 2),
        ("41617", "Otávio Ramos", "BELO HORIZONTE/MG", 2, 15, 4),
        ("41609", "Larissa Teixeira", "SALVADOR/BA", 3, 9, 6),
    ):
        entregue = segunda_anterior + timedelta(days=dia, hours=hora)
        # A entrega de São Paulo chegou 1 dia depois do previsto: a semana anterior mostra um selo "+1 dia"
        alem = 1 if pedido == "41622" else 0
        entregas[f"BR9{pedido}BR"] = _entrega_do_historico(pedido, cliente, cidade, entregue, dias_viagem, alem)
    # (pedido, cidade, dias atrás, dias de viagem, dias além do prazo)
    for pedido, cidade, atras, viagem, alem in (
        ("41501", "SALVADOR/BA", 20, 7, 2), ("41502", "SALVADOR/BA", 33, 8, 3), ("41503", "FEIRA DE SANTANA/BA", 47, 9, 1),
        ("41504", "SALVADOR/BA", 26, 5, 0), ("41505", "ILHEUS/BA", 40, 6, 0),
        ("41511", "BELO HORIZONTE/MG", 22, 6, 2), ("41512", "UBERLANDIA/MG", 18, 4, 0), ("41513", "BELO HORIZONTE/MG", 30, 3, 0),
        ("41514", "CONTAGEM/MG", 38, 5, 0), ("41515", "JUIZ DE FORA/MG", 52, 4, 0),
        ("41521", "RECIFE/PE", 25, 8, 2), ("41522", "RECIFE/PE", 44, 6, 0),
    ):
        entregue = (agora - timedelta(days=atras)).replace(minute=0, second=0, microsecond=0)
        entregas[f"BR9{pedido}BR"] = _entrega_do_historico(pedido, "", cidade, entregue, viagem, alem)
    historico_entregas.salvar(
        os.path.join(pasta, historico_entregas.ARQUIVO),
        {"versao": 2, "acompanhados": {}, "entregas": entregas,
         "recuperacao": {"tentativas": {}, "sem_entrega": [], "feitos": 0, "restantes": 0}},
    )


def _pedidos_de_frete_ficticios() -> list[dict]:
    """Pedidos em aberto fictícios para a página de Frete; o primeiro tem prazo acima de 3 dias úteis."""

    def servico(preco: float, prazo: int) -> dict:
        return {"disponivel": True, "preco": preco, "preco_fmt": f"R$ {preco:.2f}".replace(".", ","),
                "prazo": prazo, "msg_prazo": None, "erro": None}

    # Casos da página: SEDEX 12 (03140) não atende nenhum pedido (nota única); no 41774 o SEDEX 10 é exceção e sobra um
    # serviço só (sem selo); 41776 tem serviços diferentes (Mais barato e Mais rápido); 41778 tem a Melhor opção; 41779 empata
    nao = {"disponivel": False}
    return [
        {"numero": "41774", "situacao": "Aberto", "nome_cliente": "Rafael Moura", "valor": 289.9,
         "cep_destino": "69900000", "destino_label": "Rio Branco/AC",
         "servicos": {"03220": servico(78.4, 5), "03158": nao, "03140": nao}},
        {"numero": "41776", "situacao": "Aberto", "nome_cliente": "Sandra Pacheco", "valor": 159.0,
         "cep_destino": "30140071", "destino_label": "Belo Horizonte/MG",
         "servicos": {"03220": servico(32.5, 2), "03158": servico(48.7, 1), "03140": nao}},
        {"numero": "41778", "situacao": "Aberto", "nome_cliente": "Bruno Tavares", "valor": 412.0,
         "cep_destino": "22240110", "destino_label": "Rio de Janeiro/RJ",
         "servicos": {"03220": servico(21.9, 1), "03158": servico(35.4, 2), "03140": nao}},
        {"numero": "41779", "situacao": "Aberto", "nome_cliente": "Camila Rocha", "valor": 98.5,
         "cep_destino": "40020000", "destino_label": "Salvador/BA",
         "servicos": {"03220": servico(27.0, 2), "03158": servico(27.0, 2), "03140": nao}},
    ]


def _gravar_dados_ficticios(pasta: str, agora: datetime) -> None:
    """CSV do Tiny e cache dos Correios fictícios, na pasta de dados da demonstração."""
    with open(os.path.join(pasta, consulta_correios.CSV_ENTRADA), mode="w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["Número do Pedido no Tiny", "Situação", "Código de Rastreio", "Cliente"])
        for pedido, rastreio, cliente, situacao, _ in PEDIDOS:
            escritor.writerow([pedido, situacao, rastreio, cliente])
    def prevista_em(dias: int) -> str:
        return (agora + timedelta(days=dias)).replace(hour=23, minute=59, second=59, microsecond=0).isoformat()

    # Os quatro casos da coluna "Prazo dos Correios" em Atrasados: passou 2 dias (41732), vence hoje (41738),
    # sem data prevista (41741); os demais ainda estão no prazo (previsto para daqui a 3 dias)
    prevista_por_pedido = {"41732": prevista_em(-2), "41738": prevista_em(0), "41741": None}
    objetos = {}
    for pedido, rastreio, _, _, eventos in PEDIDOS:
        objeto = {
            "tipoPostal": {"categoria": "SEDEX", "sigla": "AE"},
            "eventos": [_evento_api(agora, ev) for ev in eventos],
        }
        prevista = prevista_por_pedido.get(pedido, prevista_em(3))
        if prevista:
            objeto["dtPrevista"] = prevista
        objetos[rastreio] = objeto
    salvar_cache(os.path.join(pasta, consulta_correios.CACHE_ARQUIVO), objetos, agora)
    _gravar_historico_demo(pasta, agora)


def _rotular_como_demonstracao(destino: Path) -> None:
    """Troca "Dados de ..." do cabeçalho das páginas da demo por um rótulo de demonstração (só aqui, não no painel)."""
    rotulos = {
        consulta_correios.RELATORIO_HTML: (
            re.compile(r'(<span class="meta-dados"[^>]*>)Dados '),
            r'\1Modo Demonstração<span class="meta-longo"> (Portfólio)</span> · Dados ',
        ),
        consulta_correios.RELATORIO_ATRASADOS: (re.compile(r'(<div class="meta">[^<]*?)Dados de '), r"\1Modo Demonstração · Dados de "),
        ARQUIVO_ENTREGUES: (re.compile(r'(<div class="meta">[^<]*?)Dados de '), r"\1Modo Demonstração · Dados de "),
    }
    for nome, (padrao, troca) in rotulos.items():
        caminho = destino / nome
        gravar_texto(str(caminho), padrao.sub(troca, caminho.read_text(encoding="utf-8"), count=1))
    # data-demo="1" em todas as páginas: o frontend desativa o botão Consultar quando a demo abre sem servidor
    for nome in (*rotulos, ARQUIVO_FRETE):
        caminho = destino / nome
        gravar_texto(str(caminho), _CORPO.sub('<body data-demo="1"', caminho.read_text(encoding="utf-8"), count=1))


def gerar_dados_demonstracao(pasta_destino: Path | str | None = None) -> dict[str, str]:
    """Gera as páginas da demonstração com dados fictícios e devolve os caminhos gerados.

    Sem `pasta_destino`, grava na raiz do projeto, mas só se não houver dado real (cache, CSV ou histórico
    em `Arquivos/`): senão a demonstração trocaria o painel real por pedidos inventados.
    """
    if pasta_destino is None:
        if any((BASE_DIR / "Arquivos" / nome).exists() for nome in ARQUIVOS_REAIS):
            raise RuntimeError(
                "Há dados reais neste projeto: indique uma pasta para a demonstração "
                "(python Arquivos/demo_data.py <pasta>), para não trocar o painel real."
            )
        destino = BASE_DIR
    else:
        destino = Path(pasta_destino)
    destino.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as pasta_dados:
        _gravar_dados_ficticios(pasta_dados, datetime.now())
        if consulta_correios.processar(usar_cache=True, pasta_dados=pasta_dados, pasta_saida=str(destino)) is False:
            raise RuntimeError("Não foi possível gerar as páginas da demonstração.")
        # Frete fictício (sem consultar a API): a página e o alert_frete.js de verdade, com um pedido de prazo longo
        FreteReportGenerator(config=FreteConfig(cep_origem="01000000")).gerar_html(
            _pedidos_de_frete_ficticios(),
            atrasados=ler_contagem_atrasados(pasta_dados),
            urgencia=ler_urgencia_atrasados(pasta_dados),
            pasta_saida=str(destino),
        )

    _rotular_como_demonstracao(destino)

    return {
        "relatorio": str(destino / consulta_correios.RELATORIO_HTML),
        "atrasados": str(destino / consulta_correios.RELATORIO_ATRASADOS),
        "entregues": str(destino / ARQUIVO_ENTREGUES),
        "frete": str(destino / ARQUIVO_FRETE),
        "alert": str(destino / "alert_frete.js"),
    }


if __name__ == "__main__":
    try:
        gerados = gerar_dados_demonstracao(sys.argv[1] if len(sys.argv) > 1 else None)
    except RuntimeError as erro:
        sys.exit(f"Erro: {erro}")
    print("Dados de demonstração gerados com sucesso:")
    for k, v in gerados.items():
        print(f"  - {k}: {v}")
