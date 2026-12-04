---
target: painel relatorio_rastreio.html (24a critica)
total_score: 31
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 1
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:b82849ec52783778787ce79caa75942b71a4fff5a5257ccd2e1bc787c41d1782"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-04T14-40-43Z
slug: relatorio-rastreio-html
---
⚠️ DEGRADED: single-context (o papel de designer não delega a subagentes; A e B rodaram em sequência)

# 24ª crítica — painel (commit 52c7cf3, dados de 04/12 10:50 e 11:37)

Dados mudaram desde a 23ª: 14 pedidos. 7 atrasados, todos com 4 dias, nível **Atenção** (primeira vez ao vivo): 4 em trânsito, 2 aguardando retirada (43530, 43449) e 1 que saiu para entrega (43425). Mais 5 em trânsito e 2 que saíram para entrega no prazo. Nenhum não enviado (sem grupo), entregue, devolvido ou aviso. Faixa: "7 Atrasados" e "2 Aguardando retirada". A consulta automática das 11:37 rodou durante a rodada e manteve a mesma composição. Alto e Crítico continuam sem caso ao vivo.

## Nota
| # | Heurística | Nota |
|---|---|---|
| 1 | Visibilidade do estado | 3 |
| 2 | Linguagem do mundo real | 4 |
| 3 | Controle e liberdade | 3 |
| 4 | Consistência | 3 |
| 5 | Prevenção de erro | 3 |
| 6 | Reconhecimento | 3 |
| 7 | Eficiência | 3 |
| 8 | Estética e minimalismo | 3 |
| 9 | Recuperação de erro | 3 |
| 10 | Ajuda | 3 |
| **Total** | | **31/40** |

## Conferido
- Atenção ao vivo: selo âmbar 6,37:1 (claro) e 8,63:1 (escuro); linha `.order-atraso` 7,09 e 10,47:1; teal 5,25 e 7,35:1; número do chip de atraso 6,47 e 6,32:1; número do chip de retirada 5,02 e 10,47:1.
- 43425, que saiu para entrega e está atrasado: selo teal "Saiu para entrega" e linha "Atrasado · 4 dias · Atenção" logo depois, nas 3 visões e no celular; conta em Atrasados. As 2 retiradas atrasadas seguem a mesma regra.
- Ordem: retiradas primeiro, depois os atrasados, depois o atrasado que saiu para entrega, depois os demais.
- Frete com `frete.css`/`frete.js`: aba ativa igual às outras páginas, sem estouro, contraste das abas 7,17 e 16,56:1 (claro) / 8,33 e 15,83:1 (escuro). Nenhuma chave de alerta de prazo gravada (os 18 pedidos não têm prazo longo).
- Sem estouro em 1440, 1024, 768, 375 e 360, claro e escuro, nas 4 abas e nas 3 visões do Painel. A Tabela fica indisponível no celular, como previsto.
- Iframes da mesma origem agora ficam em branco (cabeçalhos de segurança); a varredura foi feita página por página.

## Achados
- **P1 — Atrasados diz "Em trânsito" para as retiradas.** `Arquivos/consulta_correios.py:212` (`_linha_de_atrasado`) não mapeia `aguardando_retirada`: 43530 e 43449 aparecem como "Em trânsito" na coluna Status, enquanto o Painel diz "Aguardando retirada". No celular, Status e Último Evento são `.col-secundaria` e somem: o cartão não diz que o pedido espera retirada. Correção: status "Aguardando retirada" com o selo âmbar da retirada, e manter o status visível no cartão do celular. Dono: backend (+ frontend para o celular).
- **P2 — O chip "Atrasados" fica vermelho com todos em Atenção.** O número e o ícone usam sempre `--color-danger` (DESIGN.md, Faixa de ação), mas os 7 cartões e a página Atrasados dizem "Atenção" em âmbar. O vermelho promete Crítico. Correção: o chip usa a cor do nível mais grave presente (vermelho com algum Crítico, laranja com Alto, âmbar só com Atenção). Dono: designer (DESIGN.md) e backend (classe no chip). Precisa do aval do usuário porque muda uma regra escrita.
- **P2 — A contagem da aba Atrasados não tem estilo.** `<span class="atrasados-count">7</span>` (`Arquivos/correios/navegacao.py:94`) não tem regra em `web/css`: aparece como texto solto, "Atrasados 7", em vez da bolha descrita no DESIGN.md. Correção: criar a regra em `web/css/components.css` (bolha de 12px/600, `--color-danger-bg`/`--color-danger`, ou a cor do nível mais grave, se o item anterior for aprovado). Dono: frontend.
- **P2 — A tabela de Atrasados corta o que mais importa.** Em 1440, "Último Evento" tem 115px e fica em duas linhas cortadas ("Objeto aguardand…"); Cliente quebra em 3 linhas; a linha tem 113px; Dias (153px) e Ações (156px) sobram. Correção: dar a maior coluna ao Último Evento (mín. 220px, sem corte em 2 linhas no desktop) e estreitar Dias e Ações ao conteúdo. Dono: frontend.
- **P2 — Tentativa de entrega sem sucesso parece trânsito normal.** 43475, 43589 e 43568 têm último evento "Tentativa de entrega não efetuada" ou "Objeto não entregue - carteiro não atendido", mas o selo é "Em trânsito", com a descrição "Objeto postado, a caminho do destinatário". Proposta: tratar esses eventos como aviso (linha roxa existente, filtro "Com aviso"). Dono: backend. Decisão do usuário.
- **P3 — Compacta muda o alinhamento do selo.** Nos cartões com selo e linha de atraso (retirada e saiu para entrega), o bloco quebra para a segunda linha, alinhado à esquerda; nos outros, fica à direita da primeira linha. A coluna de status salta. Correção: manter o bloco à direita (`margin-left: auto` na quebra) ou empilhar a linha de atraso sob o selo, como na Tabela. Dono: frontend.
- **P3 — DESIGN.md se contradiz sobre os filtros.** Em "Densidade", diz que a faixa de filtros nunca quebra linha; em "Filtros", diz que ela quebra a partir de 641px, e a implementação quebra. Correção: apagar a linha antiga. Dono: designer.

## Falsos positivos do detector
`cramped-padding` no `.table-wrapper` de Atrasados e Entregues (o espaço está nas células); borda do "Mais barato" no Frete (exceção documentada). O 1.75rem/1.25rem do Frete não aparece mais.

## Veredito
Os dados novos mostraram problemas reais fora do Painel: a página Atrasados é a mais fraca, com a retirada rotulada errado e as colunas mal distribuídas. O Painel tratou bem os atrasos reais (escala, linha de atraso, ordem). Corrigir o P1 e os P2 de frontend; levar ao usuário o chip pela cor do pior nível e a tentativa de entrega como aviso.
