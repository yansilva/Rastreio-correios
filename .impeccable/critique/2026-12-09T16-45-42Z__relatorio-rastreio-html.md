---
target: "relatorio_rastreio.html#tela7-vazios-erros"
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:9bf653843b76b95ec7da95fdadffb5c062cf2b738e439ef510c6cca781efd4d6"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-09T16-45-42Z
slug: relatorio-rastreio-html
---
# 26ª crítica ampliada — Tela 7: estados vazios e de erro (09/12)

⚠️ DEGRADED: single-context. Sem nota (nota só no fim).

Tudo simulado no navegador: fetch e EventSource trocados por versões falsas só na aba (nenhuma requisição a /atualizar, /regerar ou às APIs); vazios por injeção da marcação real do backend. 1440 e 360px, claro e escuro.

## O que cada mensagem diz (aconteceu? / o que fazer?)
| Situação | Mensagem | Diz o que houve | Diz o que fazer |
|---|---|---|---|
| Consultar em cooldown (429) | "⏳ Cooldown ativo! Próxima atualização permitida em 1m 35s" (status) + botão "Disponível em 1:35" | sim | sim (esperar, com contagem) |
| Consulta falhou (SSE ❌) | "❌ A consulta falhou. O motivo está no terminal acima." + terminal com a linha do erro | sim | parcial (não diz tentar de novo) |
| Conexão de logs caiu | "❌ Conexão de logs interrompida. Tente atualizar novamente." | sim | sim |
| /atualizar 500 | "❌ Erro na resposta do servidor." | vago | não |
| Servidor fora do ar | "❌ Servidor offline ou inacessível." | sim | não |
| Recarregar em espera (429 do /regerar) | "❌ Aguarde 25 s para regerar de novo." (alert, vermelho) | sim | sim, mas com cor de erro |
| Sem dados em cache | "❌ não há dados em cache; clique em Consultar Tiny e Correios primeiro" | sim | sim (minúscula no início) |
| Regerar falhou | "❌ Não foi possível regerar a página; o motivo está no terminal." | sim | não: não há terminal aberto |
| Busca sem resultado (Cartões, Compacta, Tabela) | "Nenhum pedido encontrado para “zzz”." + Limpar busca | sim | sim |
| Painel sem pedidos | "Nenhum pedido em acompanhamento" + explicação | sim | não precisa |
| Atrasados vazio | "Nada atrasado" + "Ver o painel" | sim | sim |
| Entregues vazio | "Nenhuma entrega nesta semana" (errado na semana anterior) | parcial | — |
| Frete vazio | "Nenhum pedido em aberto" + explicação | sim | não precisa |
| Rota desconhecida | JSON cru {"sucesso": false, "erro": "Arquivo não encontrado"} | sim | não |

## Achados
- P2 — "Regerar falhou" manda olhar "o terminal", mas o Recarregar não abre o terminal da página (só a Consulta abre); o operador não tem onde ver o motivo. Backend (service.py:15 MENSAGEM_REGERAR_GENERICA) + frontend (logs.js regerarPagina): ou abrir o terminal e ligar o /logs durante o regerar, ou trocar o texto para "Não foi possível recarregar os dados salvos. Tente de novo; se continuar, clique em Consultar Tiny e Correios."
- P2 — 429 do Recarregar sai como erro vermelho (❌, role=alert) e o botão volta ativo na hora, sem contagem; o da Consulta sai âmbar (⏳, status) com contagem no botão. Frontend (logs.js regerarPagina): tratar 429 como espera: toast âmbar e botão desativado com "Disponível em 0:25".
- P3 — Toast no celular tem 180px de largura (metade da tela) e 114px de altura; textos longos quebram em 4 linhas e cobrem o título. Frontend: largura calc(100% - 24px) até 640px.
- P3 — "Fechar" do toast com 27px (já anotado na tela 1).
- P3 — /atualizar 500 ou servidor fora do ar: o terminal fica aberto só com ">> Conectando ao servidor para sincronização...", parecendo que ainda conecta. Frontend (logs.js): escrever a linha do erro no terminal ou fechá-lo.
- P3 — Textos: "não há dados em cache" começa minúsculo (backend service.py:200: "Não há dados salvos. Clique em Consultar Tiny e Correios primeiro."); "Servidor offline ou inacessível." sem próximo passo ("Confira se o painel está rodando e tente de novo."); "Erro na resposta do servidor." vago; "terminal acima": o terminal fica abaixo do toast ("no terminal da página").
- P3 — Rota desconhecida devolve JSON cru. Backend (handler.py:247): para pedidos de página (.html ou Accept text/html), uma página simples "Página não encontrada" com link para o Painel.

## Vazios lado a lado (proposta de padrão)
| Página | Alinhamento | Ícone | Título | Ação |
|---|---|---|---|---|
| Painel sem pedidos | esquerda | check, verde | 14px/600, Tinta Discreta | — |
| Painel busca vazia | esquerda | lupa, fundo verde | (sem título) | Limpar busca, esticado |
| Atrasados | esquerda | check, verde | 14px/600, Tinta Discreta | Ver o painel, esticado |
| Entregues | esquerda | check, verde | 14px/600, Tinta Discreta | — |
| Frete sem pedidos | centro | inbox, neutro | 20px/700, Tinta | — |
| Frete busca vazia | centro | — | texto | Limpar filtro, botão com borda |
Proposta: padrão do Frete para todos (centro, ícone neutro em Tinta Discreta, título 20px/700 em Tinta, texto 14px Tinta Discreta, ação como botão secundário na largura do texto). Verde só quando a notícia é boa ("Nada atrasado"). Precisa do aval do usuário porque muda o visual de 4 páginas.

## Não vi
- Painel sem nenhum arquivo gerado (primeira execução): não removi arquivos; pela leitura do código, o GET da página daria o mesmo JSON cru do 404.
- O fim feliz da consulta (✅ PROCESSO FINALIZADO) recarrega a página; não simulei para não navegar.
