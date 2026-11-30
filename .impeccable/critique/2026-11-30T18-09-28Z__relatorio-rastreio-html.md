---
target: painel relatorio_rastreio.html (21a critica)
total_score: 31
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:a9c5e3cb88c0e937a9842cfc80c94e34cd11e0d3d498f3697f3278841b01b015"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-11-30T18-09-28Z
slug: relatorio-rastreio-html
---
⚠️ DEGRADED: single-context (o papel de designer não delega a subagentes; A e B rodaram em sequência)

# 21ª crítica — relatorio_rastreio.html (commit 720aef1, dados de 30/11 14:49)

Dados: 29 pedidos; 28 "Não enviado", todos com etiqueta emitida hoje e o Tiny em "Enviado"; 1 retirada atrasada com aviso (43312, 7 dias, Crítico).

## Nota
| # | Heurística | Nota | Ponto-chave |
|---|---|---|---|
| 1 | Visibilidade do estado | 3 | — |
| 2 | Linguagem do mundo real | 4 | — |
| 3 | Controle e liberdade | 3 | — |
| 4 | Consistência | 4 | — |
| 5 | Prevenção de erro | 3 | — |
| 6 | Reconhecimento | 3 | — |
| 7 | Eficiência | 3 | — |
| 8 | Estética e minimalismo | 2 | "Situação no Tiny: Enviado" em 28 de 28 cartões; lista de 8164px de cartões iguais |
| 9 | Recuperação de erro | 3 | — |
| 10 | Ajuda | 3 | — |
| **Total** | | **31/40** | Bom |

## Ajuste da 20ª conferido
Compacta no celular: "Copiar rastreio" só com ícone, 44×44px, `aria-label="Copiar rastreio <código>"`, na linha do selo; sem sobreposição; sem estouro em 375 e 360. Cartões e Tabela mantêm o texto (120×44).

## Achados
- **[P2] Linha "Situação no Tiny: Enviado" nos 28 não enviados.** `cards.py`, regra da 19ª (em `nao_enviado`, a linha aparece quando o Tiny diz "enviado"). Com os dados de hoje, todos os 28 têm etiqueta emitida hoje e o Tiny em "Enviado": é o fluxo normal (marca-se Enviado no Tiny ao emitir a etiqueta; a postagem vem depois), não divergência. A divergência que importa, etiqueta parada há mais de 2 dias, já tem o selo âmbar "sem postagem". Erro da especificação do designer na 19ª (com 7 casos, li como divergência). Correção: em `nao_enviado`, não mostrar a linha; quem avisa é o "sem postagem". Dono: backend (`cards.py`) e designer (DESIGN.md).
- **[P3] Compacta no celular: o ícone de copiar fica entre o selo e "Último evento hoje".** A ordem visual vira status, ação, metadado. Correção: ícone no fim da linha, depois de "Último evento". Dono: frontend.

## Falsos positivos do detector
"RIO DE JANEIRO/RJ" repetido no histórico; padding de `.table-wrapper` (Entregues e Atrasados); 1.75rem/1.25rem do frete (computado 24/20/16px); borda do "Mais barato" (exceção documentada).

## Medidas
Sem estouro em 1440/1024/768/375/360, claro e escuro, 4 abas, Cartões, Compacta e Tabela. Filtros sem rolagem de 768 a 1440. Primeiro cartão 558/694/381/381. Selos: neutro 6,92/7,13:1; retirada 6,37/8,63:1; atraso 6,47/6,32:1.

## Valor de outra rodada
Baixo. As últimas críticas acham o que os dados novos mostram, não defeitos de interface. O próximo ganho vem de funcionalidade: agrupar os não enviados de hoje num bloco recolhido ("28 pedidos com etiqueta emitida hoje, aguardando postagem") e deixar a lista para o que muda.
