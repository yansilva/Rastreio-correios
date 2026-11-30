# Brief: agrupar os pedidos aguardando postagem

Aprovado pelo usuário na 21ª crítica (2026-11-30). Especificação no DESIGN.md, seção "Grupo aguardando postagem". Este brief diz quem faz o quê e como aceitar.

**Problema:** com 28 pedidos "Não enviado" (etiqueta emitida, ainda sem postagem), a lista tem 28 cartões iguais de 221px (8164px de página) abaixo da única retirada que pede ação. Esses pedidos estão no fluxo normal e não pedem nada hoje.

**Solução:** na visão padrão, eles viram um cabeçalho recolhido, "**28** pedidos aguardando postagem", que abre a lista quando o operador quer.

## Decisões (as marcadas com ✔ foram aprovadas pelo usuário em 2026-11-30)

| Tema | Decisão |
|---|---|
| Quem entra ✔ | Todo `nao_enviado` que **não** é "Sem postagem", **não** tem aviso dos Correios e **não** tem selo "Tiny desatualizado". Não depende da data da etiqueta. |
| Mínimo | O grupo só existe com **3 ou mais** pedidos. Com 1 ou 2, os cartões aparecem normais. |
| Elemento | Botão nativo com `aria-expanded` (padrão de divulgação), **não** `details`. Motivo: os cartões precisam continuar irmãos dentro de `.orders-list`; a ordenação (`ordenarPedidos` faz `appendChild`), os filtros, a Tabela e o estado vazio trabalham sobre `.orders-list > .order-card`. Um `details` em volta deles quebraria a ordenação e a Tabela. |
| Posição | Onde estaria o primeiro cartão do grupo na ordem de urgência: depois de em trânsito e antes dos encerrados (entregue e devolvido). O servidor já manda esses pedidos juntos (prioridade 4). |
| Estado inicial ✔ | Fechado na primeira vez; depois, o último estado é lembrado no `localStorage` (`painel.grupoPostagem`), como a ordem e os históricos. |
| Quando o grupo existe | Só na **visão padrão**: sem filtro de status, sem busca, ordem "Urgência", visão Cartões ou Compacta. Fora disso, o cabeçalho some e os cartões aparecem normais. |
| Tabela ✔ | Sem grupo: a Tabela mostra todas as linhas, porque é a visão de varrer e ordenar. |
| Ícone | `i-inbox` (o mesmo de "Não enviados" no resumo e na pílula) e um **ícone novo `i-chevron-down`** para o estado. |

## Texto

- **Fechado:** ícone inbox · "**28** pedidos aguardando postagem" · "Etiqueta emitida, ainda sem postagem nos Correios" · "Mostrar" + seta para baixo.
- **Aberto:** igual, com "Ocultar" e a seta para cima (girada 180°).
- **Singular:** não se aplica, porque o mínimo é 3.
- O nome acessível do botão é o texto inteiro, por exemplo "28 pedidos aguardando postagem. Etiqueta emitida, ainda sem postagem nos Correios. Mostrar". O estado vem do `aria-expanded`.
- "Aguardando postagem" é o termo do próprio evento dos Correios ("Aguardando postagem pelo remetente").

## Visual (Mesa Limpa)

- **Cabeçalho `.order-group`:** largura da lista, fundo Superfície, borda 1px `--color-border`, raio 10px (`--radius-lg`), como o cartão. Margem igual à que separa os cartões.
- **Botão `.order-group-toggle`:** ocupa o cabeçalho inteiro; `min-height: 48px` no desktop e 56px no celular; 12×16px de espaço interno; `display: flex; align-items: center; gap: 12px`; fundo transparente; hover com Superfície 2; foco com o anel azul padrão.
- Ícone inbox de 16px em Tinta Discreta.
- Título em 14px/600, Tinta, número `tabular-nums`.
- Descrição em 13px/400, Tinta Discreta. No celular (≤640px), fica só para o leitor de tela (ver "Visões e larguras").
- "Mostrar"/"Ocultar" em 13px/500 na cor de link (`--color-link`), alinhado à direita (`margin-left: auto`), com o chevron de 16px depois.
- Chevron: rotação de 180° quando aberto, em 120ms. Com `prefers-reduced-motion`, sem transição.
- Sem cor de status: o grupo não pede ação (Zero Is Calm, Amber Means Action).

## Filtros, busca e contagens

- **Pílula "Todos":** continua contando todos (29). O grupo fechado não muda nenhum contador.
- **Pílula "Não enviados":** ao ativar, o grupo some e os cartões aparecem todos, normais (é um filtro, o operador pediu para ver).
- **Busca:** qualquer termo desliga o grupo, e o cartão que bate aparece normal. Assim, buscar o número, o cliente ou o rastreio de um pedido do grupo sempre o mostra, sem precisar abrir nada.
- **Resumo e faixa de ação:** não mudam. "Não enviados 28" continua no resumo.
- **Contador ao lado da busca:** continua "29 pedidos" na visão padrão.
- **Filtro lembrado** (`sessionStorage`): se a página voltar com filtro ou busca, o grupo fica desligado até limpar.
- **"Limpar filtros" e Esc:** voltam à visão padrão, e o grupo reaparece no estado salvo (fechado ou aberto).
- **Ordem "Mais recente", "Mais antigo" ou "Pedido":** o grupo some, porque os pedidos se misturam na ordem escolhida.
- **"Expandir históricos":** não abre o grupo.

## Visões e larguras

- **Cartões e Compacta:** o cabeçalho igual nas duas. Os cartões do grupo, quando abertos, ficam no formato da visão.
- **Tabela:** sem grupo (decisão aprovada).
- **Celular (≤640px), revisto em 2026-11-30:** uma linha só, com 56px de altura mínima. Medido em 360px: sobram 196px para o título; "**28** pedidos aguardando postagem" ocupa 218px e quebrava, e a descrição quebrava embaixo (107px no total).
  - **Título curto visível:** "**28** aguardando postagem" (164px). O longo fica para o leitor de tela, no mesmo padrão dos chips: `<span class="order-group-titulo"><strong class="order-group-numero">28</strong> <span class="rotulo-longo">pedidos aguardando postagem</span><span class="rotulo-curto" aria-hidden="true">aguardando postagem</span></span>`. Acima de 640px, aparece só o longo. Confira se as regras de `.rotulo-longo` e `.rotulo-curto` valem fora da faixa de ação; se forem restritas a ela, estenda-as ao `.order-group`.
  - **Descrição:** em ≤640px, `.order-group-desc` fica `.sr-only` (visualmente oculta, lida pelo leitor de tela), nunca `display: none`.
  - O nome acessível continua com o texto inteiro.
- **Sem JS:** os cartões aparecem todos, como hoje (melhoria progressiva).

## Acessibilidade

- `<button type="button" aria-expanded="false|true">`: Enter e Espaço nativos; o leitor de tela anuncia "recolhido" ou "expandido".
- O foco fica no botão ao abrir e fechar. Ao fechar com o foco dentro de um cartão do grupo, o foco volta para o botão.
- Alvo de pelo menos 44px (48 no desktop, 56 no celular).
- Os cartões escondidos usam `display: none`, então saem da ordem de Tab e do leitor de tela.

## Contrato HTML (backend: `Arquivos/correios/cards.py` e `consulta_correios.py`)

O backend só marca os cartões; não gera o cabeçalho (o JS gera, porque a posição depende da ordem e dos filtros).

- `data-grupo="aguardando-postagem"` no `.order-card` de cada pedido que entra no grupo (regra de "Quem entra", acima). Pedido com "Sem postagem", aviso ou "Tiny desatualizado" **não** recebe o atributo.
- Ícone novo em `Arquivos/correios/icons.py`: `"chevron-down": '<path d="M6 9l6 6 6-6"/>'`.
- Nada mais muda: `data-status`, `data-ordem`, a prioridade e os contadores seguem iguais.
- `demo_data.py`: marcar os não enviados da demonstração também (opcional).

## Frontend (`web/js/dashboard.js` e `web/css/components.css`)

1. **`atualizarGrupoPostagem()`**, chamada no fim de `applyFilters`, depois de `ordenarPedidos` e em `definirVisao`:
   - `cartoes = .orders-list > .order-card[data-grupo="aguardando-postagem"]`;
   - `ativo = cartoes.length >= 3 && !activeStatusFilter && !termo && ordem === 'urgencia' && visao !== 'tabela'`;
   - se ativo: cria o cabeçalho (uma vez), põe antes do primeiro cartão do grupo na ordem atual, `hidden = false`, e aplica o estado salvo (`orders-list.grupo-fechado` quando fechado);
   - se não: `hidden = true` e tira `grupo-fechado`.
2. **Clique no botão:** alterna `aria-expanded`, o texto "Mostrar"/"Ocultar" e `grupo-fechado`; grava `painel.grupoPostagem` com try/catch; se o foco estava num cartão que vai sumir, devolve ao botão.
3. **CSS:** `.orders-list.grupo-fechado > .order-card[data-grupo="aguardando-postagem"] { display: none; }`. Use uma classe própria, e não `order-hidden`, para não misturar com o filtro: `linhasDaTabela`, a contagem e o estado vazio continuam olhando só `order-hidden`.
4. **Estilo do cabeçalho:** o da seção "Visual" acima, nos dois temas, só com tokens.
5. **Ao abrir:** os cartões aparecem sem a animação `is-entering`.

## Critérios de aceite (QA)

- [ ] Com os dados atuais (28 elegíveis), a visão padrão mostra a retirada 43312 e logo depois o cabeçalho "28 pedidos aguardando postagem", fechado, e nenhum dos 28 cartões.
- [ ] Clicar (ou Enter/Espaço) abre: `aria-expanded="true"`, "Ocultar", seta girada, 28 cartões na ordem de urgência. Clicar de novo fecha.
- [ ] O estado aberto/fechado fica salvo ao recarregar; sem `localStorage`, começa fechado sem erro.
- [ ] A pílula "Não enviados" mostra os 28 cartões sem cabeçalho; "Todos" volta ao grupo.
- [ ] Buscar o número, o cliente ou o rastreio de um pedido do grupo mostra o cartão sem abrir nada; limpar a busca volta ao grupo no estado salvo.
- [ ] Ordem "Mais recente", "Mais antigo" e "Pedido": sem cabeçalho, todos os cartões. "Urgência": grupo de volta.
- [ ] Tabela: 29 linhas, sem cabeçalho de grupo.
- [ ] Contadores iguais aos de antes: "Todos 29", "Não enviados 28", resumo "28 Não enviados", "29 pedidos".
- [ ] Pedido com "Sem postagem", aviso ou "Tiny desatualizado" fica fora do grupo; com 1 ou 2 elegíveis, não há grupo.
- [ ] Em 375 e 360px, o cabeçalho tem uma linha só ("28 aguardando postagem" e "Mostrar"), com 56px de altura; o leitor de tela lê o título longo e a descrição.
- [ ] Cabeçalho com pelo menos 48px no desktop e 56px no celular; foco visível; sem estouro em 1440, 1024, 768, 375 e 360, claro e escuro.
- [ ] Contraste: título (Tinta), descrição (Tinta Discreta) e "Mostrar" (link) ≥ 4,5:1 sobre Superfície e Superfície 2 (hover), nos dois temas.
- [ ] Com `prefers-reduced-motion`, a seta troca sem transição.
- [ ] Sem JS, os 28 cartões aparecem normais.
