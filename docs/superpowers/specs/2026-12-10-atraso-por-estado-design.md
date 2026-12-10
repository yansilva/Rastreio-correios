# Estados com atraso recorrente na página Entregues

Data: 2026-12-10 · Autor: coordenador (com o usuário) · Status: aguardando revisão do usuário

## Por que

O usuário quer saber, sem montar a conta à mão, **quais estados vêm tendo atraso recorrente nas entregas**. Mais adiante ele pretende usar isso para decidir se algum estado precisa de outro método de envio. Por enquanto, o pedido é só **ver quais estados têm recorrência**.

Hoje não dá para responder:

- O histórico (`Arquivos/entregas_historico.json`) guarda só as entregas da semana atual e da anterior. `historico_entregas.podar` apaga o resto.
- O histórico não guarda a data prevista de entrega nem o serviço. Os Correios mandam os dois em cada rastreio (`dtPrevista` e `tipoPostal`, presentes em `rastreios_cache.json`), mas o painel descarta.

Em 10/12/2026 o histórico tinha 62 entregas (30/11 a 10/12), sendo 26 para SP. Os 18 pedidos em acompanhamento eram todos SEDEX (sigla AE) e todos tinham `dtPrevista`.

## Objetivo e critérios de sucesso

- A página Entregues ganha, **no topo**, a seção "Estados com atraso recorrente (últimos 90 dias)".
- **Atraso** é a chegada depois da **data prevista pelos próprios Correios**. Não é a regra de "mais de 3 dias" do painel.
- Para cada estado com entregas na janela, a seção mostra:
  - número de entregas;
  - quantas chegaram fora do prazo e o percentual;
  - quantos dias, em média, as atrasadas passaram da data prevista.
- Um estado é **recorrente** quando, nos últimos 90 dias, tem **pelo menos 5 entregas**, **20% ou mais fora do prazo** e **pelo menos 3 entregas atrasadas**. Os recorrentes aparecem primeiro e destacados.
- A seção diz desde quando há dados, para o usuário saber se os números já são confiáveis.
- A seção já sai com números na primeira semana, porque o painel **recupera uma vez as entregas dos últimos 60 dias**.
- A parte que já existe da página Entregues (semana atual e anterior, resumo e tabela) continua igual.

## Fora do escopo

- Comparar serviços (PAC e SEDEX) ou transportadoras, ou sugerir um método de envio por estado.
- Cobrança ou reclamação pedido a pedido junto aos Correios.
- Gráfico mês a mês, exportação, filtros e busca na seção.
- Acompanhar entregas de outras transportadoras. O painel só rastreia Correios.

## O que não pode acontecer

- Um estado ser marcado como recorrente por 1 ou 2 entregas ruins.
- Contar contra o estado um atraso causado pelo cliente, como não buscar na agência ou não estar em casa.
- Guardar nomes de clientes por 6 meses sem necessidade.
- A consulta normal ficar muito mais lenta, ou a recuperação estourar o limite da API dos Correios.
- A página Entregues ou o Painel mudarem de comportamento fora desta seção.

## Restrições

- **Fontes de dados:** só o que já chega hoje. Do Tiny, a lista dos últimos 60 dias (`tiny/config.py`, `dias_atras_padrao`). Dos Correios, os eventos, o `dtPrevista` e o `tipoPostal`.
  - A recuperação não faz nenhuma chamada extra ao Tiny: os pedidos `ENTREGUE` já vêm na mesma resposta e hoje são descartados em `TinyOrderService.filtrar_pedidos_para_rastreio`.
- **Regras do projeto:**
  - nenhum script, estilo ou `on...=` inline (`tests/test_paginas_csp.py`);
  - todo dado de fora é escapado;
  - páginas e arquivos gravados com `gravar_texto` ou `.tmp` + `os.replace`;
  - testes sem chamar as APIs;
  - cobertura de 80% ou mais;
  - textos em pt-BR.
- **Histórico:** continua fora do git.
- **Regerar do cache** (`/regerar`, `usar_cache=True`): nunca chama API, então não recupera nada. Só recalcula a seção com o que já está guardado.

## Abordagens consideradas

1. **Seção no topo da página Entregues (escolhida pelo usuário).** Os dados de entrega já moram ali e não há tela nova. Em troca, a página fica um pouco mais longa.
2. **Aba nova "Estados".** Sobra espaço para mostrar mês a mês, mas é mais uma aba no menu e mais uma tela para manter e avaliar nas críticas.
3. **Só um aviso no Painel** (chip "N estados com atraso recorrente"). Rápido de ver, mas tem pouco detalhe para decidir.

Sobre o histórico inicial, o usuário escolheu **recuperar os últimos 60 dias** em vez de começar do zero. Começar do zero levaria semanas até os números servirem.

## Decisões do usuário

- A seção fica no topo da página Entregues.
- Recuperar as entregas dos últimos 60 dias.
- Por enquanto, só mostrar quais estados têm recorrência.
- Recorrência exige que o atraso tenha se repetido: pelo menos 3 entregas atrasadas, além do mínimo de 5 entregas e de 20% ou mais fora do prazo. Um atraso isolado nunca marca o estado.

## Decisões do coordenador (podem ser revistas)

1. **Chegada efetiva.** É a primeira, em ordem de data, entre:
   - a entrega;
   - a primeira tentativa de entrega sem sucesso (evento com a marca `nao_entregue` em `tracking.py`);
   - o objeto ficar disponível para retirada (marca de retirada, LDI/01 e LDI/03).

   Assim, atraso causado pelo cliente não conta contra o estado.
2. **Fora do prazo:** a data (dia do calendário) da chegada efetiva é depois do dia de `dtPrevista`. Os dias além do prazo são a diferença em dias de calendário, como no resto do painel.
3. **Data prevista usada:**
   - Para pedidos acompanhados ao vivo, vale a **primeira** `dtPrevista` vista enquanto o pedido estava em acompanhamento. Ela fica guardada em `acompanhados` e é copiada para a entrega quando o pedido é registrado. O motivo: os Correios podem recalcular a data no caminho, e a primeira é a promessa feita na postagem.
   - Para pedidos recuperados, vale a `dtPrevista` que vier na consulta, porque é a única disponível.
   - A primeira `dtPrevista` só vale depois que aparece o evento de postagem.
   - Conferido em 10/12/2026: os Correios continuam mandando `dtPrevista` para objetos já entregues. Os 4 entregues no cache tinham a data, inclusive um entregue em 27/10, seis semanas antes.
   - Eventos desfeitos por "Favor desconsiderar" (EST/11) não valem como chegada efetiva.
4. **Estado:** é a UF do endereço da unidade do evento de chegada efetiva (`EventoRastreio.uf`). Se faltar, a UF sai do fim de "Cidade/UF" (`cidade`).
5. **O que fica fora da conta:**
   - devolvidos;
   - entregas sem `dtPrevista`;
   - entregas sem UF.

   A seção informa quantas entregas ficaram fora da conta por falta de dado.
6. **Regra de recorrência:**
   - janela de 90 dias pela data da chegada efetiva;
   - mínimo de 5 entregas;
   - 20% ou mais fora do prazo;
   - pelo menos 3 entregas atrasadas (decisão do usuário).

   Os quatro números ficam em constantes num lugar só, para o usuário poder ajustar depois. O mínimo de entregas e o percentual contam só as entregas que entram na conta (decisão 5).
7. **Ordem e destaque:**
   - **Recorrentes:** vêm primeiro, ordenados pelo percentual fora do prazo, do maior para o menor, e levam um selo "Recorrente".
   - **Com 5 ou mais entregas, abaixo do limite:** vêm em seguida, na mesma ordem.
   - **Com menos de 5 entregas:** ficam numa linha só, "Poucas entregas para avaliar", com a UF e a quantidade de cada um.
   - **Sem nenhum estado com 5 entregas:** a seção usa o estado vazio padrão (`.empty-state`), com um texto que explica que os números aparecem conforme as entregas acontecem.
8. **Guarda e privacidade:**
   - As entregas ficam guardadas por **180 dias**.
   - Depois de saírem das duas semanas que a página mostra, as entradas **perdem o nome do cliente**. Ficam pedido, rastreio, cidade, UF, serviço, datas e data prevista.
   - O serviço (`tipoPostal.categoria` e `sigla`) é guardado agora, para uma comparação futura, mas não aparece nesta seção.
9. **Recuperação em lotes:**
   - **Quem entra:** os pedidos do Tiny com situação `ENTREGUE` e rastreio começando com "A" que não estão no histórico.
   - **Tamanho do lote:** cada consulta real recupera até **80** desses rastreios, do mais antigo para o mais novo, com o mesmo intervalo de 0,2 s entre chamadas. As consultas seguintes continuam até a lista acabar.
   - **Rastreios tentados:**
     - não se repetem;
     - um rastreio sem entrega nos Correios não é tentado de novo.
   - **Falhas** (regra revista depois de duas rodadas do QA, em 10/12/2026):
     - **Defeito do rastreio** (HTTP 4xx fora 408 e 429, exceção inesperada): é tentado de novo em até 3 consultas.
     - **Erro passageiro** (rede, tempo esgotado, HTTP 408, 429 ou 5xx, resposta que não é JSON): conta à parte e só esgota em 10 consultas.
     - **Três erros passageiros seguidos** interrompem o lote da consulta, para não insistir com os Correios fora do ar.
     - **Fila rotativa:** quem já falhou vai para o fim da fila, e assim nenhum rastreio trava os de trás.
   - **Token recusado** (`CorreiosAuthError`): interrompe a recuperação sem derrubar a consulta.
   - **Fim da recuperação:** a seção mostra "Recuperando entregas anteriores: N de M" enquanto a recuperação não termina.
   - **Entregas já guardadas no formato antigo** (as 62 de 30/11 a 10/12, sem `dtPrevista` nem a UF do evento) também entram na recuperação e são consultadas de novo uma vez, cerca de 62 chamadas. A migração para `versao: 2` as marca como incompletas.
   - **`PEDIDOS_IGNORADOS`** ficam de fora da recuperação.
   - **Recuperação contínua:** ela roda a cada consulta real, sem fim definitivo, e pega também entregas que o painel perdeu depois.
10. **A recuperação também alimenta a lista da semana:** um pedido recuperado que foi entregue na semana atual ou na anterior entra nessa lista como qualquer outra entrega. Ele chega sem nome de cliente se o Tiny não trouxer.

## O que fica para quem constrói

- **Formato do arquivo:** os nomes dos novos campos e a migração do `entregas_historico.json` para `versao: 2`. O arquivo antigo precisa continuar sendo lido.
- **Recuperação:** como os pedidos `ENTREGUE` do Tiny chegam até ela sem nova chamada ao Tiny, seja por um segundo arquivo, seja por uma lista em memória no fluxo de `executar_rastreio`.
- **Funções:** os nomes e a divisão entre `historico_entregas.py`, `pagina_entregues.py` e um módulo novo de estatística por estado, se fizer sentido.
- **Visual da seção:** o designer especifica no DESIGN.md e o frontend implementa. Precisa seguir os padrões do painel:
  - dois temas;
  - sem rolagem lateral da página;
  - alvos de 44 px no celular;
  - tabela que vira cartões até 640 px, com `data-label`;
  - selo "Recorrente" com contraste de 4,5:1 ou mais;
  - nada inline.
- **Demo:** `demo_data.py` passa a gerar dados que mostrem a seção, com pelo menos um estado recorrente, um abaixo do limite e um com poucas entregas.
- **Testes:**
  - regra de recorrência, incluindo 5 entregas com 1 atrasada (não é recorrente) e 10 com 2 (também não);
  - chegada efetiva (retirada, tentativa sem sucesso e entrega direta);
  - primeira `dtPrevista`;
  - poda de 180 dias e remoção do nome;
  - migração do arquivo;
  - lotes da recuperação com a API simulada;
  - escape;
  - CSP.

## Riscos

- Nos pedidos recuperados, se os Correios recalculam o `dtPrevista` depois de um atraso, o atraso pode ficar escondido. Os pedidos acompanhados ao vivo não têm esse problema (decisão 3).
- A primeira recuperação faz mais chamadas aos Correios: cerca de 5 a 6 entregas por dia, ou seja, 300 a 350 em 60 dias, divididas em lotes de 80.
- Estados com pouco volume demoram a chegar a 5 entregas e podem nunca ser avaliados.
