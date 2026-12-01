---
target: painel relatorio_rastreio.html (22a critica)
total_score: 32
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:6eea095023c3e9916b9a0729426634c7651dee51b6b0b2c595fa3d5df80b22bb"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-01T12-15-19Z
slug: relatorio-rastreio-html
---
⚠️ DEGRADED: single-context (o papel de designer não delega a subagentes; A e B rodaram em sequência)

# 22ª crítica — relatorio_rastreio.html (commit 871fb46, dados de 01/12 09:12)

Dados mudaram desde 30/11: 29 pedidos, 28 "Em trânsito" (todos em transferência) e 1 "Saiu para entrega" (43476); nenhum não enviado, nada atrasado, nenhuma retirada, nenhum aviso. A faixa é a linha calma. O grupo "aguardando postagem" não aparece com esses dados: foi testado simulando `data-grupo` em 6 cartões no DOM (removido depois).

## Nota
| # | Heurística | Nota |
|---|---|---|
| 1 | Visibilidade do estado | 3 |
| 2 | Linguagem do mundo real | 4 |
| 3 | Controle e liberdade | 3 |
| 4 | Consistência | 4 |
| 5 | Prevenção de erro | 3 |
| 6 | Reconhecimento | 3 |
| 7 | Eficiência | 3 |
| 8 | Estética e minimalismo | 3 |
| 9 | Recuperação de erro | 3 |
| 10 | Ajuda | 3 |
| **Total** | | **32/40** |

## Conferido
- Grupo (simulado): fechado 48px no desktop e 56px no celular; em 360px uma linha, "6 aguardando postagem" + "Mostrar", título longo e descrição em sr-only; abrir/fechar com aria-expanded, foco fica no botão, estado gravado em `painel.grupoPostagem`; busca pelo número de um pedido do grupo mostra o cartão e esconde o cabeçalho; limpar a busca devolve o grupo fechado; Tabela com 29 linhas e sem grupo. Contraste claro 17,75/7,69/6,27:1, escuro 14,62/7,70/8,14:1 (título/descrição/"Mostrar").
- Linha do Tiny: 0 cartões.
- Compacta do celular: ícone de copiar de 44×44 no fim da linha (x 289 de 336).
- "Saiu para entrega" ao vivo pela primeira vez: selo teal 5,25:1 claro; na Tabela.
- Atrasados vazio: "Nada atrasado. Todos os pedidos estão dentro do prazo de 3 dias."
- Sem estouro em 1440/1024/768/375/360, claro e escuro, 4 abas, 3 visões; filtros sem rolagem de 768 a 1440.

## Achados
- P0, P1, P2, P3: nenhum que valha corrigir.
- Observação (não é defeito): com o grupo aberto, nada marca o fim dele; como ele fica no fim da lista, antes dos encerrados, não confunde.

## Falsos positivos do detector
Padding de `.table-wrapper` (Entregues); 1.75rem/1.25rem do frete (computado 24/20/16px); borda do "Mais barato" (exceção documentada).

## Veredito
Painel estável. Nada a corrigir. Outra rodada só vale com dados novos que ainda não vimos ao vivo (grupo com não enviados reais, atraso Alto/Atenção, devolvido) ou depois de uma funcionalidade nova.
