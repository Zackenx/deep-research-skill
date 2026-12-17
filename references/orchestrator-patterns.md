# Padrões de orquestrador: o que copiar e o que ignorar

Mapa de decisão para quem vai evoluir este orquestrador. Cada linha tem o mecanismo e
o custo real de adoção — não é lista de features.

## Vale copiar

| Mecanismo | Por que | Custo |
|---|---|---|
| **Roteamento de fonte como estágio** | escolher a rota (doc oficial / fórum / vertical tipo PubMed-EDGAR-arXiv / agregador) **antes** de planejar evita buscar no lugar errado | barato: é uma tabela de domínio → camada |
| **Artefato tipado por estágio** | nota de filho validada e persistida por schema (não texto livre) impede que o histórico único do subagente vire gargalo | médio: definir schema por estágio |
| **Parada por cobertura de evidência** | para quando os slots fecham, não quando o gerador "parece confiante" | já implementado via `open` |
| **Fonte especializada por vertical** | arXiv/PubMed/EDGAR/GitHub batem busca web genérica no domínio delas | baixo se for só `site:` + leitura; alto se exigir MCP próprio |

## Vale saber, mas não adotar agora

| Mecanismo | Por que não |
|---|---|
| **Event log durável com replay por cursor** | resolve reconexão a stream vivo e reemissão de eventos. O ledger JSON já cobre *registro*; replay-como-serviço exige backend de eventos |
| **Event sourcing + CQRS completo** | o eixo mais caro do conjunto. Resolve problema de auditoria/consistência que este orquestrador não tem |
| **Durable execution por subtarefa** | exige infra de workflow. O `resume` do ledger cobre o caso "sessão caiu no meio" |
| **Rubric que filtra vantagem herdada de subagente** | resolve premiar relatório enganoso **em treino**. Sem treinar modelo, não se aplica |

## Contra-evidência que importa antes de acelerar

Três achados que apontam para o lado oposto do instinto "mais agentes / mais busca":

1. **Paralelismo pode reduzir diversidade.** Estudo controlado com prompt e volume
   casados: baseline single-agent tem diversidade semântica maior que multi-agente, e
   o modo paralelo é o mais fraco — agentes paralelos convergem em ideias sobrepostas.
   *Escopo:* mede ideação/brainstorm em tarefa divergente, **não** decomposição por
   faceta fixa. Não invalida leque por ângulo ortogonal, mas tira o "mais é melhor"
   como default.
2. **Redundância alta correlaciona negativamente com sucesso** em sistemas coletivos,
   com ótimo em redundância moderada. Medir sobreposição de URL é proxy barato disso.
3. **Quote e auditoria elevam rastreabilidade, não fidelidade.** Link válido, formato
   consistente e quote verbatim são todos compatíveis com afirmação não sustentada.
   A conferência claim↔evidência continua humana (ou do pai, relendo a fonte).

## Higiene do fan-out e da auditoria (erros que custam uma rodada inteira)

Regras que só aparecem quando se roda um fan-out numerado de verdade. Cada uma é um erro
observado, com o mecanismo que o explica.

- **Não use campo preenchido pelo filho como chave do lote.** Filho reetiqueta a própria
  faixa (`S4`, `F09`, nome do ângulo) e o índice montado a partir desse campo devolve zero
  registros. Resolva pelo *stem* do arquivo que **você** atribuiu (`f04-...`) e guarde o
  rótulo do filho como dado, nunca como chave.
- **Erro de sintaxe no fim do comando não significa que o comando falhou.** Um `init` com
  muitos `--sub` em encadeamento bash pode imprimir `{"ok": true, "slots": 12}` e sair com
  erro no `)` final — o estado já está gravado. Depois de qualquer chamada do ledger cujo
  shell morre em `syntax error`/`unexpected EOF`, rode `open` ou `show` antes de reenviar:
  repetir cego duplica fonte em `close` e faz `init` falhar por ledger existente.
- **Nunca abrevia URL com `...`.** `raw.githubusercontent.com/repo/.../arquivo.md` lê como
  citado e não casa com nada — num relatório de 57 fontes, 5 "faltaram" só por isso. Quando
  o `audit` sai 3 listando as URLs ausentes, a lista do próprio audit é o mapa: rode um
  `str.replace` no `.md` (Python: `read()` → `replace()` → `write()`) trocando cada forma
  abreviada pela URL verbatim e audite de novo. Não cace à mão.
- **`budget` antes de escrever a seção de contagem, não depois.** Fechar o mesmo slot com
  URLs diferentes soma fonte, então o total medido passa do número de URLs distintas que
  você citou (55 escritos à mão contra 57 do `budget`, no mesmo relatório).
- **Quando um campo `data_fonte` do filho contradiz o texto da própria fonte, o pai confere e
  o referencial vence.** Banner de "consultado em <data>" e rodapé de última atualização
  divergem entre si; o relatório diz o que a página que você abriu diz, e marca `s/d` quando
  não há data impressa.

## Contrato de saída que sobrevive a truncamento

Peça o arquivo, não o resumo: `out/<faixa>.json` gravado antes de responder. Com vários filhos,
um `summary` rende 5 linhas e serve de confirmação; o payload vem do disco. E o sinal de que
a faixa está pronta é `json.loads` no arquivo, não o status `completed` — o filho grava e
continua "running" procurando o que já entregou.

## Como usar isto

Antes de adicionar mecanismo novo, responda: **que falha observada em uso real ele
resolve?** Se a resposta é hipotética, não adote — o custo de infraestrutura é pago
agora e a falha pode nunca acontecer. Os dois bugs do ledger desta ferramenta foram
achados rodando-a numa pergunta real, não lendo papers.
