---
target: "relatorio_rastreio.html#critica-27"
total_score: 31
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 1
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:5b2030aa4c368c52c510807468fcaf0376ccb9757d6d48c0949181a36b49ab91"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-10T12-44-33Z
slug: relatorio-rastreio-html
---
# 27ª crítica — produto inteiro, ao vivo (10/12, base 468bab9)

⚠️ DEGRADED: single-context. Nota: 31/40 (25ª 32 · 26ª 29 · 27ª 31). Dados reais de 10/12 09:34: 17 em trânsito, nada atrasado, 1 com aviso, 25 entregues na semana. Nada chamou /atualizar nem as APIs; fetch trocado na aba para simular o Recarregar.

## Correções da 26ª, conferidas
- Tabela do Painel (1440): linhas de 61–63px, Ações numa linha (Copiar rastreio + Ver cartão), sem rolagem. OK.
- Ver cartão: cartão a 16px do topo, foco no título, anel `is-destacado` aplicado e removido em 1,6 s. OK.
- Cartões 360px: nenhuma sobreposição no `.order-meta` (17 cartões), sem rolagem lateral. OK.
- Entregues 1440: nenhuma célula estoura; 768: Cidade e Postado em ocultas, sem invasão. OK.
- Estado vazio: marcação e visual novos no Painel (#noResults) e no Atrasados (verde). Ver P1.
- Recarregar 429: toast âmbar "⏳ Aguarde 0:25…", role=status, item "Disponível em 0:13" contando, cliques bloqueados na espera. OK.
- Toast 360px: 336px de largura, Fechar 72×44. OK.
- Alerta de prazo: sem alerta hoje; código revisto (marca como visto só ao fechar, devolve o foco). Chave não gravada.
- 404: página "Página não encontrada" com "Voltar ao Painel". Ver P3.
- Atrasados 641–1023 com Status: regra no CSS conferida (sai Último Evento, Cliente fica, Aviso no Status); sem dados ao vivo.

## Achados
### P1
1. Botão/link da ação do estado vazio sem estilo fora do Frete. `.btn-limpar` só tem estilo de base em `web/css/frete.css:111–145`; no Painel e no Atrasados vale só o raio (`components.css:2669`). Resultado: "Limpar busca" é o botão nativo do navegador (fundo #f0f0f0, borda outset, Arial 13px) no tema escuro, e "Ver o painel" no Atrasados é link azul #0000EE sobre Superfície escura (≈2,2:1, reprova AA). Hoje é a primeira coisa que o operador vê no Atrasados. Correção: mover o estilo de base de `.btn-limpar` (fundo Superfície, borda `--color-border-strong`, Tinta, 13px/500, 0×14px, hover, foco) do frete.css para o main.css, junto do componente de vazio; `a.btn-limpar` com `display:inline-flex; align-items:center`. Dono: frontend.
### P3
2. 404 sempre claro (ignora o tema salvo) e link no azul padrão do navegador, sem o padrão de vazio. Correção: carregar main.css e o script de tema, usar `.empty-state` com ícone `i-search`, texto "O endereço não existe neste painel." e a ação `.btn-limpar`. Dono: backend (handler.py).
3. Tom do aviso de espera da Consulta: "⏳ Cooldown ativo! Próxima atualização permitida em 1m 35s" (jargão em inglês, exclamação) contra "⏳ Aguarde 0:25 para recarregar os dados salvos." Correção: "⏳ Aguarde 1:35 para consultar de novo." Dono: frontend (logs.js:247).
4. Entregues em 768px: o botão Copiar desce para baixo do código e a linha vai a 98px (desktop 77px). Correção: botão ao lado do código até 768px ou só ícone de copiar com aria-label entre 641–1023. Dono: frontend.
5. Nome de cliente com CNPJ/CPF na frente ("34.669.925 Erica Ribeiro Ferreira"), vindo do Tiny, aparece no Entregues e no Painel. Decisão do usuário (ver abaixo).
6. Sobra de código: `MENSAGENS_VAZIO` em dashboard.js:33–36 com três textos sem uso. Dono: frontend.

## Decisões do usuário
- Remover do nome exibido o número de documento que o Tiny põe antes do nome (só na tela; o dado guardado não muda). Recomendo: sim, por privacidade em tela e leitura.

## Não vi
- Atrasados com pedidos (hoje vazio): larguras de 641–1023 e o Aviso no Status só pelo CSS.
- Alerta de prazo ao vivo (nenhum pedido com prazo longo hoje).
- Tema claro só no 404 e no Frete; o resto no escuro.
- Demo não regerada nesta rodada.
