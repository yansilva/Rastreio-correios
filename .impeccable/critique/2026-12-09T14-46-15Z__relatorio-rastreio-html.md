---
target: painel relatorio_rastreio.html (26a critica)
total_score: 31
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 1
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:ce42df6314688978d45b2d154b65402b6482fd236e949207750ce99a2308ec04"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-09T14-46-15Z
slug: relatorio-rastreio-html
---
⚠️ DEGRADED: single-context (o papel de designer não delega a subagentes; A e B rodaram em sequência)

# 26ª crítica — painel (commit 4c1cce7, dados de 09/12 11:17)

Dados mudaram desde 04/12: 30 pedidos.
- 3 atrasados, todos **Crítico** (o primeiro Crítico ao vivo desde a escala única): 43525 (9 dias), 43475 (9 dias, com aviso) e 43568 (7 dias, com aviso).
- 26 em trânsito no total (4 saíram para entrega, 1 com aviso), 2 entregues, 2 não enviados (sem grupo: o mínimo é 3), nenhum devolvido.
- **Nenhuma retirada:** o endereço de retirada não aparece ao vivo. Testei-o injetando no DOM a marcação real de `retirada_html()` (gerada em Python, sem API) num cartão.
- Faixa: "3 Atrasados" (vermelho, `data-urgencia="alta"`), "0 Retirada" zerado, "3 Com aviso".

## Nota
| # | Heurística | Nota |
|---|---|---|
| 1 | Visibilidade do estado | 3 |
| 2 | Linguagem do mundo real | 4 |
| 3 | Controle e liberdade | 3 |
| 4 | Consistência | 4 |
| 5 | Prevenção de erro | 2 |
| 6 | Reconhecimento | 3 |
| 7 | Eficiência | 4 |
| 8 | Estética e minimalismo | 3 |
| 9 | Recuperação de erro | 2 |
| 10 | Ajuda | 3 |
| **Total** | | **31/40** |

## Conferido
- Chip e bolha pelo nível: os dois em vermelho, `data-urgencia="alta"`, nas 4 abas; a incoerência da 25ª acabou.
- Atrasados: aviso com o selo curto "Aviso" sem repetir o evento; sem coluna Status quando todos estão em trânsito.
- Endereço de retirada (simulado com a marcação real): linha de 48px em 1024, fundo Superfície 2, 8×12px, raio 6px, ícone `i-building` de 16px em Tinta Discreta; botão 32px no desktop e 44px no celular (abaixo do texto em 360). Contraste: rótulo 6,92/7,13:1, endereço e CEP 15,96/13,54:1, botão 5,64/7,54:1 (claro/escuro). CEP em Cascadia Mono. Compacta igual; a Tabela monta "Retirar em Centro, Campinas/SP" com o endereço inteiro no sr-only.
- Sem estouro horizontal em 1440, 1024, 768, 375 e 360, claro e escuro, 4 abas e 3 visões; tabelas sem rolagem interna de 768 a 1440.

## Achados
- **P1 — Em 360px o selo de atraso fica por cima de "Último evento".** No 43525, "Atrasado · 9 dias · Crítico" (165px, `nowrap`) passa 14px por cima de "Último evento há 4 dias": a grade do `.order-meta` tem colunas fixas (165px 16px 120px) e o selo transborda a dele. Em 375px cabe. Aparece com o selo mais longo, o de Crítico. Correção: no celular, deixar "Último evento" ir para a linha de baixo quando não couber (`grid-template-columns: auto 1fr` com `minmax(0, …)` e quebra, ou `flex-wrap`), sem cortar o selo. Dono: frontend (`web/css/components.css`).
- **P2 — O alerta de prazo é marcado como visto assim que aparece.** `alert_frete.js` grava `alerta_prazo_v2_<pedidos>` logo depois de montar o modal, e todas as páginas carregam o script. Qualquer carga de página (uma aba esquecida, a recarga depois da consulta, o QA, a crítica) consome o aviso, mesmo que ninguém o leia. Nesta rodada, abrir o Painel mostrou o modal do 43774 e gravou a chave; apaguei a chave no fim, para o usuário ver o aviso. Correção: gravar só quando o operador clicar em "Fechar" ou "Ver opções de frete" (ou Esc). Dono: backend (gerador do `alert_frete.js`, `Arquivos/frete`).
- **P3 — A caixa de título erra abreviações e alguns nomes.** Pelo próprio `caixa_de_titulo`: "RUA DR. JOAO" vira "Rua DR. Joao" (DR. é lido como sigla sem vogal); "DI MARCO" vira "DI Marco" (DI é lido como numeral romano); "AGF VILA MARIANA" vira "Agf", e "AC CENTRAL" vira "Ac" (siglas de agência dos Correios). Correção: palavra que termina em ponto vira "Dr."; numeral romano só com I, V e X; lista curta de siglas da rede (AC, AGF, ACF, CDD, CEE) em caixa-alta. Dono: backend (`Arquivos/correios/retirada.py`), e a regra no DESIGN.md (designer).

## Falsos positivos do detector
- `repeated-container-text`: "CAMPINAS/SP" 3 vezes no 43619; duas estão no histórico recolhido (eventos diferentes na mesma cidade).
- `cramped-padding` no `.table-wrapper` de Atrasados e Entregues; borda do "Mais barato" no Frete (exceção documentada).
- "Tiny desatualizado" nos entregues: decisão do usuário (lembrete), não é alarme falso.

## Veredito
As correções da 25ª estão certas e o Crítico ao vivo segue a escala em todas as peças. O endereço de retirada está pronto, mas ainda sem caso real. Corrigir o P1 (selo sobreposto em 360) e o P2 (alerta consumido ao abrir); o P3 é barato e evita endereços com "DR." e "Agf".
