# Como medir um orquestrador de pesquisa

Decisão de quantos filhos, o que significa aproveitamento, e quais benchmarks valem
rodar. Só relevante quando o assunto É avaliação — para o loop normal, o SKILL.md basta.

## Aproveitamento do retorno dos filhos

Medição que dimensiona o leque. Rode sobre os transcripts da delegação
(`<cache>/delegation/live/<delegation_id>/task-*.log`) e sobre o entregável:

| Métrica | Como medir | O que significa |
|---|---|---|
| Sobreposição entre filhos | interseção das URLs de cada `task-*.log` | alta = pagou 2× pela mesma resposta |
| Achados devolvidos | contar itens no `achados[]` de cada filho | volume que entrou no seu contexto |
| Achados usados | contar afirmações do entregável rastreáveis a um filho | o que virou valor |
| Aproveitamento | usados ÷ devolvidos | abaixo de ~25% = contrato de retorno frouxo |

Cálculo em código, nunca de cabeça — o número importa para decidir o tamanho do
próximo leque.

Baseline medido: 3 filhos sem teto de volume → ~80 achados, ~12 usados (15%). Com teto
de 8 no corpo → 6 filhos, ~50 achados, mesmo aproveitamento de conteúdo mas 6 ângulos
em vez de 3. O teto não reduz a cobertura; reduz a pilha que o pai não lê.

## Benchmarks que valem rodar localmente

Só os abertos e executáveis sem infraestrutura proprietária.

| Benchmark | Mede | Licença/execução | Cuidado |
|---|---|---|---|
| DeepResearch Bench | RACE (qualidade do relatório) + FACT (precisão de citação) | Apache-2.0, scripts locais | RACE **não** é acurácia: é score de qualidade relativo à referência. FACT só olha pares que já têm citação |
| ResearchRubrics | compliance a rúbricas de expert | MIT, judge configurável | nenhum sistema passa de ~70% — bom para comparação interna, não para "passar" |
| DRACO | 100 tarefas reais com rúbrica em 4 eixos | MIT, dataset público | **o judge define a escala** (10–25 pontos de variação entre judges). Número sem judge declarado é ininterpretável |
| BrowseComp-Plus | retrieval puro, corpus fixo | aberto | isola retriever e modelo; não usa web viva |

Regra que vale acima de qualquer tabela: **nunca compare números de benchmarks
diferentes.** Judges, escalas e recortes distintos — a comparação vira ruído.

## O que a evidência diz sobre acurácia de citação

Números que devem calibrar o quanto você confia no próprio relatório:

- Validade de link passa fácil (>94%) e relevância de tópico também (>80%) — e mesmo
  assim a acurácia fática fica em 39–77%. Link que abre não é fato verificado.
- Acurácia de citação entre sistemas varia de 40% a 80%.
- Sugerir mais profundidade **piora** a acurácia fática (~42% de queda de 2 para 150
  tool calls). Não existe "buscar mais para garantir".
- Metade das afirmações de um relatório pode não estar totalmente sustentada, mesmo
  nos sistemas de fronteira.

Implicação para a seção `## Contagem` e `## Frases não sustentadas`: elas existem porque
o formato bonito esconde essa taxa, não porque o relatório esteja errado.
