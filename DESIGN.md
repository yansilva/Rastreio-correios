---
name: Rastreio Correios
description: Painel local de expedição que mostra, de relance, quais pedidos do Tiny ERP estão atrasados ou parados.
colors:
  primary: "#2554d9"
  primary-hover: "#1d44b8"
  primary-light: "#eef2fd"
  on-primary: "#ffffff"
  link: "#2554d9"
  bg: "#f6f7f9"
  surface: "#ffffff"
  surface-hover: "#f1f3f6"
  header-bg: "#f1f3f6"
  border: "#e3e6ea"
  border-strong: "#7b8594"
  text-main: "#101828"
  text-muted: "#475467"
  text-subtle: "#667085"
  success: "#15803d"
  success-bg: "#dcfce7"
  success-border: "#bbf7d0"
  warning: "#b45309"
  warning-bg: "#fef3c7"
  warning-border: "#fde68a"
  danger: "#b91c1c"
  danger-bg: "#fee2e2"
  danger-border: "#fecaca"
  high-text: "#9a3412"
  high-bg: "#ffedd5"
  info: "#0284c7"
  info-bg: "#e0f2fe"
  info-border: "#bae6fd"
  info-text: "#0369a1"
  success-text: "#166534"
  warning-text: "#92400e"
  purple: "#9333ea"
  purple-bg: "#f3e8ff"
  purple-border: "#e9d5ff"
  purple-text: "#7e22ce"
  teal-text: "#0f766e"
  teal-bg: "#f0fdfa"
  teal-border: "#99f6e4"
  console-bg: "#0f172a"
  console-header: "#1e293b"
  console-text: "#f8fafc"
typography:
  display:
    fontFamily: "Segoe UI Variable Display, Segoe UI, system-ui, -apple-system, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "1rem"
    fontWeight: 600
    lineHeight: 1.4
  number:
    fontFamily: "Segoe UI Variable Display, Segoe UI, system-ui, -apple-system, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: 1.1
    fontFeature: "tabular-nums"
  body:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
  secondary:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 500
    lineHeight: 1.5
  badge:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Roboto, Helvetica Neue, Arial, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.4
  mono:
    fontFamily: "Cascadia Mono, Cascadia Code, ui-monospace, SFMono-Regular, Consolas, monospace"
    fontSize: "0.8125rem"
    fontWeight: 400
rounded:
  sm: "6px"
  md: "8px"
  lg: "10px"
  full: "9999px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.secondary}"
    rounded: "{rounded.md}"
    padding: "0 14px"
    height: "36px"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
    textColor: "{colors.on-primary}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text-main}"
    borderColor: "{colors.border-strong}"
    rounded: "{rounded.md}"
    padding: "0 14px"
    height: "36px"
  nav-tab:
    backgroundColor: "transparent"
    textColor: "{colors.text-muted}"
    rounded: "0"
    padding: "0 12px"
    height: "40px"
  nav-tab-active:
    textColor: "{colors.text-main}"
    indicator: "inset 0 -2px 0 {colors.primary}"
  filter-pill:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text-muted}"
    borderColor: "{colors.border-strong}"
    rounded: "{rounded.sm}"
    padding: "0 10px"
    height: "32px"
  filter-pill-active:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
  search-input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text-main}"
    borderColor: "{colors.border-strong}"
    rounded: "{rounded.md}"
    padding: "0 12px 0 36px"
    height: "40px"
  dash-card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text-main}"
    rounded: "{rounded.lg}"
    padding: "14px 16px"
  order-card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: "14px 16px"
  badge-red:
    backgroundColor: "{colors.danger-bg}"
    textColor: "{colors.danger}"
    rounded: "{rounded.sm}"
    padding: "2px 8px"
---

# Design System: Rastreio Correios

> **Direção atual: "Mesa Limpa"** (aprovada pelo usuário em 2026-11-24). Este documento já descreve a direção nova. A implementação segue `.equipe/brief-mesa-limpa.md` (lotes A–D do frontend); até o fim dela, partes do código ainda usam a direção anterior, resumida em **Histórico de direção**, no fim do arquivo.

## Overview

**Creative North Star: "A Mesa Limpa"**

O painel é uma ferramenta de operação diária. Quem o abre quer saber, em poucos segundos, o que chegou, o que está parado e o que está atrasado. A Mesa Limpa é uma mesa de trabalho arrumada: superfícies brancas e planas sobre um cinza frio muito claro, linhas finas no lugar de sombras, tipografia do sistema e cor só onde há algo a fazer.

O sistema é denso sem ser apertado. Os números do resumo são médios e alinhados (algarismos de largura fixa); a lista de pedidos rola abaixo, com cada pedido num cartão plano e uma linha do tempo vertical de eventos. A busca e os filtros ficam sempre à vista.

O sistema tem modo claro e escuro, com a alternância seguindo a preferência do sistema operacional. No escuro, as superfícies são grafite frio, sem azul-marinho.

**Key Characteristics:**
- Superfícies planas e bordas de 1px; sombra só como resposta ao hover.
- Cor de status (vermelho, laranja, âmbar, verde, roxo, azul) é o principal sinal de urgência, sempre com texto.
- Fonte do sistema, sem fonte web; códigos de rastreio em monoespaçada.
- Cantos discretos (6 a 10px); o círculo completo fica para o botão flutuante e para contadores.
- Movimento só de cor e borda, em 120ms.
- Português brasileiro em todos os rótulos.

## Colors

A paleta é fria e neutra, com um único azul de ação e um conjunto de cores semânticas para estados de pedido. Os tokens mantêm os nomes de `web/css/main.css` (`--color-*`); só os valores mudam.

### Primary
- **Azul Ação** (`--color-primary`, #2554d9; 6,27:1 com texto branco): ação principal e seleção ativa. Usado no botão "Consultar Tiny e Correios", no filtro ativo e no sublinhado da aba atual. O título do painel deixa de ser azul.
- **Azul Pressionado** (`--color-primary-hover`, #1d44b8): hover do botão principal.
- **Azul Névoa** (`--color-primary-light`, #eef2fd): fundo do cartão de resumo ativo.
- **Link** (`--color-link`, #2554d9 no claro; #8db0ff no escuro).

### Neutral
- **Papel** (`--color-bg`, #f6f7f9): fundo da página.
- **Superfície** (`--color-surface`, #ffffff): cartões, campos, tabelas e barras.
- **Superfície 2** (`--color-surface-hover` e `--color-header-bg`, #f1f3f6): cabeçalho de tabela, hover de linha, aba e segmento pressionados.
- **Borda** (`--color-border`, #e3e6ea): cartões e divisórias.
- **Borda de controle** (`--color-border-strong`, #7b8594): contorno de campos, filtros e botões secundários (3,73:1 sobre a superfície; 3,48:1 sobre o papel).
- **Tinta** (`--color-text-main`, #101828): texto principal.
- **Tinta Discreta** (`--color-text-muted`, #475467): rótulos e metadados (7,69:1 na superfície; 6,92:1 na Superfície 2).
- **Tinta Sutil** (`--color-text-subtle`, #667085): placeholder, contadores dentro de filtros e números zerados. Só sobre `--color-surface` (4,97:1) ou `--color-bg` (4,64:1); sobre a Superfície 2 fica em 4,48:1 e não passa.

### Status (sem mudança de valor)
- **Crítico** (7+ dias): texto `--color-danger` #b91c1c sobre `--color-danger-bg` #fee2e2 (5,30:1).
- **Alto** (5–6 dias): texto `--color-high-text` #9a3412 sobre `--color-high-bg` #ffedd5 (6,38:1).
- **Atenção** (3–4 dias) e **Aguardando retirada**: texto `--color-warning-text` #92400e sobre `--color-warning-bg` #fef3c7 (6,37:1).
- **Entregue**: `--color-success-text` #166534 sobre `--color-success-bg` #dcfce7 (6,49:1).
- **Devolvido**: `--color-purple-text` #7e22ce sobre `--color-purple-bg` #f3e8ff (5,92:1).
- **Em trânsito / informação**: `--color-info-text` #0369a1 sobre `--color-info-bg` #e0f2fe (5,17:1).
- **Saiu para entrega** (novo, 2026-11-25): `--color-teal-text` #0f766e sobre `--color-teal-bg` #f0fdfa (5,25:1), borda `--color-teal-border` #99f6e4. O degrau entre o azul e o verde.
- **Borda do selo "Mais barato"** (#bfdbfe, `--color-badge-border`): exceção de página em `Arquivos/frete/report.py`; no escuro, `rgba(147, 197, 253, 0.35)`.

**Exceções do detector** (registradas em `.impeccable/config.json`, só para o arquivo indicado):
- `side-tab` em `web/css/components.css`: a borda esquerda de 3px da timeline usa a cor neutra `--color-border` como trilho; não é acento colorido.
- `design-system-font` em `web/css/components.css`: `Sfmono-Regular` é o fallback monoespaçado da pilha mono.

### Named Rules
**The One Signal Rule.** O azul de ação aparece em no máximo um elemento de decisão por área visível. Cor de status é reservada para estado do pedido; nunca usar vermelho ou verde como decoração.

**The Contrast Floor Rule.** Texto precisa de 4,5:1 sobre o fundo onde aparece, nos dois temas, inclusive em selos de fundo translúcido (medir com a composição do alfa sobre a superfície real). Recalcule sempre que um hexadecimal mudar.

**The Control Edge Rule.** Campos, filtros e botões cujo contorno é o único limite visível usam `--color-border-strong`, com pelo menos 3:1 contra o fundo nos dois temas (WCAG 1.4.11). A borda fina `--color-border` fica para cartões e divisórias.

## Typography

**Sans:** pilha do sistema, sem fonte web. `--font-sans: "Segoe UI Variable Text", "Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif`. Título e números usam `--font-display: "Segoe UI Variable Display", "Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif`.
**Mono:** `--font-mono: "Cascadia Mono", "Cascadia Code", ui-monospace, SFMono-Regular, Consolas, monospace`, para códigos de rastreio, CEP e o console de logs.
**Números:** `font-variant-numeric: tabular-nums` em resumo, contadores, datas, dias, preços e colunas numéricas.

A Inter deixa de ser carregada (`@font-face` sai de `main.css` e do frete). O arquivo `web/fonts/InterVariable.woff2` fica no repositório até o usuário decidir sobre ele; a direção não depende dele. No Windows a fonte é a Segoe UI Variable; no Android, Roboto; no iPhone, San Francisco.

### Hierarchy
Escala de seis degraus (12, 13, 14, 16, 20 e 24px = 0.75, 0.8125, 0.875, 1, 1.25 e 1.5rem). Pesos 400, 500 e 600; 700 e 800 saem.
- **Display** (600, 24px / 1.2, -0.01em; 20px no celular): título da página, uma vez por página.
- **Number** (600, 24px / 1.1, tabular; 20px no celular): números do resumo.
- **Title** (600, 16px / 1.4): número e cliente no cabeçalho do cartão de pedido.
- **Body** (400, 14px / 1.5): texto de evento e células de tabela.
- **Secondary** (500, 13px): meta do cabeçalho, botões, abas, filtros, rótulos do resumo, datas.
- **Badge / Caption** (600, 12px): selos, contadores e cabeçalho de tabela. Menor tamanho permitido.
- **Campos no celular:** busca, seletor de ordem e valores do frete em 16px até 640px (o iOS não amplia a página ao focar).

Sem caixa-alta: rótulos do resumo, cabeçalhos de tabela, selos e o título da faixa de ação passam a usar caixa normal, sem `letter-spacing`.

### Named Rules
**The Zero Is Calm Rule.** Contador zerado não chama atenção: sem atrasos nem retiradas a faixa vira uma linha verde calma; chips, filtros e cartões zerados ficam neutros (filtro e chip com borda tracejada, número em Tinta Sutil) e não filtram; o mesmo vale para os totais zerados da página de atrasados.

**The One Meaning Per Color Rule.** Verde é "entregue" e vermelho, laranja e âmbar são pendências; o frete não usa verde para "disponível".

**The Number First Rule.** Em cada cartão de resumo, o número vem antes do rótulo.

**The Ramp Rule.** Nenhum texto abaixo de 12px, e todo tamanho cai num dos seis degraus.

## Layout & Density

Coluna central de 1040px, com 24px de margem lateral no desktop e 12px no celular.

**Cabeçalho (`header`):**
- **A partir de 1100px:** duas linhas. Na primeira, o título e a meta, alinhados à esquerda. Na segunda, as abas à esquerda e as ferramentas (`.header-tools`: tema e "Consultar Tiny e Correios") à direita, na mesma linha. Uma borda de 1px (`--color-border`) fecha o cabeçalho, com 20px até a faixa de ação.
- **De 641 a 1099px:** título e meta, depois as abas e, abaixo delas, as ferramentas (decisão do usuário).
- **Até 640px:** título na linha de cima com o tema (ícone de 44px) à direita; a meta curta numa linha, a 12px: "Dados 04/11 15:24 (há 13 min) · próxima em 35 min"; abas fixas no topo (ver Navigation); "Consultar" vira o botão flutuante.
- A idade dos dados ("há N min") fica sempre visível. A meta usa `.meta-longo`/`.meta-curto` e `.contagem-completa`/`.contagem-curta`, escolhidas por CSS.

**Densidade:**
- Espaço entre blocos: 12px (cartões entre si), 16px (busca → filtros → lista), 20px (cabeçalho → conteúdo). Escala de espaçamento: 4, 8, 12, 16, 20, 24px.
- Cartões: 14×16px de espaço interno. Linha de tabela: 44px no desktop. Alvos: 32–40px no desktop, 44px no celular.
- Cartões de resumo em grade de 4 colunas (desktop); no celular, faixa de 4 colunas com o número acima de um rótulo de 12px, alinhados pelo topo (`justify-content: flex-start`), com 8×4px de espaço interno.
- O contador de pedidos (`#filterCount`) fica à direita da busca, na mesma linha (`.search-row`).

## Elevation & Depth

Plano por padrão. Em repouso, nada tem sombra, exceto o botão flutuante do celular.

### Shadow Vocabulary
- **Repouso** (`--shadow-sm: none`): cartões, campos, filtros e botões.
- **Hover** (`--shadow-md: 0 1px 2px rgba(16, 24, 40, .06), 0 2px 8px -2px rgba(16, 24, 40, .08)`): cartão de resumo e cartão de pedido, junto com a borda passando a `--color-border-strong`. No escuro, `--shadow-md: 0 0 0 1px #343c49` (um anel, porque sombra some no escuro).
- **Ação flutuante** (`--shadow-lg`, como hoje): só o botão flutuante do celular.
- **Foco** (contorno, não sombra): `outline: 2px solid var(--color-primary); outline-offset: 2px` em todo controle; na busca, borda azul e anel `0 0 0 3px` a 15% do azul.

### Named Rules
**The Quiet Lift Rule.** Sombras são resposta a estado. Nada sobe (`translateY`) no hover; muda a borda e entra a sombra mínima.

## Shapes

- `--radius-sm` (6px): filtros, chips da faixa de ação, selos, segmentos da visão.
- `--radius-md` (8px): campos, botões, menu Opções, contêiner do controle segmentado.
- `--radius-lg` (10px): cartões de resumo, cartões de pedido, tabelas, faixa de ação, estado vazio.
- `--radius-full`: só o botão flutuante, os pontos de status e o contador da aba Atrasados.

Bordas sempre de 1px. A timeline usa trilho de 3px em `--color-border`. Nenhum acento colorido na lateral de cartões (a borda lateral do frete já saiu).

## Motion

- `--motion: 120ms ease-out`, só em `color`, `background-color`, `border-color` e `box-shadow`. Sem `transition: all`, sem `translateY` no hover, sem `scale` no clique.
- O giro do ícone no botão de consulta continua: é feedback de "consultando". O `fadeIn` dos cartões do frete sai.
- `@media (prefers-reduced-motion: reduce)`: `transition: none` e `animation: none` em tudo; o botão de consulta mostra o estado só pelo texto.

## Components

### Buttons
- **Primary (`.btn-action`):** fundo Azul Ação, texto branco, 36px de altura, 0×14px, 13px peso 600, raio de 8px, sem sombra. Hover: Azul Pressionado. No celular vira o círculo flutuante de 52px no canto inferior direito, com `--shadow-lg` e `aria-label`.
- **Secondary (`.btn-theme`, `.btn-copy`, `.btn-limpar`):** fundo Superfície, borda `--color-border-strong`, texto Tinta, 36px, raio de 8px. Hover: fundo Superfície 2. No celular, 44px.
- **Disabled:** fundo Superfície 2, texto Tinta Sutil, borda `--color-border`, sem movimento.

### Navigation (`.nav-tabs`)
- **Fonte única:** `nav_html(ativa, atrasados=None)` em `Arquivos/correios/navegacao.py`. Ordem fixa: Painel, Atrasados, Entregues, Opções de Frete. A aba ativa leva `class="nav-tab active"` e `aria-current="page"`.
- **Style:** abas sublinhadas, sem borda nem pílula. Texto Tinta Discreta, 13px peso 500, 40px de altura, 0×12px, raio 0. Ícone de 16px à esquerda, na cor do texto.
- **Aba atual:** texto Tinta, peso 600, e sublinhado de 2px em Azul Ação (`box-shadow: inset 0 -2px 0 var(--color-primary)`). Sem fundo.
- **Hover:** texto Tinta e fundo Superfície 2.
- **Contagem de atrasados (`.atrasados-count`, valores fechados na 24ª crítica, 2026-12-04):** só com valor > 0 e só nas páginas que recebem a contagem. Até a 24ª ela não tinha regra no CSS e aparecia como texto solto.
  - Bolha: `display: inline-flex`, centralizada; `min-width: 18px`, `height: 18px`, `padding: 0 6px`, `margin-left: 6px`; raio cheio (`--radius-full`); sem borda.
  - Texto: 12px peso 600, `tabular-nums`, `line-height: 1`.
  - Cor: a mesma família do chip de atrasados, pelo mesmo `data-urgencia` no `<span>` (`baixa` → `--color-warning-text` sobre `--color-warning-bg`; `media` → `--color-high-text` sobre `--color-high-bg`; `alta` → `--color-danger` sobre `--color-danger-bg`). Sem o atributo (página que só recebe o número), usa a família âmbar. Contraste: os pares dos selos (claro 6,37/6,38/5,30:1).
  - Na aba ativa, a bolha não muda. No celular (abas sem ícone), igual.
- **Celular (até 640px):** nav fora do `<header>`, `position: sticky` no topo, fundo Superfície e borda inferior de 1px; quatro abas numa linha, sem ícones, 44px de altura, 13px.

### Faixa de ação (`.action-strip`)
- Fundo Superfície, borda `--color-border`, raio de 10px, 8×12px de espaço interno. Título "Precisam de ação" em Secondary, Tinta Discreta, sem caixa-alta.
- **Borda sempre neutra** (decisão de 2026-11-24, 17ª crítica): a faixa nunca fica com borda vermelha, nem com atraso. Quem mostra a urgência é o chip de atraso, com ícone e número na cor do nível mais grave (ver "Chip de atrasados pelo pior nível"). Uma borda de alarme no contêiner repete o chip e, quando fica fixa, dá alarme falso (acontecia com 0 atrasados).
- **Chips (`.action-chip`), todos no mesmo molde contornado:**
  - fundo transparente, borda de 1px `--color-border-strong`, raio de 6px;
  - rótulo em Secondary (13px, peso 500, Tinta);
  - número em 13px, peso 600, tabular;
  - altura de 38px no desktop (aceita pelo coordenador) e 44px no celular.
- **Cor só no ícone e no número:** o atraso na cor do nível mais grave presente (ver abaixo), âmbar (`--color-warning-text`) na retirada e roxo (`--color-purple-text`) no aviso.
  - Zerado: Tinta Sutil e borda tracejada.
  - Nenhum chip tem fundo tingido em repouso, para a informação (aviso) não pesar mais que a urgência (atraso).
- **Chip de atrasados pelo pior nível** (24ª crítica, aprovado pelo usuário em 2026-12-04; substitui o "sempre vermelho"). Com 7 atrasados todos em Atenção, o chip vermelho prometia um Crítico que não existia. O backend põe no botão `.action-chip[data-filter="atrasado"]` o atributo `data-urgencia`, calculado pelo atrasado mais grave da lista:
  | `data-urgencia` | Quando | Ícone e número | Fundo e borda do estado ativo |
  |---|---|---|---|
  | `baixa` | só Atenção (3–4 dias) | `--color-warning-text` | `--color-warning-bg`, borda `--color-warning-text` |
  | `media` | algum Alto (5–6 dias), nenhum Crítico | `--color-high-text` | `--color-high-bg`, borda `--color-high-text` |
  | `alta` | algum Crítico (7+ dias) | `--color-danger` | `--color-danger-bg`, borda `--color-danger` |
  - Sem atrasados, o chip fica zerado e sem o atributo (The Zero Is Calm Rule).
  - O rótulo "Atrasados" continua em Tinta, também no estado ativo. Contraste do número sobre o fundo ativo, claro: 6,37:1 (âmbar), 6,38:1 (laranja) e 5,30:1 (vermelho), os mesmos pares dos selos; no escuro, os mesmos pares dos selos, todos ≥ 4,5:1 (âmbar medido: 8,63:1). Em repouso, sobre a Superfície, o vermelho mediu 6,47:1 (claro) e 6,32:1 (escuro); o QA mede o âmbar e o laranja em repouso nos dois temas.
  - O `title` continua "Mais de 3 dias em trânsito desde a postagem."; a cor não é o único sinal, porque o nível aparece em cada cartão.
- **Ativo:** fundo tingido da família do chip, com borda na cor do texto.
  - O atraso usa a família do seu `data-urgencia` (tabela acima).
  - A retirada usa `--color-warning-bg` e borda `--color-warning-text`.
  - O aviso usa `--color-purple-bg` e borda `--color-purple-text`.
  - Hover: fundo Superfície 2.
- **Calma:** "Nada atrasado nem aguardando retirada" numa linha, fundo `--color-success-bg`, texto `--color-success-text`, ícone de check, 8×12px.
  - Com aviso (decisão do usuário, 2026-11-24): a linha calma continua e o chip "**N** Com aviso" fica na mesma linha, encostado à direita (`margin-left: auto`) no desktop. É o mesmo chip contornado, sobre o fundo Superfície, para não se misturar ao verde.
  - No celular, para caber numa linha só, o texto calmo usa o padrão de rótulo longo e curto dos chips: longo em `.sr-only`, curto "Nada atrasado" com `aria-hidden`, e o chip "**N** Aviso" ao lado.
- **Celular:** o título sai da tela (sr-only) e os chips ficam lado a lado, cada um do tamanho do texto.

### Resumo (`.dash-card`, `.summary-card`)
- Fundo Superfície, borda `--color-border`, raio de 10px, 14×16px, sem sombra. Hover: borda forte e `--shadow-md`. Ativo: borda de 2px em Azul Ação e fundo Azul Névoa.
- Número em Number (24px, 600, tabular) na cor Tinta; zerado em Tinta Sutil. Rótulo em Secondary (13px), Tinta Discreta, caixa normal.
- Ícone do painel: 32×32, fundo Superfície 2, raio de 8px, traço na cor Tinta Discreta (o tom de status só no cartão ativo). Some no celular.
- Os quatro cartões do painel (Não enviados, Em trânsito, Entregues hoje, Devolvidos) **não somam o total**: o pedido aguardando retirada não entra em nenhum deles (o token `aguardando_retirada` substitui `em_transito`) e fica só na faixa de ação. Os atrasados continuam contados no cartão do status deles e também aparecem na faixa. O total de pedidos é o do contador ao lado da busca.

### Filtros de status (`.filter-pill`)
- Antes eram pílulas redondas; agora são **filtros de raio 6px** (`--radius-sm`).
- 32px de altura (44px no celular), 0×10px, 13px peso 500, fundo Superfície, borda `--color-border-strong`, texto Tinta Discreta. Contador (`.pill-count`) em 12px, Tinta Sutil, tabular.
- **Ativo:** fundo Azul Ação, texto e contador brancos.
- **Zerado:** borda tracejada em `--color-border`, sem filtrar.
- **Layout:** ativas primeiro e zeradas no fim.
  - Até 640px (celular): uma linha só, com rolagem horizontal; com Tab, o filtro rola até ficar visível.
  - De 641px para cima (desde 2026-11-25, com a 9ª pílula; aprovado pelo usuário na 18ª crítica): os filtros **quebram em linhas**, com 8px entre elas, sem rolagem nem esmaecimento. Nove pílulas não cabem nos 1040px do contêiner (estouram 133px), e em 1024px a rolagem escondia 228px.

### Selos (`.badge`, `.dias-badge`)
- **Style:** bolinha de 6px na cor do texto (`::before`, `border-radius: 50%`) e o texto; 12px peso 600, caixa normal, 2×8px, raio de 6px, `white-space: nowrap`, fundo tingido e borda da mesma família.
- **Texto:** sempre diz o estado; o atraso diz o nível ("Atrasado · 6 dias · Alto"). A cor nunca é o único sinal.
- **Variants:** `badge-red` (Crítico, devolvido em alerta), `badge-orange` (Alto), `badge-yellow` (Atenção, aguardando retirada, sem postagem, Tiny desatualizado), `badge-neutral` (não enviado), `badge-green` (entregue), `badge-purple` (devolvido; com `badge-aviso`, o selo curto "Aviso" das visões Compacta e Tabela), `badge-blue` (em trânsito, postado), `badge-teal` (saiu para entrega).
- **Descrição:** a explicação fica num `<span class="sr-only">` logo depois do selo.
- **Selo neutro (`badge-neutral`, definido em 2026-11-30, 19ª crítica):** "Não enviado". Só tokens que já existem: fundo `--color-surface-hover` (Superfície 2), texto `--color-text-muted` (Tinta Discreta), borda de 1px `--color-border`, bolinha na cor do texto.
  - Claro: #475467 sobre #f1f3f6, 6,92:1. Escuro: #a3adbb sobre #1b212a, 7,13:1.
  - Mesmo molde dos outros selos (12px peso 600, 2×8px, raio de 6px).
- **The Amber Means Action Rule.** O âmbar (`badge-yellow`) fica só para o que pede ação: aguardando retirada, sem postagem (o Tiny diz enviado e os Correios só têm a etiqueta), Atenção (3–4 dias) e Tiny desatualizado. Estado que só espera, como "Não enviado", usa o selo neutro. Com 17 pedidos não enviados em âmbar (19ª crítica), a retirada real sumia na lista.

### Cartões de pedido (`.order-card`)
- Fundo Superfície, borda `--color-border`, raio de 10px, sem sombra; hover com borda forte e `--shadow-md`.
- **Cabeçalho (`.order-header`):** fundo Superfície (não mais cinza) e borda inferior de 1px; 14×16px. À esquerda, "#43122" e o cliente em Title; abaixo, o rastreio em mono 13px. À direita, o selo, "Último evento hoje" e "Copiar rastreio".
- **Situação no Tiny (`.order-tiny-status`):** só aparece quando a situação do Tiny diverge do status dos Correios (decisão do usuário, 2026-11-24). Quando confirma o que os Correios já dizem (por exemplo, "Enviado" com o pedido em trânsito), a linha não é renderizada. **Pedido não enviado** (`nao_enviado`, os Correios ainda não têm o objeto): a linha **nunca aparece** (21ª crítica, 2026-11-30, aprovado pelo usuário; substitui a regra da 19ª). O Tiny vira "Enviado" quando a etiqueta é emitida, antes da postagem: isso é o fluxo normal, não divergência. O caso que importa, etiqueta parada há mais de 2 dias, já aparece no selo âmbar "Sem postagem", com a divergência dele. O resto da regra continua igual. Quem decide se diverge é o backend (`Arquivos/correios/cards.py`); o frontend não esconde por CSS. O selo "Tiny desatualizado" continua para a divergência que pede ação.
- **Celular (≤640px), `.order-meta`:** flex com quebra (`flex-wrap: wrap`, 6×8px de espaço), como na Compacta: selo, "Último evento" e "Copiar rastreio" vão para a linha de baixo quando não cabem, nunca se sobrepõem (antes, em 360px, o selo Crítico cobria "Último evento" em 14px).
- **Evento:** data em Secondary tabular, texto em Body, local em peso 600.
- **Timeline:** trilho de 3px em `--color-border`, bolinha de 10px. Evento crítico pinta bolinha e trilho na cor do status, sem fundo tingido.
- **Encerrados (`.order-closed`):** título em Tinta Discreta, no fim da lista.
- A ordem por urgência, o "Tiny desatualizado" e o histórico em `<details class="order-history">` continuam.

### Página Atrasados (`pedidos_atrasados.html`, revista na 24ª crítica, 2026-12-04)
Aprovado pelo usuário. Com os primeiros atrasados reais, a página mostrava "Em trânsito" para as retiradas (43530, 43449), e no celular o status sumia.
- **Status:** o mesmo do Painel, como selo, não como texto solto. `aguardando_retirada` → `badge badge-yellow` "Aguardando retirada"; em trânsito → `badge-blue`; saiu para entrega → `badge-teal`; devolvido → `badge-purple`. Quem escreve é o backend (`_linha_de_atrasado`).
- **Celular (≤640px):** a célula Status deixa de ser `.col-secundaria` e aparece no cartão logo depois de "Dias", com o rótulo "Status". Assim, a retirada atrasada mostra "4 dias · Atenção" e "Aguardando retirada". Último Evento, Postagem e Local continuam secundários.
- **Colunas no desktop:** "Último Evento" é a coluna que explica o atraso e fica com o maior espaço: `min-width: 220px`, texto inteiro, quebrando linha, sem reticências nem `line-clamp`. "Dias", "Status" e "Ações" ficam do tamanho do conteúdo (`width: 1%; white-space: nowrap`). Em 1440px, antes: Último Evento 115px e cortado, Dias 153px, Ações 156px, linha de 113px.
- Totais (Total, Crítico, Alto, Atenção) e escala de cores continuam iguais.
- **Aviso na célula Status (26ª crítica, aprovado pelo usuário em 2026-12-09):** no celular o "Último Evento" some, e o Aviso dos Correios ia junto. O backend (`_linha_de_atrasado`) escreve o selo curto também na célula Status, depois do selo de status (e da retirada curta, se houver):
  ```html
  <td data-label="Status">
    <span class="badge badge-blue">Em trânsito</span>
    <span class="badge badge-purple badge-aviso badge-aviso-status" title="Aviso dos Correios: {texto}">Aviso</span><span class="sr-only status-aviso-sr"> Aviso dos Correios: {texto}</span>
  </td>
  ```
  - **Só até 640px:** `.badge-aviso-status` e `.status-aviso-sr` ficam `display: none` acima de 640px, onde o "Último Evento" já mostra o aviso. Até 640px aparecem, e o selo de "Último Evento" (oculto) não é lido duas vezes, porque a célula inteira está oculta.
  - Selo e cor iguais aos da Compacta (roxo, texto "Aviso"); no celular, na mesma linha do selo de status quando couber, quebrando para baixo quando não.
- **Ações empilhadas só aqui:** no Atrasados, "Copiar rastreio" e "Copiar endereço" ficam um embaixo do outro na coluna Ações (`flex-direction: column; align-items: stretch`, `min-width: 140px`). A regra é escopada a `table:has(td[data-label="Último Evento"])` e nunca vale para a Tabela do Painel, onde as ações ficam numa linha (a regra sem escopo deixava toda linha da Tabela com 97px).
- **Larguras (desktop):** ver "Tabelas" e, a partir da 29ª crítica, o bloco abaixo, que prevalece nesta página.

#### Atrasados: decisões da 29ª crítica (aprovadas pelo usuário em 2026-12-11)
Foco no PC (1024px ou mais); no celular só precisa caber. O fundo âmbar leve das linhas (`tr.urgencia-*`), o selo de nível ("4 dias · Atenção") e a escala continuam iguais.

- **Largura da página:** só no Atrasados, o contêiner vai até **1280px** (`max-width: 1280px`, com as mesmas margens laterais); as outras páginas continuam com 1040px. Gancho: classe `pagina-atrasados` no `<body>` (backend), e a regra de largura escopada a ela.
- **Colunas, na ordem:** Pedido · Cliente · Rastreio · Dias · **Prazo dos Correios** · Último Evento · Local · Status (só quando os status se misturam, regra atual) · Ações. **Postagem sai** da tabela em todas as larguras; a data vai no `title` da célula Dias (`title="Postado em 07/12/2026"`) e num `.sr-only` depois do selo (" , postado em 07/12/2026"), para o leitor de tela não perder a informação. No celular, o cartão também deixa de ter Postagem.
- **Larguras por faixa** (`min-width` nas que quebram; `width: 1%; white-space: nowrap` nas que não quebram):

  | Coluna | 1280–1440px (tabela ~1240px) | 1024–1279px (tabela ~980px) |
  |---|---|---|
  | Pedido | nowrap, ~70px | nowrap, ~64px |
  | Cliente | `min-width: 180px`, até 2 linhas | `min-width: 120px`, até 2 linhas |
  | Rastreio | nowrap, ~130px | nowrap, ~120px |
  | Dias | nowrap, ~130px | nowrap, ~125px |
  | Prazo dos Correios | nowrap, ~110px | nowrap, ~100px |
  | Último Evento | o resto, `min-width: 220px` | o resto, `min-width: 170px` |
  | Local | `min-width: 150px` (cidades longas em 1 linha) | sai como coluna: vira 2ª linha do Último Evento (ver abaixo) |
  | Status | nowrap, `width: 1%` (~110px; antes 142px) | nowrap, `width: 1%` |
  | Ações | 2 botões empilhados, `width: 1%`, ~170px | idem |

  - **Local entre 1024 e 1279px:** a célula Local vira `.col-secundaria` (fora da tela, presente para o leitor), e o Último Evento ganha uma 2ª linha `<span class="evento-local">Rio de Janeiro/RJ</span>` em 12px, Tinta Discreta. O backend escreve o span sempre; ele fica `display: none` a partir de 1280px (onde a coluna Local aparece) e até 640px (onde o Último Evento é secundário). Assim o espaço vai para Cliente e Último Evento, e a tabela cabe sem rolar em 1024px. Se ainda faltar (Status presente e nomes longos), rola o `.table-wrapper`, nunca a página.
  - **641–1023px:** continuam as regras da 26ª (sai Último Evento quando há Status; Aviso no Status; Cliente visível), agora sem Postagem.
  - Linha alvo no PC: 1 linha de texto por célula em 1280px+, exceto Último Evento (até 2) e Cliente (até 2).
- **Título visível da tabela:** um `h2` acima do `.table-wrapper` (abaixo dos cartões de resumo), no estilo dos títulos da Entregues (16px peso 600, Tinta, margem 0 0 12px):
  - "**6 pedidos há mais de 3 dias em trânsito · 2 fora do prazo dos Correios**".
  - Singular: "1 pedido há mais de 3 dias em trânsito"; "· 1 fora do prazo dos Correios"; com zero, "· nenhum fora do prazo dos Correios". Sem data prevista em nenhum, a segunda parte some.
  - Números em `tabular-nums`. Com a lista vazia, não há título (só o estado vazio "Nada atrasado").
  - **Subtítulo (`.meta`)**: "Atrasado aqui: mais de 3 dias desde a postagem · Dados de 11/12 10:48" (antes, "Pedidos com mais de 3 dias em trânsito · …", que o título agora já diz).
  - **Título da aba (`<title>`)**: "Atrasados — Rastreio Correios" (mesmo molde da Entregues, "Entregues — Rastreio Correios"); sai "Mais de 3 Dias".
- **Coluna "Prazo dos Correios"** (mesma régua da Entregues):
  - **Data usada:** a primeira data prevista guardada (`historico_entregas.prevista_inicial`), nunca a recalculada. **"Hoje" é a data dos dados** (o momento da consulta que gerou a página), não a hora em que alguém abre a página: a página é estática e não pode mudar de dia sozinha. Conta por dia de calendário.
  - **Já passou:** selo `.selo-prazo` "+2&nbsp;dias" / "+1&nbsp;dia" (o mesmo componente da Entregues: âmbar de raio 6px com borda, 12px/600).
  - **Vence hoje:** "vence hoje", 13px, **Tinta** peso 500 (o mais próximo de virar atraso, sem cor de alerta).
  - **Ainda no prazo:** "vence 12/12", 13px, Tinta Discreta, `tabular-nums`.
  - **Sem data prevista:** "—" em Tinta Discreta, `aria-hidden`, com `.sr-only` "sem data prevista".
  - **Marcação** (backend, `_linha_de_atrasado`, tudo escapado):
    ```html
    <td role="cell" data-label="Prazo dos Correios">
      <span class="selo-prazo" title="Previsto para 09/12/2026">+2&nbsp;dias</span><span class="sr-only"> além da data prevista pelos Correios, 09/12/2026</span>
    </td>
    <td role="cell" data-label="Prazo dos Correios"><span class="prazo-vence prazo-hoje" title="Previsto para 11/12/2026">vence hoje</span></td>
    <td role="cell" data-label="Prazo dos Correios"><span class="prazo-vence" title="Previsto para 12/12/2026">vence 12/12</span></td>
    <td role="cell" data-label="Prazo dos Correios"><span class="prazo-sem" aria-hidden="true">—</span><span class="sr-only">sem data prevista</span></td>
    ```
    Cabeçalho `<th scope="col">Prazo dos Correios</th>`. O leitor ouve "Prazo dos Correios, +2 dias além da data prevista pelos Correios, 09/12/2026" ou "vence 12/12". O `title` traz a data completa para o mouse.
  - O "Fora do prazo" do título conta as linhas com selo `.selo-prazo`.
  - Convivência com o selo de nível: o nível é pílula (raio cheio, sem borda, "4 dias · Atenção"); o prazo é retângulo com borda e sinal de mais ("+2 dias"), em colunas vizinhas. Mesmo significado (demora), formas diferentes, como na Entregues.
- **Botão "Copiar mensagem para o cliente":**
  - **Botão:** `.btn-copy .btn-copy-mensagem`, texto visível "Copiar mensagem", `aria-label="Copiar mensagem para o cliente do pedido #43692"` (contém o texto visível), `data-copy="{mensagem inteira}"`, `data-copy-toast="Mensagem copiada"`. Na coluna Ações, **embaixo** de "Copiar rastreio" (ações já empilhadas nesta página); com retirada, a ordem é Copiar rastreio, Copiar mensagem, Copiar endereço. Mesmo estilo secundário, 32px de altura no PC, 44px no celular, largura igual entre os botões da célula (`align-items: stretch`).
  - **Ao copiar:** o mesmo fluxo do "Copiar rastreio" (`app.js`, `copiarRastreio`). Muda só o toast: com `data-copy-toast`, o toast de sucesso usa esse texto ("Mensagem copiada", verde, 2 s); a falha mostra "Não foi possível copiar a mensagem. Tente de novo." (erro, até fechar), sem jogar a mensagem inteira no toast. Sem o atributo, tudo continua como hoje. (Não usar `data-copy-rotulo` aqui: daria "Mensagem copiado".)
  - **Quem monta:** o backend, ao gerar a linha, com os mesmos dados da linha. Texto puro, uma quebra de linha antes de "Rastreio:"; no `data-copy`, a quebra vai como `&#10;`.
  - **Primeiro nome:** sim, quando der para tirar com segurança. É a 1ª palavra do nome já sem CPF/CNPJ, em caixa de título, **só se** tiver 2 letras ou mais, só letras, e o nome tiver 2 palavras ou mais e não estiver todo em maiúsculas (nome todo em maiúsculas costuma ser empresa). Senão, a saudação é só "Olá!". A mensagem é copiada e o operador pode editar antes de enviar.
  - **Textos exatos** (exemplos com nome e dados inventados; `{…}` = campo; cidade em caixa de título com `caixa_de_titulo`; o último evento como veio dos Correios):
    - **Atrasou** (passou da data prevista):
      > Olá, Ana! Seu pedido #41234 está com os Correios e passou 2 dias da data prevista de entrega (09/12). Último registro: Objeto em transferência - por favor aguarde (Rio de Janeiro/RJ). Já estamos acompanhando com os Correios e avisamos assim que houver novidade.
      > Rastreio: AE123456789BR

      Singular: "passou 1 dia da data prevista".
    - **Ainda no prazo** (inclui "vence hoje"):
      > Olá, Ana! Seu pedido #41234 está a caminho com os Correios, com entrega prevista até 12/12. Último registro: Objeto em transferência - por favor aguarde (Rio de Janeiro/RJ). Qualquer novidade, avisamos.
      > Rastreio: AE123456789BR

      No dia: "com entrega prevista para hoje (11/12)".
    - **Sem data prevista:**
      > Olá, Ana! Seu pedido #41234 está a caminho com os Correios. Último registro: Objeto em transferência - por favor aguarde (Rio de Janeiro/RJ). Estamos acompanhando e avisamos assim que houver novidade.
      > Rastreio: AE123456789BR
    - **Aguardando retirada** (status `aguardando_retirada`; vale antes das três acima):
      > Olá, Ana! Seu pedido #41234 chegou e está esperando por você para retirada nos Correios: Agência dos Correios, Centro, Campinas/SP. Leve um documento com foto e o código de rastreio.
      > Rastreio: AE123456789BR

      Com endereço completo, o trecho depois de "Correios:" é a forma curta + logradouro: "{nome do local}, {logradouro, número}, {bairro}, {Cidade/UF}". Sem endereço guardado: "…para retirada na agência dos Correios indicada no rastreio."
    - **Saiu para entrega:** usa o texto do prazo correspondente (atrasou ou no prazo), e o último registro já diz "Objeto saiu para entrega ao destinatário".
    - Sem nome: "Olá!" no lugar de "Olá, Ana!". Sem local no evento: some o " (Cidade/UF)".
  - **Celular:** os botões ficam um embaixo do outro, na largura do cartão, com 44px; "Copiar mensagem" cabe numa linha em 360px.

### Endereço de retirada (`.order-retirada`, definido em 2026-12-05)
Aprovado pelo usuário. Os Correios mandam no evento LDI o endereço da agência, e hoje o cartão mostra só "CAMPINAS/SP" no histórico. O operador precisa do endereço completo para passar ao cliente.
- **Quando aparece:** só com o status "Aguardando retirada" e com o endereço no objeto. Sem endereço (cache antigo), a linha não é renderizada e nada muda.
- **Texto, na ordem:** rótulo "Retirar em" · nome do local · logradouro, número[, complemento] · bairro · Cidade/UF · CEP. Entre os blocos, " · "; dentro do logradouro, vírgula. Campo vazio sai com o separador dele. Exemplo: "Retirar em Agência dos Correios · Avenida Francisco Glicerio, 889, Quadra 4 · Centro · Campinas/SP · CEP 13012-970".
- **Caixa de título, feita no backend** (uma função testada, que nunca toca o dado guardado):
  - Primeira letra maiúscula em cada palavra; "de", "da", "do", "das", "dos", "e" em minúscula, salvo na primeira palavra.
  - Ficam como vieram: a UF depois da barra ("SP"); numerais romanos ("XV de Novembro"); palavras com dígito ou barra ("S/N", "1A"); siglas de 2 letras sem vogal ("QD", "BL").
  - O nome do local vem em caixa mista ("Agência dos Correios") e fica como veio.
  - **Não inventar acentos:** "GLICERIO" vira "Glicerio", não "Glicério". Um acento errado é pior que um que falta.
  - Por que converter: a linha tem cerca de 80 caracteres, e em caixa-alta fica difícil de ler e de colar numa mensagem ao cliente. O histórico continua mostrando o local em caixa-alta, como veio.
- **CEP:** "CEP " seguido de `<code>` com o formato 00000-000 (fonte mono, 13px). Se não tiver 8 dígitos, sai como veio.
  - **Sem quebra (26ª crítica):** `.order-retirada-cep { white-space: nowrap; }`. "CEP 13012-970" quebra antes do bloco, nunca no espaço nem no hífen (em 360px saía "13012-" numa linha e "970" na outra). Vale para cartão, Compacta e a retirada curta.
  - **Retirada curta sem endereço:** se só houver cidade/UF, o `.sr-only` e o `title` não são gerados (o texto visível já diz tudo; antes o leitor de tela ouvia a cidade duas vezes).
- **Visual (neutro, não é alerta; quem pede ação é o selo âmbar):**
  - Linha própria logo abaixo do `.order-header`, antes do aviso e da timeline. Fundo `--color-surface-hover` (Superfície 2), sem borda, raio de 6px, 8×12px de espaço interno, 12px de margem lateral e 8px acima.
  - Ícone `i-building` de 16px (o mesmo do chip de retirada) em Tinta Discreta. Não usar `i-map-pin`, que já é "Saiu para entrega".
  - Rótulo "Retirar em" em 13px/600, Tinta Discreta; endereço em 13px/400, Tinta; o texto vai inteiro, quebrando linha, sem reticências.
  - Contraste: Tinta Discreta sobre Superfície 2 dá 6,92:1 (claro) e 7,13:1 (escuro); a Tinta passa com folga.
- **Ação: só copiar, sem link de mapa.**
  - Botão `.btn-copy` "Copiar endereço" no fim da linha (`margin-left: auto`; no celular, abaixo do texto, alinhado à esquerda), 32px no desktop e 44px no celular. O `aria-label` é "Copiar endereço da agência", que contém o texto visível. O `data-copy` leva o endereço inteiro numa linha, separado por vírgulas e com o CEP.
  - O toast diz "Endereço copiado". O `app.js` hoje diz "Rastreio … copiado" para todo `.btn-copy`: ele passa a ler `data-copy-rotulo` ("Endereço"), e sem o atributo continua igual.
  - Sem mapa: quem vai à agência é o cliente, não o operador; o link levaria a outro site, com o endereço numa URL externa, e não ajuda a tarefa. O endereço copiado basta para o cliente abrir no mapa dele.
- **Cartões e Compacta:** a mesma linha, acima do evento, nas duas visões.
- **Tabela (Painel):** na célula Status, abaixo do selo e da linha de atraso, a forma curta "Retirar em Centro, Campinas/SP" (bairro e cidade) em 12px, Tinta Discreta, com o endereço inteiro no `title` e num `.sr-only`. Sem botão de copiar na Tabela: "Ver cartão" leva ao cartão com o botão. O frontend monta a forma curta a partir dos spans do cartão.
- **Página Atrasados:** a mesma forma curta na célula Status (visível no celular, que já mostra o Status), e o botão "Copiar endereço" na coluna Ações, abaixo de "Copiar rastreio". O backend gera os dois.
- **Celular (≤640px):** a linha ocupa a largura do cartão; o texto quebra à vontade e o botão vai para baixo dele, com 44px.
- **Contrato HTML** (backend: `Arquivos/correios/cards.py` e `consulta_correios.py`; sem `style=`, sem script inline, tudo escapado). No cartão, logo depois do `.order-header`:
  ```html
  <p class="order-retirada">
    <svg class="icon icon-building" aria-hidden="true" focusable="false"><use href="#i-building"></use></svg>
    <span class="order-retirada-rotulo">Retirar em</span>
    <span class="order-retirada-endereco">
      <span class="order-retirada-nome">Agência dos Correios</span><span class="sep" aria-hidden="true"> · </span>
      <span class="order-retirada-logradouro">Avenida Francisco Glicerio, 889, Quadra 4</span><span class="sep" aria-hidden="true"> · </span>
      <span class="order-retirada-bairro">Centro</span><span class="sep" aria-hidden="true"> · </span>
      <span class="order-retirada-cidade">Campinas/SP</span><span class="sep" aria-hidden="true"> · </span>
      <span class="order-retirada-cep">CEP <code>13012-970</code></span>
    </span>
    <button type="button" class="btn-copy btn-copy-endereco" data-copy-rotulo="Endereço"
      data-copy="Agência dos Correios, Avenida Francisco Glicerio, 889, Quadra 4, Centro, Campinas/SP, CEP 13012-970"
      aria-label="Copiar endereço da agência">Copiar endereço</button>
  </p>
  ```
  - Span de campo vazio não é gerado, nem o separador dele.
  - Página Atrasados, célula Status, depois do selo: `<span class="retirada-curta" title="{endereço inteiro}">Retirar em Centro, Campinas/SP<span class="sr-only">: {endereço inteiro}</span></span>`; na célula Ações, o mesmo botão `.btn-copy-endereco` depois de "Copiar rastreio".
  - Tabela do Painel: o frontend cria o mesmo `<span class="retirada-curta">` a partir de `.order-retirada-bairro` e `.order-retirada-cidade` do cartão, e o `title` a partir do `data-copy`.
  - O texto do botão de copiar fica fora da busca do painel (como o `.sr-only`); o endereço entra na busca, para buscar por cidade ou bairro.

### Aviso dos Correios (`.order-aviso`, definido em 2026-11-24)
Evento informativo dos Correios, como "Sua entrega ou retirada nos Correios pode levar mais tempo do que o previsto". **Não é status:** o selo de status continua o real (por exemplo, Em trânsito), e o aviso é uma informação a mais. Aparece enquanto o objeto não foi entregue. Em pedido entregue ou devolvido, não aparece.
- **Tentativa de entrega sem sucesso também gera aviso** (24ª crítica, aprovado pelo usuário em 2026-12-04). Os eventos "não entregue", como "Tentativa de entrega não efetuada" e "Objeto não entregue - carteiro não atendido", passam a gerar o aviso, com a linha roxa, o selo curto "Aviso" e o filtro "Com aviso". O texto do aviso é o do próprio evento, com o local se houver. Motivo: com o selo "Em trânsito" e a descrição "Objeto postado, a caminho do destinatário", o operador não via que a entrega falhou (43475, 43589 e 43568 em 04/12).
  - O status continua "Em trânsito".
  - Um "não entregue" depois de "Saiu para entrega" continua desfazendo a saída: o pedido volta a "Em trânsito", com o aviso.
  - Como os outros avisos, aparece enquanto o objeto não foi entregue; em entregue ou devolvido, não aparece.
  - Se o pedido estiver atrasado, a regra do atraso não muda: o selo de atraso continua, e o aviso vem na linha roxa (ou no selo curto "Aviso").
- **Cor:** família roxa (`--color-purple-text`, `--color-purple-bg`, `--color-purple-border`). Não use âmbar, laranja nem vermelho, que são da escala de urgência. O azul (info) também fica de fora, porque o status que mais acompanha o aviso é "Em trânsito", que já é azul, e os dois virariam uma coisa só. O roxo também é o do "Devolvido", mas a forma é outra: no cartão, o aviso é uma linha com rótulo, não um selo, e não aparece em devolvido.
- **Contraste (AA):**
  - Claro: #7e22ce sobre #f3e8ff dá 5,92:1, e sobre branco dá 6,98:1.
  - Escuro: #c084fc sobre o fundo a 15% dá 5,91:1 sobre #151a21 e 5,48:1 sobre #1b212a.
  - A borda roxa no escuro (`rgba(192, 132, 252, .35)`) dá 1,9:1. É decorativa: quem separa a linha da superfície é o fundo tingido, e o texto identifica a linha.
- **No cartão:** uma linha própria, logo abaixo do `.order-header` e acima da "Situação no Tiny" e da timeline.
  - Caixa: fundo `--color-purple-bg`, borda de 1px `--color-purple-border`, raio de 6px, 8×12px de espaço interno, 12px de margem lateral, 8px de margem acima.
  - Conteúdo: ícone `i-info` de 16px (círculo com "i", que não é o triângulo de alerta), na cor do texto; rótulo "Aviso dos Correios" em 13px peso 600; depois o texto do aviso em 13px peso 400. Tudo em `--color-purple-text`.
  - O texto vai **inteiro**, quebrando linha, sem reticências. Os avisos têm menos de 100 caracteres.
  - Se o backend mandar a data do evento, ela vai no fim em Secondary tabular, por exemplo "· 22/11".
  - No celular (até 640px), a data vai logo depois do rótulo: "Aviso dos Correios · 24/11" na primeira linha e o texto do aviso inteiro na linha de baixo, alinhado ao rótulo. A data não fica solta à direita.
  - No celular, o mesmo, ocupando a largura do cartão.
- **Na visão Compacta e na Tabela:** selo curto `badge badge-purple badge-aviso` com o texto "Aviso", ao lado do selo de status (depois dele). O texto completo vai no `title` e num `.sr-only` logo depois do selo ("Aviso dos Correios: …").
- **Faixa de ação:** o chip `.action-chip[data-filter="com_aviso"]` fica depois de "Aguardando retirada", com "**N** Com aviso" (no celular, "**N** Aviso"; singular e plural iguais).
  - Segue o molde contornado da faixa: roxo só no ícone e no número, e fundo roxo só quando ativo.
  - `title` final, que vale para o frontend: **"Pedidos ainda não entregues com aviso dos Correios"**.
  - O chip só aparece com N > 0. Aviso é informação, não ação, e não deve ocupar a faixa zerado.
  - Sem atraso e sem retirada, a faixa é a linha calma com o chip de aviso ao lado (ver "Faixa de ação"). Com atraso ou retirada, a faixa normal aparece com o chip de aviso no fim.
- **Ordem da lista:** o aviso não muda a ordem por urgência (decisão do usuário, 2026-11-24).
- **Filtro:** `.filter-pill[data-filter="com_aviso"]` com o rótulo "Com aviso", o ícone `i-info` e `.pill-count`, logo depois de "Aguardando retirada". O estilo é o mesmo dos outros filtros (neutro, com Azul Ação quando ativo), sem roxo.
  - Zerado: borda tracejada e não filtra (The Zero Is Calm Rule).
  - Estado vazio: o `.empty-state` padrão, com check verde e o texto "Nenhum pedido em aberto com aviso dos Correios."

### Saiu para entrega (`.badge-teal`, `.order-atraso`, definido em 2026-11-25)
Status de quando o último evento (ignorando os avisos) é "Objeto saiu para entrega ao destinatário". É um subestado de Em trânsito: o pedido continua contando e filtrando em "Em trânsito". Brief: `.equipe/brief-saiu-para-entrega.md`.
- **Selo:** `badge badge-teal` com o texto "Saiu para entrega", no lugar de "Em trânsito". Bolinha de 6px como os outros selos, sem ícone.
- **Cor:** família teal, o degrau entre o azul (Em trânsito) e o verde (Entregue). Não é azul (ficaria igual a Em trânsito), não é roxo (o aviso aparece no mesmo cartão), não é índigo (perto do Azul Ação) e não é quente (urgência). O fundo é quase branco, e não pastel cheio como o do verde, para não parecer "Entregue".
- **Contraste (AA):** claro 5,25:1; escuro #2dd4bf sobre o fundo a 15% dá 7,33:1 sobre #151a21 e 6,73:1 sobre #1b212a.
- **Linha de atraso (`.order-atraso`), regra geral:** aparece **sempre que o pedido está atrasado e o selo não é o de atraso**, ou seja, em "Aguardando retirada" e em "Saiu para entrega" (retirada aprovada pelo usuário na 18ª crítica, 2026-11-25). O selo continua o de status; a linha mostra o atraso. Quando o selo já é o de atraso, a linha não aparece.
- **Atrasado e saiu para entrega:** o selo é "Saiu para entrega" (decisão do usuário). O atraso aparece numa linha `.order-atraso` logo depois do selo: ícone `i-clock` e "Atrasado · 8 dias · Crítico", em 13px peso 500 tabular, na cor da escala (`--color-danger`, `--color-high-text` ou `--color-warning-text`), sem fundo nem borda. O pedido continua em Atrasados (faixa e filtro). No celular, a linha fica abaixo do selo.
- **Filtro:** `.filter-pill[data-filter="saiu_para_entrega"]`, "Saiu para entrega", ícone `i-map-pin`, logo depois de "Em trânsito". Estilo neutro como os outros. Vazio: o `.empty-state` padrão de filtro, "Nenhum pedido neste filtro" (ver "Estado vazio").
- **Faixa de ação e resumo:** não mudam. O status não pede ação.
- **Compacta e Tabela:** o selo; quando atrasado, o texto de atraso abaixo dele (na Tabela, na célula Status).
- **Legenda:** entra em "O que significam os status?", depois de "Aguardando retirada".
- **Ordem da lista:** não muda; segue a urgência.

### Grupo aguardando postagem (`.order-group`, definido em 2026-11-30)
Aprovado pelo usuário na 21ª crítica. Os pedidos "Não enviado" no fluxo normal (etiqueta emitida, sem postagem) viram um cabeçalho recolhido na visão padrão. Brief: `.equipe/brief-agrupar-nao-enviados.md`.
- **Quem entra:** `.order-card[data-grupo="aguardando-postagem"]`, marcado pelo backend. Ficam de fora o "Sem postagem", o pedido com aviso e o pedido com "Tiny desatualizado". O grupo só existe com 3 ou mais pedidos.
- **Quando existe:** só na visão padrão (sem filtro, sem busca, ordem por urgência, Cartões ou Compacta). Filtro, busca, outra ordem e a Tabela mostram os cartões normais.
- **Elemento:** botão nativo `.order-group-toggle` com `aria-expanded`, gerado pelo JS antes do primeiro cartão do grupo. Não é `details`: os cartões continuam irmãos em `.orders-list`. Fechado, a lista ganha `grupo-fechado` e os cartões do grupo ficam com `display: none` (classe própria, nunca `order-hidden`).
- **Texto:** "**N** pedidos aguardando postagem" (14px/600, Tinta), "Etiqueta emitida, ainda sem postagem nos Correios" (13px, Tinta Discreta) e "Mostrar"/"Ocultar" (13px/500, `--color-link`) com `i-chevron-down` girando 180° em 120ms (sem transição com movimento reduzido). Ícone `i-inbox` em Tinta Discreta.
- **Caixa:** Superfície, borda `--color-border`, raio de 10px; botão com 48px de altura mínima no desktop e 56px no celular; hover em Superfície 2. Sem cor de status.
- **Celular (≤640px):** uma linha só. O título visível é o curto, "**N** aguardando postagem", e o longo vai para o leitor de tela (`.rotulo-longo` / `.rotulo-curto`, como nos chips). A descrição fica `.sr-only`. Motivo: em 360px o título longo e a descrição quebravam, e o cabeçalho chegava a 107px.
- **Contadores:** nada muda (pílulas, resumo, faixa e "N pedidos").
- **Decisões do usuário (2026-11-30):** entram todos os não enviados elegíveis, sem olhar a data da etiqueta; o estado aberto/fechado é lembrado no `localStorage` (`painel.grupoPostagem`, fechado na primeira vez); a Tabela fica sem grupo.

### Tabelas (`.orders-table`, `.table-wrapper`)
- Contêiner com fundo Superfície, borda `--color-border`, raio de 10px.
- Cabeçalho: 12px peso 600, Tinta Discreta, caixa normal, fundo Superfície 2, borda inferior de 1px.
- Linhas de 44px no desktop, divisória de 1px; hover com fundo Superfície 2. Códigos em mono; números e datas tabulares.
- Cliente com no máximo 2 linhas (`-webkit-line-clamp: 2`) e o nome completo no `title`.
- O resto (larguras fixas a partir de 1024px, rolagem do contêiner entre 641 e 1023px, ações numa linha, celular sem Tabela) continua.
- **Larguras (26ª crítica, 2026-12-09).** Regra geral: código, data, número, selo e botão nunca quebram (`white-space: nowrap`, coluna do tamanho do conteúdo com `width: 1%`); só texto livre (Cliente, Último Evento, Cidade) quebra. Nada estoura a célula: quem não cabe no contêiner rola dentro do `.table-wrapper`, nunca por cima da coluna vizinha.
  - **Tabela do Painel, 641–1023px:** esconder "Tiny" e "Último evento" (presentes para o leitor de tela via `.col-secundaria`); Pedido, Cliente, Rastreio, Status e Ações ficam. Cliente com `min-width: 140px`. Se ainda faltar espaço, rola o contêiner. Ações numa linha (Copiar rastreio + Ver cartão), linha de 44–56px.
  - **Atrasados:** Pedido, Rastreio, Postagem, Dias, Status, Local e Ações com `width: 1%; nowrap`; Cliente `min-width: 140px`; Último Evento com o resto (`min-width: 220px`). Entre 641 e 1023px, Postagem e Local viram `.col-secundaria` (ocultas), o resumo vira 2×2, não 3+1, e as larguras mínimas baixam: Último Evento 160px e Cliente 100px (abaixo de 768px, 125px e 76px). Com 220/140px a tabela rolava ~90px em 768px; assim, sem a coluna Status, cabe sem rolar de 641 a 1440px. Com a coluna Status (só quando os status se misturam), rola dentro do `.table-wrapper`.
    - **Com a coluna Status, a partir de 1024px (F2 do QA, 2026-12-09):** Local 100px (sem espremer), Último Evento `min-width: 180px`, Cliente `min-width: 96px`; de 1024 a 1099px a Postagem sai da tela (`.col-secundaria`).
    - **Com a coluna Status, de 641 a 1023px:** o Cliente **fica visível** (o operador liga para o cliente; sem o nome, a linha não serve para isso). Quem sai da tela é o **Último Evento** (`.col-secundaria`, presente para o leitor de tela), como já acontece no celular. O motivo do atraso continua visível porque o selo de Status e o selo curto "Aviso" (`.badge-aviso-status`) passam a aparecer até 1023px nesse caso, não só até 640px. Cliente com `min-width: 100px` (76px abaixo de 768px). Se ainda faltar espaço, rola o `.table-wrapper`.
  - **Entregues:** Rastreio com `width: 1%; nowrap` e o botão Copiar ao lado em 13px na fonte do corpo (não mono); Cidade `min-width: 120px` com quebra (FLORIANOPOLIS/SC quebra, não invade "Postado em"); Dias `width: 1%; nowrap`; Postado em e Entregue em com `width: 14%` a partir de 1024px e 20–23% abaixo disso, sem quebrar. Entre 641 e 1023px, Cidade e Postado em ficam ocultas na tela (como no celular).
- **"Ver cartão" (Tabela → Cartões):** o cartão de destino para a 16px do topo (`scroll-margin-top: 16px` em `.order-card`) e ganha destaque breve: classe `.is-destacado` por 1,6 s, com anel `box-shadow: 0 0 0 2px var(--color-primary)` que some com a transição padrão. Com `prefers-reduced-motion: reduce`: rolagem sem `smooth` e anel fixo por 1,6 s, sem transição. O foco vai para o título do cartão (`tabindex="-1"`). Se o cartão estiver num grupo fechado, o grupo abre antes.

### Estado vazio (`.empty-state`, padrão único, aprovado pelo usuário na 26ª crítica, 2026-12-09)
Modelo: o vazio do Frete, o melhor da 26ª crítica. Substitui o vazio antigo, que era alinhado à esquerda, tinha check verde em todo caso, título de 14px em Tinta Discreta e a ação esticada até 958px.
- **Marcação (sempre esta; sem `style=`, sem emoji):**
  ```html
  <div class="empty-state" role="status">            <!-- role só no vazio que aparece depois de uma ação (busca/filtro) -->
    <span class="empty-icon"><svg class="icon icon-inbox" aria-hidden="true" focusable="false"><use href="#i-inbox"></use></svg></span>
    <h2 class="empty-titulo">Nenhum pedido em acompanhamento</h2>
    <p class="empty-texto">Os pedidos enviados do Tiny já foram entregues ou ainda não têm rastreio.</p>
    <div class="empty-acoes"><a class="btn-limpar" href="relatorio_rastreio.html">Ver o painel</a></div>   <!-- só quando há ação -->
  </div>
  ```
  - Notícia boa: `class="empty-state empty-state-ok"` e ícone `i-check-circle`.
  - Ação que é botão (limpar busca): `<button type="button" class="btn-limpar">Limpar busca</button>` dentro de `.empty-acoes`.
  - Sem `.empty-texto` quando não há explicação útil; sem `.empty-acoes` quando não há ação.
  - Na Tabela, o `td` não é a caixa: `<tr><td colspan="N" class="empty-cell"><div class="empty-state" role="status">…</div></td></tr>`. O `td.empty-cell` fica sem padding e sem borda.
- **Visual:**
  - Caixa: fundo Superfície, borda `--color-border`, raio de 10px (`--radius-lg`), texto centralizado, 48×20px de espaço interno (32×16px até 640px; 32×20px no vazio de busca, `.empty-state.filtro-vazio`).
  - Ícone: 28px, `--color-text-subtle`, 10px abaixo. Em `.empty-state-ok`, `--color-success-text`. Sem círculo de fundo.
  - Título `.empty-titulo`: 20px peso 700 (16px até 640px), Tinta (`--color-text-main`), margem 0 0 6px.
  - Texto `.empty-texto`: 14px, Tinta Discreta, `max-width: 48ch`, centralizado com `margin-inline: auto`, margem inferior de 16px.
  - Ação `.empty-acoes`: `display: flex; justify-content: center`; o botão é o Secondary (`.btn-limpar`), na largura do texto, nunca esticado; 36px no desktop, 44px no celular.
- **Textos de cada vazio:**
  | Onde | Ícone | Título | Texto | Ação |
  |---|---|---|---|---|
  | Painel sem pedidos (`LISTA_VAZIA_HTML`, backend) | `i-inbox` | Nenhum pedido em acompanhamento | Os pedidos enviados do Tiny já foram entregues ou ainda não têm rastreio. | — |
  | Busca/filtro sem resultado no Painel (`#noResults` em Cartões e Compacta; `td.empty-cell` na Tabela; frontend, `preencherVazio`) | `i-search` | Nenhum pedido encontrado para “termo” (sem termo: "Nenhum pedido neste filtro") | — | Limpar busca (ou "Limpar filtros") |
  | Atrasados vazio (backend, `consulta_correios.py`) | `i-check-circle`, `.empty-state-ok` | Nada atrasado | Nenhum pedido está há mais de 3 dias em trânsito. | Ver o painel (link) |
  | Entregues sem entregas (backend, `pagina_entregues.py`) | `i-inbox` | Nenhuma entrega nesta semana / Nenhuma entrega na semana anterior (segue a semana mostrada) | Entregas aparecem aqui quando os Correios confirmam a entrega. | — |
  | Frete sem pedidos e busca vazia | já seguem o padrão | | | |
  - Verde só em "Nada atrasado" e em "Nenhum pedido em aberto com aviso dos Correios" (boa notícia). Este último é a única busca/filtro vazio com `.empty-state-ok`: o filtro "Com aviso" vazio quer dizer que nenhum pedido tem problema. Os demais vazios de busca e filtro nunca são verdes: não achar não é bom nem ruim.
- **CSS: o que reaproveitar.** As regras de `.empty-state`, `.empty-icon`, `h2`, `p` e `.filtro-vazio` de `web/css/frete.css` (392–405) sobem para `web/css/main.css` como componente comum (main.css porque é a folha que todas as páginas carregam; a página de Frete carrega só `main.css` e `frete.css`), com os nomes `.empty-titulo`, `.empty-texto`, `.empty-acoes` e `.empty-state-ok`. Saem: os blocos antigos de `.empty-state` em `components.css` (≈1009, 1472–1529, 2635, 2791–2850, com `.emoji`, o círculo verde e o `.btn-link` esticado) e a cópia em `frete.css`. O Frete passa a usar o comum (o `report.py` só troca `h2`/`p` pelas classes novas). `.empty-state[hidden] { display: none; }` continua.

### Inputs / Fields
- **Busca (`.search-input`):** 40px, raio de 8px, borda `--color-border-strong`, lupa de 16px em Tinta Sutil, placeholder em Tinta Sutil. Foco: borda azul e anel de 3px a 15%.
- **Celular:** busca recolhida num botão de 44px até ser aberta (como hoje); campos em 16px.
- **Busca do frete:** o mesmo campo, acima dos filtros de valor.

### Controles da lista (`.search-row`, `.list-meta`, `.filters-row`)
- **Desktop:** busca e contador; filtros; "Limpar filtros", visão (Cartões, Compacta, Tabela) e Opções. Alvos de 32–40px.
- **Visão (segmentado):** contêiner com raio de 8px (`--radius-md`), 2px de espaço interno e borda `--color-border-strong`; cada segmento com raio de 6px (`--radius-sm`), nunca pílula (`--radius-full`). No celular, o segmento tem pelo menos 44×44px e 0×8px de espaço interno, para o texto não encostar no contorno. Segmento ativo com fundo Superfície 2, texto Tinta e anel interno de 1px em `--color-border-strong`, sem azul. No celular, a Tabela fica desativada com borda tracejada.
- **Celular:** a mesma grade de hoje (busca recolhida, contador, visão e Opções numa linha; ao abrir, a busca ocupa a linha).
- **Opções:** menu com raio de 10px e borda `--color-border`; seletor de ordem, "Recarregar dados salvos de HH:MM" e "Expandir históricos".
- **Atalhos:** `/` foca a busca e Esc limpa.

### Página Entregues (`entregues_semana.html`)
- Semana atual e anterior do histórico local (`Arquivos/entregas_historico.json`, fora do git), gerada por `Arquivos/correios/pagina_entregues.py`.
- **Seletor de semana (`.entregues-seletor`):** controle segmentado da Visão, com os mesmos raios (8px no contêiner e 6px no segmento); o intervalo "(dd/mm–dd/mm)" não quebra.
- **Título da semana visível (28ª crítica, aprovado pelo usuário em 2026-12-11):** o `h2` "Entregas desta semana (07/12–13/12)" / "Entregas da semana anterior (30/11–06/12)" deixa de ser `.sr-only` e aparece acima dos três cartões de cada semana, no mesmo estilo de "Estados com atraso recorrente" (16px peso 600, Tinta, margem 0 0 12px). Motivo: depois da seção de estados, a página passava direto ao seletor e as entregas ficavam sem título. O seletor continua acima dos títulos; troca de semana troca o título junto com o painel.
- **Duas medidas de tempo, rótulos que não se confundem:** na seção de estados, "Atraso médio" é contra a data prevista dos Correios; na semana, os dias são do envio à entrega. Por isso, na semana: cartão "Média de dias até a entrega" (antes "Média de dias") e coluna "Dias até entregar" (antes "Dias"; o `data-label` acompanha).
- **"dia" ou "dias":** singular abaixo de 2, plural a partir de 2, em toda a página (seção de estados, cartão "Mais demorado" e coluna da semana): "1,0 dia", "1,5 dia", "2,0 dias". O número e a palavra ficam juntos com `&nbsp;`.
- **Resumo:** três cartões (total, média de dias até a entrega, mais demorado). O rótulo do mais demorado quebra depois de "Mais demorado"; só "10,0&nbsp;dias" fica junto.
- **Lista:** tabela com Pedido, Cliente, Rastreio (mono, com "Copiar rastreio"), Cidade, Postado em, Entregue em e Dias até entregar. No celular vira cartões, com Cidade e Postado em ocultos na tela e presentes para o leitor de tela.
- **Dias:** acima de 7 dias, `.dias-badge.urgencia-baixa` (âmbar, decisão do usuário).
- **Fora do prazo por entrega (`.selo-prazo`, pedido do usuário em 2026-12-11).** Mostra qual entrega da semana chegou depois da data prevista pelos Correios, a mesma regra do "Fora do prazo" da tabela de estados (`atraso_estados.dias_alem_do_prazo(item) > 0`). Liga a lista do dia a dia à análise por estado. Vale igual para esta semana e para a semana anterior.
  - **Onde:** coluna nova **"Fora do prazo"**, logo depois de "Entregue em" e antes de "Dias até entregar" (lê-se "entregue em 09/12, 2 dias além do previsto"). Coluna do tamanho do conteúdo (`width: 1%; white-space: nowrap`), números e selo alinhados à esquerda. Não vai dentro de "Entregue em" nem de "Dias até entregar": cada medida na sua coluna, para não se confundirem.
  - **Conteúdo da célula:**
    - Atrasou (valor > 0): selo `+2&nbsp;dias` (`+1&nbsp;dia` no singular; o valor é inteiro, por dia de calendário).
    - No prazo (valor 0 ou menos): o texto "No prazo", 13px, Tinta Discreta, sem selo.
    - Sem `dt_prevista` ou sem chegada (None): "—" em Tinta Discreta, com `.sr-only` "sem data prevista".
  - **Marcação** (backend, `pagina_entregues.py`, tudo escapado):
    ```html
    <td role="cell" data-label="Fora do prazo">
      <span class="selo-prazo" title="Previsto para 07/12/2026 · chegou em 09/12/2026">+2&nbsp;dias</span><span class="sr-only"> além da data prevista pelos Correios</span>
    </td>
    <td role="cell" data-label="Fora do prazo"><span class="prazo-ok">No prazo</span></td>
    <td role="cell" data-label="Fora do prazo"><span class="prazo-sem" aria-hidden="true">—</span><span class="sr-only">sem data prevista</span></td>
    ```
    Cabeçalho: `<th role="columnheader" scope="col">Fora do prazo</th>`. O `title` com as duas datas é um extra para o mouse no PC; o leitor de tela ouve "Fora do prazo, +2 dias além da data prevista pelos Correios".
  - **Estilo:** `.selo-prazo` é o mesmo selo de `.selo-recorrente` (mesma família de significado: "contra a data prevista"), sem a margem à esquerda: 12px peso 600, 2×8px, raio de 6px (`--radius-sm`), fundo `--color-warning-bg`, texto `--color-warning-text`, borda 1px `--color-warning-border`, `tabular-nums`. Contraste já medido: 6,37:1 (claro) e 8,63:1 (escuro). Recomenda-se uma regra comum (`.selo-recorrente, .selo-prazo`).
  - **Convivência com o selo de "Dias até entregar" (`.dias-badge.urgencia-baixa`, > 7 dias):** os dois são âmbar porque os dois falam de demora (um significado por cor), mas medem coisas diferentes e se distinguem por **forma, coluna e texto**:
    - `.dias-badge`: pílula (raio cheio), 13px peso 700, sem borda, número de dias corridos desde a postagem ("9,0 dias"), na coluna "Dias até entregar".
    - `.selo-prazo`: retângulo de raio 6px com borda, 12px peso 600, sempre com sinal de mais ("+2 dias"), na coluna "Fora do prazo".
    - Numa linha há no máximo esses dois pontos âmbar; nada de fundo tingido na linha, nem barra, nem cor no texto das outras células. As entregas no prazo não ganham cor nenhuma (verde não: no prazo é o esperado, não notícia).
  - **Larguras (desktop primeiro):** a coluna mede ~90px (o cabeçalho "Fora do prazo" é o mais largo). Em 1440px cabe sem mudança. Em 1024px, conferir: se a tabela não couber sem rolar, Postado em e Entregue em saem de 14% para 12%; se ainda faltar, rola dentro do `.table-wrapper` (regra geral), nunca a página.
  - **Celular (só não quebrar):** no cartão, a linha "Fora do prazo" com o rótulo do `data-label` e o selo, `nowrap`; sem mudança de layout do cartão.
  - **Contagem na semana (`.summary-sub`, aprovada pelo usuário em 2026-12-11).** No cartão "Entregues" da semana, uma linha abaixo do número e do rótulo: "5 fora do prazo (17%)", em 13px, peso 400, Tinta Discreta, `tabular-nums` e 4px de margem acima (sem âmbar: é resumo, não alerta). Com zero, "Nenhuma fora do prazo". A porcentagem é arredondada (metade para cima) sobre o total de entregas da semana, inclusive as sem data prevista; estas nunca contam como fora do prazo. Vale para esta semana e para a anterior. É uma linha dentro do cartão, não um quarto cartão (que empurraria os três atuais e repetiria a seção de estados).
- **Semana vazia:** só o estado vazio.

### Estados com atraso recorrente (`.estados-atraso`, página Entregues, definido em 2026-12-10)
Plano: `docs/superpowers/plans/2026-12-10-atraso-por-estado.md`, Tarefa 7 (marcação, classes e textos fixos lá; não mudar). Spec: `docs/superpowers/specs/2026-12-10-atraso-por-estado-design.md`. Primeiro filho de `<main id="conteudo">`, antes de `.entregues-seletor`. É leitura de padrão, não fila de trabalho: não tem botão nem link, e não deve parecer urgente.
- **Separação das semanas, sem competir com elas:**
  - A seção é uma caixa própria: fundo Superfície, borda `--color-border`, raio de 10px (`--radius-lg`), 16×20px de espaço interno (12×12px até 640px), margem inferior de 24px antes do seletor de semana. Sem sombra e sem fundo tingido.
  - Título `h2#titulo-estados` em 16px peso 600, Tinta (abaixo do h1 da página e no mesmo peso dos títulos de bloco), margem 0 0 4px. Sem ícone.
  - `.estados-meta` em 13px, Tinta Discreta, margem 0 0 12px; quebra linha à vontade (no celular os " · " podem cair no começo da linha, sem problema).
  - A tabela de dentro (`.table-wrapper` + `.estados-tabela`) não repete a caixa: dentro da seção, `.table-wrapper` fica sem borda, sem fundo e sem raio próprios (a caixa é a seção), e a tabela ocupa no máximo 640px de largura (4 colunas curtas não se esticam em 1440px). Cabeçalho igual ao das outras tabelas (12px/600, Tinta Discreta, fundo Superfície 2).
  - Números: `tabular-nums`, alinhados à direita em Entregas, Fora do prazo e Atraso médio (Estado à esquerda). "2,1&nbsp;dias" não quebra.
- **Linha recorrente e selo "Recorrente" (família âmbar, a do atraso):**
  - Um significado por cor: no painel, âmbar/laranja/vermelho são a escala de atraso. "Recorrente" quer dizer atraso que se repete, então usa o âmbar (`--color-warning-*`), o degrau mais baixo da escala: chama atenção sem dizer "crítico". Não usar vermelho (urgência de um pedido), roxo (aviso dos Correios), azul (status/ação) nem verde.
  - `tr.estado-recorrente`: barra de 3px à esquerda na primeira célula (`box-shadow: inset 3px 0 0 var(--color-warning)`) e a UF em `<strong>` (peso 700). **Negrito só nos recorrentes** (28ª crítica): nas outras linhas a UF fica em peso 400, sem `<strong>`, para o negrito somar ao selo e à barra em vez de valer para todos. Sem fundo tingido na linha: o fundo fica para o selo, e a linha continua legível no hover (Superfície 2).
  - `span.selo-recorrente`: selo como os outros (`.badge`): 12px peso 600, 2×8px, raio de 6px (`--radius-sm`), fundo `--color-warning-bg`, texto `--color-warning-text`, borda 1px `--color-warning-border`, `white-space: nowrap`, 6px à esquerda da UF. Sem bolinha e sem ícone.
  - Contraste medido (AA, 4,5:1):
    - Claro: texto #92400e sobre #fef3c7 = 6,37:1. Barra #b45309 sobre branco = 5,02:1 (não precisa de 3:1 por ser decorativa, mas passa).
    - Escuro: #fbbf24 sobre o fundo a 15% = 8,63:1 sobre #151a21 e 7,93:1 sobre #1b212a (hover). Barra #fbbf24 = 10,47:1.
    - A borda do selo (#fde68a no claro, 1,12:1) é decorativa; quem separa o selo é o fundo e o texto.
- **Notas (`p.estados-nota`):** 13px, Tinta Discreta, margem 8px 0 0, sem ícone, sem cor de status, sem caixa. Os três são informação, não alerta: nenhum leva âmbar. Os números da recuperação ("80 de 320") e as quantidades em `tabular-nums`. Com tabela, as três notas ficam dentro do resumo (ver abaixo), na ordem: recuperação, poucas entregas, fora da conta. No estado vazio, ficam como antes: recuperação abaixo da meta, as outras duas abaixo do vazio.
- **Resumo ao lado da tabela (decisão do usuário, 2026-12-10).** Em tela larga a tabela parava em 640px e deixava meia caixa vazia, e a página não explicava por que ES e SC (2 de 6, 33%) ou BA (29%) ficam sem selo. O resumo responde à pergunta da seção e mostra a regra.
  - **Marcação** (backend, em `_secao_estados_html`; só quando há tabela). Depois de `p.estados-meta`, um contêiner com o resumo **antes** da tabela no HTML (o leitor de tela ouve a resposta e a regra antes do detalhe):
    ```html
    <div class="estados-corpo">
      <div class="estados-resumo">
        <p class="estados-resumo-principal">2 estados com atraso recorrente: <strong>RJ</strong> e <strong>DF</strong></p>
        <p class="estados-regra">Um estado é recorrente quando tem, nos últimos 90 dias, 5 ou mais entregas, 3 ou mais fora do prazo e pelo menos 20% fora do prazo.</p>
        <p class="estados-nota">Recuperando entregas anteriores: 80 de 320</p>          <!-- só com progresso() -->
        <p class="estados-nota">Poucas entregas para avaliar: RS (4), GO (3), MS (3)</p>  <!-- só com poucas -->
        <p class="estados-nota">1 entrega sem data prevista ou estado ficou fora da conta.</p>
      </div>
      <div class="table-wrapper"><table role="table" class="estados-tabela">…</table></div>
    </div>
    ```
    `section`, `h2`, `p.estados-meta`, a tabela e os textos das notas não mudam; as notas só mudam de lugar.
  - **Frase principal (`.estados-resumo-principal`):**
    - 2 ou mais: "N estados com atraso recorrente: RJ e DF"; com 3 ou mais, vírgulas e "e" antes do último ("RJ, DF e SC"). Ordem igual à da tabela. Cada UF em `<strong>`, escapada. Entre o "e" e a última UF vai `&nbsp;` ("RJ e&nbsp;DF"), para a última UF nunca ficar sozinha na linha (em 1024px, com o resumo em 260px, quebrava em "RJ / e DF").
    - 1: "1 estado com atraso recorrente: RJ".
    - 0: "Nenhum estado com atraso recorrente nos últimos 90 dias." Se algum estado avaliado tiver entregas fora do prazo, segue, na mesma linha: " Ainda há entregas fora do prazo; veja a tabela." Tom neutro: sem verde, sem ícone de check.
  - **Regra (`.estados-regra`):** "Um estado é recorrente quando tem, nos últimos {JANELA_DIAS} dias, {MINIMO_ENTREGAS} ou mais entregas, {MINIMO_ATRASADAS} ou mais fora do prazo e pelo menos {PERCENTUAL_MINIMO}% fora do prazo." Montada com as constantes de `Arquivos/correios/atraso_estados.py`, nunca com números escritos no texto.
  - **Visual (não compete com a tabela nem parece alerta):**
    - Sem caixa, sem fundo, sem ícone e sem âmbar: o âmbar fica no selo e na barra da tabela. As UFs da frase ficam só em negrito, sem selo.
    - Frase principal em 14px peso 600, Tinta (abaixo do título de 16px), margem 0 0 6px.
    - Regra em 13px, Tinta Discreta, margem 0 0 4px. Notas como definido acima.
    - Linhas de no máximo 52ch.
  - **Layout:**
    - **1024px ou mais: duas colunas.** `.estados-corpo` em grade: `grid-template-columns: minmax(0, 640px) minmax(260px, 1fr)`, `column-gap: 32px`, `align-items: start` (a tabela fica no topo sem regra própria); a tabela na coluna 1 e o resumo na coluna 2 (`grid-template-areas: "tabela resumo"`, sem mudar a ordem do HTML). O resumo tem `border-left: 1px solid var(--color-border)` e `padding-left: 24px`, o que separa as duas leituras sem criar outra caixa.
      - **Resumo centralizado na altura da tabela (pedido do usuário, 2026-12-11):** a coluna do resumo estica até a altura da linha da grade, e a divisória de 1px vai de cima a baixo. O conteúdo (frase, regra e notas, como um bloco só, com os espaços entre eles mantidos) fica centralizado na vertical: `.estados-resumo { align-self: stretch; display: flex; flex-direction: column; justify-content: center; }`. Em coluna flex as margens não se fundem, então `.estados-resumo .estados-regra` fica com `margin-bottom: 0`, e os 8px até as notas continuam vindo do `margin-top` da nota. Motivo: com 8 estados a tabela mede ~390px e o resumo ~130px, e o bloco vazio embaixo ficava maior que o próprio resumo.
      - **Resumo mais alto que a tabela** (poucos estados avaliados): a linha da grade passa a ter a altura do resumo, que fica naturalmente no topo; a tabela continua no topo (pelo `align-items: start` da grade), sem ser esticada nem centralizada. Se a coluna do resumo ficar abaixo de 260px, quem encolhe é a tabela (`minmax(0, 640px)`), nunca o resumo.
    - **Até 1023px: uma coluna, resumo em cima.** O resumo vem antes da tabela, como no HTML (resposta antes do detalhe), sem borda lateral, com 16px de margem abaixo. A tabela segue com a largura máxima de 640px (e vira cartões até 640px).
    - **360px:** o texto quebra à vontade; nada de rolagem lateral.
  - **Estado vazio** ("Ainda não há entregas suficientes por estado"): continua como está, sem `.estados-corpo` e sem resumo.
  - **Conferir:** 360, 640, 641, 1023, 1024 e 1440px, claro e escuro. Em 1024px, a coluna do resumo precisa ter pelo menos 260px; em 1440px, a frase principal cabe numa linha.
- **Sem estado avaliado:** o `.empty-state` padrão (`estado_vazio_html`, ícone neutro, título 20px) dentro da seção, no lugar do `.table-wrapper`; com a seção já sendo caixa, o vazio de dentro fica sem borda e sem fundo próprios e com 24×16px de espaço interno. As notas continuam abaixo.
- **Por largura:**
  - **641px ou mais:** tabela de 4 colunas, largura máxima 640px, à esquerda da seção. Linha de 44px.
  - **Até 640px:** cada `tr` vira um cartão como na tabela da semana (`thead` oculto para a tela e mantido para o leitor; `td::before` com o `data-label` em 12px/600 Tinta Discreta). Cartão em grade de 2 colunas: Estado (com o selo) ocupa a linha toda em cima; Entregas, Fora do prazo e Atraso médio embaixo, em 3 colunas iguais de rótulo sobre valor. Separação entre cartões por divisória de 1px `--color-border`; a barra âmbar de 3px fica na borda esquerda do cartão recorrente.
  - **Para depois (celular, 2026-12-11):** em 360px a seção ocupa ~968px antes das entregas da semana. A recomendação do designer é mostrar no celular só o resumo e os recorrentes, com "Ver todos os estados" para abrir o resto. O usuário adiou: por enquanto o foco é o navegador do PC, e no celular nada muda.
  - **360px:** nada de rolagem lateral; os três números cabem em 3 colunas (≈100px cada); o selo nunca quebra e desce para baixo da UF se faltar espaço.
- **Leitor de tela:** a `section` é anunciada pelo título "Estados com atraso recorrente" (`aria-labelledby`); a tabela pelo `caption` (`.sr-only`, "Entregas fora do prazo por estado, últimos 90 dias"); "Recorrente" é texto do selo, lido junto da UF ("DF Recorrente"), sem `aria-label` nem `title`. Cor e barra não carregam informação sozinhas. Os `role` explícitos da marcação ficam: eles mantêm a semântica de tabela quando o CSS muda o `display` no celular.
- **Tema:** tudo por token; nenhum valor de cor fixo.

### Página Opções de Frete (`opcoes_frete.html`)
- CSS embutido em `Arquivos/frete/report.py`, com os mesmos tokens (repetidos lá) e a mesma pilha de fontes.
- Cada serviço é uma linha de ~44px (desktop) com Serviço | Preço | Prazo | Selos; preço em 16px peso 600 tabular. No celular, 2 colunas e serviço único na linha toda.
- **Resumo no celular:** rótulos curtos ("Pedidos", "Menor frete", "Prazo > 3 dias"); os números dos pedidos do menor frete só no desktop. O link continua levando ao cartão.
- **Decisões da 30ª crítica (aprovadas pelo usuário em 2026-12-11).** A página é um relatório pronto: os campos são filtros locais, não há cotação nem ação nova ("só confiro", sem botão Copiar). Continuam iguais: o topo com o pacote padrão e o CEP de origem, a largura de 1040px e o estado vazio. Os itens abaixo prevalecem sobre a linha "Cada serviço é uma linha" acima, no desktop.
  - **Tabela a partir de 641px (foco em 1024px ou mais):** uma linha por pedido, uma coluna por serviço. Até 640px continuam os cartões de hoje (o backend escreve os dois; a tabela fica `display:none` até 640px e os cartões, `display:none` acima). Marcação `table.orders-table.frete-tabela` dentro de `.table-wrapper`, com `<caption class="sr-only">Fretes por pedido; preço e prazo de cada serviço</caption>`.
    - **Colunas, na ordem:**
      1. **Pedido** (`<th scope="row">`): 1ª linha "#41234" (peso 600, `tabular-nums`) + valor "R$ 581,22" (13px, Tinta Discreta, mesma linha); 2ª linha o cliente (13px, Tinta Discreta, uma linha com reticências, `title` com o nome inteiro, sem CPF/CNPJ). O `id="pedido-41234"` e o `tabindex="-1"` passam para o `<tr>` (o link do "Menor frete do lote" e o alerta de prazo continuam levando até a linha, com o mesmo destaque `.is-destacado`).
      2. **Destino**: "Rio de Janeiro/RJ" na 1ª linha e o CEP "22240-110" na 2ª (13px, Tinta Discreta, `tabular-nums`). Sem ícone de alfinete na tabela.
      3. **Uma coluna por serviço** que atende pelo menos um pedido do lote, na ordem de hoje (a do backend: SEDEX, SEDEX 12, SEDEX 10, PAC…). Cabeçalho = nome do serviço (`<th scope="col">`). Serviço que não atende ninguém não vira coluna (vai para o aviso único, abaixo).
    - **Célula de serviço:** preço na 1ª linha (16px peso 600, `tabular-nums`, alinhado à esquerda) e prazo na 2ª ("1 dia útil", 13px, Tinta Discreta, com o ícone de relógio de hoje); o selo, quando houver, à direita do preço na mesma linha (quebra para baixo se faltar espaço).
      - **Não atende este pedido:** "Indisponível" em 13px, Tinta Discreta, `title` com o motivo dos Correios ("Sem atendimento para esta rota"); `.sr-only` com o mesmo motivo.
      - **Leitor de tela:** como a 1ª coluna é `th scope="row"`, numa célula ouve-se "Pedido #41234, SEDEX, R$ 31,27, 1 dia útil, Melhor opção". Os selos são texto de verdade (o ícone é `aria-hidden`).
    - **Larguras** (página em 1040px; área da tabela ~990px no tema de hoje, ~919px em 1024): Pedido `min-width: 170px`, Destino `min-width: 150px`, colunas de serviço repartem o resto por igual (`width` automático, `min-width: 130px`). Com 2 serviços (hoje) cada um fica com ~300px em 1280/1440 e ~280px em 1024; com 4 serviços, ~165px. Em 1280 e 1440 a tabela é a mesma de 1024 com mais respiro, porque a página fica em 1040px. Se um lote tiver 5 serviços ou mais, rola dentro do `.table-wrapper`, nunca a página.
    - **Altura:** linha de ~60px (2 linhas de texto, padding 10×12px). Os 23 pedidos de hoje cabem em ~1.400px de tabela, contra 6.156px da página atual; em 1024×768 aparecem ~6 pedidos sem rolar.
    - **Ordem padrão:** a de hoje, do pedido mais novo para o mais antigo (número decrescente). Sem ordenação por clique nesta rodada.
    - **Filtros e contador:** busca, valor mínimo e valor máximo continuam iguais e agem nos `<tr>` (os mesmos `data-busca`, `data-valor`, `data-menor`, `data-longo` passam do cartão para a linha; o script filtra linhas e cartões juntos). "Mostrando N de 23" continua acima da tabela, `aria-live="polite"`. Com zero linhas, a tabela some e aparece o estado vazio de hoje, fora da tabela.
    - **Tema:** mesmos tokens das outras tabelas (cabeçalho em Superfície 2, bordas `--color-border`, hover de linha `--color-surface-hover`); conferir os dois temas.
  - **Aviso único de serviço indisponível:** quando um serviço não atende **nenhum** pedido do lote, uma linha abaixo do resumo e acima dos filtros:
    > SEDEX 10 não atende nenhum pedido deste lote (sem atendimento para estas rotas).

    Vários: "SEDEX 10 e Mini Envios não atendem nenhum pedido deste lote." Estilo nota neutra (não alerta): 13px, Tinta Discreta, ícone de informação de 16px (`aria-hidden`), sem caixa colorida, margem 0 0 12px; `<p class="frete-aviso-servicos">`. Nos cartões do celular, a linha "Indisponível: SEDEX 10…" some nesses casos. **Exceção por pedido** (o serviço atende parte do lote e não este pedido): na tabela, a célula "Indisponível" acima; no cartão, continua a linha "Indisponível: {serviço} ({motivo})" de hoje, só para esse serviço.
  - **Selos:**
    - Com **um serviço disponível só** no pedido: nenhum selo.
    - Quando o **mesmo serviço** é o mais barato e o mais rápido: um selo só, **"Melhor opção"**, com o ícone de estrela de traço; mesmo componente e cor dos selos de hoje (`.servico-selo`, raio `--radius-sm`, 12px peso 600). Classe `servico-selo-melhor`.
    - Quando são serviços diferentes: "Mais barato" num e "Mais rápido" no outro, como hoje.
    - Empate de preço ou de prazo entre serviços: nenhum selo daquele critério (não há "o" mais barato).
    - Tabela: o selo fica na célula, ao lado do preço. Cartão do celular: no mesmo lugar de hoje, abaixo do prazo.
  - **Molde das outras páginas:**
    - **Ordem da página:** resumo → título → aviso único (se houver) → filtros e contador → tabela.
    - **Título visível** logo abaixo do resumo, `h2` 16px peso 600, margem 0 0 12px: "23 pedidos em aberto" / "1 pedido em aberto". Conta o lote inteiro (não muda com o filtro; quem muda é o "Mostrando N de 23").
    - **Aba:** `<title>Frete — Rastreio Correios</title>`. O `h1` "Opções de Frete Correios" continua.
    - **Resumo sempre com 3 cartões:** com o filtro vazio, "0 Pedidos mostrados", "— Menor frete do lote" e "0 Com prazo acima de 3 dias"; nenhum some, nada pula.
    - **Menor frete do lote:** "R$ 11,94" + "6 pedidos", com os números no `title` ("Pedidos #41851, #41849, #41807, #41748, #41714 e #41307") e no `.sr-only`. O link leva ao primeiro deles. Com **um pedido só**: "Pedido #41851", com link direto, sem `title`. Com o lote de 1 pedido, o título vira "1 pedido em aberto" e o resumo continua com os 3 cartões.
  - **Aviso nos filtros de valor:**
    - Cada campo ganha um `<p class="campo-erro" id="valMin-erro">` vazio logo abaixo, ligado por `aria-describedby="valMin-erro"`. Ao ficar inválido, o campo recebe `aria-invalid="true"`, borda `--color-danger` e o texto aparece em 13px `--color-danger` com o ícone de alerta (`aria-hidden`); o `<p>` tem `aria-live="polite"`.
    - **Negativo:** "Use um valor de 0 ou mais." (em cada campo).
    - **Mínimo maior que o máximo:** a mensagem vai no **máximo**: "O valor máximo precisa ser maior que o mínimo (R$ 300,00)."; os dois campos ganham `aria-invalid="true"`.
    - Enquanto houver erro, o filtro de valor com problema é ignorado e a lista mostra o resultado sem ele (não fica vazia por causa de um erro de digitação). A mensagem some assim que o valor fica válido. Valida ao digitar, sem esperar o envio (não há envio).
  - **Correções do QA (31ª rodada, 2026-12-11), feitas antes do commit:**
    - **Topo compacto no PC (900px ou mais).** O botão de tema sobe para a linha das abas (antes só a partir de 1100px; entre 641 e 899px ele continua numa linha abaixo das abas). Só a página Frete mudou: o `.header-tools` dela tem só o botão de tema; Painel, Atrasados e Entregues têm também o Consultar e continuam com o corte em 1100px, sem mudança. Busca, valor mínimo e valor máximo ficam na mesma linha da barra de filtros, com o rótulo sobre o campo (campos de 150px, busca ocupa o resto); a busca desce 25px para alinhar com os campos e não se mexe quando um erro aparece. A mensagem de erro fica abaixo do campo (a barra cresce só enquanto o erro existe). Margens: resumo 20px e barra de filtros 16px abaixo. Até 899px a barra continua como antes (busca numa linha, campos abaixo).
    - **Medidas** (23 pedidos, 2 serviços, claro e escuro iguais; altura até a 1ª linha da tabela → pedidos inteiros sem rolar): 1024×768 de 651px → 544px, 1 → 3 pedidos; 1280×800 de 601px → 544px, 3 → 4; 1440×900 de 601px → 544px, 4 → 5. Altura da página de 2.165/2.115px para 2.058px.
    - **Alerta de prazo:** o botão "Ver opções de frete" e o clique na notificação abrem `opcoes_frete.html#pedido-N` (o primeiro pedido com prazo longo). A página rola até a linha, põe o foco nela e marca com `.is-destacado` (contorno de 2px na cor de ação); no celular, onde a linha está escondida, o destino é o cartão do pedido (`.pedido-card.is-destacado`). O mesmo vale para o link "Menor frete do lote" e para a mudança do `#` com a página já aberta.
    - **Resumo no singular:** "1 Pedido mostrado" com um pedido; "0" e "N" no plural ("Pedidos mostrados"; no celular "Pedido"/"Pedidos"). O texto acompanha o filtro.
    - **Estado vazio do filtro:** um texto só para busca, valor ou os dois: "Nenhum pedido encontrado com estes filtros." com o botão "Limpar filtro".
 só é gravada quando o operador fecha o alerta (botão, Esc ou clique fora), nunca ao aparecer. Recarregar a página sem fechar mostra o alerta de novo. Ao abrir, o script guarda `document.activeElement`; ao fechar, devolve o foco a ele (se ainda existir e for focável; senão, ao `#main`/primeiro título da página), nunca ao `body`. Texto no singular com um pedido ("O pedido 43774 possui…").

### Toasts
- **Cores:** `--color-success` (cópia e atualização), `--color-danger` (erro e "Copie manualmente"), `--color-warning` (cooldown e "Tabela indisponível no celular") e `--color-primary` por padrão; o texto usa `--console-bg` ou `--console-text`, o que tiver mais contraste. Raio de 8px.
- **Sucesso:** `role="status"`, `aria-live="polite"`; a cópia some em 2 s, os demais em 3,5 s.
- **Erro:** `role="alert"`, fica até "Fechar"; falha dupla de cópia mostra "Copie manualmente: CÓDIGO".
- **Espera não é erro (26ª crítica):** tempo de espera (429) é sempre aviso âmbar, `role="status"`, ícone ⏳ e nunca ❌, tanto na Consulta quanto no "Recarregar dados salvos". No Recarregar: toast "⏳ Aguarde 0:25 para recarregar os dados salvos." e o item do menu fica `aria-disabled="true"` com o rótulo "Disponível em 0:25", contando a cada segundo (a mesma `tempoEspera` da Consulta), e volta sozinho ao zerar. Sem `disabled` (o foco não cai no body).
- **Textos de erro dizem o que fazer:** "Não foi possível recarregar os dados salvos. Tente de novo; se continuar, clique em Consultar Tiny e Correios." · "Não há dados salvos. Clique em Consultar Tiny e Correios primeiro." · "Servidor fora do ar. Confira se o painel está rodando e tente de novo." · "O motivo está no terminal da página" (não "acima"). Quando a consulta falha antes do streaming, a linha do erro também vai para o terminal, que não fica parado em "Conectando…".
- **Celular (≤640px):** largura `calc(100% - 24px)`, centralizado (12px de cada lado), no topo; texto quebra em até 3 linhas. "Fechar" com 44px de altura mínima e 44px de largura mínima, em todas as larguras (também no desktop).

### Console (SSE)
- Fundo `--console-bg`, cabeçalho `--console-header`, texto claro em mono de 13px (0.8125rem); linhas com borda esquerda de 2px por nível. Os três pontos decorativos continuam.

### Ícones
- SVG de traço de 1.75px, `currentColor`, 16px nos controles e 1.1em no texto; sprite em `Arquivos/correios/icons.py`. Tema mostra o ícone do tema de destino.

## Do's and Don'ts

### Do:
- **Do** usar a cor de status junto com texto.
- **Do** usar `--radius-sm` em filtros, chips e selos, `--radius-md` em campos e botões e `--radius-lg` em cartões e tabelas.
- **Do** usar `tabular-nums` em números e a mono em códigos.
- **Do** testar em 360 e 375px, nos dois temas, e as duas semanas de Entregues.
- **Do** reutilizar os tokens de `:root` e `[data-theme="dark"]`; nunca escrever hexadecimais novos em componente.

### Don't:
- **Don't** usar Tinta Sutil fora de `--color-surface` e `--color-bg`, nem para texto informativo.
- **Don't** voltar a pílulas redondas em filtros, sombras em repouso ou movimento de subida no hover.
- **Don't** usar caixa-alta com espaçamento em rótulos, selos ou cabeçalhos de tabela.
- **Don't** usar emoji como ícone, gradientes, ilustrações decorativas ou acento colorido na lateral de cartões.
- **Don't** criar uma segunda cor de ação; o azul é a única cor de decisão.
- **Don't** usar 700 ou 800 de peso; o máximo é 600.

## Dark Mode

Superfícies em grafite frio: `--color-bg` #0e1116, `--color-surface` #151a21, `--color-surface-hover` e `--color-header-bg` #1b212a, `--color-border` #262d38, `--color-border-strong` #6b7585 (3,75:1 na superfície; 4,06:1 no fundo), `--color-text-main` #e8ebf0 (14,6:1), `--color-text-muted` #a3adbb (7,70:1; 7,13:1 na Superfície 2), `--color-text-subtle` #8a94a3 (5,70:1), `--color-primary` #2f62e6 (5,24:1 com branco), `--color-primary-hover` #2552c4, `--color-primary-light` #1b2333, `--color-link` #8db0ff (8,14:1).

Status (sem mudança): textos `--color-warning-text` #fbbf24, `--color-high-text` #fb923c, `--color-danger` #f87171, `--color-success-text` #4ade80, `--color-info-text` #38bdf8, `--color-purple-text` #c084fc sobre fundos a 15% de opacidade. Medido sobre #151a21: 8,63, 6,56, 5,72, 8,25, 6,92 e 5,91:1; sobre #1b212a, o menor é 5,32:1 (vermelho).

Bordas de status no escuro (definidas em 2026-11-24, 16ª crítica): a cor do texto do mesmo status a 35%, para a borda nunca ficar mais clara que o texto. `--color-success-border: rgba(74, 222, 128, .35)`, `--color-warning-border: rgba(251, 191, 36, .35)`, `--color-danger-border: rgba(248, 113, 113, .35)`, `--color-info-border: rgba(56, 189, 248, .35)`, `--color-purple-border: rgba(192, 132, 252, .35)`, `--color-teal-border: rgba(45, 212, 191, .35)` (com `--color-teal-text: #2dd4bf` e `--color-teal-bg: rgba(20, 184, 166, .15)`, desde 2026-11-25). Valem para selos, chips da faixa de ação e a faixa calma. Antes, esses tokens não tinham valor no escuro e herdavam o pastel do claro (#bbf7d0, #fde68a, #fecaca, #bae6fd, #e9d5ff), o que fazia um halo claro em volta do selo. Regra: todo token usado no claro precisa de valor próprio no escuro.

Console fica escuro nos dois temas (`--console-*`, `--log-*`).

## Histórico de direção

**Até 2026-11-24: "O Painel de Expedição".** Inter embutida (`web/fonts/InterVariable.woff2`), pesos até 800, display de 28px e números de 28px; azul #2563eb também no título; fundo #f8fafc, bordas #e2e8f0, Tinta #0f172a/#475569/#64748b; escuro em azul-marinho (#0b0f19, #151c2c, #192237, borda #26334d, texto #f8fafc/#b6c2d2, Azul Névoa #1e293b). Raios de 16px (cartões e campos), 12px (cartão de pedido) e pílulas redondas em filtros, abas e botões. Sombra mínima em repouso e cartões subindo 2px no hover; `transition: all 0.2s`. Rótulos, selos e cabeçalhos de tabela em caixa-alta com 0.05em. Cabeçalho centralizado com abas em pílula. Trocada pela Mesa Limpa a pedido do usuário ("visual mais moderno"), escolhida entre três direções na 15ª rodada.
