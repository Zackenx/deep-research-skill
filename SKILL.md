---
name: deep-research
description: "Pesquisa profunda multi-fonte com veredito e fontes."
version: 1.0.1
license: MIT
platforms: [linux, macos, windows]
---

# Deep Research

Loop de pesquisa em camadas que termina em um relatório com veredito. Investiga
ativamente a **contra-evidência**, registra cada fonte em um ledger de evidência e
declara, no próprio relatório, o que **não** conseguiu confirmar.

Não depende de framework pago nem de API de busca proprietária: usa busca web,
leitura de páginas e subagentes — ferramentas que o agente já tem.

São três níveis de esforço. **Em todos a varredura vai para subagentes** e só a
síntese fica no pai — quem varre não conclui. Quantos filhos disparar é escolha de
quem usa a skill (o ambiente e a ferramenta de subagentes mandam); a **recomendação é
10**, distribuídos pelos ângulos reais do tema — foi o número mais testado e com
melhores resultados. Veja `### Quantos subagentes (recomendado: 10)`.

## When to Use

- "pesquisa isso pra mim", "o que dizem sobre Y", "isso é confiável?"
- Comparar opções, tecnologias ou serviços
- Levantar a visão de fóruns e comunidades sobre um tema
- Auditar um projeto local com apoio de fontes externas
- Qualquer pergunta aberta cuja resposta exija mais de uma fonte

**Não use para:** pergunta factual única ("qual a capital da França") ou leitura de
arquivo local que se resolve abrindo o arquivo — responda direto.

## Regra de ouro: idioma

| Situação | Idioma da busca |
|---|---|
| Padrão | **inglês** |
| Assunto é de um país específico | idioma do país **+** inglês |
| Termo local sem tradução (nome de programa, gíria) | original **+** inglês |

Buscar um tema local só em inglês acha quase nada; buscar em inglês um tema que só
existe no país de origem acha texto de terceiros chutando. Escolha pelo assunto, não
por hábito.

## Regra de ouro: rede

O fetch tem três camadas e para na primeira que funcionar:

1. **Direto com headers de browser completos** — resolve a maioria. Muitos sites que
   falham num extract simples abrem normal com `Accept`, `Accept-Language` e
   `Sec-Fetch-*` de Chrome; não conclua bloqueio antes de tentar aqui.
2. **Proxy SOCKS5 via túnel WireGuard** (opcional; o fetcher sobe o túnel sozinho
   quando existe config) — só para geobloqueio.
3. **Desiste e reporta.**

**Header de browser não é disfarce completo — o TLS entrega.** A camada 1 troca
cabeçalho mas mantém o handshake TLS do Python/curl, e anti-bot moderno olha JA3/JA4
antes de ler o HTTP. Quando o alvo passa de IP mas ainda devolve 403 "seco", não é
geobloqueio — é fingerprint, e insistir em proxy/header queima tempo. Troque de fonte
(espelho, cache, API pública) em vez de tentar parecer mais humano.

**Proxy/VPN não aumenta capacidade de coleta — medido: corta pela metade.** Antes de
colocar um túnel no caminho crítico de uma coleta que já passa sem ele, rode a mesma
carga na rota direta e compare. Se o IP não é o gargalo, o túnel só soma latência.

**403 nem sempre é bloqueio.** Re-tente com espera antes de rotular: borda de CDN
devolve 403/429 transitório que vira 200 na segunda tentativa. Só marque anti-bot
quando o corpo trouxer marcador (`cloudflare`, `just a moment`, `ddos-guard`,
`captcha`). Anti-bot puro **não cede a proxy** — troque de fonte em vez de gastar
rotações de país.

**404 do fetcher não é prova de página morta — e o extract não é prova de página
viva.** Rode as duas rotas em sentidos opostos antes de descartar fonte: se o fetcher
devolver 404 numa URL que aparece indexada na busca, repita com o extract; e
vice-versa. O fetcher pode devolver 404 para uma página viva que o extract entrega
inteira, e descartar aí perde justamente a fonte que sustenta a conclusão. No Windows,
`curl.exe` pode falhar com `schannel: SEC_E_WRONG_PRINCIPAL` em site cujo certificado
não cobre o SNI pedido: é erro de verificação local, não bloqueio do site.

## Nível de esforço (sem tetos numéricos)

| Nível | Quando | Profundidade esperada |
|---|---|---|
| **rápido** | fato único, "existe?", um número | 1 rodada, resposta direta |
| **padrão** | comparação, decisão | 2 rodadas, comparação com veredito |
| **profundo** | "mapeie o tema", decisão de peso | rodadas até a cobertura fechar |

**Nenhum número encerra a pesquisa; quem encerra é a cobertura.**

| O que | Estado | Como tratar |
|---|---|---|
| **Tempo** | removido | `budget` mostra os minutos só como sintoma de travamento (loop, 429, site lento). Nunca é motivo para encerrar. |
| **Fontes** | removido | `budget` conta o que entrou e imprime "sem limite". Muitas fontes sem slot novo = girando em falso: troque o vocabulário ou o ângulo. |
| **Rodadas** | decidido pela cobertura | Abre rodada nova só se houver slot `aberto` ou contradição sem desempate. |
| **Retorno por filho** | 8 + 2 nuance | Esse é o único funil rígido, e é de volume de leitura, não de coleta. |

**`budget` nunca sai com erro** — retorna 0 e só informa (nível, fontes, minutos,
slots). Declare o nível em uma linha **antes** de começar. Se quem pediu não
especificou, use **padrão**.

### Quantos subagentes (recomendado: 10)

**O número de subagentes não é regra fixa.** Cada agente que usa a skill decide
quantos disparar, conforme o tema, o próprio limite de tarefas simultâneas e a
ferramenta de subagentes disponível. **A recomendação é 10** — foi o número mais
testado e com melhores resultados: dá ângulos ortogonais suficientes para cobrir o
tema sem estourar o contexto do pai.

A tabela abaixo é o cardápio de ângulos para um leque de 10. Se usar menos filhos,
junte os ângulos que couberem (nunca deixe a contra-evidência de fora, que é o único
essencial); se usar mais, distribua os ângulos e use os excedentes para refinamento.

| Ordem | Ângulo | Observação |
|---|---|---|
| 1 | Oficial | documentação, termos, política, changelog |
| 2 | Comunidade / fórum | experiência real, reclamação |
| 3 | Contra-evidência | falha, risco, golpe, limitação — **nunca opcional** |
| 4 | Documentação técnica | manual, especificação, referência de API |
| 5 | Dados primários | dataset, estatística, série oficial |
| 6 | Imprensa | notícia, análise, investigação |
| 7 | Acadêmico | papers, arXiv, benchmarks |
| 8 | Implementação | repositório, código, issues |
| 9 | Contexto regional | restrição, diferença por país/idioma |
| 10 | Síntese adversarial | "o que contradiz o que os outros 9 trouxeram" |

Se o tema não tiver camadas reais para tantos filhos, os excedentes recebem
**refinamento dos ângulos mais fracos**: repetir a pergunta mais específica, com
vocabulário diferente, para o mesmo ângulo — nunca inventar camada inexistente.
Filho ocioso é desperdício; filho com ângulo falso devolve lixo.

**O filtro de retorno é o que torna o leque viável** (teto de volume em
`### Contrato de retorno`).

### Pare por cobertura, não por esgotamento

A evidência que a pesquisa vai encontrar aparece **cedo**. Runs corretos montam a
evidência cedo e param logo depois; runs errados continuam buscando muito mais tempo
sem recuperar o que faltava — o excedente é *wasted tail*, e a acurácia acompanha o
**recall acumulado de evidência relevante**, não o número de buscas.

Consequência operacional: **quando uma rodada não fecha nenhum slot novo e não traz
nenhuma URL que já não estava no ledger, a pesquisa acabou** — mesmo com metade do
teto livre. Rodada extra só nesse caso *piora*: mais tool calls degradam a acurácia
fática (queda medida de ~42% de 2 para 150 chamadas; ver `references/research-benchmarks.md`).

Coletar mais existe para tema que realmente tem muitas camadas, não para justificar
mais buscas. Medir o que já foi coletado é o `research_ledger.py open`; decidir se
ainda vale abrir rodada é essa regra, não o saldo do orçamento.

**O consumo é medido, não estimado.** `budget` diz quantas fontes já entraram e há
quanto tempo a pesquisa roda. Muitas fontes e nenhum slot novo = a busca está girando
em falso: troque o vocabulário ou o ângulo em vez de continuar.

## Ledger de evidência (obrigatório em todos os níveis)

No nível rápido dá para segurar poucas fontes na cabeça. Acima disso não: a partir da
terceira rodada se esquece qual sub-pergunta já fechou e começa a buscar de novo o que
já tem. O ledger existe para isso — uma lista explícita de slots, não um parágrafo de
raciocínio.

Um **slot** é uma sub-pergunta do passo 1. Estado possível:

| Estado | Significa |
|---|---|
| `aberto` | ainda sem fonte que responda |
| `fechado` | tem fonte com URL |
| `contradito` | duas fontes credíveis discordam |

**Ciclo de vida do slot.** `contradict` marca divergência; `resolve` desempata e
devolve o slot para `fechado` **somente quando o slot já tem fonte registrada** — sem
fonte não há como fechar, e ele volta para `aberto`. Se já rodou `resolve` e o slot
reabriu, feche com `close S2 --url ... --nota "por que essa fonte vence"`. Sem o
`resolve`, o slot fica `contradito` para sempre e o `audit` nunca passa. `close` numa
URL já registrada atualiza a nota em vez de falhar, para registrar re-verificação.

**Antes de documentar um comando novo, rode-o do jeito que a skill vai mandar.**
Documentação de CLI só está pronta depois de o comando ser executado exatamente na
forma escrita. `--nivel` aceita só os valores acentuados (`rápido`, `padrão`,
`profundo`); na dúvida, rode `--help` e corrija o literal, não a estrutura do comando.

```bash
L="python scripts/research_ledger.py --run <slug>"

$L init "<pergunta principal>" --sub "<sub1>" --sub "<sub2>" --nivel profundo
$L close S1 --url URL --nota "o que essa fonte prova"
$L contradict S2 --url URL --valor "o valor que essa fonte dá" --nota "condição"
$L resolve S2 --valor-final "o valor que venceu" --por "como verifiquei"
$L open                      # o que ainda falta
$L budget                    # consumo real: fontes e minutos (só informa)
$L mark-unused "fato" --motivo "por que não entrou"
$L audit relatorio.md        # audita o .md contra o ledger (exit 3 = revisar)
$L list                      # todos os ledgers em cache
$L resume                    # retoma pesquisa interrompida
```

**Muitos slots com nota em prosa: rode o CLI de dentro do Python.** `--nota` com
apóstrofo ou acento quebra o shell, e `close --nota` pode sair ≠ 0 com `stderr` vazio
(grave a nota com `json.dump` no JSON do ledger). Monte as tuplas `(slot, url, nota)` e
chame `subprocess.run([sys.executable, LEDGER, "--run", slug, "close", slot, "--url",
url, "--nota", nota])` num laço, de um `.py` salvo ou de heredoc **citado** (`<<'PY'`).
**`add-slot` continua a numeração** — 10 subs no `init` → o próximo é `S11`, não `L1`;
feche pelo `id` devolvido no JSON. Se um comando sair ≠ 0, confira com `show`/`open`
antes de repetir: boa parte dos "erros" já gravou o slot. Detalhes:
`references/ledger-cli-edge-cases.md`.

**Quando usar:** `init` logo após decompor — ele cria os slots e marca o início da
contagem. `close` a cada fonte que fecha uma sub-pergunta. `contradict` no momento em
que duas fontes divergem. `resolve` quando se desempata na fonte primária. `budget` a
cada rodada. `audit` antes de entregar — ele acusa slot aberto, fonte registrada que
não aparece no relatório e contradição pendente sem citar os dois valores.

O ledger **não** é entregável: ele fica no cache (`$RESEARCH_LEDGER_DIR`, padrão
`~/.deep-research/cache/<slug>.json`) e morre com a pesquisa. Quem lê é o relatório,
não o JSON.

### Retomar pesquisa interrompida

Queda de sessão, timeout ou `/new` no meio de uma pesquisa **não perde o que já foi
coletado** — o ledger guarda cada fonte fechada com URL e nota. Ao retomar:

```bash
$L list          # acha o run com slot aberto (marca: 2ab, 3ab...)
$L resume        # imprime o que já está pago e o que falta buscar
```

`resume` separa **JÁ COLETADO (não busque de novo)** de **FALTA BUSCAR**. Busque só os
pendentes; não refaça a rodada inteira. O que o ledger **não** guarda é o texto das
páginas (isso é do `research_fetch.py batch`, no `.jsonl`). Se precisar reler uma
fonte, o `resume` dá a URL.

**"Comece do zero" desliga o `resume`.** Pedido para ignorar pesquisa anterior é run
novo: abra outro `--run <slug>-v2` e não reescreva o JSON antigo, que pode ser a única
cópia de uma rodada ainda consultável; diga em uma linha que o run anterior ficou
intacto.

**`resume` é para run interrompido, não para pedido novo.** Se a mesma pesquisa volta
com uma restrição diferente, o ledger antigo não serve: os slots estão fechados contra
a pergunta velha. Abra run novo e passe os achados do run antigo como camada "já
apurado — confirme ou corrija" no `context` de cada filho.

## Delegação (obrigatória em todos os níveis)

**Toda pesquisa dispara subagentes — rápido, padrão e profundo.** Não é otimização,
é a regra da ferramenta: o pai nunca varre sozinho.

O motivo é simples: quem varre não deve ser quem conclui. Se as 20 páginas passam pelo
contexto do pai, ele chega no relatório com o julgamento contaminado por 15 snippets
irrelevantes e o começo da pesquisa já saiu da janela. Os filhos comem o ruído; o pai
recebe extrato e decide.

O que muda entre níveis é **como os filhos se distribuem**, não se delega ou não.
No **rápido**, os filhos se concentram nos ângulos do núcleo (oficial, comunidade,
contra-evidência) e os restantes refazem a pergunta mais específica com vocabulário
diferente. Em **padrão** e **profundo**, os ângulos secundários ocupam mais filhos.

Os ângulos saem dos slots do passo 1: cada slot pertence a uma camada de fonte, e cada
filho recebe os slots da camada dele.

**Ângulo que não pode mudar o veredito não vira filho** — vira uma busca a mais dentro
de outro.

**Tema de lista (N itens: 20 entidades, 50 elementos): o ângulo é o item.** Distribua
os itens em blocos mais ou menos iguais entre os filhos (com 10 filhos, `ceil(N/10)`
por filho — 20 itens viram 2 por filho, 50 viram 5) e adapte o contrato de retorno ao
bloco de cada item (5–7 campos, ≤ 90 palavras por bloco).

**Lista: o pai extrai a fonte primária ANTES e manda o filho VERIFICAR, não
descobrir.** Quando existe uma fonte que já cobre a maior parte dos itens, o pai baixa
e parseia essa fonte e grava um **dossiê por faixa** (`dossies/dossie_<k>.md`) com o
que já sabe item a item; cada filho abre `read_file(dossie_k.md)` e recebe como missão
*confirmar ou corrigir*, usando o esforço só no que a fonte primária não dá.

**Filho de lista precisa de teto de busca explícito no `context`, com `null`
liberado.** Sem isso, o filho entra em loop de `web_search` e ao bater o limite do
harness **devolve zero** — não devolve parcial, devolve texto de interrupção, e a faixa
inteira se perde. Escreva no `context` (não só no brief): máximo ~20 buscas para a
faixa, nunca repetir query, preferir extrair a URL que ele já tem, `null` é resposta
válida e esperada, e **entregar o JSON incompleto-mas-válido vale mais que não
entregar**. O teto é guardrail do filho contra loop — não é critério de parada da
pesquisa, que continua sendo a cobertura.

**A linha da lista é obrigatória e fica FORA do teto narrativo de achados.** Diga
isso no `context`: o teto de 8 limita comentário, nunca item solicitado. Filho que
entende o contrário entrega 8 de 10 itens "para caber".

**Brief compartilhado em arquivo, não repetido em 10 contexts.** Escreva as regras
comuns (fontes que funcionam, como ler cada site, regras de classificação, contrato de
retorno, formato de saída) num `.md` no scratch e abra cada filho com
`read_file('<scratch>/_brief.md')`, deixando no `context` só o bloco de itens dele.
Dez cópias do mesmo texto custam 10× e divergem entre si quando se corrige uma e
esquece as outras.

**`output_schema` malformado derruba o lote inteiro antes de disparar.** O erro volta
como `output_schema is not a valid JSON Schema` e **nenhuma** task sobe: perde-se a
chamada e não se recebe nada, nem os filhos que já estavam prontos. `required` tem de
ficar no mesmo nível de `properties` daquele objeto (com `type: "object"`), nunca solto
dentro de `items`; schemas fundos — `required` + `enum` em três níveis — é onde isso
quebra. Monte raso, um objeto por nível com só os campos que o relatório lê, e reenvie
o lote completo.

**`output_schema` garante o container, não os nomes dos campos.** Cada filho inventa
os seus (`serve` vs `para_que_serve`, `nome` vs `titulo`) e o pai conclui "campo vazio
em 90 de 113 itens" quando é só sinônimo. Monte um mapa de sinônimos por filho antes
de tratar ausência como ausência.

**Campos definidos pelo pedido: fixe um schema de linha completo antes do fan-out.**
Escreva `required` e tipos por campo em cada `output_schema`, incluindo enums exatos
para status, boolean/null para disponibilidade, datas no formato pedido, URLs por
campo e `evidencias[]` com `tipo`, `quote`, `contexto` e `url`. Não use
`items: {"type":"object"}` aberto quando o relatório precisa ser unido automaticamente.

**Preserve a diferença entre desconhecido e negativo.** `null` significa que a
evidência não confirmou o campo; não o converta em `false`, zero ou uma data
estimada. Faça a sonda própria prevista para o campo, registre em `observacoes` o que
faltou confirmar e mantenha o valor nulo. Valide invariantes estruturais como erros,
mas classifique lacunas documentais legítimas como avisos visíveis no relatório —
nunca force um valor só para deixar o validador verde.

Os checks transversais vão no `context` do filho que cobre os itens afetados, **nunca
numa task extra**: se o ambiente tiver teto de tarefas simultâneas (por exemplo,
`max_concurrent_children: 10`), a task além do teto é recusada (`Too many tasks`) sem
que o lote suba.

**Teto numérico vai convertido para o `context` do filho.** Se o pedido tem limite em
outra unidade ou moeda, calcule o valor com a taxa do dia e escreva o número no
contexto; filho que não sabe o teto devolve tudo como se coubesse e o pai filtra
depois. A taxa e a data vão declaradas no relatório.

Vários filhos buscando o mesmo termo devolvem respostas iguais e custam N×. Cada
ângulo precisa de vocabulário próprio.

**Contra-evidência é o único ângulo nunca opcional** — é o que separa "achei" de
"achei algo que se sustenta". Entidade **sem nenhuma** reclamação também é sinal de
alerta (página nova, fachada) — diga isso, não ignore.

### Contrato de retorno (escrito no context de cada filho)

Copie este bloco no `context` de cada task, ajustando o ângulo:

```
Ângulo: <um dos ângulos>
Pergunta: <o que você está tentando descobrir>
Sub-perguntas: <os slots dessa camada>

REGRA DE VOLUME: devolva até 8 achados no corpo. Ranqueie por "muda a decisão?" —
não por "é interessante". Se achou 30 coisas, escolha as 8 melhores e liste
o resto só como título numa linha (sem detalhe).

ESCAPE DE NUANCE: se um 9º/10º achado for necessário para não distorcer a conclusão
(ex.: o 8º diz "é grátis" e o 9º diz "só até 100 req/dia"), inclua-o marcando
`nuance: true` e diga em uma linha por que ele não podia ficar de fora. Máximo 10.

Regras de retorno:
- URL por afirmação. Sem link, o achado não entra.
- **Parágrafo verbatim (`quote`) + `contexto`** por FATO — não uma frase recortada.
  Copie a passagem onde a afirmação aparece; se o trecho depende do entorno, diga em
  uma linha o que vem antes/depois. Sem quote → INFERÊNCIA.
- **Quote não é prova de fidelidade.** Provam que as palavras existem, não que são
  representativas. Para os fatos que decidem, o pai lê a passagem em volta.
- Marcar FATO (fonte que abriu) vs INFERÊNCIA (deduzido) em cada item.
- Lista do que NÃO achou, separada dos achados.
- Sem fonte verificável → escrever "sem fonte verificável". Não invente.
- pt-BR, curto: achados, não narração da busca.
- Só texto de volta; temporários apenas em <scratch>.
```

**O teto de 8 é o que permite usar um leque grande de filhos.** Sem ele, 10 filhos ×
27 achados = 270 itens no contexto para usar 12 (15% de aproveitamento medido). Com
ele, 10 × 8 = 80 — cabe na leitura.

**O escape de nuance existe porque o teto rígido distorce.** Se o achado que corrige o
anterior fica de fora, o pai recebe uma conclusão errada e bem embasada — pior que
receber um item a mais. Máximo 10, marcado `nuance: true`, com uma linha de
justificativa. Se todo filho estourar sempre, o teto está apertado: suba para 10 no
tema, não ignore.

**Filtro certo vs filtro errado.** O critério é **"muda a decisão"**, nunca "é
interessante". O achado que o filho julga irrelevante pode ser o decisivo. Por isso o
filho **lista o resto como título**, sem detalhe: se o pai precisar, sabe que existe e
pede de volta.

### O que o pai faz com o retorno

1. **Fecha os slots no ledger** com as URLs que o filho trouxe (`close`/`contradict`).
   Filho é leaf e não escreve no ledger — isso é do pai, para não corromper estado.
2. **Reabre a fonte primária dos 1–2 fatos que sustentam o veredito.** Filho declarar
   "confiança alta" não substitui o GET do pai.
3. **Em saída tabular (N itens × vários campos), re-derive os campos numéricos do lote
   inteiro e compare com o consolidado.** Um parser próprio sobre as páginas que os
   filhos citaram roda em segundos e cospe a lista de divergências. Cada divergência é
   bug de um dos dois lados, e descobrir qual exige abrir a linha na fonte; sem essa
   passada, o erro do filho entra no entregável com `confianca: alta` e passa no
   `audit` (que só confere link, não número).
4. **Em saída tabular, reconcilie LINHAS antes de publicar — contar itens não pega
   linha perdida.** `len(consolidado) == N` e o `audit` verde não provam nada sobre as
   linhas internas: eles conferem *slug* e *URL*. Guarde o **número de linhas que cada
   filho declarou** e compare, bloco a bloco, a soma no disco × no consolidado; onde
   divergir, faça o diff do conjunto por chave e liste o que falta — a linha ausente
   sai do próprio arquivo do filho, não de um novo run. Some ao lado quantas linhas o
   patch CRIOU: o invariante é `disco + criadas == consolidado`; imprima os três. A
   perda costuma acontecer DEPOIS do merge, na fase de correções — por isso a
   reconciliação roda de novo ao fim de toda edição, e as contagens em prosa do
   entregável são regeradas do próprio JSON.
5. **Escreve o relatório.** Filho entrega extrato; a conclusão é sempre do pai — ele não
   viu os outros ângulos nem sabe o que quem pediu vai decidir. **Cada campo vem do
   filho do ângulo** — `references/multi-angle-consolidation.md`.

### Autorização e limites

- Avise em uma linha o que vai rodar: "disparando N subagentes: X ângulos do tema +
  Y refinamentos" (recomendado: 10).
- Dispare as tasks e confira o `count` do retorno: se vier menos do que enviou, os
  que faltaram não ficaram em fila — re-dispare os ausentes na hora.
- Filho truncado no transcript: o `.log` do filho trunca a linha `final` e as mensagens
  `assistant|`. O `summary` do `state.db` é o melhor payload disponível — mas **não é
  garantidamente íntegro**: ele trunca acima de um limiar de tamanho e troca o fim do
  texto por um rodapé `Full subagent output saved to: <caminho>.txt`, e esse caminho
  pode não existir no disco. Nunca trate "li o `summary`" como "tenho o payload", e
  nunca conte uma faixa como entregue sem tentar `json.loads` no JSON dela.
  Extraia com varredura de chaves balanceadas, não com regex guloso. **Re-dispare apenas
  a faixa cujo JSON não parseou**, nunca o lote.
- **O contrato que sobrevive a truncamento: o filho grava, o pai lê o arquivo.** Peça no
  `context` que o filho escreva o JSON completo em `<scratch>/out/<faixa>.json` **antes**
  de responder, e declare o caminho no retorno. Com arquivo, dispense `output_schema`:
  o pai valida com `json.loads` e ignora o `summary`. O arquivo do filho costuma chegar
  muito antes de o status dele virar `completed` — o sinal de que a faixa está pronta é
  `json.loads` no arquivo, não a mensagem de conclusão do lote. Depois de juntar, conte
  contra o N pedido e liste os slugs ausentes: uma faixa pode parsear 0 itens. Trate
  faixa sem JSON como **slot ainda aberto**, não como entregue-vazio.
- Filho só faz varredura. Se ele voltar pedindo para o pai decidir, a resposta é do pai.

## Quando o tema é o próprio projeto de quem pediu (auditoria local)

"Pesquise melhorias para o meu projeto" não é pesquisa de web com contexto de projeto:
são **duas camadas de evidência**, e os filhos só cobrem uma delas.

- **Camada web (filhos):** o que existe lá fora e o que aconteceu com quem tentou.
- **Camada local (pai):** o que o projeto **realmente** faz. É onde estão os defeitos
  que importam, e nenhum filho tem acesso a ela.

A camada local é trabalho do pai e é **obrigatória**:

1. **Leia o código dos pontos que decidem**, não o README nem relatórios antigos do
   próprio projeto (eles descrevem a intenção, não o estado). Use `search_files` no
   modo `content` pelo mecanismo exato — lock de arquivo, `sync_all`, verificação de
   mtime, normalização de texto, índice de busca. O que se procura muitas vezes é a
   **ausência**: `search_files` com `output_mode="count"` devolvendo `0` prova que não
   há lock, e isso vale mais que dez blogs.
2. **Meça os dados reais**, não o que a documentação promete. Conte arquivos, agrupe
   por prefixo, calcule tamanho e número de registros por arquivo.
3. **Feche slot com `file:///`.** `close S2 --url "file:///caminho/absoluto" --nota
   "<número medido> + <mecanismo>"`: a nota carrega o dado e o raciocínio, para o
   relatório ficar auditável como qualquer fonte.
4. **Diga de onde veio cada achado** — código, dados ou web. Achado de código é FATO
   verificável; achado de web sobre o projeto é suposição até conferir no disco.
5. **Quando a queixa é "a API externa me bloqueou", a fonte primária é o log do
   serviço que consome, não o código.** Agrupe por hora e por dia e compare com o
   volume do período: é o que separa rate limit de bloqueio de política e o que mostra
   quantas chamadas **tiveram sucesso** — número que desmonta a conclusão "parou de
   funcionar".

**Entregue sem tocar em nada.** O pedido padrão é "só pesquisa, não faça ou modifique
nada do projeto": o relatório precisa dizer **explicitamente** que nenhum arquivo foi
alterado.

## Procedure

1. **Decomponha.** Antes de buscar, escreva as sub-perguntas que juntas respondem o
   pedido — uma por slot do ledger. Critério: nenhuma sub-pergunta é respondível pela
   mesma página que outra. Elas vão alimentar os filhos do passo 3. **Registre no
   ledger** (`research_ledger.py init`) — essas sub-perguntas viram os slots, e é o
   ledger que diz quando a pesquisa acabou.

2. **Escolha as camadas de fonte.** Não busque tudo no mesmo lugar:

   | Camada | O que buscar | Como |
   |---|---|---|
   | Oficial | documentação, termos, política | extract direto na fonte |
   | Comunidade | experiência real, reclamação | `site:reddit.com` e fóruns do tema |
   | Técnica | manual, especificação, API | documentação do projeto, repositório |
   | Dados primários | dataset, estatística, série | portais oficiais, API pública |
   | Contra-evidência | falha, risco, limitação | `<entidade> problema`, `<entidade> review`, `<entidade> issue` |

3. **Delegue a varredura — sempre.** Aplique `## Delegação`: dispare as tasks
   (recomendado: 10 filhos) com o contrato de retorno e o teto de 8 achados. Distribua
   os ângulos que o tema tem e use os filhos restantes em refinamento (vocabulário
   diferente para a pergunta mais fraca), nunca em ângulo inventado.

   O pai **não** faz `web_search`/`web_extract` da varredura principal — recebe os
   extratos e decide. Varredura no pai é exceção declarada (filho falhou, tema
   sigiloso, ou pedido de pressa); nesse caso diga "varri inline porque X".

4. **Faça o balanço de lacuna.** Rode `research_ledger.py open` (o que ainda está
   `aberto` ou `contradito`) e `research_ledger.py budget` (fontes e minutos já
   gastos). O que está aberto é a lacuna e é o que decide se há rodada nova; o `budget`
   serve para notar ritmo — muitas fontes sem slot novo significa girar em falso.

5. **Rodada 2 — só nas lacunas.** Reformule a pergunta com vocabulário novo (o termo
   que o setor usa, não o que o leigo usa). Nunca repita a query que já rodou.

   **Pare por cobertura, não por confiança.** O critério para abrir rodada 3 não é
   "acho que dá mais" — é: ainda existe slot `aberto`, ou uma contradição sem
   desempate? Se todos os slots fecharam e as contradições foram resolvidas, **pare**.
   Rodada extra sem lacuna não acha fato novo — só adiciona ruído que atrapalha a
   síntese.

   **Contradição é estado, não detalhe.** Quando duas fontes credíveis discordam
   (valor diferente, "funciona" vs "não funciona"), preserve **os dois valores com as
   condições de cada um** e abra um gap para desempatar. Nunca escolha um em silêncio,
   e nunca dilua para "as fontes divergem" sem dizer quem disse o quê. Registre com
   `contradict` — o slot vira `contradito` e a auditoria final cobra que os dois
   valores apareçam no relatório. Ao desempatar na fonte primária, feche com `resolve
   --valor-final "X" --por "como verifiquei"`.

6. **Busca adversária.** Uma busca negativa por entidade citada — no nível rápido vai
   dentro do filho de contra-evidência; em padrão e profundo tem ângulo próprio.

7. **Verifique o que decide.** A conclusão inteira costuma depender de 1–2 fatos. Abra
   a fonte primária desses fatos, não o snippet. Snippet desatualizado é a causa nº 1
   de relatório errado.

   **Quando a pergunta tem um limite em outra unidade ou moeda, converta tudo antes
   de julgar** — com a taxa do dia e a data declaradas no relatório, senão o número
   não é auditável. Converta **todos** os candidatos, inclusive os que parecem caros:
   é a tabela lado a lado que mostra a diferença.

8. **Relate.** Escreva o relatório, salve em arquivo no scratch e rode
   `research_ledger.py audit relatorio.md`. Exit 3 = tem slot aberto, fonte coletada
   que não entrou, ou contradição não citada. Corrija e rode de novo antes de
   entregar. Depois entregue **o relatório no chat, na ordem e no formato pedidos**; o
   anexo complementa, não substitui uma tabela/JSON explicitamente solicitados. O
   scratch morre em 24h, então nunca use-o como entrega durável.

   **Relatório revisado vai em arquivo novo** (`relatorio-<slug>-v2.md`): regravar o
   mesmo caminho depois de um patch é recusado pelo guard de sobrescrita. O mesmo vale
   para os dados: grave JSON via `json.dump` de dentro do Python, não à mão no
   `write_file`. Quando o guard barrar, troque de ferramenta (Python ou `patch`) ou de
   nome de arquivo na primeira negativa.

## Formato do relatório

````
## Veredito
Duas ou três linhas. Responde a pergunta. Sem "depende".
Se a meta é batida mas o atributo pedido não é verificável, diga as duas coisas na
mesma frase — não deixe a ressalva para o meio do relatório.

## [tabela, se comparar]
| Opção | Critério 1 | Critério 2 | Nota |

## Evidência
- **URL** — o que esta fonte prova (não o que ela diz no título)

## O que não deu pra confirmar
- X: nenhuma fonte primária; só menção de terceiro
- Y: bloqueado por anti-bot — 3 rotas tentadas

## Coletado e não usado
- Fato que apareceu e não sustentou o veredito — e por quê

## Frases não sustentadas
- "frase citada aqui" → citação não sobreviveu (motivo)

## Contagem
- Fontes coletadas: N · citadas no relatório: M
- Se M < N, a diferença está em "coletado e não usado"
````

**As quatro últimas seções são obrigatórias.** A de incerteza impede ficção confiante;
a de "coletado e não usado" pega o fato que apareceu, foi ignorado na hora de escrever,
e costuma ser o mais importante. "Frases não sustentadas" é a diferença entre linkar e
provar: a citação que existe mas não sustenta a frase vai declarada ali, não escondida.
"Contagem" expõe quantas fontes foram baixadas versus quantas realmente citadas. Se
não houver nada em alguma delas, escreva `nenhum` — não apague a seção.

**A seção "frases não sustentadas" é onde entram os erros do próprio relator,
nominalmente.** Quando uma medição reportada antes estava errada e foi refeita, o
número antigo vai ali com o motivo do erro. Correção de própria medição abre a
resposta, não fica no rodapé.

**Número que decide sai com a margem e o método, nunca só o valor.** "mil registros por
hora" sozinho vira promessa; "61.273 registros/h medidos em 200 itens, rota X" é o que
pode ser usado.

## Ferramentas

### Fetcher local (quando o extract falha)

```bash
python scripts/research_fetch.py probe URL [URL...]
python scripts/research_fetch.py get URL --max-chars 6000
python scripts/research_fetch.py batch lista.txt --out saida.jsonl
```

`probe` classifica sem baixar o texto (bom para triagem de 20 URLs). `batch` grava
incremental em `.jsonl` — sobrevive a timeout e retoma de onde parou.

**A saída do `get` pode vir com bytes NUL.** Aí o filtro trata o stream como binário e
devolve `Binary file (standard input) matches` em vez das linhas — perda de tempo
silenciosa. Encanar sempre limpando os NUL antes de filtrar:
`research_fetch.py get URL --max-chars N | tr -d '\000' > saida.txt` e depois buscar
no arquivo.

**Não despeje página inteira no contexto.** Um fetch de página longa chega fácil a
20k+ tokens, e isso vira contexto morto. Acima disso, guarde o texto em arquivo e
mantenha no raciocínio só o caminho, um trecho do topo e a linha que sustenta a
afirmação. Use `--max-chars` para cortar na origem.

**Dados embutidos na página (JSON/atributos) são fonte melhor que o texto renderizado.**
Página que monta o item em HTML costuma carregar os dados em atributos (`data-*`) ou em
JSON embutido: extraia com regex + `json.loads` em vez de caçar o valor em parágrafo.

### Sonda anti-bot

`python scripts/probe_antibot_layer.py URL` sonda a rota em três clientes HTTP e
imprime a camada classificada. Antes de pesquisar o "bypass", identifique a camada —
interstitial de borda, widget, detecção passiva e gate do próprio site pedem remédios
incompatíveis: `references/anti-bot-layer-identification.md`.

### Ledger de evidência

Comandos completos em `## Ledger de evidência`. Códigos de saída: `0` ok · `3`
auditoria achou problema · `4` aviso de ritmo, não bloqueio.

Sem `--run`, usa `current.json` (uma pesquisa por vez). Com `--run <slug>`, até
pesquisas paralelas ficam separadas. O diretório do cache é controlado por
`RESEARCH_LEDGER_DIR` (padrão: `~/.deep-research/cache`).

### Túnel manual (raro; o fetcher sobe sozinho)

`python scripts/mullvad_socks.py status|up --country <cc>|list|down`. Um túnel por
vez — o mesmo `PrivateKey` não sustenta duas sessões WireGuard. O resto do PC continua
no IP normal. Caminhos de config/binário vêm das variáveis de ambiente
`MULLVAD_CONF_DIR`, `WIREPROXY_BIN` e `MULLVAD_STATE_DIR`.

### Scripts auxiliares

Todos usam só a biblioteca padrão do Python (3.10+).

| Script | O que faz |
|---|---|
| `probe_antibot_layer.py` | Sonda a URL em vários clientes HTTP e classifica a camada anti-bot. |
| `research_fetch.py` | Fetch com headers de browser; cai para SOCKS5 quando há túnel configurado (`get`/`batch`/`probe`). |
| `research_ledger.py` | Ledger de evidência: `init`, `add-slot`, `close`, `contradict`, `resolve`, `open`, `budget`, `audit`, `resume`, `show`, `list`, `mark-unused`, `reset`. |
| `mullvad_socks.py` | Sobe/derruba um SOCKS5 local a partir de uma config WireGuard (usa o binário `wireproxy`). |

## Pitfalls

- **A premissa técnica do pedido é hipótese, não fato.** Cada status declarado
  (200/403, "funciona", "morreu") é uma afirmação a re-testar. "A borda me bloqueia"
  quase nunca é a borda: interstitial, widget embutido, detecção passiva e gate do
  próprio site são camadas distintas, com remédios incompatíveis — e o sintoma "200
  limpo + submit recusado" indica que o gate é do site, não da CDN. Tabela de
  marcadores e receita de sonda: `references/anti-bot-layer-identification.md`.
- **Quem pediu contestando um número medido é evidência, não resistência.** Quando quem
  pediu diz "nunca vi isso acontecer", o relatório está batendo contra a experiência
  dele — volte ao artefato bruto (o log completo, não o agregado) e verifique antes de
  defender a conclusão. Se o erro era seu, corrija explicitamente.
- **Status por credencial ≠ status por endpoint.** Uma API pode negar leitura de um
  recurso e permitir outro com a mesma credencial; separe as duas dimensões antes de
  concluir "a API foi bloqueada".
- **Concluir "site bloqueado" sem tentar headers de browser.** Metade dos 403 some na
  primeira tentativa séria.
- **Tratar porta SOCKS aberta como túnel pronto.** O túnel escuta antes de o
  handshake terminar; valide com uma requisição real de teste antes de usar.
- **Insistir com proxy em alvo anti-bot.** Cloudflare/DDoS-Guard não cedem a IP
  novo — troque de fonte.
- **Confiar em snippet.** Snippet de busca tem texto de anos atrás e sem contexto.
- **Aceitar número ou quote do filho sem achar a string no corpo.** Filho devolve
  números redondos e quotes parafraseadas com cara de verbatim: para o fato que
  decide, ache a string exata no corpo baixado pelo pai.
- **Aceitar `null` ou lista vazia do filho como ausência comprovada.** `null` e
  `itens: []` podem ser "não procurei"; faça a sonda própria e só então registre a
  ausência.
- **Tratar HTTP 200 como prova de página viva.** Domínio desvinculado, parking e
  página de erro educada devolvem 200; leia o corpo.
- **Flag anti-detecção é candidata a CAUSA do bloqueio, não remédio.** Antes de somar
  mais uma camada de stealth, isole a dimensão com a mesma credencial em duas origens
  — mesma resposta ⇒ a política é do app/credencial, e proxy não resolve nada.
- **Dois filhos lendo a MESMA fonte em sentidos opostos é contradição de leitura, não
  do mundo.** Compare o trecho exato que cada um usou antes de registrar `contradict`.
- **Relatório sem seção de incerteza.** É o modo mais fácil de entregar mentira com
  aparência de rigor. A seção é obrigatória mesmo quando vazia (`nenhum`).
- **Rodada 2 por completude.** Se a lacuna está fechada, pare. Rodada extra sem slot
  novo não acha fato — adiciona ruído.
- **Traduzir um nome próprio ou termo local.** Buscar a tradução em vez do nome original
  perde as fontes que usam o nome original.
- **Delegar a conclusão.** Filho entrega extrato, não veredito; quem fecha é o pai.
- **Disparar ângulo que não existe no tema.** Filho de um ângulo sem camada real
  devolve lixo; use refinamento.
- **Aplicar o teto sem o escape de nuance.** Cortar o 9º achado que corrige o 8º
  transforma o relatório em conclusão errada e bem citada.
- **Pedir "tudo que achou".** Sem teto de volume, 10 filhos devolvem ~270 achados para
  ~12 usados. O teto é o que torna o leque grande viável.
- **Não delegar "porque é rápido".** Toda pesquisa delega — rápido inclusive.
- **Confiar no `count` sem conferir.** Batch longo pode devolver menos tasks do que foi
  enviado; re-dispare os ausentes.
- **Tratar a falha de um filho como fim do lote.** Em fan-out de vários filhos, um
  pode falhar; os outros valem e o ângulo que falhou pode ser re-disparado.
- **Ledger de memória.** "Faço o balanço mentalmente" é o mesmo que não fazer.
- **Nunca digitar uma URL de memória ao fechar slot** e **nunca encurtar a URL do
  ledger no relatório** — o `audit` casa URL normalizada e acusa divergência.
- **Tratar link válido como prova.** Fonte real que não sustenta a frase é o modo de
  erro mais comum; leia o parágrafo inteiro, não a frase isolada.
- **Tratar quote verbatim como prova de fidelidade.** Quote prova que as palavras
  existem, não que representam a fonte. Para o que decide, leia a passagem em volta.
- **Aceitar `NO-GO` / "é impossível" de um filho como veredito.** Filho que não
  conseguiu não prova que é impossível — a conclusão negativa precisa de sonda
  própria.
- **Validar bloqueio com amostra curta.** Bloqueio por volume/sessão só aparece
  depois de dezenas de itens; amostra de 8 não mede taxa de sucesso nem de degradação.
- **Medir desempenho com poucos itens.** Amostra curta não sustenta promessa de taxa.
- **Estimar o orçamento de cabeça.** "Já li umas 10" costuma ser 25. Só o `budget`.
- **Refazer a pesquisa do zero depois de queda.** `list` acha o run interrompido e
  `resume` diz o que falta.
- **Contagem em prosa também é dado — calcule, não digite.** Números redondos em
  prosa que não batem com a tabela do próprio relatório.
- **Mudar uma política exige varrer todos os lugares onde ela está codificada.** Uma
  regra repetida em três arquivos é uma regra que vai divergir; procure todas as
  ocorrências antes de editar.
- **Testar o orquestrador só lendo o código.** Rode a ferramenta numa pergunta real
  antes de declarar que funciona.
- **Achar que compaction é grátis.** Compactar perde estado de tarefa; grave o estado
  em arquivo (ledger, dossiê, JSON do filho) antes que a janela aperte.
- **Virar fábrica de verificação.** Mais agentes e mais verificações têm custo real;
  o retorno é logarítmico depois que os slots fecharam.
- **Aceitar do filho um fato que mora no código local.** Filho de web responde o que
  está publicado, não o que o repositório faz — isso é camada do pai.
- **Publicar faixa lida como `MIN/MAX`.** Um outlier de banco distorce a faixa: use
  moda/mediana com `n` declarado e diga o método.
- **Seções "coletado e não usado" e "contagem" ausentes.** Se não houve nada, escreva
  `nenhum` — não apague a seção.

## Verification

- [ ] Toda afirmação material tem link
- [ ] Cada entidade passou por uma busca adversária
- [ ] 403 re-testado com espera antes de classificar como bloqueio
- [ ] Nível declarado no topo do relatório
- [ ] Subagentes disparados (recomendado: 10) e o `count` do retorno confere
- [ ] Cada filho recebeu teto de 8 (+2 nuance) no contexto
- [ ] Nenhum filho passou de 10 achados
- [ ] Nenhum ângulo vazio disparado
- [ ] Fatos que decidem re-verificados no pai, não aceitos do filho
- [ ] Todo FATO tem quote verbatim, não só URL
- [ ] Fatos que decidem: quote lido com a passagem em volta, não isolado
- [ ] Todo `null` confirmado por sonda própria; permanece desconhecido (não `false`/zero)
- [ ] Contradição preservada com os dois valores, não diluída
- [ ] Nenhuma fonte citada só pelo nome — toda fonte tem domínio/URL
- [ ] Seção "não deu pra confirmar" presente e não vazia quando houve bloqueio
- [ ] Seção "coletado e não usado" presente
- [ ] Seção "frases não sustentadas" presente (ou `nenhum`)
- [ ] Seção "contagem" com coletadas vs citadas
- [ ] `research_ledger.py open` sem slot aberto
- [ ] `research_ledger.py audit` retornou OK (exit 0)
- [ ] `research_ledger.py budget` rodado e o consumo real conferido
- [ ] Exit 4 do `budget`, se houve, tratado como aviso — não como motivo para cortar
- [ ] Nenhuma rodada extra aberta sem slot novo ou URL nova
- [ ] Nenhum `contradict` em divergência já resolvida
- [ ] Contagem em prosa confere com a tabela/JSON do mesmo relatório
- [ ] Há uma conclusão ("é possível/não é possível") veio de sonda própria, não de
      relato de terceiro nem de `NO-GO` de filho
- [ ] Tema é projeto local: código e dados medidos no pai, com slot `file:///` fechado
- [ ] Tema é projeto local: relatório declara explicitamente que nenhum arquivo foi alterado
- [ ] Fonte com 200 foi lida no corpo, não só o status
- [ ] Números reportados vêm de medição com método e margem declarados
- [ ] Nenhum limite numérico reintroduzido como critério de parada — quem encerra é a cobertura
- [ ] Follow-up sobre tema já coberto: respondido do material do run anterior, sem run novo
- [ ] Veredito responde a pergunta original, não a que ficou fácil responder
