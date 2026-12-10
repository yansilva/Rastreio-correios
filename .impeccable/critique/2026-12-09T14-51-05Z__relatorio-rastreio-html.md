---
target: "relatorio_rastreio.html#tela1-cartoes"
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 1
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:ce42df6314688978d45b2d154b65402b6482fd236e949207750ce99a2308ec04"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-09T14-51-05Z
slug: relatorio-rastreio-html
---
# 26ª crítica ampliada — Tela 1: Painel, visão Cartões (09/12)

⚠️ DEGRADED: single-context. Sem nota (nota só no fim da última tela).

Dados de 09/12 11:17: 30 pedidos, 3 atrasados Críticos, 4 saíram, 2 entregues, 2 não enviados, nenhuma retirada.
Varredura: 1440, 1024, 768, 375, 360 × claro e escuro. Sem estouro horizontal em nenhum estado.

## Estados vistos
- Faixa com chips (Atrasados vermelho alta, Aguardando retirada zerado e aria-disabled, Com aviso).
- Busca sem resultado: "Nenhum pedido encontrado para “zzz”." + Limpar busca; contador "0 de 30 pedidos"; role=status.
- Filtro sem resultado: inalcançável, pílulas zeradas são aria-disabled (correto).
- Grupo aguardando postagem (simulado com 3): 50px no desktop, 58px no celular; abre e fecha, foco fica no botão, aria-expanded certo.
- Menu Opções: 360×370 no desktop, 320×253 em 360px, itens de 44px no celular; Ordenar, Recarregar, Expandir.
- Legenda "O que significam os status?" dentro do menu.
- Expandir históricos: abre 28 históricos e vira "Recolher históricos".
- Terminal ao vivo (simulado com addLog): fundo slate fixo, 13px mono, cores por tipo, não estoura.
- Consultar: "Consultando..." com aria-busy; espera "Disponível em 1:30" com aria-disabled, contraste 7,58:1; no celular vira só "0:19" com aria-label completo.
- Toasts: sucesso role=status 10,25:1; erro role=alert 6,45:1; ficam dentro da tela em todas as larguras.

## Achados
- P1 (já da 26ª) — 360px: selo "Atrasado · 9 dias · Crítico" sobrepõe "Último evento" em 14px no 43525. Frontend, components.css (.order-meta).
- P2 — Botão "Fechar" do toast de erro tem 27px de altura em todas as larguras (mínimo 44px no celular). Frontend, components.css (.toast button): min-height 44px no ≤768px, ou área de toque ampliada.
- P3 — Busca sem resultado: ícone num quadrado verde (success-bg + verde), que no painel significa "entregue". Frontend: ícone neutro (Superfície 2 + Tinta Discreta), como os cartões zerados.
- P3 — Busca sem resultado: "Limpar busca" ocupa a largura toda (958px) com texto centralizado, longe da frase alinhada à esquerda. Frontend: justify-self:start ou width:auto.
- (fora do escopo desta tela, já relatado) P2 alerta de prazo marcado como visto ao aparecer.

## Falsos positivos / ok
- Menu Opções some quando a busca tem foco no celular: intencional (dá largura à busca).
- Terminal com fundo escuro também no tema claro: é o padrão de terminal.

## Não vi
- Faixa calma (há atrasados hoje; depende de regerar com dados sem atraso) — verei na demo ou na tela 7.
- Retirada ao vivo (testada na 26ª com HTML injetado).
- Consulta real (proibido): só simulação por addLog/ajustarBotaoConsulta/iniciarEsperaConsulta.
