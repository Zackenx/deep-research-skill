# Identificar a camada anti-bot antes de pesquisar o bypass

Escopo: o pedido chega como "o Cloudflare me bloqueia", "o captcha fica em loop" ou
"meu script clica e o desafio volta". A resposta certa depende de **qual camada** está
barrando, e as camadas não compartilham remédio.

## As quatro camadas

| Camada | Como se reconhece | O que resolve | O que NÃO resolve |
|---|---|---|---|
| **Interstitial de borda** (Challenge Page) | HTML "Just a moment" / "Attention Required", `__cf_chl_opt`, `cf-chl-*`, header `cf-mitigated` | `cf_clearance` colhido em navegador real, injetado com **mesmo IP** e **mesma string de UA** | Resolver widget; token de solver sem cookie |
| **Widget Turnstile embutido no app** | `cf-turnstile`, iframe `challenges.cloudflare.com`, sitekey `0x4AAAA…` | Interação real no browser, ou gate de risco já favorável | `cf_clearance` — resolver widget **não emite** o cookie |
| **Detecções passivas** (JSD / Bot Management) | script `jsd/main.js`, cookies `__cf_bm`, `_cfuvid`, `__cflb` | Nada a "resolver": alimenta o score e pode endurecer depois | Procurar token/cookie de passe: não existe |
| **Gate do próprio site** | endpoint próprio devolvendo JSON de desafio (`required: true`, bytecode, PoW) | O header/campo que o servidor espera | Qualquer bypass de Cloudflare |

A quarta é a que mais engana: o site usa Cloudflare para transporte, mas quem decide é o
backend dele. Marcador de que é esta: a rota entrega **200 limpo**, `cf_clearance` é emitido
normalmente, e o bloqueio só aparece no submit. Nesse cenário, otimizar o clique é otimizar
a camada errada — e é o erro mais caro porque a pesquisa inteira sai bem embasada sobre a
camada que não decide.

## Sonda de 10 minutos

`scripts/probe_antibot_layer.py URL` executa os passos 1–3 de uma vez e imprime a camada
classificada.

1. **GET a rota real** (a de login/cadastro, não a home) com **três clientes HTTP
distintos** — urllib/OpenSSL, `curl.exe`/SChannel e, se houver, requests. O alvo pode
recusar um handshake TLS e aceitar outro; "403 em um cliente" não é "site bloqueado".
2. **Grepar o corpo** pelos marcadores da tabela. A **ausência de todos** é informação:
significa que não há desafio de borda naquela rota.
3. **Ler os headers de borda** — `server`, `cf-ray`, `cf-mitigated`, `cf-cache-status`.
`server: cloudflare` sozinho não diz nada; `cf-mitigated: challenge` diz tudo.
4. **Se 200 limpo**: o gate, se existir, acontece depois do render. Não conclua "não tem
anti-bot" — conclua "não tem anti-bot **na borda**".
5. **Procurar o endpoint de desafio do próprio site** nos bundles JS que a página carrega.
É lá que aparece o contrato real: o que ele exige (PoW, token de widget, observer de sessão).

Repita a sonda **em mais de uma rota e mais de um fluxo**. Exigência de anti-bot costuma
variar por endpoint dentro do mesmo site, e um único 200 não autoriza dizer "o site não
bloqueia".

## Token ≠ cookie

A confusão que mais custa rodada:

- **Widget Turnstile** produz **token** de uso único, validade ~300 s, validado no servidor.
Replay devolve `timeout-or-duplicate`. Não vira cookie. Fluxo multi-step exige token **novo
a cada etapa** — reaproveitar produz exatamente o sintoma "o clique passou e voltou".
- **Challenge Page** produz **cookie** `cf_clearance`. TTL efetivo ~30 min (Challenge
Passage), mas o atributo `Expires` do cookie é de **1 ano** — código que lê `Expires`
reenvia cookie morto em loop. É `Partitioned` (CHIPS): clearance colhido dentro de iframe
não vale na primeira parte.
- **Pre-clearance vem desligada por padrão**: resolver widget **não** emite `cf_clearance`.
A estratégia "resolvo o checkbox e colho o cookie" é nula na maioria dos sites.

## Quando o gate é do próprio site

Sintomas: 200 limpo na borda, `cf_clearance` emitido, e o submit recusa mesmo com o captcha
resolvido.

- Reproduza o endpoint de desafio **você mesmo**, com POST, e leia o JSON de resposta: os
campos `required` dizem exatamente quais provas o servidor quer.
- O mesmo endpoint costuma responder por `flow`/`persona` — itere os fluxos plausíveis e
registre qual devolve o quê. A exigência pode variar por fluxo, e uma resposta só não
caracteriza o gate.
- Se a resposta traz bytecode (`dx`) e PoW (semente + dificuldade), o custo de reproduzir é
alto e **muda com frequência**: trate como sinal de "não vale automatizar aqui", não como
desafio a vencer.
- Token de solver externo costuma ser recusado por **binding de hostname** — o servidor só
aceita token produzido dentro da página real.

## Teste econômico (encerra a maioria dessas pesquisas)

Antes de recomendar harness próprio, compare com o custo de uma alternativa pronta (serviço
ou ferramenta que já resolve o problema). Se a alternativa custa menos que o custo por
unidade do bypass (proxy + solver + retrabalho + manutenção), o veredito é "não automatize"
— e isso é uma resposta, não uma desistência.

Some ao custo, sempre: taxa de falha **medida** (não a declarada pelo vendor), retrabalho,
e manutenção permanente — detecção adaptativa é retreinada e quebra bypass estático em
semanas.

## Registrar no ledger

Cada camada sondada é um slot fechado com a URL (ou `file:///`) e a nota carrega **o
marcador que provou a camada**. Sem isso a próxima sessão refaz a sonda e reabre a mesma
dúvida.
