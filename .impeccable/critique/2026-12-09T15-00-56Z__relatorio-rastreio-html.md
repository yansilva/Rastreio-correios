---
target: "relatorio_rastreio.html#tela3-tabela"
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 1
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:ce42df6314688978d45b2d154b65402b6482fd236e949207750ce99a2308ec04"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-09T15-00-56Z
slug: relatorio-rastreio-html
---
# 26ª crítica ampliada — Tela 3: Painel, visão Tabela (09/12)

⚠️ DEGRADED: single-context. Sem nota (nota só no fim).

Dados reais de 09/12 11:17 + retirada simulada (marcação real de retirada_html() injetada no cartão; a Tabela monta a forma curta a partir dele) + grupo aguardando postagem com 3.
Larguras 1440, 1024, 768 × claro e escuro. Em 375 e 360 a Tabela é desativada por desenho (DESIGN.md:493): segmento 44×44 com contorno tracejado, aria-disabled, toast "Tabela indisponível no celular." e a visão cai para Compacta.

## Medido
- Colunas na ordem do DESIGN: Pedido, Cliente, Rastreio, Status, Último evento, Tiny, Ações. Cabeçalho fixo (sticky). Ordenação com aria-sort e seta aria-hidden; foco volta ao cabeçalho.
- Sem rolagem lateral da página nem do contêiner em 1440, 1024 e 768; nenhuma célula cortada.
- Status: selo, "Aviso" e a forma curta "Retirar em Centro Historico de Sao Jose, Sao Jose dos Campos/SP" (12px, title e sr-only com o endereço inteiro), 7,69:1 claro e 7,70:1 escuro.
- Busca sem resultado: linha de vazio dentro da tabela (colspan 7, role=status) com "Limpar busca"; contador "0 de 30".
- Filtro Atrasados: 3 linhas (#43525, #43475, #43568).
- Ver cartão de um pedido do grupo: troca para Cartões, abre o grupo, rola e foca o cartão (tabindex -1).

## Achados
- P1 — Regressão: as Ações da Tabela empilham. "Copiar rastreio" vira bloco de 168px e "Ver cartão" desce para a linha de baixo; TODAS as 30 linhas ficam com 97px (o DESIGN.md:480 pede "ações numa linha"). Causa: a regra da página Atrasados `.table-wrapper td[data-label="Ações"] .btn-copy { display:block; width:100% }` (components.css:3365, e a do celular em :3352) vale também para a tabela do Painel, que tem as mesmas classes. Frontend: restringir as duas regras à tabela de Atrasados com `table:has(td[data-label="Último Evento"])`, como as regras vizinhas.
- P3 — Ver cartão: o cartão para colado na borda de cima (scroll-margin-top 0) e não ganha destaque nenhum (o foco por script não mostra anel), então o operador não vê qual cartão abriu. Frontend: `scroll-margin-top: 16px` no .order-card e um destaque breve (anel de 2px na cor primária por ~1,5s, ou estilo para .order-card:focus quando tabindex=-1), respeitando prefers-reduced-motion.
- P3 — 768px: "Último evento" e "Tiny" ficam com 61px enquanto Status tem 204px; "há 4 dias" cabe, mas datas maiores quebram em 3 linhas. Frontend, ajuste fino das larguras entre 641 e 1023px (opcional).

## Falsos positivos
- Contraste 2,27:1 da forma curta no escuro: medição durante a transição de tema; sem transição dá 7,70:1.
- Tabela some no celular: é decisão de design.

## Não vi
- Retirada ao vivo (injetada).
- Copiar rastreio: não cliquei para não sobrescrever a área de transferência do usuário; é o mesmo handler genérico já testado (app.js copiarRastreio).
- Tabela em 375/360: não existe por desenho.
