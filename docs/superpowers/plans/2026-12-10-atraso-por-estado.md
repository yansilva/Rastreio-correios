# Estados com atraso recorrente — Plano de implementação

> **Para quem executa:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para implementar este plano tarefa por tarefa. Os passos usam caixas (`- [ ]`) para acompanhar o andamento.

**Objetivo:** mostrar, no topo da página Entregues, quais estados têm entregas fora do prazo prometido pelos Correios de forma recorrente nos últimos 90 dias.

**Arquitetura:**
- O histórico de entregas (`entregas_historico.json`) passa à versão 2 e guarda 180 dias. Cada entrega ganha a UF, a chegada efetiva, a data prevista e o serviço.
- Um módulo novo, sem rede, calcula os números por estado a partir do histórico.
- Outro módulo novo recupera, em lotes de 80 por consulta real, as entregas que o painel não tem: os pedidos `ENTREGUE` do Tiny, que passam a ir para um segundo CSV, e as entradas antigas sem prazo.
- A página Entregues monta a seção a partir do histórico, então `/regerar` também a mostra.

**Tecnologia:** Python 3.12 (biblioteca padrão), `unittest` e pytest, HTML gerado no servidor e CSS em `web/css/components.css`.

**Design:** [docs/superpowers/specs/2026-12-10-atraso-por-estado-design.md](../specs/2026-12-10-atraso-por-estado-design.md). Leia o design junto com este plano.

## Restrições globais

- Nenhuma dependência nova.
- **Testes sem rede:** nunca chamar Tiny, Correios ou frete. Nunca rodar `/atualizar` nem `executar_rastreio.main()` de verdade.
- **Páginas:**
  - nenhum `<script>` com código, `style=` ou `on...=` inline (`tests/test_paginas_csp.py`);
  - todo dado de fora passa por `html.escape`.
- **Gravação de arquivos:** `gravar_texto` ou `.tmp` + `os.replace`. Nunca `Set-Content` do PowerShell.
- Cobertura de 80% ou mais. Textos em pt-BR.
- **Fora do git:** `Arquivos/entregas_historico.json` e `Arquivos/entregues_tiny.csv`. O `.gitignore` já cobre os dois (`Arquivos/entregas_historico.json` e `*.csv`).
- **Regerar do cache** (`processar(usar_cache=True)`): não chama API e não recupera nada.
- **Números fixos do design:**
  - janela de **90** dias;
  - mínimo de **5** entregas;
  - **20%** ou mais fora do prazo;
  - pelo menos **3** atrasadas;
  - guarda de **180** dias;
  - lote de **80**;
  - **3** tentativas;
  - pausa de **0,2 s** entre consultas.
- **Demo:** gerada só em pasta temporária, nunca na raiz.
- **Commit:** nenhum sem aprovação do usuário. No fim há um commit só, com o design e este plano. `graphify-out/` fica fora.
- **Verificação de cada tarefa:**
  - `python -m pytest -q` sem falhas;
  - `python -m ruff check Arquivos tests` com "All checks passed!".

## Foco de revisão

São as entradas que o design implica e que mais provavelmente quebram na mão do usuário. Cada uma tem um teste na tarefa dona:

1. **UF suja vinda dos Correios** (`"rj "`, `""`, `"BR"` do evento de etiqueta): é normalizada ou a entrega fica fora da conta. Nunca aparece um estado "BR". Teste na Tarefa 2.
2. **`dtPrevista` ausente, vazia ou inválida:** a entrega fica fora da conta, sem erro. Testes nas Tarefas 1 e 4.
3. **`entregues_tiny.csv` ausente ou com rastreio repetido:** a recuperação segue só com as entradas incompletas e não consulta o mesmo rastreio duas vezes. Teste na Tarefa 6.
4. **Chegada no próprio dia previsto** (prevista `T23:59:59`): conta como no prazo, porque a comparação é por dia. Teste na Tarefa 4.
5. **Histórico real versão 1** (entradas com cliente, sem `postado_em`): migra sem perder entrada, e a lista da semana continua igual. Teste na Tarefa 2.

---

### Tarefa 1: Prazo e serviço no objeto rastreado

**Arquivos:**
- Modificar: `Arquivos/correios/models.py` (`ObjetoRastreio`)
- Modificar: `Arquivos/correios/tracking.py` (`TrackingService.processar_objeto`)
- Teste: `tests/test_prazo_correios.py` (novo, com o mesmo cabeçalho de `sys.path` de `tests/test_historico_entregas.py`)

**Interfaces:**
- **Produz:**
  - `ObjetoRastreio.dt_prevista: datetime | None = None`
  - `ObjetoRastreio.servico: str = ""`, que é `tipoPostal.categoria` (ex.: "SEDEX")
  - `ObjetoRastreio.servico_sigla: str = ""`, que é `tipoPostal.sigla` (ex.: "AE")

- [ ] **Passo 1: escrever os testes que falham**

```python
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
                objeto = TrackingService.processar_objeto("AE1BR", {"dtPrevista": prevista, "tipoPostal": tipo, "eventos": [evento]})
                self.assertIsNone(objeto.dt_prevista)
                self.assertEqual((objeto.servico, objeto.servico_sigla), ("", ""))
```

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `python -m pytest tests/test_prazo_correios.py -q`
Esperado: FAIL com `AttributeError: 'ObjetoRastreio' object has no attribute 'dt_prevista'`.

- [ ] **Passo 3: implementar**
  - Acrescentar os três campos ao `ObjetoRastreio`.
  - Em `processar_objeto`, preencher os campos logo depois de criar o objeto, quando `dados_brutos` é um `dict`:
    - `datetime.fromisoformat` em `dtPrevista` só quando é `str`; qualquer erro deixa `None`;
    - `tipoPostal` só quando é `dict`, com `str(... or "")`.

- [ ] **Passo 4: rodar e ver passar**

Rodar: `python -m pytest tests/test_prazo_correios.py tests/test_correios.py -q`
Esperado: PASS.

---

### Tarefa 2: Histórico versão 2 (migração, chegada efetiva, prazo, guarda de 180 dias)

**Arquivos:**
- Modificar: `Arquivos/correios/historico_entregas.py`
- Teste: `tests/test_historico_entregas.py`. Acrescentar as classes abaixo e ajustar quatro testes:
  - `test_registra_entregue_uma_vez`;
  - `test_carregar_arquivo_ausente_ou_corrompido`;
  - `test_salvar_e_carregar_ida_e_volta`;
  - `test_podar_mantem_semana_atual_e_anterior`.

**Interfaces:**
- **Consome:** `ObjetoRastreio.dt_prevista`, `.servico` e `.servico_sigla` (Tarefa 1); `marcas_do_evento` e `EventoRastreio.desconsiderado` (já existem).
- **Produz:**
  - `VERSAO = 2`, `DIAS_GUARDA = 180` e `UFS` (`frozenset` das 27 siglas: AC, AL, AP, AM, BA, CE, DF, ES, GO, MA, MT, MS, MG, PA, PB, PR, PE, PI, RJ, RN, RS, RO, RR, SC, SP, SE, TO).
  - `_estrutura_vazia()` devolve `{"versao": 2, "acompanhados": {}, "entregas": {}, "recuperacao": {"tentativas": {}, "sem_entrega": [], "feitos": 0, "restantes": 0}}`.
  - `carregar(caminho)`, que migra o arquivo:
    - um arquivo sem `"versao": 2` marca cada entrada com `"incompleta": True`;
    - `recuperacao` ausente ou com formato errado vira a padrão;
    - grava `versao = 2`.
  - `chegada_efetiva(objeto: ObjetoRastreio) -> EventoRastreio | None` devolve o evento mais antigo, com data válida e não desconsiderado, cujas marcas tocam `{"entregue", "nao_entregue", "retirada"}`.
  - `uf_da_entrega(item: dict) -> str` usa `item["uf"]` (sem espaços e em maiúsculas) quando está em `UFS`. Se não, e só quando `item["cidade"]` tem "/", usa o trecho depois da última "/", nas mesmas condições. Nos outros casos, devolve `""`.
  - `prevista_inicial(anterior: str | None, objeto: ObjetoRastreio) -> str | None`:
    - devolve `anterior` quando é uma data ISO válida;
    - se não, devolve `objeto.dt_prevista` em ISO (`timespec="seconds"`) quando `objeto.is_postado` é verdadeiro;
    - nos outros casos, `None`.
  - `registrar_entrega(dados, objeto, pedido, cliente, agora, *, dt_prevista: str | None = None) -> bool`:
    - grava `CAMPOS_V2` (abaixo);
    - `dt_prevista` tem preferência sobre `objeto.dt_prevista`;
    - quando o rastreio já existe com `"incompleta": True`, completa os campos novos, mantém `pedido`, `registrado_em` e o `cliente` (se não for vazio), tira `incompleta` e devolve True;
    - quando o rastreio já existe completo, devolve False, como hoje.
  - `podar(dados, agora)`:
    - apaga as entradas sem data de entrega válida, como hoje;
    - apaga as entradas com `entregue_em` anterior a `agora.date() - 180 dias`;
    - nas entradas com `entregue_em` antes da segunda-feira da semana anterior, troca `cliente` por `""`.
  - `CAMPOS_V2 = {"pedido", "cliente", "rastreio", "cidade", "uf", "postado_em", "entregue_em", "chegada_em", "dt_prevista", "servico", "servico_sigla", "registrado_em"}`.
    - `chegada_em` é a data ISO do evento de `chegada_efetiva`.
    - `uf` sai de `uf_da_entrega({"uf": evento.uf, "cidade": cidade})`.

- [ ] **Passo 1: escrever os testes que falham**

```python
# Além dos imports que o arquivo já tem: from correios.tracking import TrackingService (no topo)
def _ev(dt, codigo, tipo, uf="RJ", cidade="RIO DE JANEIRO"):
    return {"codigo": codigo, "tipo": tipo, "descricao": "x", "dtHrCriado": dt,
            "unidade": {"endereco": {"cidade": cidade, "uf": uf}}}

POSTADO = _ev("2026-12-01T10:00:00", "PO", "01", "SP", "SAO PAULO")
HOJE = datetime(2026, 12, 10, 12, 0)  # quinta: semana anterior começa em 30/11


class TestChegadaEfetiva(unittest.TestCase):
    def _chegada(self, *eventos):
        objeto = TrackingService.processar_objeto("AE1BR", {"eventos": [*eventos, POSTADO]})
        return hist.chegada_efetiva(objeto).dt_hr_criado

    def test_entrega_direta(self):
        self.assertEqual(self._chegada(_ev("2026-12-03T14:00:00", "BDE", "01")), "2026-12-03T14:00:00")

    def test_retirada_conta_antes_da_entrega(self):
        self.assertEqual(self._chegada(_ev("2026-12-08T10:00:00", "BDE", "01"), _ev("2026-12-04T09:00:00", "LDI", "01")),
                         "2026-12-04T09:00:00")

    def test_tentativa_sem_sucesso_conta(self):
        self.assertEqual(self._chegada(_ev("2026-12-06T10:00:00", "BDE", "01"), _ev("2026-12-05T10:00:00", "BDE", "20")),
                         "2026-12-05T10:00:00")

    def test_evento_desfeito_nao_conta(self):
        self.assertEqual(self._chegada(_ev("2026-12-07T10:00:00", "BDE", "01"), _ev("2026-12-06T10:00:00", "EST", "11"),
                                       _ev("2026-12-05T10:00:00", "BDE", "20")), "2026-12-07T10:00:00")


class TestRegistroV2(unittest.TestCase):
    def _objeto(self):
        bruto = {"dtPrevista": "2026-12-04T23:59:59", "tipoPostal": {"categoria": "SEDEX", "sigla": "AE"},
                 "eventos": [_ev("2026-12-08T10:00:00", "BDE", "01", "sp "), _ev("2026-12-05T09:00:00", "LDI", "01", "sp "), POSTADO]}
        return TrackingService.processar_objeto("AE1BR", bruto)

    def test_registra_campos_novos(self):
        dados = hist._estrutura_vazia()
        self.assertTrue(hist.registrar_entrega(dados, self._objeto(), "1", "Fulano", HOJE))
        item = dados["entregas"]["AE1BR"]
        self.assertEqual(set(item), hist.CAMPOS_V2)
        self.assertEqual((item["uf"], item["chegada_em"], item["dt_prevista"]), ("SP", "2026-12-05T09:00:00", "2026-12-04T23:59:59"))
        self.assertEqual((item["servico"], item["servico_sigla"]), ("SEDEX", "AE"))

    def test_prevista_do_acompanhamento_vence(self):
        dados = hist._estrutura_vazia()
        hist.registrar_entrega(dados, self._objeto(), "1", "", HOJE, dt_prevista="2026-12-02T23:59:59")
        self.assertEqual(dados["entregas"]["AE1BR"]["dt_prevista"], "2026-12-02T23:59:59")

    def test_completa_entrada_incompleta(self):
        dados = hist._estrutura_vazia()
        dados["entregas"]["AE1BR"] = {**_item("AE1BR", datetime(2026, 12, 8, 10)), "cliente": "Fulano",
                                      "registrado_em": "2026-12-08T11:00:00", "incompleta": True}
        self.assertTrue(hist.registrar_entrega(dados, self._objeto(), "1", "", HOJE))
        item = dados["entregas"]["AE1BR"]
        self.assertNotIn("incompleta", item)
        self.assertEqual((item["cliente"], item["registrado_em"], item["uf"]), ("Fulano", "2026-12-08T11:00:00", "SP"))

    def test_uf_suja(self):
        self.assertEqual(hist.uf_da_entrega({"uf": " rj "}), "RJ")
        self.assertEqual(hist.uf_da_entrega({"uf": "", "cidade": "Recife/PE"}), "PE")
        self.assertEqual(hist.uf_da_entrega({"uf": "BR", "cidade": "BR"}), "")
        self.assertEqual(hist.uf_da_entrega({"cidade": "SEM UF"}), "")
        self.assertEqual(hist.uf_da_entrega({}), "")


class TestPrevistaInicial(unittest.TestCase):
    def test_guarda_a_primeira_e_so_depois_da_postagem(self):
        postado = ObjetoRastreio(codigo="X", is_postado=True, dt_prevista=datetime(2026, 12, 9, 23, 59, 59))
        sem_postagem = ObjetoRastreio(codigo="X", dt_prevista=datetime(2026, 12, 9, 23, 59, 59))
        self.assertEqual(hist.prevista_inicial("2026-12-05T23:59:59", postado), "2026-12-05T23:59:59")
        self.assertEqual(hist.prevista_inicial(None, postado), "2026-12-09T23:59:59")
        self.assertEqual(hist.prevista_inicial("ontem", postado), "2026-12-09T23:59:59")
        self.assertIsNone(hist.prevista_inicial(None, sem_postagem))


class TestMigracaoEGuarda(unittest.TestCase):
    def test_arquivo_v1_vira_v2_sem_perder_entrada(self):
        sem_postagem = _item("B", datetime(2026, 12, 8, 9))
        sem_postagem["postado_em"] = None
        bruto = {"versao": 1, "acompanhados": {"AE9": {"pedido": "9"}},
                 "entregas": {"A": {**_item("A", datetime(2026, 12, 9, 9)), "cliente": "Fulano"}, "B": sem_postagem}}
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "h.json")
            Path(caminho).write_text(json.dumps(bruto), encoding="utf-8")
            dados = hist.carregar(caminho)
        self.assertEqual(dados["versao"], 2)
        self.assertEqual(dados["recuperacao"], hist._estrutura_vazia()["recuperacao"])
        self.assertTrue(all(item["incompleta"] for item in dados["entregas"].values()))
        self.assertEqual(dados["entregas"]["A"]["cliente"], "Fulano")
        self.assertEqual([i["rastreio"] for i in hist.entregas_da_semana(dados, HOJE)], ["A", "B"])

    def test_podar_guarda_180_dias_e_tira_o_nome_fora_das_duas_semanas(self):
        dados = hist._estrutura_vazia()
        for rastreio, dia in (("LIMITE", datetime(2026, 6, 13, 9)), ("VELHA", datetime(2026, 6, 12, 9)),
                              ("ANTIGA", datetime(2026, 11, 29, 9)), ("ANTERIOR", datetime(2026, 11, 30, 9))):
            dados["entregas"][rastreio] = {**_item(rastreio, dia), "cliente": "Fulano"}
        hist.podar(dados, HOJE)
        self.assertEqual(set(dados["entregas"]), {"LIMITE", "ANTIGA", "ANTERIOR"})
        self.assertEqual(dados["entregas"]["ANTIGA"]["cliente"], "")
        self.assertEqual(dados["entregas"]["ANTIGA"]["pedido"], "ANTIGA")
        self.assertEqual(dados["entregas"]["ANTERIOR"]["cliente"], "Fulano")
```

**Ajustes nos quatro testes antigos:**
- **`test_registra_entregue_uma_vez`:** o conjunto de chaves passa a ser `hist.CAMPOS_V2`.
- **`test_carregar_arquivo_ausente_ou_corrompido`:** `vazio = hist._estrutura_vazia()`.
- **`test_salvar_e_carregar_ida_e_volta`:** `dados` em versão 2, com `recuperacao` padrão.
- **`test_podar_mantem_semana_atual_e_anterior`:** "VELHA" (28/10) fica no histórico, com `cliente == ""`. Use `"cliente": "Fulano"` nos itens.

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `python -m pytest tests/test_historico_entregas.py -q`
Esperado: FAIL com `AttributeError: ... has no attribute 'chegada_efetiva'`, entre outros.

- [ ] **Passo 3: implementar** as interfaces acima em `historico_entregas.py`.
  - Atualizar a docstring do módulo: o histórico guarda 180 dias, e a página mostra duas semanas.
  - Na chegada efetiva:
    - pular os eventos com `desconsiderado`;
    - ler a data com `_data`;
    - ficar com o menor `datetime`.

- [ ] **Passo 4: rodar e ver passar**

Rodar: `python -m pytest tests/test_historico_entregas.py tests/test_pagina_entregues.py -q`
Esperado: PASS.

---

### Tarefa 3: Primeira data prevista no fluxo da consulta

**Arquivos:**
- Modificar: `Arquivos/consulta_correios.py`, dentro de `processar`: o laço `for venda in vendas` (por volta da linha 606) e o laço "saiu do Tiny" (por volta da linha 743).
- Teste: `tests/test_prazo_correios.py`

**Interfaces:**
- **Consome:** `historico_entregas.prevista_inicial` e `registrar_entrega(..., dt_prevista=...)`, da Tarefa 2.
- **Produz:**
  - cada item de `historico["acompanhados"]` ganha `"dt_prevista": str | None`;
  - o arquivo de teste ganha o auxiliar `rodar_consulta_real(pasta: str, respostas: dict[str, dict | None]) -> bool`, que a Tarefa 6 reaproveita. Ele:
    - executa `consulta_correios.processar(usar_cache=False, pasta_dados=pasta, pasta_saida=pasta)`, então nada é gravado fora da pasta temporária;
    - substitui por dublês, com `patch.object(consulta_correios, ...)`:
      - `CorreiosConfig`, cujo `credenciais_preenchidas()` devolve True;
      - `CorreiosClient`;
      - `obter_token`;
      - `time.sleep`;
      - `consultar_objeto`, que devolve `respostas[rastreio]`;
    - cala o `sys.stdout`.

**O que mudar no fluxo:**
- No laço principal, calcular `prevista = historico_entregas.prevista_inicial(historico["acompanhados"].get(str(rastreio), {}).get("dt_prevista"), obj_classificado)`.
  - Passar `dt_prevista=prevista` ao `registrar_entrega`.
  - Gravar `"dt_prevista": prevista` em `acompanhados_novo[...]`.
- No laço "saiu do Tiny", passar `dt_prevista=historico_entregas.prevista_inicial(visto.get("dt_prevista"), objeto_saiu)`.

- [ ] **Passo 1: escrever os testes que falham**

```python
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
```

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `python -m pytest tests/test_prazo_correios.py -q`
Esperado: FAIL. O `dt_prevista` sai `None` ou com a data de 09/01.

- [ ] **Passo 3: implementar** as mudanças descritas acima.

- [ ] **Passo 4: rodar e ver passar**

Rodar: `python -m pytest -q`
Esperado: PASS.

---

### Tarefa 4: Estatística por estado

**Arquivos:**
- Criar: `Arquivos/correios/atraso_estados.py`
- Teste: `tests/test_atraso_estados.py` (novo)

**Interfaces:**
- **Consome:** `historico_entregas.uf_da_entrega`, `_data` e `_uma_casa` (Tarefa 2 e já existentes).
- **Produz:**

```python
JANELA_DIAS = 90
MINIMO_ENTREGAS = 5
PERCENTUAL_MINIMO = 20
MINIMO_ATRASADAS = 3

@dataclass(frozen=True)
class EstadoAtraso:
    uf: str
    entregas: int
    atrasadas: int
    percentual: int                 # inteiro, metade para cima: 3 de 7 = 43
    media_dias_alem: float | None   # só das atrasadas, uma casa (_uma_casa); None sem atrasadas
    recorrente: bool

@dataclass(frozen=True)
class ResumoEstados:
    avaliados: list[EstadoAtraso]   # estados com >= MINIMO_ENTREGAS
    poucas: list[tuple[str, int]]   # (uf, entregas) dos demais: mais entregas primeiro, depois UF
    fora_da_conta: int              # na janela, mas sem dt_prevista, chegada_em ou UF
    desde: date | None              # dia de referência mais antigo entre as entregas contadas

def dias_alem_do_prazo(item: dict) -> int | None: ...
def resumo_por_estado(entregas: Iterable[dict], agora: datetime) -> ResumoEstados: ...
```

**Regras que os testes fixam:**
- **`dias_alem_do_prazo`:** `(chegada_em.date() - dt_prevista.date()).days`. Devolve `None` quando uma das duas datas falta ou é inválida.
  - "Fora do prazo" quer dizer `> 0`.
- **Dia de referência:** `chegada_em` ou, sem ela, `entregue_em`.
  - A entrega está na janela quando esse dia é `>= agora.date() - 90 dias`.
  - Fora da janela, a entrega não entra em nenhum número.
- **Recorrente:** `entregas >= 5`, `atrasadas >= 3` e `atrasadas * 100 >= 20 * entregas`. A conta é inteira, sem ponto flutuante.
- **Ordem de `avaliados`:**
  - recorrentes antes;
  - depois a fração `atrasadas/entregas`, da maior para a menor (`fractions.Fraction`);
  - depois a UF.

- [ ] **Passo 1: escrever os testes que falham**

```python
AGORA = datetime(2026, 12, 10, 12, 0)

def _e(uf, dia, alem=0, prevista=True):
    chegada = datetime(2026, 12, dia, 10, 0)
    return {"uf": uf, "cidade": f"X/{uf}", "chegada_em": chegada.isoformat(), "entregue_em": chegada.isoformat(),
            "dt_prevista": (chegada - timedelta(days=alem)).replace(hour=23, minute=59, second=59).isoformat() if prevista else None}

def _estado(uf, entregas, atrasadas, alem=2):
    return [_e(uf, 1 + i % 9, alem if i < atrasadas else 0) for i in range(entregas)]


class TestDiasAlemDoPrazo(unittest.TestCase):
    def test_compara_por_dia(self):
        base = {"dt_prevista": "2026-12-16T23:59:59"}
        self.assertEqual(atraso_estados.dias_alem_do_prazo({**base, "chegada_em": "2026-12-16T10:00:00"}), 0)
        self.assertEqual(atraso_estados.dias_alem_do_prazo({**base, "chegada_em": "2026-12-18T08:00:00"}), 2)
        self.assertEqual(atraso_estados.dias_alem_do_prazo({**base, "chegada_em": "2026-12-14T08:00:00"}), -2)
        self.assertIsNone(atraso_estados.dias_alem_do_prazo({"dt_prevista": None, "chegada_em": "2026-12-14T08:00:00"}))
        self.assertIsNone(atraso_estados.dias_alem_do_prazo({"dt_prevista": "x", "chegada_em": "2026-12-14T08:00:00"}))


class TestResumoPorEstado(unittest.TestCase):
    def test_recorrente_exige_5_entregas_20_por_cento_e_3_atrasos(self):
        entregas = (_estado("DF", 7, 3) + _estado("RJ", 5, 1) + _estado("SP", 10, 2)
                    + _estado("MG", 15, 3) + _estado("BA", 16, 3))
        resumo = atraso_estados.resumo_por_estado(entregas, AGORA)
        self.assertEqual([e.uf for e in resumo.avaliados], ["DF", "MG", "RJ", "SP", "BA"])
        self.assertEqual({e.uf for e in resumo.avaliados if e.recorrente}, {"DF", "MG"})
        df = resumo.avaliados[0]
        self.assertEqual((df.entregas, df.atrasadas, df.percentual), (7, 3, 43))

    def test_media_so_das_atrasadas(self):
        entregas = [_e("DF", 1, 1), _e("DF", 2, 2), _e("DF", 3, 4), _e("DF", 4, 0), _e("DF", 5, -2)]
        self.assertEqual(atraso_estados.resumo_por_estado(entregas, AGORA).avaliados[0].media_dias_alem, 2.3)

    def test_poucas_entregas_ficam_de_fora_da_avaliacao(self):
        resumo = atraso_estados.resumo_por_estado([_e("PE", 1, 5), _e("BA", 2), _e("BA", 3)], AGORA)
        self.assertEqual(resumo.avaliados, [])
        self.assertEqual(resumo.poucas, [("BA", 2), ("PE", 1)])

    def test_fora_da_conta_e_janela_de_90_dias(self):
        sem_uf = {**_e("", 3), "cidade": "SEM UF"}
        sem_chegada = {**_e("RJ", 4), "chegada_em": None}
        no_limite = {**_e("SP", 1), "chegada_em": "2026-09-11T10:00:00", "entregue_em": "2026-09-11T10:00:00"}
        fora = {**_e("SP", 1), "chegada_em": "2026-09-10T10:00:00", "entregue_em": "2026-09-10T10:00:00"}
        resumo = atraso_estados.resumo_por_estado([_e("SP", 2, prevista=False), sem_uf, sem_chegada, no_limite, fora], AGORA)
        self.assertEqual(resumo.fora_da_conta, 3)
        self.assertEqual(resumo.poucas, [("SP", 1)])
        self.assertEqual(resumo.desde, date(2026, 9, 11))

    def test_sem_entregas(self):
        self.assertEqual(atraso_estados.resumo_por_estado([], AGORA), atraso_estados.ResumoEstados([], [], 0, None))
```

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `python -m pytest tests/test_atraso_estados.py -q`
Esperado: FAIL com `ModuleNotFoundError: No module named 'correios.atraso_estados'`.

- [ ] **Passo 3: implementar** `atraso_estados.py` com as interfaces e regras acima. O módulo não faz I/O.

- [ ] **Passo 4: rodar e ver passar**

Rodar: `python -m pytest tests/test_atraso_estados.py -q`
Esperado: PASS.

---

### Tarefa 5: Lista dos pedidos entregues no Tiny

**Arquivos:**
- Modificar: `Arquivos/tiny/orders.py` (`TinyOrderService`)
- Modificar: `Arquivos/tiny_rastreio.py`
- Modificar: `Arquivos/consulta_correios.py`: só a constante `CSV_ENTREGUES_TINY = "entregues_tiny.csv"`, ao lado de `CSV_ENTRADA`.
- Teste: `tests/test_tiny.py`

**Interfaces:**
- **Produz:**
  - `TinyOrderService.filtrar_entregues_para_recuperacao(pedidos: list[PedidoTiny]) -> list[PedidoTiny]` (staticmethod). Fica com os pedidos de situação "ENTREGUE" (sem diferenciar maiúsculas) e rastreio que, sem espaços, começa com "A".
  - `TinyOrderService.exportar_entregues_csv(pedidos: list[PedidoTiny], caminho_saida: str) -> tuple[str, int]`:
    - mesmas 4 colunas de `exportar_csv`;
    - rastreio repetido sai uma vez só, a primeira;
    - o rastreio é gravado sem espaços.
  - `tiny_rastreio.gerar_csv_entregues(pedidos: list[dict]) -> tuple[str, int]` grava `Arquivos/entregues_tiny.csv`.
  - `tiny_rastreio.processar()` chama `gerar_csv_entregues` depois de `gerar_csv`, num `try` próprio. Se falhar, imprime "Aviso: não foi possível gravar a lista de entregues do Tiny (...)." e continua devolvendo True. Nenhuma chamada extra ao Tiny.

- [ ] **Passo 1: escrever os testes que falham**

```python
def _p(numero, situacao, rastreio):
    return PedidoTiny(id=numero, numero=numero, situacao=situacao, codigo_rastreamento=rastreio, cliente=f"Cliente {numero}")

class TestEntreguesParaRecuperacao(unittest.TestCase):
    def test_filtra_so_entregues_com_rastreio_dos_correios(self):
        pedidos = [_p("1", "ENTREGUE", "AE1BR"), _p("2", "entregue", "AE2BR"), _p("3", "Entregue", "  AE3BR "),
                   _p("4", "ENTREGUE", "BR4"), _p("5", "Enviado", "AE5BR"), _p("6", "ENTREGUE", None), _p("7", "Cancelado", "AE7BR")]
        self.assertEqual([p.numero for p in TinyOrderService.filtrar_entregues_para_recuperacao(pedidos)], ["1", "2", "3"])

    def test_exporta_sem_repetir_rastreio(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho, total = TinyOrderService().exportar_entregues_csv(
                [_p("1", "ENTREGUE", "AE1BR"), _p("2", "ENTREGUE", " AE1BR")], os.path.join(pasta, "entregues_tiny.csv"))
            linhas = list(csv.reader(open(caminho, encoding="utf-8")))
        self.assertEqual(total, 1)
        self.assertEqual(linhas[0], ["Número do Pedido no Tiny", "Situação", "Código de Rastreio", "Cliente"])
        self.assertEqual(linhas[1], ["1", "ENTREGUE", "AE1BR", "Cliente 1"])

    def test_falha_na_lista_de_entregues_nao_derruba_o_tiny(self):
        with (patch.object(tiny_rastreio, "TinyConfig") as config, patch.object(tiny_rastreio, "buscar_pedidos", return_value=[{"pedido": {}}]),
              patch.object(tiny_rastreio, "gerar_csv", return_value=("x.csv", 0)),
              patch.object(tiny_rastreio, "gerar_csv_entregues", side_effect=OSError("disco")),
              patch("sys.stdout", new_callable=io.StringIO) as saida):
            config.return_value.token = "t"
            self.assertTrue(tiny_rastreio.processar())
        self.assertIn("lista de entregues do Tiny", saida.getvalue())

    def test_nome_do_arquivo_e_o_que_a_consulta_le(self):
        with patch.object(TinyOrderService, "exportar_entregues_csv", return_value=("", 0)) as exportar:
            tiny_rastreio.gerar_csv_entregues([])
        self.assertEqual(os.path.basename(exportar.call_args.kwargs["caminho_saida"]), consulta_correios.CSV_ENTREGUES_TINY)
```

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `python -m pytest tests/test_tiny.py -q`
Esperado: FAIL com `AttributeError: ... 'filtrar_entregues_para_recuperacao'`.

- [ ] **Passo 3: implementar** as interfaces acima. `gerar_csv_entregues` passa `caminho_saida=` como argumento nomeado.

- [ ] **Passo 4: rodar e ver passar**

Rodar: `python -m pytest tests/test_tiny.py tests/test_executar_rastreio.py -q`
Esperado: PASS.

---

### Tarefa 6: Recuperação em lotes

**Arquivos:**
- Criar: `Arquivos/correios/recuperacao.py`
- Modificar: `Arquivos/consulta_correios.py`, em `processar`, dentro de `if not usar_cache:`. A chamada entra depois do laço "saiu do Tiny" e antes de `historico["acompanhados"] = acompanhados_novo`.
- Modificar: `README.md` e `docs/architecture.md`, nos trechos sobre o histórico de entregas: 180 dias, nome só por duas semanas, `entregues_tiny.csv` e a recuperação em lotes.
- Teste: `tests/test_recuperacao.py` (novo; importa `rodar_consulta_real` de `tests.test_prazo_correios`)

**Interfaces:**
- **Consome:** `registrar_entrega`, `_estrutura_vazia` e a chave `recuperacao` (Tarefa 2); `TrackingService.processar_objeto`; `CorreiosAuthError`; `CSV_ENTREGUES_TINY` (Tarefa 5).
- **Produz:**

```python
LOTE = 80
MAX_TENTATIVAS = 3

@dataclass(frozen=True)
class Candidato:
    pedido: str
    rastreio: str
    cliente: str

def ler_entregues_tiny(caminho: str) -> list[Candidato]: ...
def selecionar_candidatos(historico: dict, entregues_tiny: list[Candidato], ignorados: set[str]) -> list[Candidato]: ...
def executar(historico: dict, caminho_csv: str, consultar: Callable[[str], dict | None], agora: datetime,
             ignorados: set[str], *, lote: int = LOTE, pausa: float = 0.2) -> None: ...
def progresso(historico: dict) -> tuple[int, int] | None: ...
```

**Regras:**
- **`ler_entregues_tiny`:**
  - arquivo ausente ou ilegível devolve `[]`;
  - linha sem rastreio é ignorada;
  - rastreio repetido fica só com a primeira linha.
- **`selecionar_candidatos`:**
  - **Quem entra:**
    - as entradas do histórico com `"incompleta": True` (o candidato usa `pedido`, `rastreio` e `cliente` da própria entrada);
    - os rastreios do Tiny que não estão em `historico["entregas"]`.
  - **Quem sai:**
    - rastreios em `recuperacao["sem_entrega"]`;
    - rastreios com `recuperacao["tentativas"][r] >= 3`;
    - pedidos em `ignorados`.
  - Sem repetição de rastreio.
  - Ordem: pedido numérico crescente; pedidos não numéricos vão no fim, por texto.
- **`executar`:**
  - **Consulta:** consulta os `lote` primeiros candidatos, com `time.sleep(pausa)` entre as chamadas.
  - **`CorreiosAuthError`:** interrompe o lote. Imprime "Aviso: recuperação de entregas interrompida (token recusado)." e não propaga o erro.
  - **Outra exceção:** soma 1 em `tentativas[r]`.
  - **Objeto `entregue` com data de entrega:** vai para `registrar_entrega(..., cliente=candidato.cliente)` e sai de `tentativas`.
  - **Qualquer outro resultado, inclusive `None`:** o rastreio entra em `sem_entrega`.
  - **"Resolvido nesta rodada":** registrado, sem entrega ou que chegou à 3ª tentativa.
  - **Progresso, no fim:**
    - `recuperacao["feitos"] += resolvidos`;
    - `recuperacao["restantes"] = len(selecionar_candidatos(...))`, calculado de novo depois da rodada;
    - com `restantes == 0`, `feitos` volta a 0.
- **`progresso`:** devolve `(feitos, feitos + restantes)` quando `restantes > 0`. Se não, `None`. Também devolve `None` quando o histórico não tem a chave `recuperacao`.
- **Ligação em `processar`:**
  - chamar `recuperacao.executar(historico, os.path.join(pasta_dados, CSV_ENTREGUES_TINY), lambda r: consultar_objeto(r, None, cliente_correios), agora, pedidos_ignorados)`;
  - colocar a chamada dentro de `try/except Exception` que só imprime "Aviso: a recuperação de entregas falhou (...)."

- [ ] **Passo 1: escrever os testes que falham**

```python
# Imports: io, os, tempfile, unittest, datetime, timedelta, Path, patch; consulta_correios;
# from correios import historico_entregas as hist, recuperacao as rec; from correios.cache import salvar_cache;
# from correios.exceptions import CorreiosAuthError, CorreiosError; from tests.test_prazo_correios import rodar_consulta_real
AGORA = datetime(2026, 12, 10, 12, 0)

def _bruto_entregue(uf="BA", base=AGORA):
    """Entregue 4 dias antes de `base`, com prazo 6 dias antes (2 dias de atraso) e postagem 9 dias antes."""
    return {"dtPrevista": (base - timedelta(days=6)).replace(hour=23, minute=59, second=59, microsecond=0).isoformat(),
            "tipoPostal": {"categoria": "SEDEX", "sigla": "AE"}, "eventos": [
        {"codigo": "BDE", "tipo": "01", "descricao": "Objeto entregue",
         "dtHrCriado": (base - timedelta(days=4)).replace(microsecond=0).isoformat(),
         "unidade": {"endereco": {"cidade": "SALVADOR", "uf": uf}}},
        {"codigo": "PO", "tipo": "01", "descricao": "Objeto postado",
         "dtHrCriado": (base - timedelta(days=9)).replace(microsecond=0).isoformat()}]}

def _csv(pasta, linhas):
    caminho = os.path.join(pasta, "entregues_tiny.csv")
    Path(caminho).write_text("Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n"
                             + "".join(f"{p},ENTREGUE,{r},Cliente {p}\n" for p, r in linhas), encoding="utf-8")
    return caminho


class TestSelecao(unittest.TestCase):
    def test_ler_csv_ausente_repetido_e_sem_rastreio(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertEqual(rec.ler_entregues_tiny(os.path.join(pasta, "nao.csv")), [])
            caminho = _csv(pasta, [("1", "AE1BR"), ("2", "AE1BR"), ("3", "")])
            self.assertEqual(rec.ler_entregues_tiny(caminho), [rec.Candidato("1", "AE1BR", "Cliente 1")])

    def test_novos_e_incompletos_do_mais_antigo(self):
        historico = hist._estrutura_vazia()
        historico["entregas"]["AE1BR"] = {"pedido": "10", "rastreio": "AE1BR", "entregue_em": "2026-12-01T10:00:00"}
        historico["entregas"]["AE2BR"] = {"pedido": "50", "rastreio": "AE2BR", "cliente": "Ana",
                                          "entregue_em": "2026-12-01T10:00:00", "incompleta": True}
        tiny = [rec.Candidato("10", "AE1BR", ""), rec.Candidato("100", "AE3BR", ""), rec.Candidato("9", "AE4BR", "")]
        escolhidos = rec.selecionar_candidatos(historico, tiny, {"100"})
        self.assertEqual([c.rastreio for c in escolhidos], ["AE4BR", "AE2BR"])
        self.assertEqual(escolhidos[1].cliente, "Ana")

    def test_nao_repete_sem_entrega_nem_esgotados(self):
        historico = hist._estrutura_vazia()
        historico["recuperacao"].update(sem_entrega=["AE5BR"], tentativas={"AE6BR": 3, "AE7BR": 2})
        tiny = [rec.Candidato(str(n), f"AE{n}BR", "") for n in (5, 6, 7)]
        self.assertEqual([c.rastreio for c in rec.selecionar_candidatos(historico, tiny, set())], ["AE7BR"])


class TestExecutar(unittest.TestCase):
    def test_lotes_de_80_e_progresso(self):
        historico, chamadas = hist._estrutura_vazia(), []
        def consultar(r):
            chamadas.append(r)
            return _bruto_entregue()
        with tempfile.TemporaryDirectory() as pasta:
            caminho = _csv(pasta, [(str(n), f"AE{n:09d}BR") for n in range(1, 86)])
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
            self.assertEqual((len(chamadas), rec.progresso(historico)), (80, (80, 85)))
            rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
        self.assertEqual(len(chamadas), 85)
        self.assertIsNone(rec.progresso(historico))
        self.assertEqual(historico["entregas"]["AE000000001BR"]["uf"], "BA")

    def test_falha_tenta_de_novo_ate_3_vezes(self):
        historico = hist._estrutura_vazia()
        def consultar(r):
            raise CorreiosError("fora do ar")
        with tempfile.TemporaryDirectory() as pasta:
            caminho = _csv(pasta, [("1", "AE1BR")])
            for _ in range(3):
                rec.executar(historico, caminho, consultar, AGORA, set(), pausa=0)
            self.assertEqual(historico["recuperacao"]["tentativas"]["AE1BR"], 3)
            self.assertEqual(rec.selecionar_candidatos(historico, rec.ler_entregues_tiny(caminho), set()), [])

    def test_token_recusado_para_sem_derrubar(self):
        historico = hist._estrutura_vazia()
        def consultar(r):
            if r == "AE2BR":
                raise CorreiosAuthError("token")
            return _bruto_entregue()
        with tempfile.TemporaryDirectory() as pasta, patch("sys.stdout", new_callable=io.StringIO) as saida:
            rec.executar(historico, _csv(pasta, [("1", "AE1BR"), ("2", "AE2BR"), ("3", "AE3BR")]), consultar, AGORA, set(), pausa=0)
        self.assertEqual(set(historico["entregas"]), {"AE1BR"})
        self.assertEqual(historico["recuperacao"]["tentativas"], {})
        self.assertIn("token recusado", saida.getvalue())

    def test_sem_entrega_nao_volta(self):
        historico = hist._estrutura_vazia()
        with tempfile.TemporaryDirectory() as pasta:
            rec.executar(historico, _csv(pasta, [("1", "AE1BR")]), lambda r: None, AGORA, set(), pausa=0)
        self.assertEqual((historico["entregas"], historico["recuperacao"]["sem_entrega"]), ({}, ["AE1BR"]))

    def test_sem_csv_completa_as_antigas(self):
        historico = hist._estrutura_vazia()
        historico["entregas"]["AE1BR"] = {"pedido": "1", "rastreio": "AE1BR", "cliente": "Ana",
                                          "entregue_em": "2026-12-06T10:00:00", "incompleta": True}
        rec.executar(historico, "nao_existe.csv", lambda r: _bruto_entregue(), AGORA, set(), pausa=0)
        item = historico["entregas"]["AE1BR"]
        self.assertNotIn("incompleta", item)
        self.assertEqual((item["dt_prevista"], item["cliente"]), ("2026-12-04T23:59:59", "Ana"))


class TestNaConsulta(unittest.TestCase):
    def test_consulta_real_recupera(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "rastreios_tiny.csv").write_text("Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n", encoding="utf-8")
            _csv(pasta, [("7", "AE7BR")])
            self.assertTrue(rodar_consulta_real(pasta, {"AE7BR": _bruto_entregue(base=datetime.now())}))
            self.assertIn("AE7BR", hist.carregar(os.path.join(pasta, hist.ARQUIVO))["entregas"])

    def test_regerar_nao_recupera(self):
        with tempfile.TemporaryDirectory() as pasta:
            Path(pasta, "rastreios_tiny.csv").write_text("Número do Pedido no Tiny,Situação,Código de Rastreio,Cliente\n", encoding="utf-8")
            _csv(pasta, [("7", "AE7BR")])
            salvar_cache(os.path.join(pasta, "rastreios_cache.json"), {}, datetime.now())
            with (patch.object(consulta_correios, "consultar_objeto", side_effect=AssertionError("chamou a API")),
                  patch("sys.stdout", new_callable=io.StringIO)):
                self.assertIsNot(consulta_correios.processar(usar_cache=True, pasta_dados=pasta, pasta_saida=pasta), False)
```

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `python -m pytest tests/test_recuperacao.py -q`
Esperado: FAIL com `ModuleNotFoundError: No module named 'correios.recuperacao'`.

- [ ] **Passo 3: implementar** `recuperacao.py` e a ligação em `processar`, como descrito acima. Depois, atualizar o README e o `docs/architecture.md`.

- [ ] **Passo 4: rodar e ver passar**

Rodar: `python -m pytest -q`
Esperado: PASS.

---

### Tarefa 7: Seção "Estados com atraso recorrente" na página Entregues

**Quem faz:**
1. O **designer** especifica primeiro a seção no `DESIGN.md`:
   - selo "Recorrente" com contraste de 4,5:1 ou mais nos dois temas;
   - destaque da linha recorrente;
   - linhas de nota (recuperação, poucas entregas, fora da conta);
   - cartões até 640 px;
   - alvos de 44 px quando houver elemento clicável (a seção não tem nenhum).
2. Depois, o **frontend** escreve o CSS e o HTML.

**Arquivos:**
- Modificar: `DESIGN.md` (designer)
- Modificar: `Arquivos/correios/pagina_entregues.py`
- Modificar: `web/css/components.css`, onde já estão os estilos `entregues-*`
- Teste: `tests/test_pagina_entregues.py`

**Interfaces:**
- **Consome:** `atraso_estados.resumo_por_estado` e as constantes (Tarefa 4); `recuperacao.progresso` (Tarefa 6); `estado_vazio_html` (já existe).
- **Produz:** `_secao_estados_html(historico: dict, agora: datetime) -> str`. A função `montar_html_entregues` a insere como primeiro filho de `<main id="conteudo">`, antes de `.entregues-seletor`.

**Marcação e textos fixos.** O CSS e o DESIGN.md seguem estes nomes:

```html
<section class="estados-atraso" aria-labelledby="titulo-estados">
  <h2 id="titulo-estados">Estados com atraso recorrente</h2>
  <p class="estados-meta">Últimos 90 dias · fora do prazo = chegou depois da data prevista pelos Correios · Dados desde 11/09/2026</p>
  <p class="estados-nota">Recuperando entregas anteriores: 80 de 320</p>                <!-- só com progresso() -->
  <div class="table-wrapper">
    <table role="table" class="estados-tabela">
      <caption class="sr-only">Entregas fora do prazo por estado, últimos 90 dias</caption>
      <thead role="rowgroup"><tr role="row">
        <th role="columnheader" scope="col">Estado</th><th role="columnheader" scope="col">Entregas</th>
        <th role="columnheader" scope="col">Fora do prazo</th><th role="columnheader" scope="col">Atraso médio</th>
      </tr></thead>
      <tbody role="rowgroup">
        <tr role="row" class="estado-recorrente">                                        <!-- classe só nos recorrentes -->
          <td role="cell" data-label="Estado"><strong>DF</strong> <span class="selo-recorrente">Recorrente</span></td>
          <td role="cell" data-label="Entregas">7</td>
          <td role="cell" data-label="Fora do prazo">3 (43%)</td>
          <td role="cell" data-label="Atraso médio">2,1&nbsp;dias</td>                       <!-- "—" sem atrasadas -->
        </tr>
      </tbody>
    </table>
  </div>
  <p class="estados-nota">Poucas entregas para avaliar: BA (2), PE (1)</p>             <!-- só com poucas -->
  <p class="estados-nota">1 entrega sem data prevista ou estado ficou fora da conta.</p> <!-- plural: "N entregas ... ficaram" -->
</section>
```

- **Sem nenhum estado em `avaliados`:**
  - no lugar do `table-wrapper` entra `estado_vazio_html("Ainda não há entregas suficientes por estado", "Os números aparecem conforme as entregas acontecem. Um estado entra na conta a partir de 5 entregas nos últimos 90 dias.")`;
  - as notas continuam aparecendo.
- **Sem `desde`:** a meta termina em "...pelos Correios", sem "Dados desde".
- **Escape:** toda UF passa por `escape`.

- [ ] **Passo 1: escrever os testes que falham**

```python
HOJE = datetime(2026, 12, 10, 10, 0)

def _v2(uf, dia, alem=0, pedido="1"):
    chegada = datetime(2026, 12, dia, 10, 0)
    return {"pedido": pedido, "cliente": "", "rastreio": f"AE{uf}{dia}{pedido}BR", "cidade": f"X/{uf}", "uf": uf,
            "postado_em": None, "entregue_em": chegada.isoformat(), "chegada_em": chegada.isoformat(),
            "dt_prevista": (chegada - timedelta(days=alem)).replace(hour=23, minute=59, second=59).isoformat(),
            "servico": "SEDEX", "servico_sigla": "AE", "registrado_em": chegada.isoformat()}

def _hist2(itens, recuperacao=None):
    return {"versao": 2, "acompanhados": {}, "entregas": {i["rastreio"]: i for i in itens},
            "recuperacao": recuperacao or {"tentativas": {}, "sem_entrega": [], "feitos": 0, "restantes": 0}}

def _secao(html):
    return html[html.index('<section class="estados-atraso"'):html.index("</section>") + 10]


class TestSecaoEstados(unittest.TestCase):
    def test_no_topo_com_recorrente_destacado(self):
        itens = [_v2("DF", d, 2 if d <= 3 else 0, str(d)) for d in range(1, 8)] + [_v2("RJ", d, 1 if d == 1 else 0, str(d)) for d in range(1, 7)]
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

    def test_semanas_continuam_iguais(self):
        html = montar_html_entregues(_hist2([_v2("SP", 9)]), HOJE, dados_em=HOJE)
        self.assertIn('data-painel-semana="0"', html)
        self.assertIn('data-painel-semana="1"', html)
```

O teste de CSP (`tests/test_paginas_csp.py`) já percorre as páginas geradas e precisa continuar passando sem mudança.

**Testes antigos:**
- Os testes antigos da página montam o histórico na versão 1, sem `recuperacao` e sem `dt_prevista`. Por isso, `_secao_estados_html` e `recuperacao.progresso` precisam aceitar o dicionário sem a chave `recuperacao`.
- Nesses testes, a seção aparece com o estado vazio e a nota de "fora da conta".
- Se algum teste antigo contar estados vazios, `<h2>` ou `<table>` na página inteira, ajuste-o para olhar só os painéis da semana. Não mude o que ele verifica.

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `python -m pytest tests/test_pagina_entregues.py -q`
Esperado: FAIL com `ValueError: substring not found` (a seção ainda não existe).

- [ ] **Passo 3: o designer especifica a seção no `DESIGN.md`.**

- [ ] **Passo 4: implementar `_secao_estados_html` e o CSS em `components.css`.**
  - Usar os tokens existentes nos dois temas.
  - A partir de 641 px, a seção fica numa tabela.
  - Até 640 px, vira cartões com `data-label`, como a tabela da semana.
  - Nada de rolagem lateral da página em 360 px.

- [ ] **Passo 5: rodar e ver passar**

Rodar: `python -m pytest -q`
Esperado: PASS. A conferência visual fica para a verificação final, com a demo da Tarefa 8.

---

### Tarefa 8: Demo com a seção preenchida

**Arquivos:**
- Modificar: `Arquivos/demo_data.py`
- Teste: `tests/test_demo_data.py`

**Interfaces:**
- **Consome:** o formato da versão 2 (Tarefa 2) e a seção (Tarefa 7).
- **Produz:**
  - `_gravar_historico_demo(pasta: str, agora: datetime) -> None`, no lugar de `_gravar_entregas_da_semana_anterior`. Grava `"versao": 2` com:
    - as 3 entregas da semana anterior que já existem, agora com `uf`, `chegada_em`, `dt_prevista`, `servico` e `servico_sigla`;
    - **BA:** 6 entregas nos últimos 60 dias, 3 fora do prazo (recorrente);
    - **MG:** 6 entregas, 1 fora do prazo (abaixo do limite);
    - **PE:** 2 entregas (poucas).
  - Todos os nomes são fictícios, e as datas são relativas a `agora`.
  - Em `_gravar_dados_ficticios`, cada objeto do cache ganha `"dtPrevista"` (`agora + 3 dias`, às `23:59:59`) e `"tipoPostal": {"categoria": "SEDEX", "sigla": "AE"}`.

- [ ] **Passo 1: escrever o teste que falha**

```python
def test_demo_mostra_estados_com_atraso(self):
    with tempfile.TemporaryDirectory() as pasta:
        html = Path(gerar_dados_demonstracao(pasta)["entregues"]).read_text(encoding="utf-8")
    secao = html[html.index('<section class="estados-atraso"'):]
    self.assertIn('<strong>BA</strong> <span class="selo-recorrente">Recorrente</span>', secao)
    self.assertIn("<strong>MG</strong>", secao)
    self.assertIn("Poucas entregas para avaliar: PE (2)", secao)
```

- [ ] **Passo 2: rodar e ver falhar**

Rodar: `python -m pytest tests/test_demo_data.py -q`
Esperado: FAIL.

- [ ] **Passo 3: implementar** `_gravar_historico_demo` e os campos do cache.

- [ ] **Passo 4: rodar e ver passar**

Rodar: `python -m pytest tests/test_demo_data.py -q`
Esperado: PASS.

---

## Verificação final (antes de pedir o commit)

- [ ] `python -m pytest -q --cov=Arquivos --cov-report=term` passa, com cobertura de 80% ou mais.
- [ ] `python -m ruff check Arquivos tests`: "All checks passed!".
- [ ] `git status` mostra só os arquivos deste plano, mais o design e o plano. `graphify-out/` fica fora.
- [ ] O QA valida a demo, gerada em pasta temporária:
  - a seção em 360, 768 e 1280 px, nos dois temas;
  - leitor de tela: o título da seção, o caption da tabela e o selo lido como texto;
  - `/regerar` mostra a seção sem chamar API.
- [ ] Pedir ao usuário a aprovação do commit e do push.
