---
target: "opcoes_frete.html#tela6"
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 0
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\opcoes_frete.html"
target_fingerprint: "sha256:99a53acb3f1c530c022003d5fda0b3d8a68461d6381090747b8103478a1625bb"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\opcoes_frete.html"
timestamp: 2026-12-09T16-37-02Z
slug: opcoes-frete-html
---
# 26ª crítica ampliada — Tela 6: Opções de Frete (opcoes_frete.html, 09/12)

⚠️ DEGRADED: single-context. Sem nota (nota só no fim).

Dados de 09/12 13:04: 12 pedidos, menor frete R$ 11,94 (5 pedidos), 1 com prazo acima de 3 dias (#43774, SEDEX 6 dias úteis por condição especial do CEP). Nenhuma API chamada.
Larguras 1440, 1024, 768, 375, 360 × claro e escuro. Simulado: página sem pedidos com a marcação de report.py.

## Medido
- Não há tabela: cada pedido é um cartão (número, valor, cliente, destino com CEP mono) com os serviços em linhas (nome, R$, prazo, selos "Mais barato"/"Mais rápido") e a frase de indisponíveis. Valores em R$ com vírgula, prazo "1 dia útil"/"6 dias úteis"/"Prazo indisponível".
- Sem estouro em nenhuma largura; nada sai do cartão; contraste de todos os textos ≥ 4,5:1 nos dois temas.
- Modal de prazos: role=dialog, aria-modal, título e texto ligados; foco abre em "Fechar", Tab fica preso no modal, Esc fecha; botões 44px; texto 9,43:1, primário 5,17:1.
- Bolha de Atrasados na aba: alta, vermelha; aria-current=page na aba Frete.
- Busca sem resultado: "Nenhum pedido encontrado para esta busca." + "Limpar filtro", role=status; contador "0".
- Página sem pedidos (simulada): ícone neutro (inbox), título 20px/700 em Tinta, texto centralizado. É o melhor estado vazio do produto.
- Celular: cartões empilham os serviços; campos 44px.

## Achados
- P3 — Modal diz "Os pedidos 43774 possuem prazos…" com um pedido só. Backend (alert_frete.js gerado em Arquivos/frete): singular "O pedido 43774 tem prazo de entrega acima de 3 dias úteis" quando houver 1.
- P3 — Celular: o link "Menor frete · Pedidos …" do resumo tem 16px de altura (alvo abaixo de 24px). Frontend: padding vertical para chegar a 44px ou o cartão inteiro como alvo.
- P3 — Busca sem resultado: o resumo continua com "Menor frete do lote" sublinhado e focável (tabindex 0, sem href) apontando para nada. Frontend (frete.js): tirar do Tab e o sublinhado quando não há pedido mostrado.
- P3 — "Limpar filtro" devolve o foco ao campo "Sem mínimo", não à busca. Frontend: focar a busca.
- P3 — Esc no modal devolve o foco ao body. Frontend: focar o título da página ou o primeiro pedido com prazo longo.

## Comparação com Atrasados e Entregues
- Larguras: não se aplica (cartões, não tabela) e não há estouro; é a tela mais estável.
- Estados vazios: Frete (centralizado, ícone neutro, título forte) ≠ Atrasados/Entregues (à esquerda, check verde, título apagado) ≠ Painel (à esquerda, lupa em verde). Proposta para o fim: padronizar no modelo do Frete.

## Não vi
- Erro de API de frete: não existe estado de erro de página; o erro aparece por serviço ("Nenhum serviço disponível para este destino.", "Prazos indisponíveis nesta consulta"), e não simulei.
- Filtros de valor com números (só a busca).
- O modal foi visto na abertura real; a chave alerta_prazo_v2_43774 foi gravada pelo script ao mostrar e APAGADA no fim.
