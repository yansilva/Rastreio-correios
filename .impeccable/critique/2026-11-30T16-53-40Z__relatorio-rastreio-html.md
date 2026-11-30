---
target: painel relatorio_rastreio.html (19a critica)
total_score: 30
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:731a67296ac7a369336b78cc86642504fbb4db428aa937730a0c8715a0c31a4d"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-11-30T16-53-40Z
slug: relatorio-rastreio-html
---
⚠️ DEGRADED: single-context (o papel de designer não delega a subagentes; A e B rodaram em sequência)

# 19ª crítica — relatorio_rastreio.html (commit ad0c783, dados de 30/11 13:20)

Dados novos: 18 pedidos, 17 "Não enviado" (etiqueta emitida hoje, Tiny "Pronto para envio") e 1 retirada atrasada com aviso (43312, 6 dias, Alto).

## Nota
| # | Heurística | Nota | Ponto-chave |
|---|---|---|---|
| 1 | Visibilidade do estado | 3 | Retirada atrasada agora mostra "Atrasado · 6 dias · Alto" (P1 da 18ª fechado) |
| 2 | Linguagem do mundo real | 4 | — |
| 3 | Controle e liberdade | 3 | — |
| 4 | Consistência | 3 | "Não enviado" e "Aguardando retirada" usam o mesmo selo âmbar |
| 5 | Prevenção de erro | 3 | — |
| 6 | Reconhecimento | 3 | — |
| 7 | Eficiência | 3 | — |
| 8 | Estética e minimalismo | 2 | 17 cartões de 221px com selo âmbar e "Situação no Tiny: Pronto para envio" repetidos |
| 9 | Recuperação de erro | 3 | — |
| 10 | Ajuda | 3 | — |
| **Total** | | **30/40** | Bom |

## Correções da 18ª conferidas
- Linha de atraso na retirada: 43312, 7,31:1 claro e 7,72:1 escuro; no celular em linha própria; na Compacta e na Tabela.
- Filtros: 2 linhas sem rolagem em 1440 (1040/1040), 1024 (969/969) e 768 (713/713); rolagem no celular (44px).
- "Postado" sem caixa-alta (0 selos em caixa-alta).
- Contador "Atrasados 1" nas quatro páginas.

## Achados
- **[P2] "Não enviado" em âmbar.** `cards.py`, `ROTULO_SELO["nao_enviado"] = ("Não enviado", "badge-yellow")`. Mesmo selo (6,37:1, mesma cor) de "Aguardando retirada" e de "Atenção". Com 17 pedidos, o âmbar vira papel de parede e a única retirada real some na lista. Correção: selo neutro (`badge-neutral`: fundo Superfície 2, texto Tinta Discreta, borda `--color-border`); âmbar só para "sem postagem", que pede ação. Dono: designer (DESIGN.md), backend (classe) e frontend (CSS).
- **[P2] "Situação no Tiny: Pronto para envio" nos 17 não enviados.** `cards.py`, `situacao_tiny_concorda`: para `nao_enviado` só aceita "enviado", então o estado coerente aparece como divergência. Correção: em `nao_enviado`, a linha só aparece se o Tiny disser "enviado" ou "entregue" (o resto é coerente). Dono: backend.
- **[P3] Compacta e Tabela: selo "Aviso" antes da linha de atraso.** `dashboard.js:153` (`sincronizarSelosAviso`) insere o aviso logo depois do selo. A ordem fica status, aviso, atraso; o atraso é mais urgente. Correção: inserir depois de `.order-atraso` quando existir. Dono: frontend.
- **[P3] Número "Alto" da aba Atrasados em `--color-high` (#c2410c)**, fora do DESIGN.md (detector). `components.css:940` `.num-alto`. Correção: `--color-high-text`, como o selo. Dono: frontend.
- **[P3] "Último evento há 6 dias" quebra com "dias" sozinho em 360px** (`.order-age`). Correção: `white-space: nowrap` ou espaço não separável antes de "dias". Dono: frontend.
- **[P3] Local "BR" em negrito** em "Etiqueta emitida - BR" (17×): o evento não tem cidade. Correção: omitir o local quando for só o país. Dono: backend.
- **[P3] Resumo soma 17 e o painel diz 18 pedidos.** A retirada não entra em nenhum dos quatro cartões; o DESIGN.md diz que eles somam o total. Correção: ajustar o texto do DESIGN.md (a retirada fica na faixa). Dono: designer.
- **A conferir:** 43312 postado em 23/11 mostra "6 dias" em 30/11 (7 dias corridos). Dono: backend.

## Falsos positivos do detector
"RIO DE JANEIRO/RJ" repetido no histórico; padding de `.table-wrapper` (Entregues e Atrasados); tamanhos 1.75rem/1.25rem do frete (computado 24/20/16px); borda do "Mais barato" (exceção documentada).

## Medidas
Sem estouro em 1440/1024/768/375/360, claro e escuro, nas 4 abas. Primeiro cartão 558/600/694/381/381.

## Perguntas
- "Não enviado" passa a ter selo neutro (cinza), deixando o âmbar só para o que pede ação?
