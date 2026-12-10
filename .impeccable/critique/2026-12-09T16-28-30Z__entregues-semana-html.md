---
target: "entregues_semana.html#tela5"
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 2
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\entregues_semana.html"
target_fingerprint: "sha256:564d3e74108e610abbacdeba2524dc111c94ee00899bff05f10bb1e0f47cf9b7"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\entregues_semana.html"
timestamp: 2026-12-09T16-28-30Z
slug: entregues-semana-html
---
# 26ª crítica ampliada — Tela 5: Entregues (entregues_semana.html, 09/12)

⚠️ DEGRADED: single-context. Sem nota (nota só no fim).

Dados de 09/12 13:03: esta semana (07/12–13/12) 14 entregues, média 2,0 dias, mais demorado #43459 7,0 dias; semana anterior (30/11–06/12) 34, média 1,6.
Larguras 1440, 1024, 768, 375, 360 × claro e escuro. Simulado: semana vazia com a marcação de pagina_entregues.py.

## Medido
- Abas da semana com aria-pressed e anúncio "Semana anterior: 34 entregas"; resumo de 3 números.
- Colunas: Pedido, Cliente, Rastreio (código + Copiar rastreio), Cidade, Postado em, Entregue em, Dias. Não há coluna de status nem selos (Entregue, Devolvido, Tiny desatualizado): o "Tiny desatualizado" fica só no Painel. Não há prazo, busca nem filtro.
- Celular (375/360): cartão Pedido|Cliente, Rastreio + botão 149×44, Entregue em|Dias; Cidade e Postado em escondidas visualmente mas lidas pelo leitor de tela (pretendido). Sem estouro.

## Achados
- P1 — 768px: a tabela se sobrepõe em todas as linhas. O botão "Copiar rastreio" (149px) cobre a Cidade, as datas encostam e se sobrepõem ("02/12/2026 16:2504/12/2026 16:34") e os Dias invadem. Cidade 64px, Postado/Entregue 100px. Frontend: entre 641 e 1023px esconder Cidade e Postado em (como no celular) ou deixar o contêiner rolar; datas nowrap.
- P1 — 1440 e 1024px: a célula Rastreio estoura 14px em todas as linhas (código + botão = 274px numa coluna de 260/242) e encosta na Cidade; cidades longas (MANHUACU/MG, ADAMANTINA/SP, BELO HORIZONTE/MG) passam por cima de "Postado em" (8 linhas em 1440, 11 em 1024). Frontend: Cidade com quebra de linha (overflow-wrap:anywhere, sem nowrap herdado) e Rastreio com largura do conteúdo (ou botão abaixo do código).
- P2 — Semana anterior vazia diz "Nenhuma entrega nesta semana". Backend, pagina_entregues.py:114: usar o título da seção ("Nenhuma entrega na semana anterior").
- P3 — "Copiar rastreio" em fonte mono aqui (herda de .entregues-rastreio / célula) e em sans no Painel e no Atrasados. Frontend: font-family do botão = var(--font-sans).
- P3 — Estado vazio com o ícone de check verde: "nenhuma entrega" não é boa notícia. Frontend/backend: ícone neutro (Tinta Discreta, Superfície 2), título em Tinta 16px.

## Comparação com Atrasados
- Larguras: o problema se repete e é pior aqui (sobreposição real, não só quebra).
- Aviso: não se aplica (a página só tem entregues; aviso some na entrega por desenho).

## Não vi
- Devolvido e "Tiny desatualizado" (não existem nesta página).
- Semana vazia real (marcação injetada).
- Copiar: não cliquei para não sobrescrever a área de transferência.
