# Deep Research — a multi-source research skill

> **Multi-source deep research with a verdict and sources.**

A research-orchestration skill for AI agents. Plain Markdown instructions that turn an
open question into a report with a verdict, traceable evidence, and an explicit
statement of what **could not** be confirmed.

Works with any agent that has web search, page fetching and subagents — only the tool
names change (see [Using with other agents](#using-with-other-agents)).

- **Version:** 1.0.1 · **Content language:** Brazilian Portuguese (pt-BR) · **License:** MIT
- **Requirements:** web search + page fetch + subagents. Python 3.10+ only for the
  helper scripts (standard library, no external dependencies).

---

## What it does

- **Subagents on independent angles.** Each covers a distinct angle — official,
  community, counter-evidence, technical documentation, primary data, press, academic,
  implementation, regional context and adversarial synthesis. How many subagents to
  use is up to whoever runs the skill; **the recommended number is 10** (the
  most-tested, best-results setting). Subagents gather; the main agent concludes from
  a filtered return (cap of 8 findings + 2 nuances per child).
- **Evidence ledger.** Every sub-question is a "slot" that must be closed with a URL
  and a quote. The ledger flags open slots, unresolved contradictions and
  collected-but-unused facts.
- **Counter-evidence is mandatory** in every round.
- **Stop on coverage, not on exhaustion.** A new round only opens if a slot is still
  open or a contradiction is unresolved. There is no time, source or round cap.
- **An honest report by construction.** Four mandatory sections: *what couldn't be
  confirmed*, *collected and not used*, *unsupported sentences* and *count*.
- **Effort levels:** `rápido` (quick), `padrão` (standard, default) and `profundo` (deep).
- **Network with fallback.** Direct fetch with browser headers → SOCKS5 proxy
  (optional) → give up and report.
- **Verification checklist** at the end of `SKILL.md`, walked before delivering.

## How it works

1. **Decompose** — turn the request into sub-questions that become ledger slots.
2. **Pick the source layers** — official, community, technical, primary data,
   counter-evidence.
3. **Delegate the sweep** — subagents (recommended: 10), each with an angle, a return
   contract and a read cap.
4. **Check the gap** — `open` and `budget` show what is missing; round 2 targets only
   the gaps, with new vocabulary.
5. **Synthesize and audit** — report in the fixed format; `research_ledger.py audit`
   checks that the slots appear in the text.

## Repository layout

```text
.
├── SKILL.md                  # the skill itself (main instruction)
├── references/               # 5 method playbooks
├── scripts/
│   ├── probe_antibot_layer.py    # probes and classifies a URL's anti-bot layer
│   ├── research_fetch.py         # fetch with fallback (direct → SOCKS5)
│   ├── research_ledger.py        # evidence ledger (slots, contradictions, audit)
│   └── mullvad_socks.py          # local SOCKS5 tunnel from a WireGuard config
├── CHANGELOG.md
├── LICENSE
└── README.md / README.en.md
```

## Installation

### Hermes Agent

Option A — clone the skill folder into your `$HERMES_HOME/skills/`:

```bash
git clone https://github.com/Zackenx/deep-research-skill.git \
  "$HERMES_HOME/skills/research/deep-research"
```

Option B — install straight from the published `SKILL.md`:

```bash
hermes skills install https://raw.githubusercontent.com/Zackenx/deep-research-skill/main/SKILL.md
```

Option C — use GitHub's **Code → Download ZIP** and upload it in the app (`SKILL.md`
sits at the zip root, which is the layout the validator expects).

The skill is available on the next session. To check: `hermes skills list`.

### Using with other agents

`SKILL.md` is plain text — any agent that reads Markdown instructions (Claude Code,
Codex, Cursor, Gemini CLI, or a chat with tools) can follow the same procedure. Only
the **tool names** change:

| Named in `SKILL.md` | Purpose | Common equivalent in other agents |
|---|---|---|
| `web_search` | web search | built-in search tool or API (Brave, Exa, Tavily, SearXNG…) |
| `web_extract` | extract text from a URL | `WebFetch`, fetch MCP, `curl` + reader |
| `delegate_task` | isolated subagent with its own context | the agent's subagent tool (`Task`/`Agent`/subagent) or parallel sessions |
| `terminal` | run the scripts in `scripts/` | Bash / exec |
| `read_file` / `write_file` / `search_files` | read, write and search files | native file tools (Read/Write/Grep) |
| `skill_view` | open a file in `references/` | read the `.md` directly |

- **Claude Code:** copy the folder to `.claude/skills/deep-research/` — the `SKILL.md` +
  `references/` + `scripts/` layout matches Agent Skills.
- **Codex / Cursor / others:** point `AGENTS.md` (or the project rule) at this
  `SKILL.md`, or attach it as a system instruction.
- **No subagents?** Split the angles into separate calls (sequential or parallel
  through the API) and merge the returns — the rest of the procedure is unchanged. How
  many subagents/calls to use is up to whoever runs the skill (recommended: 10).
- The text is in Brazilian Portuguese. Agents operating in other languages still
  understand it; the report comes out in whatever language you ask for.

### Scripts

All scripts use only the Python standard library (3.10+).

```bash
python scripts/probe_antibot_layer.py https://example.com/login
python scripts/research_fetch.py probe https://example.com
python scripts/research_fetch.py get https://example.com --max-chars 6000
python scripts/research_ledger.py init "main question" --sub "sub-question 1" --sub "sub-question 2"
python scripts/research_ledger.py open
python scripts/research_ledger.py audit report.md
python scripts/mullvad_socks.py status
```

| Script | What it does |
|---|---|
| `probe_antibot_layer.py` | Probes the URL with several HTTP clients and classifies the layer: edge/CDN, Turnstile widget, the site's own gate, or none. |
| `research_fetch.py` | Fetch with browser headers; falls back to the configured SOCKS5 (`get`/`batch`/`probe`). |
| `research_ledger.py` | Evidence ledger: `init`, `add-slot`, `close`, `contradict`, `resolve`, `open`, `budget`, `audit`, `resume`, `show`, `list`, `mark-unused`, `reset`. |
| `mullvad_socks.py` | Brings a local SOCKS5 up/down from a WireGuard config (uses the `wireproxy` binary). |

### Environment variables

None is required — the tunnel is optional and the skill works with search + fetch only.

| Variable | Used by | Default |
|---|---|---|
| `RESEARCH_LEDGER_DIR` | `research_ledger.py` | `~/.deep-research/cache` |
| `MULLVAD_CONF_DIR` | `mullvad_socks.py` | `~/mullvad` (WireGuard `.conf` files) |
| `WIREPROXY_BIN` | `mullvad_socks.py` | `wireproxy` on `PATH` |
| `MULLVAD_STATE_DIR` | `mullvad_socks.py`, `research_fetch.py` | `~/.deep-research/mullvad` |
| `MULLVAD_SCRIPT` | `research_fetch.py` | `mullvad_socks.py` next to the script |
| `RESEARCH_BLOCKED_COUNTRIES` | `research_fetch.py`, `mullvad_socks.py` | empty (comma-separated list) |

## References (`references/`)

| File | When the skill opens it |
|---|---|
| `anti-bot-layer-identification.md` | Identify the anti-bot layer (edge, widget, passive detection, site gate) before deciding what to do. |
| `ledger-cli-edge-cases.md` | Ledger CLI edge cases: quoting, long notes, slot numbering, errors that already wrote. |
| `multi-angle-consolidation.md` | Consolidate the returns into one ranked deliverable and check per-field provenance. |
| `orchestrator-patterns.md` | Orchestrator patterns: what to copy and what to ignore. |
| `research-benchmarks.md` | How to measure a research orchestrator (children, utilization, open benchmarks). |

## License

[MIT](LICENSE).
