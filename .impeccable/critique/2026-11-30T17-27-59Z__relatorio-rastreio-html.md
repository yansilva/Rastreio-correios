---
target: painel relatorio_rastreio.html (20a critica)
total_score: 32
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:4c8f27ecf4e2954f1fa199e1d2b9f083c6f0a8e65b6abdf7ea2de45598b4672c"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-11-30T17-27-59Z
slug: relatorio-rastreio-html
---
⚠️ DEGRADED: single-context (o papel de designer não delega a subagentes; A e B rodaram em sequência)

# 20ª crítica — relatorio_rastreio.html (commit d8e6bd6, dados de 30/11 14:04)

Dados: 18 pedidos, 17 "Não enviado" (7 com o Tiny dizendo "Enviado") e 1 retirada atrasada com aviso (43312, 7 dias, Crítico).

## Nota
| # | Heurística | Nota | Ponto-chave |
|---|---|---|---|
| 1 | Visibilidade do estado | 3 | Atraso visível na retirada em todas as visões |
| 2 | Linguagem do mundo real | 4 | — |
| 3 | Controle e liberdade | 3 | — |
| 4 | Consistência | 4 | Âmbar só no que pede ação; mesmo selo e mesmos dias no Painel e em Atrasados (7 dias) |
| 5 | Prevenção de erro | 3 | — |
| 6 | Reconhecimento | 3 | — |
| 7 | Eficiência | 3 | — |
| 8 | Estética e minimalismo | 3 | 17 selos cinza calmos; a única retirada se destaca |
| 9 | Recuperação de erro | 3 | — |
| 10 | Ajuda | 3 | — |
| **Total** | | **32/40** | Bom |

## Correções da 19ª conferidas
- `badge-neutral` nos 17 "Não enviado": 6,92:1 claro, 7,13:1 escuro.
- Linha do Tiny: só nos 7 em que o Tiny diz "Enviado" (divergência real); some nos 10 "Pronto para envio".
- Atraso em dias de calendário: 7 dias no Painel e em Atrasados.
- Compacta no celular: retirada, depois a linha de atraso, depois "Aviso", cada um na sua linha.
- `.num-alto` em `--color-high-text`; "há 6 dias" sem quebra (0 casos); nenhum "- BR" solto.

## Achados
- P0, P1, P2: nenhum.
- **[P3, opcional] Compacta no celular:** o "Copiar rastreio" de 44px ocupa linha própria e o cartão compacto fica com ~120px (269px no 43312). Correção possível: botão só com ícone (44×44, com `aria-label`) na mesma linha do selo. Dono: frontend. Não é defeito; só vale se o usuário usar a Compacta no celular.

## Falsos positivos do detector
"RIO DE JANEIRO/RJ" repetido no histórico; padding de `.table-wrapper` (Entregues e Atrasados); 1.75rem/1.25rem do frete (computado 24/20/16px); borda do "Mais barato" (exceção documentada).

## Medidas
Sem estouro em 1440/1024/768/375/360, claro e escuro, nas 4 abas. Filtros sem rolagem de 768 a 1440 (2 linhas). Primeiro cartão 558/600/694/381/381. Linha de atraso 6,47:1 claro, 6,32:1 escuro.

## Veredito
Painel estável. Nada que valha corrigir agora.
