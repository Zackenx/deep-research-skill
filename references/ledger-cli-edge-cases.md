# Ledger CLI — casos de borda

Detalhe que não cabe no `SKILL.md`: como fechar muitos slots sem perder chamada por quoting, por
falha silenciosa do `close --nota` ou por id errado. Vale para os três níveis de pesquisa.

## 1. `--nota` quebra o shell

Nota com apóstrofo, `$`, `->`, parênteses ou acento na mesma string derruba o comando
(`unexpected EOF while looking for matching '`) — e quando o encadeamento tem vários comandos, a
chamada inteira se perde. Não tente escapar à mão: monte a lista em Python e chame o CLI por
`subprocess.run` com argumentos separados (sem shell).

```python
import subprocess, sys
LEDGER = "scripts/research_ledger.py"   # caminho do script neste repositório
BASE = [sys.executable, LEDGER, "--run", "<slug>"]

slots = [("S1", "https://...", "o que essa fonte prova"), ("S2", "https://...", "...")]
for slot, url, nota in slots:
    subprocess.run(BASE + ["close", slot, "--url", url, "--nota", nota], check=False)
```

20 slots fecham em ~2 s. Rode de um `.py` salvo ou de heredoc **citado** (`python - <<'PY'`), cujo
corpo o shell não expande — `<<PY` sem aspas interpola `$` e backticks e é aí que quebra.

## 2. `close --nota` falha com exit ≠ 0 e `stderr` vazio

Acontece com nota longa ou densa (`$`, `->`, parênteses e acento juntos). Não há mensagem para
diagnosticar e reenviar a mesma nota queima chamada. Grave a nota direto no JSON do ledger:

```python
import json, shutil
p = "<RESEARCH_LEDGER_DIR>/<slug>.json"   # mesmo caminho que o CLI imprime em `list`
shutil.copy2(p, p + ".bak")
d = json.load(open(p, encoding="utf-8"))
slot = next(s for s in d["slots"] if s["id"] == "S7")
slot["fontes"][0]["nota"] = "texto com $, (parênteses) e acentuação"
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
```

O `audit` lê o arquivo — a nota entra igual, e o slot continua `fechado`.

## 3. `add-slot` continua a série; não inventa prefixo

O `init` cria `S1..Sn`. Cada `add-slot` devolve o próximo id na mesma série: com 10 subs no
`init`, o primeiro slot local é `S11` — **não** `L1`. `close L1` responde `ERRO: slot não
encontrado` e queima a chamada. Use sempre o `id` que o comando devolve no JSON.

```python
r = subprocess.run(BASE + ["add-slot", pergunta], capture_output=True, text=True)
novo_id = json.loads(r.stdout)["id"]      # ex.: "S11"
```

## 4. Erro de comando pode ser sucesso parcial

Boa parte dos `close`/`contradict` que saem ≠ 0 **já gravou** o slot. Antes de repetir, rode
`show`/`open` e confira o estado; reenviar às cegas duplica fonte no slot. Se duplicou ou a URL
saiu errada, não existe comando de remoção: edite o JSON (item 2, mesma receita) e rode `audit`
de novo.
