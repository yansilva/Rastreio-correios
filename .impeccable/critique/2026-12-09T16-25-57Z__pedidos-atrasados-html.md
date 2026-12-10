---
target: "pedidos_atrasados.html#tela4"
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\pedidos_atrasados.html"
target_fingerprint: "sha256:2d452cfda581aa00c80a152d6382bad4f6b6bc0835cda62ed0faec5a5a643e47"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\pedidos_atrasados.html"
timestamp: 2026-12-09T16-25-57Z
slug: pedidos-atrasados-html
---
# 26ª crítica ampliada — Tela 4: Atrasados (pedidos_atrasados.html, 09/12)

⚠️ DEGRADED: single-context. Sem nota (nota só no fim).

Dados novos: 09/12 13:03, 3 atrasados Críticos (43525 saiu para entrega, 43475 e 43568 com aviso). Simulados no DOM: linha Atenção (4 dias) com "Aguardando retirada", forma curta e "Copiar endereço"; linha Alto (6 dias); página vazia com a marcação de consulta_correios.py.
Larguras 1440, 1024, 768, 375, 360 × claro e escuro.

## Medido
- Bolha da aba pelo nível: baixa âmbar, media laranja, alta vermelha, sem atributo âmbar, nos dois temas.
- Selos de dias Atenção, Alto e Crítico ≥ 4,5:1 nos dois temas. Forma curta da retirada certa.
- Ações empilhadas: é o pretendido aqui (DESIGN.md:397). Os dois botões com a mesma largura: 115×44 no desktop, 140×44 no celular.
- Sem rolagem lateral em nenhuma largura. Celular: cartão com rótulos (data-label), Pedido|Dias, Cliente, Rastreio|Status, Ações; nada sai do cartão nem se sobrepõe.
- Teclado: "Pular para os pedidos" primeiro; aba com anel de 2px e aria-current=page.

## Achados
- P2 — No celular o selo "Aviso" some: ele fica dentro da célula "Último Evento", que é .col-secundaria e fica oculta ≤640px (43475 e 43568 hoje). Designer especifica e frontend/backend aplicam: repetir o "Aviso" na célula Status no celular (ou levar o selo para a célula Status em todas as larguras).
- P2 — Larguras das colunas mal distribuídas.
  - 1440: Status fica com 114px e os selos "Saiu para entrega" e "Aguardando retirada" quebram em 2 linhas (o DESIGN pede Status do tamanho do conteúdo, nowrap).
  - 1024 e 768: Status ganha 174–222px quase vazios enquanto o código de rastreio quebra no meio ("AE22839 / 52908R"), o selo de dias quebra ("9 dias · / Crítico"), "Copiar rastreio" quebra (73×53) e em 1024 a célula Local corta o texto.
  Frontend, components.css (regras de :3119 e de 641–1099px): nowrap no selo do Status e no código de rastreio; teto de largura no Status (a forma curta da retirada quebra dentro dele).
- P3 — 768px: resumo em 3 + 1 (o "Atenção" sozinho na 2ª linha). Frontend: 4 colunas até 640px ou 2×2.
- P3 — Página vazia: o título "Nada atrasado" está em Tinta Discreta, 14px, igual ao parágrafo, sem hierarquia; "Ver o painel" se estica por 956px. Frontend: título em Tinta e 16px; link na largura do texto (mesmo ajuste do "Limpar busca" da tela 1).

## Falsos positivos
- Ações empilhadas: pretendido nesta página.

## Não vi
- Atenção, Alto e retirada ao vivo (simulados).
- Página vazia real (marcação injetada; o resumo some no servidor, não na simulação).
- Copiar: não cliquei para não sobrescrever a área de transferência; handler genérico já testado.
