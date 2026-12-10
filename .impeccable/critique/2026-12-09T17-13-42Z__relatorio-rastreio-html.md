---
target: "relatorio_rastreio.html#final-26"
total_score: 29
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 2
target_identity: "file:C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
target_fingerprint: "sha256:921df9c3ba0326aee3a9d2aa957f2cf0bfc3b18e3c94237f67ab87b209092c59"
target_path: "C:\\Users\\yansa\\Yan\\Rastreio-correios\\relatorio_rastreio.html"
timestamp: 2026-12-09T17-13-42Z
slug: relatorio-rastreio-html
---
# 26ª crítica ampliada — Tela 8 (demo) e relatório final (09/12)

⚠️ DEGRADED: single-context. Nota geral: 29/40 (… 32 → 31 → 32 → 31 → 29). A queda vem da cobertura maior (Entregues em 768 e as regressões de tabela), não de piora nas telas já avaliadas.

## Tela 8: demonstração (completa, 2ª passada)
Gerada no scratchpad e servida de lá (http.server local em 127.0.0.1:8765, com cópia de web/); Arquivos/ não mudou; nenhuma chamada a /atualizar nem às APIs. Painel (Cartões, Compacta, Tabela), Atrasados e Entregues, claro e escuro, 1440 e 360px.
- Tem: Crítico, Atenção (só no resumo do Atrasados), Saiu para entrega, Aguardando retirada, Aviso, Devolvido, Não enviado com o grupo "3 pedidos aguardando postagem", Tiny desatualizado (no cartão do Painel, legível e ao lado do selo).
- Falta: nível Alto, Sem postagem, Frete; retirada SEM endereço da agência (o evento só traz cidade/UF, então aparece "Retirar em Sao Paulo/SP"); nenhum atrasado com Aviso; semana anterior do Entregues vazia.
- Confirmados com dados da demo: Tabela com toda linha 97px e Ações empilhadas (P1 1a); selo Crítico cobre "Último evento" 14px em 360px no #41732 (P1 2); Entregues 1440 com Rastreio 274/260px e FLORIANOPOLIS/SC passando por cima de Postado em (P1 1c); semana anterior vazia diz "Nenhuma entrega nesta semana" (P2 7); Copiar em fonte mono no Entregues (P3 14).
- Retirada curta na Tabela: confirmada, funciona ("Retirar em Sao Paulo/SP" sob o selo). Novo P3: sem endereço, o sr-only repete a cidade (": Sao Paulo/SP"), e o leitor de tela ouve a cidade duas vezes (frontend/backend, montar o sr-only só quando houver endereço).
- CEP quebrando no hífen: NÃO dá para confirmar com a demo (não há CEP). Fica com a evidência da marcação injetada na tela 2.
- Aviso escondido no celular do Atrasados: NÃO dá para confirmar com a demo (o único atrasado não tem Aviso). Fica com a evidência injetada da tela 4.
- Novo P3 (só quando a demo é aberta sem o servidor do painel, como num portfólio estático): cabeçalho diz "Próxima consulta automática em indisponível (erro do servidor)" e o botão Consultar fica ativo. Backend (demo_data.py, _rotular_como_demonstracao): trocar a linha da próxima consulta e o botão por um rótulo "Demonstração: consulta desativada".
- Dados: fictícios e coerentes. Nomes genéricos, rastreios inventados (BR112233445BR, AD100000001BR), datas relativas à geração (postado 07/12, entregue 09/12, 2,0 dias batem), cidades reais em caixa alta como a API manda. Nenhum dado real de cliente. Ressalvas P3: "Sao Paulo/SP" sem acento na retirada (é o texto da API; o painel real tem o mesmo); rastreios sequenciais (AD10000000xBR) parecem de teste.
- Backend (demo_data.py): acrescentar endereço completo da agência na retirada (logradouro, número, bairro, CEP), um pedido de 5–6 dias com Aviso, um Sem postagem e uma entrega na semana anterior.
- Nota mantida em 29/40: a demo confirmou os P1, não trouxe P0/P1 novos.

## Lista única de achados
### P1
1. Tabelas: larguras de coluna (resolver juntos, frontend, components.css):
   a. Painel Tabela: regra das Ações de Atrasados (:3365 e :3352) vaza e empilha as Ações; toda linha 97px. Restringir a table:has(td[data-label="Último Evento"]).
   b. Entregues 768: tudo se sobrepõe. Esconder Cidade e Postado em entre 641–1023 ou rolar.
   c. Entregues 1440/1024: Rastreio estoura 14px, cidades longas passam por cima de Postado em.
   d. Atrasados (P2): Status quebra em 1440; rastreio, dias e botão quebram em 1024/768.
2. Cartões 360px: selo Crítico cobre "Último evento" 14px (frontend, .order-meta).
### P2
3. Alerta de prazo marcado como visto ao aparecer (backend, gerador do alert_frete.js): gravar só ao fechar.
4. Atrasados no celular esconde o Aviso (fica no Último Evento). Designer especifica no DESIGN.md; backend repete o selo na célula Status.
5. Recarregar: erro manda para um terminal que não abre; 429 sai como erro vermelho sem contagem (backend service.py:15 + frontend logs.js).
6. CEP da retirada quebra no hífen em 360px (frontend nowrap; designer põe a regra no DESIGN.md).
7. Entregues: semana anterior vazia diz "nesta semana" (backend pagina_entregues.py:114).
8. Fechar do toast 27px (frontend; 44px até 768).
### P3
9. Estados vazios divergentes (ícone verde, título apagado, ação esticada) → padrão do Frete (decisão do usuário).
10. caixa_de_titulo: DR./DI/AGF/AC (backend retirada.py + DESIGN).
11. Toast de 180px no celular; terminal parado em "Conectando"; textos sem próximo passo; "terminal acima"; 404 em JSON cru.
12. Ver cartão sem destaque e colado no topo; Aviso desce de linha na Compacta; colunas de 768 na Tabela; resumo 3+1 no Atrasados 768.
13. Frete: plural do modal com 1 pedido; link Menor frete 16px no celular e focável sem destino; foco após Limpar filtro e Esc.
14. Entregues: botão Copiar em fonte mono.
15. Demo: sem Alto, Sem postagem, Frete, endereço da agência, atrasado com Aviso e semana anterior; aberta sem servidor diz "indisponível (erro do servidor)" e deixa Consultar ativo (backend demo_data.py).
16. Retirada curta sem endereço: sr-only repete a cidade (frontend/backend).

## Decisões do usuário
- Padronizar os vazios no modelo do Frete. Recomendo: sim.
- Aviso no celular do Atrasados: repetir na célula Status (recomendado) ou mostrar a coluna Último Evento.
- Alerta de prazo visto só ao fechar. Recomendo: sim.
