#!/usr/bin/env python3
"""
research_ledger.py — ledger de evidência para a skill deep-research.

Um "slot" é uma sub-pergunta. O ledger registra quais fecharam, com qual fonte,
e onde duas fontes se contradizem. No fim, audita o relatório contra ele:
o que ficou aberto, o que foi coletado e não usado, o que está em contradição.

Uso:
    python research_ledger.py init "pergunta principal" --sub "sub1" --sub "sub2"
    python research_ledger.py add-slot "sub3"
    python research_ledger.py close <id|trecho> --url URL --nota "o que prova" [--fato FATO|INFERENCIA]
    python research_ledger.py contradict <id> --url URL --valor "X" --nota "condição"
    python research_ledger.py open
    python research_ledger.py show
    python research_ledger.py audit relatorio.md
    python research_ledger.py reset

O arquivo vive em cache e é por pesquisa (run).
Diretório: $RESEARCH_LEDGER_DIR (padrão: ~/.deep-research/cache); arquivo <slug>.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

BASE = Path(os.environ.get("RESEARCH_LEDGER_DIR", Path.home() / ".deep-research" / "cache"))
DEFAULT_RUN = BASE / "current.json"


def slug(text: str, n: int = 40) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return (t[:n] or "run")


def resolve(path_arg: str | None, create: bool = False) -> Path:
    if path_arg:
        p = Path(path_arg)
        if not p.is_absolute():
            p = BASE / p
        if p.suffix != ".json":
            p = p.with_suffix(".json")
        return p
    if create:
        BASE.mkdir(parents=True, exist_ok=True)
    return DEFAULT_RUN


def load(path: Path) -> dict:
    if not path.is_file():
        die(f"ledger não existe: {path}\n  rode: research_ledger.py init \"<pergunta>\" --sub \"...\"")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        die(f"ledger corrompido ({path}): {e}")


def save(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def die(msg: str, code: int = 1):
    print(f"ERRO: {msg}", file=sys.stderr)
    sys.exit(code)


def find_slot(data: dict, needle: str) -> dict | None:
    """Acha por id exato ou por trecho do título (case-insensitive)."""
    needle_l = needle.strip().lower()
    for s in data["slots"]:
        if s["id"] == needle:
            return s
    hits = [s for s in data["slots"] if needle_l in s["pergunta"].lower()]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        die(f"'{needle}' casa com {len(hits)} slots: " + ", ".join(s["id"] for s in hits))
    return None


def cmd_init(a) -> int:
    path = resolve(a.run, create=True)
    if path.is_file() and not a.force:
        die(f"ledger já existe: {path}\n  use --force para sobrescrever ou --run <nome> para outro")
    subs = list(a.sub or [])
    if not subs:
        die("informe ao menos um --sub \"<sub-pergunta>\"")
    # Nem tempo nem fontes sao teto: os dois cortavam pesquisa boa.
    # Guardamos so o instante de inicio para reportar quanto levou.
    data = {
        "pergunta": a.pergunta,
        "nivel": a.nivel,
        "criado": time.strftime("%Y-%m-%d %H:%M:%S"),
        "inicio_ts": time.time(),
        "slots": [
            {"id": f"S{i+1}", "pergunta": q, "status": "aberto",
             "fontes": [], "contradicoes": []}
            for i, q in enumerate(subs)
        ],
        "coletado_nao_usado": [],
    }
    save(path, data)
    if path != DEFAULT_RUN:
        print(f"ledger: {path}", file=sys.stderr)
    print(json.dumps({"ok": True, "path": str(path), "slots": len(subs)},
                     ensure_ascii=False))
    return 0


def cmd_budget(a) -> int:
    """Mostra o consumo da pesquisa. Sem tetos: tudo aqui e informativo."""
    path = resolve(a.run)
    data = load(path)

    fontes = sum(len(s["fontes"]) for s in data["slots"])
    inicio = data.get("inicio_ts")
    if inicio:
        minutos = (time.time() - inicio) / 60
    else:
        try:
            inicio_dt = time.strptime(data["criado"], "%Y-%m-%d %H:%M:%S")
            minutos = (time.time() - time.mktime(inicio_dt)) / 60
        except Exception:
            minutos = 0.0

    print(f"  nível      : {data.get('nivel')}")
    print(f"  fontes     : {fontes} coletadas (sem limite)")
    print(f"  tempo      : {minutos:.1f} min decorridos (sem limite)")
    print(f"  slots      : {sum(1 for s in data['slots'] if s['status']=='fechado')}"
          f"/{len(data['slots'])} fechados")

    print(json.dumps({"fontes": fontes, "minutos": round(minutos, 1)},
                     ensure_ascii=False))
    return 0


def cmd_list(a) -> int:
    """Lista todos os ledgers em cache — para achar pesquisa interrompida."""
    BASE.mkdir(parents=True, exist_ok=True)
    arquivos = sorted(BASE.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not arquivos:
        print("  nenhum ledger em " + str(BASE))
        print(json.dumps({"total": 0}, ensure_ascii=False))
        return 0

    linhas = []
    for p in arquivos:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        slots = d.get("slots", [])
        fechados = sum(1 for s in slots if s["status"] == "fechado")
        abertos = [s for s in slots if s["status"] != "fechado"]
        idade_min = (time.time() - p.stat().st_mtime) / 60
        linhas.append({
            "run": p.stem,
            "pergunta": d.get("pergunta", "?")[:60],
            "slots": f"{fechados}/{len(slots)}",
            "faltam": len(abertos),
            "idade_min": round(idade_min),
            "completo": len(abertos) == 0,
        })

    print(f"  {len(linhas)} ledger(s) em {BASE}\n")
    for l in linhas:
        marca = "OK " if l["completo"] else f"{l['faltam']}ab"
        print(f"  [{marca:4s}] {l['run']:24s} {l['slots']:6s} "
              f"{l['idade_min']:>5}min  {l['pergunta']}")
    print(json.dumps({"total": len(linhas),
                      "incompletos": [l["run"] for l in linhas if not l["completo"]]},
                     ensure_ascii=False))
    return 0


def cmd_resume(a) -> int:
    """Retoma de onde parou: o que já está pago e o que falta buscar."""
    path = resolve(a.run)
    data = load(path)

    print("=" * 62)
    print(f"RETOMANDO: {data['pergunta']}")
    print(f"nível {data.get('nivel')} · criado {data.get('criado')}")
    print("=" * 62)

    fechados = [s for s in data["slots"] if s["status"] == "fechado"]
    pendentes = [s for s in data["slots"] if s["status"] != "fechado"]

    if fechados:
        print(f"\nJÁ COLETADO ({len(fechados)}) — NÃO BUSQUE DE NOVO:")
        for s in fechados:
            print(f"  [{s['id']}] {s['pergunta']}")
            for f in s["fontes"]:
                print(f"        {f['tipo']:9s} {f['url']}")
                if f.get("nota"):
                    print(f"                  {f['nota']}")

    if pendentes:
        print(f"\nFALTA BUSCAR ({len(pendentes)}):")
        for s in pendentes:
            print(f"  [{s['id']}] {s['status'].upper():11s} {s['pergunta']}")
            for c in s.get("contradicoes", []):
                print(f"        contradição: {c['valor']} ({c['url']})")
    else:
        print("\n✓ todos os slots fechados — só falta escrever e auditar")

    orc = data.get("orcamento") or {}
    if orc:
        fontes = sum(len(s["fontes"]) for s in data["slots"])
        print(f"\nORÇAMENTO já gasto: {fontes}/{orc.get('fontes_max')} fontes")

    sem_fonte = [s for s in fechados if not s["fontes"]]
    if sem_fonte:
        print(f"\n! {len(sem_fonte)} slot(s) marcados fechados SEM fonte — reabra e confirme")

    print("\n" + "-" * 62)
    print("Próximo passo: buscar apenas os slots pendentes acima.")
    return 0


def cmd_add_slot(a) -> int:
    path = resolve(a.run)
    data = load(path)
    nid = f"S{len(data['slots']) + 1}"
    data["slots"].append({"id": nid, "pergunta": a.pergunta, "status": "aberto",
                          "fontes": [], "contradicoes": []})
    save(path, data)
    print(json.dumps({"ok": True, "id": nid}, ensure_ascii=False))
    return 0


def cmd_close(a) -> int:
    path = resolve(a.run)
    data = load(path)
    slot = find_slot(data, a.slot)
    if not slot:
        die(f"slot não encontrado: {a.slot}")
    for f in slot["fontes"]:
        if f["url"] == a.url:
            # duplicata exata: atualiza a nota em vez de falhar, para o pai poder
            # registrar que re-verificou a fonte e mudou a conclusão
            if a.nota:
                f["nota"] = a.nota
                f["tipo"] = a.fato
                if slot["status"] != "contradito":
                    slot["status"] = "fechado"
                save(path, data)
                print(json.dumps({"ok": True, "id": slot["id"],
                                  "nota_atualizada": True,
                                  "status": slot["status"]}, ensure_ascii=False))
                return 0
            die(f"essa URL já está nesse slot: {a.url}\n"
                f"  para alterar a nota use --nota; para resolver contradição use resolve")
    slot["fontes"].append({
        "url": a.url,
        "nota": a.nota or "",
        "tipo": a.fato,
        "quando": time.strftime("%H:%M:%S"),
    })
    slot["status"] = "fechado"
    save(path, data)
    print(json.dumps({"ok": True, "id": slot["id"], "status": "fechado",
                      "fontes": len(slot["fontes"])}, ensure_ascii=False))
    return 0


def cmd_contradict(a) -> int:
    path = resolve(a.run)
    data = load(path)
    slot = find_slot(data, a.slot)
    if not slot:
        die(f"slot não encontrado: {a.slot}")
    slot["contradicoes"].append({
        "url": a.url, "valor": a.valor, "nota": a.nota or "",
        "resolvida": False,
        "quando": time.strftime("%H:%M:%S"),
    })
    slot["status"] = "contradito"
    save(path, data)
    print(json.dumps({"ok": True, "id": slot["id"], "status": "contradito",
                      "contradicoes": len(slot["contradicoes"])}, ensure_ascii=False))
    return 0


def cmd_resolve(a) -> int:
    """Resolve uma contradição: marca qual valor venceu e por quê, e reabre/fecha o slot.

    Sem isso, `contradito` era estado terminal e a auditoria ficava em REVISAR
    para sempre, mesmo depois de o pai ter desempatado na fonte primária.
    """
    path = resolve(a.run)
    data = load(path)
    slot = find_slot(data, a.slot)
    if not slot:
        die(f"slot não encontrado: {a.slot}")
    pendentes = [c for c in slot["contradicoes"] if not c.get("resolvida")]
    if not pendentes:
        die(f"slot {slot['id']} não tem contradição pendente")
    for c in pendentes:
        c["resolvida"] = True
        c["resolucao"] = a.por or ""
        c["valor_final"] = a.valor_final or ""
        c["resolvido_em"] = time.strftime("%Y-%m-%d %H:%M:%S")

    # volta a fechado se tem fonte, senão aberto
    slot["status"] = "fechado" if slot["fontes"] else "aberto"
    save(path, data)
    print(json.dumps({"ok": True, "id": slot["id"], "status": slot["status"],
                      "resolvidas": len(pendentes)}, ensure_ascii=False))
    return 0


def cmd_open(a) -> int:
    path = resolve(a.run)
    data = load(path)
    abertos = [s for s in data["slots"] if s["status"] != "fechado"]
    for s in abertos:
        print(f"  [{s['id']}] {s['status']:11s} {s['pergunta']}")
    if not abertos:
        print("  nenhum slot aberto")
    print(json.dumps({"abertos": len(abertos), "total": len(data["slots"])},
                     ensure_ascii=False))
    return 0


def cmd_show(a) -> int:
    path = resolve(a.run)
    print(json.dumps(load(path), ensure_ascii=False, indent=2))
    return 0


def normalizar_url(u: str) -> str:
    """Reduz uma URL a uma forma comparável (sem esquema, sem www, sem barra final)."""
    u = u.strip().lower()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    u = u.rstrip("/")
    return u


def url_presente(url: str, texto: str, texto_norm: str) -> bool:
    """Aceita URL completa, sem esquema, sem www, e dentro de markdown [txt](url)."""
    if url in texto:
        return True
    n = normalizar_url(url)
    if n in texto_norm:
        return True
    # último recurso: caminho + host sem esquema
    partes = n.split("/", 1)
    if len(partes) == 2 and partes[1] and partes[1] in texto_norm:
        return True
    return False


def cmd_audit(a) -> int:
    """Audita um relatório (arquivo ou stdin) contra o ledger."""
    path = resolve(a.run)
    data = load(path)

    if a.relatorio == "-":
        texto = sys.stdin.read()
    else:
        rp = Path(a.relatorio)
        if not rp.is_file():
            die(f"relatório não existe: {rp}")
        texto = rp.read_text(encoding="utf-8", errors="replace")
    texto_l = texto.lower()
    texto_norm = normalizar_url(texto_l)

    problemas: list[str] = []

    abertos = [s for s in data["slots"] if s["status"] != "fechado"]
    for s in abertos:
        problemas.append(f"slot {s['id']} {s['status']}: {s['pergunta']}")

    orfas = [s for s in data["slots"] if s["status"] == "fechado" and not s["fontes"]]
    for s in orfas:
        problemas.append(f"slot {s['id']} fechado sem fonte")

    sem_link: list[str] = []
    for s in data["slots"]:
        for f in s["fontes"]:
            if f["url"] and not url_presente(f["url"], texto, texto_norm):
                sem_link.append(f"{s['id']} → {f['url']}")

    contradicoes = [(s["id"], c) for s in data["slots"] for c in s["contradicoes"]]
    pendentes_contra = [(sid, c) for sid, c in contradicoes if not c.get("resolvida")]
    nao_usei = [c for c in pendentes_contra
                if c[1]["valor"].lower() not in texto_l]

    nao_usados = data.get("coletado_nao_usado", [])

    print("=" * 60)
    print(f"AUDITORIA: {data['pergunta']}")
    print(f"nível: {data.get('nivel')}   slots: {len(data['slots'])}")
    print("=" * 60)

    if not problemas:
        print("✓ todos os slots fechados")
    else:
        print(f"✗ {len(problemas)} slot(s) não fechado(s):")
        for p in problemas:
            print(f"   - {p}")

    if sem_link:
        print(f"\n! {len(sem_link)} fonte(s) no ledger que NÃO aparecem no relatório:")
        for s in sem_link[:15]:
            print(f"   - {s}")
        if len(sem_link) > 15:
            print(f"   ... e mais {len(sem_link)-15}")

    if pendentes_contra:
        print(f"\n! {len(pendentes_contra)} contradição(ões) PENDENTE(s):")
        for sid, c in pendentes_contra:
            estado = "AUSENTE DO RELATÓRIO" if c in nao_usei else "citada"
            print(f"   - [{sid}] {c['valor']} ({c['url'][:60]}) → {estado}")
    resolvidas = [(sid, c) for sid, c in contradicoes if c.get("resolvida")]
    if resolvidas:
        print(f"\n✓ {len(resolvidas)} contradição(ões) resolvida(s):")
        for sid, c in resolvidas:
            print(f"   - [{sid}] {c['valor'][:50]} → {c.get('valor_final') or 'resolvida'}")

    if nao_usados:
        print(f"\n- {len(nao_usados)} item(ns) em 'coletado e não usado'")

    print("\n" + "-" * 60)
    veredito = "OK" if not problemas and not sem_link and not nao_usei else "REVISAR"
    print(f"RESULTADO: {veredito}")
    return 0 if veredito == "OK" else 3


def cmd_mark_unused(a) -> int:
    path = resolve(a.run)
    data = load(path)
    data.setdefault("coletado_nao_usado", []).append({"fato": a.fato, "motivo": a.motivo or ""})
    save(path, data)
    print(json.dumps({"ok": True, "total": len(data["coletado_nao_usado"])}, ensure_ascii=False))
    return 0


def cmd_reset(a) -> int:
    path = resolve(a.run)
    if path.is_file():
        path.unlink()
        print(json.dumps({"ok": True, "removido": str(path)}, ensure_ascii=False))
    else:
        print(json.dumps({"ok": True, "nada_a_remover": str(path)}, ensure_ascii=False))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Ledger de evidência para deep-research")
    p.add_argument("--run", default=None,
                   help="nome/arquivo do ledger (padrão: current.json)")

    sub = p.add_subparsers(dest="cmd", required=True)

    i = sub.add_parser("init", help="cria o ledger com as sub-perguntas")
    i.add_argument("pergunta")
    i.add_argument("--sub", action="append", help="sub-pergunta (repita)")
    i.add_argument("--nivel", default="padrão", choices=["rápido", "padrão", "profundo"])
    i.add_argument("--force", action="store_true")
    i.set_defaults(func=cmd_init)

    s = sub.add_parser("add-slot", help="adiciona sub-pergunta")
    s.add_argument("pergunta")
    s.set_defaults(func=cmd_add_slot)

    c = sub.add_parser("close", help="fecha um slot com evidência")
    c.add_argument("slot")
    c.add_argument("--url", required=True)
    c.add_argument("--nota", default="")
    c.add_argument("--fato", default="FATO", choices=["FATO", "INFERENCIA"])
    c.set_defaults(func=cmd_close)

    ct = sub.add_parser("contradict", help="registra contradição em um slot")
    ct.add_argument("slot")
    ct.add_argument("--url", required=True)
    ct.add_argument("--valor", required=True)
    ct.add_argument("--nota", default="")
    ct.set_defaults(func=cmd_contradict)

    rs = sub.add_parser("resolve", help="resolve contradição (desempata e fecha o slot)")
    rs.add_argument("slot")
    rs.add_argument("--valor-final", default="", help="o valor que venceu")
    rs.add_argument("--por", default="", help="por que venceu / como foi verificado")
    rs.set_defaults(func=cmd_resolve)

    sub.add_parser("open", help="lista slots não fechados").set_defaults(func=cmd_open)
    sub.add_parser("show", help="mostra o ledger inteiro").set_defaults(func=cmd_show)
    sub.add_parser("reset", help="apaga o ledger").set_defaults(func=cmd_reset)
    sub.add_parser("budget", help="consumo vs teto (fontes/tempo)").set_defaults(func=cmd_budget)
    sub.add_parser("list", help="todos os ledgers em cache").set_defaults(func=cmd_list)
    sub.add_parser("resume", help="retoma: o que já foi coletado e o que falta").set_defaults(func=cmd_resume)

    u = sub.add_parser("mark-unused", help="registra fato coletado e não usado")
    u.add_argument("fato")
    u.add_argument("--motivo", default="")
    u.set_defaults(func=cmd_mark_unused)

    au = sub.add_parser("audit", help="audita relatório contra o ledger")
    au.add_argument("relatorio", help="caminho do .md ou '-' para stdin")
    au.set_defaults(func=cmd_audit)

    a = p.parse_args()
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
