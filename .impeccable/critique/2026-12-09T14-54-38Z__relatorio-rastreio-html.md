---
target: "relatorio_rastreio.html#tela2-compacta"
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:ce42df6314688978d45b2d154b65402b6482fd236e949207750ce99a2308ec04"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-09T14-54-38Z
slug: relatorio-rastreio-html
---
# 26ª crítica ampliada — Tela 2: Painel, visão Compacta (09/12)

⚠️ DEGRADED: single-context. Sem nota (nota só no fim).

Dados reais de 09/12 11:17 + simulações no DOM: retirada com a marcação real de retirada_html() (endereço longo de propósito), grupo aguardando postagem com 3, e clones com Atenção, Alto, Devolvido e Sem postagem.
Varredura: 1440, 1024, 768, 375, 360 × claro e escuro.

## Medido
- Sem estouro horizontal; nenhuma sobreposição dentro do cabeçalho do cartão em nenhuma largura (o P1 dos Cartões em 360px não acontece na Compacta: o selo vai para linha própria).
- Altura do cartão: 120–184px no desktop, 120–210 em 768, 170–395 no celular.
- Copiar rastreio: 44px em todas as larguras (ícone com aria-label no celular).
- Retirada: 56px no desktop, botão "Copiar endereço" 32px; no celular 147–168px, botão 44px, dentro do cartão.
- Selos (Em trânsito, Saiu para entrega, Atenção, Alto, Crítico, Aviso, Aguardando retirada, Sem postagem, Não enviado, Entregue + Tiny desatualizado, Devolvido): todos ≥ 4,5:1 nos dois temas.
- Grupo: 50px no desktop, 58px no celular.

## Achados
- P2 — CEP quebra no hífen em 360px: "CEP 12245-" numa linha, "000" na outra (code com white-space normal). Frontend, components.css: `.order-retirada-cep { white-space: nowrap }`. Designer acrescenta a regra no DESIGN.md (seção Endereço de retirada).
- P3 — Selo "Aviso" desce para uma segunda linha debaixo do selo de atraso mesmo em 1440 (a grade do .order-meta tem coluna fixa de 165px por selo), o cartão passa de 120 para 148px e a Compacta perde densidade. Frontend: pôr os selos numa célula flex com wrap e gap de 6px, quebrando só quando faltar largura.
- Observação (não é defeito): "Aviso" e "Devolvido" têm o mesmo selo roxo; o texto distingue e os dois não aparecem juntos (decisão documentada no DESIGN.md).

## Não vi
- Retirada ao vivo (nenhuma hoje; marcação real injetada).
- Atenção, Alto, Devolvido e Sem postagem ao vivo (clones com as classes do DESIGN.md).
- Faixa, filtros e busca: são os mesmos componentes da tela 1, sem diferença na Compacta.
