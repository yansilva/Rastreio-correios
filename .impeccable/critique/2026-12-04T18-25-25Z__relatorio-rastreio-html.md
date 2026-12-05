---
target: painel relatorio_rastreio.html (25a critica)
total_score: 32
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:aaf896add19101fb0420795b59f4a3a1941cf2d1f1a3959d9972734efa7d9d86"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-04T18-25-25Z
slug: relatorio-rastreio-html
---
⚠️ DEGRADED: single-context (o papel de designer não delega a subagentes; A e B rodaram em sequência)

# 25ª crítica — painel (commit 239ef33, dados de 04/12 14:55)

Dados mudaram desde a 24ª (04/12 10:50) e são os mesmos que o QA validou: 15 pedidos.
- 6 atrasados, todos em Atenção (4 dias): 3 em trânsito, 1 em trânsito com aviso (43475) e 2 retiradas (43530, 43449). O 43425 saiu da lista.
- 2 saiu para entrega, um com aviso (43568: "não entregue" em 03/12, nova saída em 04/12).
- Casos novos ao vivo para a crítica: 6 entregues hoje, todos com "Tiny desatualizado" (Tiny ainda em "Enviado"); 1 não enviado (43620, sem grupo, porque o mínimo é 3); 2 avisos de "não entregue".
- Faixa: "6 Atrasados" (âmbar, `data-urgencia="baixa"`), "2 Aguardando retirada", "2 Com aviso". Alto e Crítico continuam sem caso ao vivo.

## Nota
| # | Heurística | Nota |
|---|---|---|
| 1 | Visibilidade do estado | 3 |
| 2 | Linguagem do mundo real | 4 |
| 3 | Controle e liberdade | 3 |
| 4 | Consistência | 3 |
| 5 | Prevenção de erro | 3 |
| 6 | Reconhecimento | 3 |
| 7 | Eficiência | 4 |
| 8 | Estética e minimalismo | 3 |
| 9 | Recuperação de erro | 3 |
| 10 | Ajuda | 3 |
| **Total** | | **32/40** |

## Correções da 24ª conferidas ao vivo
- Atrasados: retiradas com selo âmbar "Aguardando retirada"; Status visível no celular (cartão com Dias e Status lado a lado); Último Evento inteiro; tabela sem rolagem interna em 1440, 1024 e 768 (0px).
- Chip pelo nível: âmbar 7,09:1 (claro) e 10,47:1 (escuro).
- Aviso de "não entregue": linha roxa 5,92 e 5,91:1; chip "2 Com aviso" 6,98 e 6,61:1; 43475 continua com o selo de atraso, e o 43568 com "Saiu para entrega" e o aviso datado de 03/12.
- Bolha da aba: existe, 20px, raio cheio, 5,30:1 (claro) e 6,19:1 (escuro).
- Compacta: linha de atraso sob o selo, sem saltos no desktop.
- Contraste ao vivo: entregue 6,49 e 8,25:1; neutro 6,92 e 7,13:1; teal 5,25 e 7,35:1.
- Sem estouro em 1440, 1024, 768, 375 e 360, claro e escuro, 4 abas e 3 visões. Nenhum alerta de prazo gravado; localStorage restaurado (Compacta, escuro).

## Achados
- **P2 — A bolha da aba Atrasados continua vermelha.** O `<span class="atrasados-count">6</span>` não leva `data-urgencia` e é pintado com `--color-danger` (rgb 248,113,113 sobre vermelho a 15%), enquanto o chip "6 Atrasados" ao lado está âmbar. No celular (360px) os dois aparecem na mesma tela com cores diferentes. O DESIGN.md manda a mesma família do chip e âmbar quando não houver o atributo. Correção: `nav_html` recebe o nível e põe `data-urgencia` no span (a contagem gravada em `atrasados_contagem.json` passa a guardar o nível, para o Frete); no CSS, a bolha sem atributo usa a família âmbar. Dono: backend (`Arquivos/correios/navegacao.py` e a contagem) e frontend (`web/css`).
- **P3 — Atrasados repete o texto quando o aviso é o próprio último evento.** No 43475, a célula mostra "Tentativa de entrega não efetuada" duas vezes (`.evento-texto` e `.order-aviso-texto`), sem rótulo. Correção: quando o texto do aviso for igual ao do último evento, não repetir; mostrar só o selo curto roxo "Aviso", como na Tabela do Painel. Dono: backend (`_linha_de_atrasado`).
- **P3 — Compacta no celular separa o selo da linha de atraso.** Em 360px, o botão de copiar (44px) fica numa linha própria entre o selo "Aguardando retirada" e "Atrasado · 4 dias · Atenção". Correção: no celular, a linha de atraso vem logo depois do selo, e o botão de copiar vai para o fim. Dono: frontend.

## Decisão do usuário
- **"Tiny desatualizado" nos entregues.** Os 6 entregues de hoje têm o selo âmbar "Tiny desatualizado" e a linha "Situação no Tiny: Enviado". Âmbar é ação (Amber Means Action): só vale se o operador marca "Entregue" no Tiny. Se não marca, são 6 selos âmbar de ruído no fim da lista, como foi o "Não enviado" na 19ª. Pergunta: o operador atualiza o Tiny para "Entregue"? Se não, tirar o selo dos entregues e deixar só a linha neutra (ou nada).

## Falsos positivos do detector
`cramped-padding` no `.table-wrapper` de Atrasados e Entregues (o espaço está nas células); borda do "Mais barato" no Frete (exceção documentada).

## Veredito
As correções da 24ª funcionam ao vivo. Falta a bolha seguir o nível, que é a última incoerência de cor da escala de urgência. Corrigir o P2; os P3 podem ir juntos. Levar ao usuário a pergunta do "Tiny desatualizado" nos entregues.
