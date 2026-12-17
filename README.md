# Deep Research — skill de pesquisa multi-fonte

> **Pesquisa profunda multi-fonte com veredito e fontes.**

Skill de orquestração de pesquisa para agentes de IA. São instruções em Markdown que
transformam uma pergunta aberta em um relatório com veredito, evidências rastreáveis e
uma declaração explícita do que **não** foi possível confirmar.

Funciona em qualquer agente que tenha busca web, leitura de páginas e subagentes — os
nomes das ferramentas são a única coisa que muda (veja
[Usar em outros agentes](#usar-em-outros-agentes)).

- **Versão:** 1.0.1 · **Idioma do conteúdo:** pt-BR · **Licença:** MIT
- **Requisitos:** busca web + fetch de página + subagentes. Python 3.10+ só para os
  scripts auxiliares (biblioteca padrão, sem dependências externas).

---

## O que ela faz

- **Subagentes em ângulos independentes.** Cada um cobre um ângulo distinto —
  oficial, comunidade, contra-evidência, documentação técnica, dados primários,
  imprensa, acadêmico, implementação, contexto regional e síntese adversarial. O
  número de subagentes é escolha de quem usa a skill; a **recomendação é 10** (o
  número mais testado e com melhores resultados). Quem varre não conclui: a conclusão
  fica com o agente principal, a partir de um retorno filtrado (teto de 8 achados + 2
  nuances por filho).
- **Ledger de evidência.** Cada sub-pergunta é um "slot" que precisa ser fechado com
  URL e citação. O ledger acusa slot aberto, contradição sem desempate e fato
  coletado que não foi usado.
- **Contra-evidência obrigatória** em toda rodada.
- **Pare por cobertura, não por esgotamento.** A rodada seguinte só abre se ainda
  houver slot aberto ou contradição sem desempate. Não há teto de tempo, fontes ou
  rodadas: quem encerra é a cobertura.
- **Relatório honesto por construção.** Quatro seções obrigatórias: *o que não deu
  pra confirmar*, *coletado e não usado*, *frases não sustentadas* e *contagem*.
- **Níveis de esforço:** `rápido`, `padrão` (padrão) e `profundo`.
- **Rede com fallback.** Fetch direto com headers de browser → proxy SOCKS5 (opcional)
  → desiste e reporta.
- **Checklist de verificação** ao final do `SKILL.md`, percorrida antes de entregar.

## Como funciona

1. **Decomponha** — transforma o pedido em sub-perguntas que viram slots do ledger.
2. **Escolha as camadas de fonte** — oficial, comunidade, técnica, dados primários,
   contra-evidência.
3. **Delegue a varredura** — subagentes (recomendado: 10), cada um com ângulo,
   contrato de retorno e teto de leitura.
4. **Faça o balanço de lacuna** — `open` e `budget` mostram o que falta; rodada 2 só
   nas lacunas, com vocabulário novo.
5. **Sintetize e audite** — relatório no formato fixo; `research_ledger.py audit`
   cobra que os slots apareçam no texto.

## Estrutura do repositório

```text
.
├── SKILL.md                  # a skill (instrução principal)
├── references/               # 5 playbooks de método
├── scripts/
│   ├── probe_antibot_layer.py    # sonda e classifica a camada anti-bot de uma URL
│   ├── research_fetch.py         # fetch com fallback (direto → SOCKS5)
│   ├── research_ledger.py        # ledger de evidência (slots, contradições, audit)
│   └── mullvad_socks.py          # túnel SOCKS5 local a partir de config WireGuard
├── CHANGELOG.md
├── LICENSE
└── README.md / README.en.md
```

## Instalação

### Hermes Agent

Opção A — copiar a pasta da skill para o seu `$HERMES_HOME/skills/`:

```bash
git clone https://github.com/Zackenx/deep-research-skill.git \
  "$HERMES_HOME/skills/research/deep-research"
```

Opção B — instalar direto pelo `SKILL.md` publicado:

```bash
hermes skills install https://raw.githubusercontent.com/Zackenx/deep-research-skill/main/SKILL.md
```

Opção C — baixar o **Code → Download ZIP** do GitHub e subir pelo app (o `SKILL.md`
está na raiz do zip, que é o formato que o validador aceita).

A skill fica disponível na próxima sessão. Para conferir: `hermes skills list`.

### Usar em outros agentes

O `SKILL.md` é texto puro — qualquer agente que leia instruções em Markdown (Claude
Code, Codex, Cursor, Gemini CLI, ou um chat com ferramentas) executa o mesmo
procedimento. Só os **nomes das ferramentas** mudam:

| Citado no `SKILL.md` | Para que serve | Equivalente comum em outros agentes |
|---|---|---|
| `web_search` | busca na web | ferramenta de busca nativa ou API (Brave, Exa, Tavily, SearXNG…) |
| `web_extract` | extrair texto de uma URL | `WebFetch`, MCP de fetch, `curl` + leitor |
| `delegate_task` | subagente isolado, com contexto próprio | ferramenta de subagente do agente (`Task`/`Agent`/subagent) ou sessões paralelas |
| `terminal` | rodar os scripts de `scripts/` | Bash / exec |
| `read_file` / `write_file` / `search_files` | ler, gravar e buscar arquivos | ferramentas nativas de arquivo (Read/Write/Grep) |
| `skill_view` | abrir uma referência de `references/` | ler o `.md` direto |

- **Claude Code:** copie a pasta para `.claude/skills/deep-research/` — o formato
  `SKILL.md` + `references/` + `scripts/` é o mesmo de Agent Skills.
- **Codex / Cursor / demais:** aponte o `AGENTS.md` (ou a regra do projeto) para este
  `SKILL.md`, ou anexe o `SKILL.md` como instrução do sistema.
- **Sem subagentes?** Divida os ângulos em chamadas separadas (sequenciais ou em
  paralelo pela API) e junte os retornos — o resto do procedimento não muda. O número
  de subagentes/chamadas é escolha de quem usa a skill (recomendado: 10).
- O texto é em pt-BR. Agentes que operam em outro idioma continuam entendendo; o
  relatório sai no idioma que for pedido.

### Scripts

Todos usam só a biblioteca padrão do Python (3.10+).

```bash
python scripts/probe_antibot_layer.py https://exemplo.com/login
python scripts/research_fetch.py probe https://exemplo.com
python scripts/research_fetch.py get https://exemplo.com --max-chars 6000
python scripts/research_ledger.py init "pergunta principal" --sub "sub-pergunta 1" --sub "sub-pergunta 2"
python scripts/research_ledger.py open
python scripts/research_ledger.py audit relatorio.md
python scripts/mullvad_socks.py status
```

| Script | O que faz |
|---|---|
| `probe_antibot_layer.py` | Sonda a URL em vários clientes HTTP e classifica a camada: borda/CDN, widget Turnstile, gate do próprio site ou nenhuma. |
| `research_fetch.py` | Fetch com headers de browser; se não abrir, tenta o SOCKS5 configurado (`get`/`batch`/`probe`). |
| `research_ledger.py` | Ledger de evidência: `init`, `add-slot`, `close`, `contradict`, `resolve`, `open`, `budget`, `audit`, `resume`, `show`, `list`, `mark-unused`, `reset`. |
| `mullvad_socks.py` | Sobe/derruba um SOCKS5 local a partir de uma config WireGuard (usa o binário `wireproxy`). |

### Variáveis de ambiente

Nenhuma é obrigatória — o túnel é opcional e a skill funciona só com busca + fetch.

| Variável | Usada por | Padrão |
|---|---|---|
| `RESEARCH_LEDGER_DIR` | `research_ledger.py` | `~/.deep-research/cache` |
| `MULLVAD_CONF_DIR` | `mullvad_socks.py` | `~/mullvad` (arquivos `.conf` WireGuard) |
| `WIREPROXY_BIN` | `mullvad_socks.py` | `wireproxy` no `PATH` |
| `MULLVAD_STATE_DIR` | `mullvad_socks.py`, `research_fetch.py` | `~/.deep-research/mullvad` |
| `MULLVAD_SCRIPT` | `research_fetch.py` | `mullvad_socks.py` ao lado do script |
| `RESEARCH_BLOCKED_COUNTRIES` | `research_fetch.py`, `mullvad_socks.py` | vazio (lista separada por vírgula) |

## Referências (`references/`)

| Arquivo | Quando a skill abre |
|---|---|
| `anti-bot-layer-identification.md` | Identificar a camada anti-bot (borda, widget, detecção passiva, gate do site) antes de decidir o que fazer. |
| `ledger-cli-edge-cases.md` | Casos de borda do CLI do ledger: quoting, notas longas, numeração de slots, erro que já gravou. |
| `multi-angle-consolidation.md` | Consolidar os retornos em um entregável ranqueado e conferir procedência por campo. |
| `orchestrator-patterns.md` | Padrões de orquestrador: o que copiar e o que ignorar. |
| `research-benchmarks.md` | Como medir um orquestrador de pesquisa (filhos, aproveitamento, benchmarks abertos). |

## Licença

[MIT](LICENSE).
