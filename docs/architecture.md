# Arquitetura do Sistema — Rastreio Correios & Frete

## 1. Visão Geral

O **Rastreio-correios** é uma aplicação em Python desenhada para automação logística operacional, auditoria de prazos e cotação de fretes. O sistema integra-se ao **Tiny ERP** e às APIs oficiais dos **Correios** (SRO - Rastreamento e Precificação/Prazos), disponibilizando um servidor HTTP local com painel web interativo para os operadores.

A arquitetura adota um design modular em camadas concêntricas com separação estrita de responsabilidades, alta testabilidade (100% mockada) e segurança defensiva contra vazamento de credenciais e *path traversal*.

---

## 2. Diagrama da Arquitetura

```text
               ┌────────────────────────────────────────────────────────┐
               │              Interface Web / Operador                  │
               │   (Dashboard HTML, Abas, Alertas JS, Streaming SSE)   │
               └───────────────────────────┬────────────────────────────┘
                                           │ HTTP / SSE
                                           ▼
               ┌────────────────────────────────────────────────────────┐
               │                     Camada Server                      │
               │               (Arquivos/server/ / run.py)              │
               │                                                        │
               │  - ServerConfig: Host, Porta (8000), Cooldown, Paths   │
               │  - Security: Whitelist de Assets, Host/Origem & CSP    │
               │  - UpdateManager: Cooldown 150s & Loop Auto (45 min)   │
               │  - RastreioRequestHandler: GET, POST /atualizar, SSE   │
               │  - ThreadedTCPServer: Concorrência multi-cliente       │
               └───────────────────────────┬────────────────────────────┘
                                           │
                        ┌──────────────────┼──────────────────┐
                        │                  │                  │
                        ▼                  ▼                  ▼
             ┌────────────────────┐ ┌──────────────┐ ┌────────────────┐
             │    Camada Tiny     │ │ Camada Correios│ │  Camada Frete  │
             │  (Arquivos/tiny/)  │ │(Arquivos/correios)│ (Arquivos/frete)│
             └──────────┬─────────┘ └──────┬───────┘ └────────┬───────┘
                        │                  │                  │
                        ▼                  ▼                  ▼
                 API REST Tiny       API REST SRO       API Preço/Prazo
                    (JSON)           (Bearer Token)     (Bearer Token)
```

---

## 3. Responsabilidades por Módulo

### 3.1 Camada Server (`Arquivos/server/` & `run.py`)
- **`run.py`**: Ponto de entrada canônico na raiz da aplicação.
- **`config.py` (`ServerConfig`)**: Centralização de configurações (porta padrão `8000`, host `127.0.0.1`, diretório base, arquivos estáticos permitidos, leitura opcional de `SERVER_HOST` e `SERVER_PORT`).
- **`security.py`**: Defesas do servidor. `resolve_public_path` (usada pelo handler) é uma lista de permissão: só saem as páginas `.html` da raiz, `alert_frete.js` e o que está em `web/`. `Arquivos/`, `tests/`, `.env`, `.git` e os caches JSON nunca saem. O caminho ainda passa pela validação canônica de `resolve_safe_path`, que impede *directory traversal* (`../`) e bloqueia arquivos confidenciais (`.env`, `.git`) e extensões executáveis (`.py`, `.bat`). `ip_na_rede_local` aceita só loopback e redes privadas (10/8, 172.16/12, 192.168/16). `host_permitido` confere o cabeçalho `Host` (anti DNS *rebinding*) e `origem_confiavel` confere `Origin`/`Referer` nos POSTs (anti-CSRF).
- **`service.py` (`UpdateManager`)**: Controle de estado, trava de concorrência, cooldown entre atualizações manuais (150 segundos) e agendamento de atualizações periódicas automáticas a cada 45 minutos. `regenerate()` refaz as páginas a partir do cache, sem chamar as APIs, no máximo uma vez a cada 5 segundos e nunca junto de uma atualização. Se a regeneração falha, o navegador recebe uma mensagem genérica; só a `SemDadosEmCacheError` ("não há dados em cache") repassa a própria mensagem. O motivo real fica no terminal e no log.
- **`logger.py` (`ServerLogQueue`, `StreamToQueue`)**: Fila thread-safe de eventos em tempo real para streaming SSE (`/logs`), sanitizando tokens e credenciais antes da exibição.
- **`handler.py` (`RastreioRequestHandler`)**: Roteamento HTTP, entrega de relatórios HTML e endpoints REST internos: GET `/logs`, `/proxima-atualizacao` e `/api/status`; POST `/atualizar` (respeita o cooldown) e `/regerar` (responde `429` com `remaining` dentro dos 5 segundos). Não envia CORS: o painel é *same-origin*. Toda resposta leva os cabeçalhos de segurança descritos na seção 5.
- **`launcher.py`**: Gerenciamento do ciclo de vida do servidor socket multithreaded e abertura segura do navegador padrão.

### 3.2 Camada Tiny ERP (`Arquivos/tiny/`)
- **`client.py` (`TinyClient`)**: Comunicação HTTP isolada com timeout explícito (30s), paginação de pedidos e detecção de erros da API Tiny.
- **`orders.py` (`TinyOrderService`)**: Regras de negócio puras: filtra os pedidos que vão para o rastreio (código de rastreio preenchido e começando com `A`, situação diferente de entregue e cancelado) e exporta o CSV `rastreios_tiny.csv` (número, situação, código de rastreio e cliente). A busca dos pedidos fica com o `TinyClient`, chamado pela fachada `tiny_rastreio.py` (subseção 3.6).
- **`config.py` & `models.py`**: Configuração e tipagem dos pedidos.

### 3.3 Camada Correios Rastreamento (`Arquivos/correios/`)
- **`client.py` (`CorreiosClient`)**: Autenticação HTTP Basic para obtenção e auto-renovação de tokens Bearer em memória, chamadas GET ao SRO com timeout (30s) e tratamento de erros 401/403/429.
- **`tracking.py` (`TrackingService`)**: Normalização de status (entregue, devolvido, em trânsito, aguardando retirada, saiu para entrega) e cálculo de urgência de atrasos. Também guarda o aviso mais recente e, na retirada, o endereço da agência (`retirada_local`). As regras estão na subseção 3.3.1.
- **`cards.py`**: HTML dos cartões de pedido: selo de status, linha "Situação no Tiny", marca de divergência, a linha de retirada e o atributo que agrupa os pedidos aguardando postagem. Também monta a faixa de ação, com o chip de atrasados (subseção 3.3.1).
- **`retirada.py`**: Endereço da agência de retirada. Converte o texto em caixa-alta dos Correios para caixa de título, sem inventar acento (de/da/do em minúscula, UF, numerais romanos e siglas mantidos), formata o CEP como `00000-000` e monta a marcação: a linha "Retirar em" do cartão, a forma curta da Tabela e da página Atrasados e o botão "Copiar endereço". O dado guardado não é alterado; a conversão só acontece ao montar o HTML, e tudo sai escapado.
- **`navegacao.py`**: Menu de abas das páginas e a contagem de atrasados ao lado da aba "Atrasados". `nivel_urgencia` traduz os dias do atrasado mais grave em `baixa`, `media` ou `alta`. O painel grava a última contagem e esse nível em `atrasados_contagem.json` (por exemplo, `{"atrasados": 6, "urgencia": "media"}`), e a página de Frete, que roda sem os dados do Tiny, lê os dois nesse arquivo. Um arquivo antigo, só com `atrasados`, continua aceito: a bolha sai sem o nível.
- **`cache.py`**: Cache em disco do último retorno dos Correios (`salvar_cache`/`carregar_cache`), que permite regerar as páginas sem chamar as APIs. `gravar_texto` grava toda página de uma vez: escreve em um `.tmp` e troca pelo arquivo final com `os.replace`, com até 5 tentativas no Windows quando o arquivo está aberto em leitura. Quem lê (o servidor, o navegador) nunca vê a página pela metade.
- **`models.py` & `exceptions.py`**: Representações tipadas de eventos e exceções especializadas. O evento guarda o tipo e o endereço completo da unidade (`unidade_tipo`, `endereco`), e o objeto guarda `retirada_local`.

#### 3.3.1 Regras de status (`tracking.py`)

As regras leem o histórico de eventos dos Correios, do evento mais novo para o mais antigo. Cada evento é classificado pelo código `codigo/tipo` (ex.: BDE/01). O texto da descrição só vale quando o código não é conhecido. Avisos nunca decidem status.

- **Devolvido:** evento de devolução ao remetente: BDE/23 (entregue ao remetente) e OEC/09 (saiu para entrega ao remetente, caminho de devolução). Sem código conhecido, vale o texto (`REMETENTE`, `DEVOLVIDO` ou `DEVOLUÇÃO`). Tem precedência sobre os demais. Some do painel quando é entregue ao remetente, ou 24 horas depois do evento de devolução.
- **Entregue:** evento de entrega ao destinatário, BDE/01. Os códigos de não entrega (BDE/02, BDE/04, BDE/06, BDE/20, BDE/46, BDE/98 e BDI/26) nunca contam como entrega, mesmo que o texto diga "entregue". Sem código conhecido, o texto "NÃO ENTREGUE" ou "TENTATIVA DE ENTREGA" vale como não entregue.
- **Aguardando retirada:** o evento de status mais recente é de retirada na agência: LDI/01 ou LDI/03 (sem código conhecido, o texto "AGUARDANDO RETIRADA" ou "PARA RETIRADA"). Qualquer outro evento de status depois dela, como transferência ou saída para entrega, desfaz a retirada.
- **Endereço de retirada:** o endereço da agência é o da unidade do mesmo evento que decidiu a retirada (`ObjetoRastreio.retirada_local`: tipo da unidade, logradouro, número, complemento, bairro, cidade, UF e CEP, só os campos que vieram). Se o pedido mudou de agência, vale a mais recente. Fica vazio quando não há retirada ou o evento não traz endereço. O cartão de um pedido aguardando retirada mostra a linha "Retirar em" logo abaixo do cabeçalho, com o botão "Copiar endereço" (o toast diz "Endereço copiado"). A Tabela e a página Atrasados mostram a forma curta "Retirar em Bairro, Cidade/UF", com o endereço inteiro no `title` e para o leitor de tela. A busca do painel acha o pedido pela cidade, bairro, rua ou CEP da agência. Os textos dos botões de copiar não entram na busca.
- **Saiu para entrega:** vale quando o evento de status mais recente (sem contar avisos) é OEC/01, "Objeto saiu para entrega ao destinatário". Um não entregue, uma transferência ou um "favor desconsiderar" depois dele desfaz o status. Nunca vale para entregue nem devolvido. No cartão, o selo "Saiu para entrega" aparece no lugar de "Em trânsito". O pedido continua contado em "Em trânsito" e tem filtro próprio. Não entra na faixa de ação, porque não pede ação.
- **Em trânsito:** postado e sem nenhum dos status acima. **Não enviado:** ainda sem evento de postagem. O selo "Não enviado" é cinza (`badge-neutral`): ainda não é problema, só espera a postagem.
- **Atrasado:** em trânsito (inclusive aguardando retirada) há mais de 3 dias corridos desde a postagem. Os dias são do calendário: a data de hoje menos a data da postagem, sem olhar a hora. Não vale para entregue nem devolvido. Níveis: Atenção (4 dias), Alto (5 e 6 dias) e Crítico (7 dias ou mais). Um pedido atrasado que saiu para entrega continua em Atrasados e mostra o selo "Saiu para entrega" com a linha de atraso ao lado.
- **Página Atrasados (`pedidos_atrasados.html`):** a coluna Status mostra o mesmo selo do painel (`ROTULO_SELO`), e não texto solto: "Aguardando retirada" (âmbar), "Saiu para entrega" (teal), "Em trânsito" ou "Devolvido". A precedência é a do painel (`_status_do_atrasado`): retirada, depois saída para entrega, depois o status do atraso. A coluna só existe quando há mais de um status entre os atrasados e continua visível no celular. Quando o aviso do pedido é o próprio último evento (o texto já está na célula do evento), a célula mostra só o selo curto "Aviso", com o texto no `title`, sem repeti-lo; a linha mantém `data-aviso="1"`.
- **Chip "Atrasados" da faixa de ação:** leva `data-urgencia` (`baixa`, `media` ou `alta`) pelo atrasado mais grave da lista, na mesma escala de `urgencia_atraso`: Atenção, Alto e Crítico. Sem atrasados, o chip fica zerado e sem o atributo.
- **Contagem na aba Atrasados:** o menu das quatro páginas (painel, Atrasados, Entregues e Frete) mostra uma bolha com o número de atrasados (`.atrasados-count`), só quando é maior que zero e só nas páginas que recebem a contagem. A bolha leva `data-urgencia` com o nível do atrasado mais grave, o mesmo do chip da faixa de ação: âmbar para `baixa`, laranja para `media` e vermelho para `alta`. Sem o atributo (sem nível, como num `atrasados_contagem.json` antigo), a bolha fica âmbar. O estilo fica no `main.css`, porque a página de Frete não carrega o `components.css`.
- **Aviso dos Correios:** FC/08 ("pode levar mais tempo") e BDE/19 ("inconsistências no endereçamento") avisam, mas não mudam o status. Sem código conhecido, vale a lista `AVISOS_CORREIOS` em `tracking.py`. Enquanto o pedido está em andamento, o cartão mostra o aviso mais recente e o filtro "Com aviso" conta esses pedidos. Entregues e devolvidos não mostram aviso.
- **Não entregue como aviso:** um evento de "não entregue" (BDE/02, BDE/04, BDE/06, BDE/20, BDE/46, BDE/98 e BDI/26: tentativa de entrega não efetuada, carteiro não atendido, prazo de retirada encerrado) também gera o aviso, com o texto do próprio evento. Ele continua sendo evento de status, porque não tem a marca "aviso": ainda desfaz a saída para entrega e a retirada, e o pedido segue em trânsito. Vale o aviso mais recente entre os avisos dos Correios e os "não entregue". Como os demais avisos, não aparece em entregue nem devolvido.
- **Favor desconsiderar (EST/11):** desfaz o evento imediatamente anterior no tempo, que é o seguinte na lista. Esse evento continua na linha do tempo, mas não decide mais nada (entregue, devolvido, retirada, saída para entrega, aviso ou postagem). O próprio EST/11 conta como o status mais recente, então também desfaz uma retirada ou uma saída para entrega logo antes dele.
- **Selo do histórico de eventos:** cada evento da linha do tempo recebe o selo pelas marcas do código (as mesmas regras acima), não por palavra solta no texto, com o texto em caixa de frase: "Aguardando retirada", "Devolvido ao remetente" e "Postado". "Entrega cancelada" ainda é pelo texto, porque não tem código no mapa. O selo do evento some quando repete o do cabeçalho do cartão.
- **Situação no Tiny:** o cartão mostra a linha só quando o Tiny diverge dos Correios (`situacao_tiny_visivel`). Pedido que os Correios ainda não têm (não enviado) nunca mostra a linha, porque o Tiny vira "Enviado" quando a etiqueta é emitida, antes da postagem. A divergência de "sem postagem" continua no selo âmbar e no texto de divergência.
- **Tiny desatualizado:** pedido entregue nos Correios cuja situação no Tiny ainda não é "Entregue" mostra o selo âmbar "Tiny desatualizado" e a linha "Situação no Tiny" (`divergencia_tiny`). O mesmo vale para devolvido com o Tiny em "Enviado" ou "Entregue". O selo continua nos entregues de propósito (decisão do usuário): é o lembrete para o operador marcar "Entregue" no Tiny. Com o pedido entregue no Tiny, ele deixa de entrar no CSV e some do painel na próxima atualização.
- **Aguardando postagem (grupo):** na visão padrão, os pedidos não enviados sem aviso e sem divergência (`data-grupo="aguardando-postagem"`) viram um grupo recolhível, quando são 3 ou mais. Com filtro ou busca ativos, ou em outra ordenação que não seja por urgência, os cartões voltam para a lista normal. A Tabela não tem grupo. O grupo começa fechado e o navegador lembra a escolha (`localStorage`, chave `painel.grupoPostagem`).
- **Entregues no painel:** o pedido entregue fica no painel só no dia da entrega. Depois, aparece na aba Entregues, que guarda o histórico local.
- **Histórico de entregas (versão 2):** `entregas_historico.json` guarda 180 dias de entregas (`DIAS_GUARDA`), e a aba mostra só as duas últimas semanas. O nome do cliente é apagado das entregas mais antigas que a semana anterior. Cada entrega guarda também a UF, a chegada efetiva (`chegada_em`: o evento mais antigo de entrega, tentativa sem sucesso ou retirada), a primeira data prevista pelos Correios (`dt_prevista`, fixada no acompanhamento depois da postagem) e o serviço. Um arquivo da versão 1 é migrado ao ler, com as entradas marcadas `incompleta`. O módulo `correios/atraso_estados.py` calcula, sem rede, os estados com atraso recorrente (últimos 90 dias, ao menos 5 entregas, 20% ou mais fora do prazo e pelo menos 3 atrasadas).
- **Recuperação em lotes:** o `tiny_rastreio.py` também grava `entregues_tiny.csv` (pedidos já entregues no Tiny, sem nova chamada ao Tiny). A cada consulta real, `correios/recuperacao.py` consulta até 80 desses rastreios (e as entradas `incompleta`) nos Correios, com pausa de 0,2 s, até 3 tentativas por rastreio. Defeito do rastreio (como HTTP 400) esgota em 3 consultas; erro passageiro (conexão, tempo esgotado, HTTP 408, 429 ou 5xx, resposta sem código HTTP) tem conta própria e esgota em 10, e 3 seguidos interrompem o lote. A fila é rotativa: quem já falhou vai para o fim, então nenhum rastreio trava os de trás. O progresso fica em `recuperacao` no histórico. Regerar do cache não recupera nada nem chama API.

### 3.4 Camada de Cotação de Frete (`Arquivos/frete/`)
- **`client.py` (`FreteClient`)**: Comunicação com os endpoints oficiais de cálculo de preço e prazo nacional dos Correios.
- **`service.py` (`FreteService`)**: Sanitização e validação de CEP, cálculo de cubagem, resolução de dimensões mínimas, classificação por menor custo/prazo e tolerância graciosa a indisponibilidade pontual de prazos.
- **`report.py` (`FreteReportGenerator`)**: Geração dos relatórios `opcoes_frete.html` e alertas em `alert_frete.js`. A página só monta o HTML: o CSS e o JS dela não ficam mais dentro do gerador. Ela carrega `web/css/main.css` e `web/css/frete.css` e, no fim do `<body>`, `web/js/frete.js` e `alert_frete.js`. Sem `<style>` nem `<script>` inline, para valer a CSP da seção 5. O modal de prazo longo do `alert_frete.js` usa as classes `.af-*` do `main.css`; o script não injeta estilo. A gravação usa `gravar_texto` (escrita atômica, ver 3.3).

### 3.5 Camada Frontend Web Modular (`web/`)
- **`web/css/main.css`**: Design tokens globais (cores HSL/HEX, espaçamentos, tipografia, bordas e sombras), variáveis CSS `:root` e `[data-theme="dark"]`, resets e navegação por abas (`.nav-tabs`), com a bolha da contagem de atrasados (`.atrasados-count`).
- **`web/css/components.css`**: Componentes da UI (cards de resumo do dashboard, controles de busca e pílulas de filtro, cards de pedidos e timeline vertical, badges de urgência e tabela de atrasados, terminal SSE do console e toasts flutuantes).
- **`web/css/frete.css`**: Estilos próprios da página de Frete (`opcoes_frete.html`), carregados depois do `main.css`, que fornece os tokens e a base. A página não carrega o `components.css`.
- **`web/js/app.js`**: Gerenciador de tema claro/escuro com alternância automática por preferência do sistema e persistência em `localStorage`, além do sistema de toasts de notificação e dos botões de copiar (código de rastreio e endereço da agência, cada um com o seu toast).
- **`web/js/dashboard.js`**: Mecanismo de busca instantânea client-side (pesquisa por pedido `#123`, nome do cliente, código de rastreio ou cidade) e filtragem interativa por status com contadores reativos. A busca acha o pedido também pelo endereço da agência de retirada, e a Tabela mostra a forma curta desse endereço no Status. Também monta o grupo recolhível "aguardando postagem" (subseção 3.3.1) e guarda em `localStorage` a ordem, a visão (Cartões, Compacta ou Tabela), os históricos abertos e o estado do grupo.
- **`web/js/frete.js`**: Script da página de Frete: tema, busca por texto e filtro de valor combinados, resumo reativo e atalhos de teclado.
- **`web/js/entregues.js`**: Script da aba Entregues (`entregues_semana.html`): alterna entre a semana atual e a anterior, sem salvar a escolha.

**Regra das páginas:** nenhuma página gerada tem `<script>` ou `<style>` inline, atributo `on...=` (como `onclick`), atributo `style=` nem URL `javascript:`. Todo script e todo estilo vêm de arquivos em `web/` (ou do `alert_frete.js`), o que permite a CSP fechada da seção 5. Para mudar estilo ou comportamento, edite o arquivo em `web/`, nunca a página gerada. O `tests/test_paginas_csp.py` gera as quatro páginas (painel, atrasados, entregues e frete) e falha se encontrar qualquer um desses itens.

### 3.6 Orquestradores e demonstração (`Arquivos/`)
- **`executar_rastreio.py`**: Roda o ciclo completo na ordem do fluxo da seção 4: Tiny, Correios e Frete. É o que o `UpdateManager` chama a cada atualização.
- **`tiny_rastreio.py`**: Fachada do Tiny. Busca os pedidos pelo `TinyClient` e grava o `rastreios_tiny.csv` pelo `TinyOrderService`.
- **`consulta_correios.py`**: Consulta os Correios e gera as páginas. `processar(usar_cache=False, pasta_dados=None, pasta_saida=None)` aceita pastas opcionais: `pasta_dados` guarda o CSV, o cache, o histórico de entregues e a contagem de atrasados; `pasta_saida` recebe as páginas. Sem elas valem `Arquivos/` e a raiz do projeto. O HTML sai de funções separadas: `montar_dashboard` (resumo e filtros; recebe `dias_max_atraso` para o chip de atrasados), `montar_pagina_atrasados` e `_linha_de_atrasado` (a linha de cada pedido da página de atrasados, com o status escolhido por `_status_do_atrasado`).
- **`consulta_frete.py`**: Cotação de frete dos pedidos em aberto e geração do `opcoes_frete.html`.
- **`demo_data.py`**: Demonstração sem credenciais. Grava um CSV e um cache fictícios numa pasta temporária e gera as páginas pelo mesmo `processar` do painel real (`usar_cache=True`), então a demonstração não diverge dele. As páginas levam o rótulo "Modo Demonstração" no cabeçalho. `python Arquivos/demo_data.py <pasta>` grava na pasta indicada. Sem pasta, grava na raiz do projeto, mas recusa quando já existe dado real em `Arquivos/` (cache, CSV ou histórico de entregues), para não trocar o painel real por pedidos inventados.
- **`web/js/logs.js`**: Streaming de logs via Server-Sent Events (SSE) `/logs`, disparo de sincronização assíncrona (`POST /atualizar`), proteção contra cliques múltiplos com cooldown e contagem regressiva fluida para a próxima verificação automática.

---

## 4. Fluxo de Dados Operacional

1. **Inicialização:**
   - O operador inicia o painel executando `python run.py` (ou com duplo clique em `ABRIR_PAINEL.bat`).
   - O servidor inicia na porta `8000` e agenda a abertura do navegador padrão.
   - Uma thread daemon inicia o ciclo de atualização automática a cada 45 minutos.

2. **Ciclo de Atualização de Dados:**
   - O operador clica em **Atualizar** no painel (ou o timer dispara automaticamente).
   - O `UpdateManager` verifica o cooldown de 150s. Se liberado, responde `200 {"status": "started"}` e inicia uma thread assíncrona.
   - **Passo 1 (Tiny):** Busca pedidos com status aberto e extrai códigos de rastreio e dados de destinatário/CEP.
   - **Passo 2 (Correios Rastreio):** Consulta o status atual de cada código no SRO dos Correios, guarda o retorno em cache e gera o `relatorio_rastreio.html`, o `pedidos_atrasados.html` e a aba Entregues (`entregues_semana.html`). Se o CSV do Tiny vier sem pedidos, as páginas são regravadas com zero cartões e a mensagem "Nenhum pedido em acompanhamento", para o painel não ficar com os pedidos antigos.
   - **Passo 3 (Correios Frete):** Realiza a cotação de PAC, SEDEX e Mini Envios para cada pedido, gerando `opcoes_frete.html` e `alert_frete.js`. Se o Tiny falhar nesse passo, a página de frete anterior é mantida.
   - Toda página é gravada de uma vez por `gravar_texto` (`.tmp` e troca), então o navegador nunca recebe uma página pela metade.
   - Conclusão é notificada via SSE para o painel atualizar as tabelas e contadores.

3. **Regeneração a partir do cache:**
   - O operador pede para regerar a página (`POST /regerar`), por exemplo depois de uma mudança no modelo das páginas.
   - O `UpdateManager` recarrega o `consulta_correios` e roda `processar(usar_cache=True)`: as três páginas são refeitas com o último retorno dos Correios em cache, sem chamar o Tiny nem os Correios.
   - Vale no máximo uma regeneração a cada 5 segundos (`429` com `remaining`) e nunca junto de uma atualização. Sem cache, a resposta é `409` com "não há dados em cache"; qualquer outro erro mostra só uma mensagem genérica ao navegador.

---

## 5. Diretrizes de Segurança

- **Segregação de Credenciais:** Tokens e códigos de acesso são lidos exclusivamente via variáveis de ambiente (`.env`).
- **Sanitização de Logs:** A fila SSE intercepta e mascara tokens em tempo real (`token=***`, `Bearer ***`).
- **Defesa em Profundidade HTTP:** O servidor só entrega o que está na lista de permissão (páginas `.html` da raiz, `alert_frete.js` e `web/`) e rejeita qualquer tentativa de navegação fora dela: `..`, arquivos `.env` e `.git`, código Python (`.py`), `Arquivos/`, `tests/` e os caches JSON. A resposta é `403` (tentativa de `..`) ou `404`.
- **Rede, Host e Origem:** Só clientes da rede local (loopback e redes privadas) são atendidos. O cabeçalho `Host` precisa apontar para este servidor, o que barra DNS *rebinding*. Todo POST (`/atualizar` e `/regerar`) confere `Origin`/`Referer`, o que barra CSRF. Não há CORS.
- **Cabeçalhos de segurança:** Toda resposta leva `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` e uma `Content-Security-Policy` sem `'unsafe-inline'`: `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'`. Por isso nenhuma página pode ter script ou estilo inline (regra na seção 3.5, garantida por `tests/test_paginas_csp.py`).
- **Erros sem vazamento:** O `/regerar` devolve ao navegador uma mensagem genérica em qualquer erro inesperado, e só a falta de cache tem mensagem própria. O detalhe fica no terminal e no log.

---

## 6. Testes e CI

- **Testes:** ficam em `tests/` e rodam com `python -m pytest tests/`, sem rede (Tiny e Correios mockados). Cobrem as regras de status, os cartões, as páginas geradas, o servidor e a orquestração, em `tests/test_executar_rastreio.py` e `tests/test_consulta_frete_processar.py`. O `tests/test_paginas_csp.py` segura a regra de páginas sem script ou estilo inline (subseção 3.5).
- **CI (`.github/workflows/ci.yml`):** roda em Python 3.11 e 3.12: `compileall`, `ruff check .` e `pytest` com `--cov=Arquivos --cov-fail-under=80`. Abaixo de 80% de cobertura, o CI falha. Na última medição (08/12/2026) a cobertura era de 91%.