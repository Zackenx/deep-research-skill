#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Identifica a CAMADA anti-bot de uma URL antes de pesquisar o bypass.

"O site me bloqueia" nao e diagnostico: interstitial de borda, widget Turnstile
embutido e gate do proprio site pedem remedios diferentes, e pesquisar a
camada errada queima a rodada inteira.

Uso:
    python probe_antibot_layer.py https://exemplo.com/login
    python probe_antibot_layer.py URL1 URL2 --json
    python probe_antibot_layer.py URL --no-curl

Saida: por URL, status em cada cliente HTTP, headers de borda, marcadores achados
no corpo e a camada classificada com o remedio correspondente.

Sem dependencias externas. `curl` entra quando existe, para comparar o handshake
TLS do sistema com o do Python (o alvo pode recusar um e aceitar outro).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}

# marcador no corpo -> (camada, o que significa)
MARKERS = [
    ("__cf_chl_opt", "interstitial", "scaffolding de Challenge Page"),
    ("cf-chl-", "interstitial", "scaffolding de Challenge Page"),
    ("Just a moment", "interstitial", "titulo classico da Challenge Page"),
    ("Attention Required", "interstitial", "block page da Cloudflare"),
    ("cf-turnstile", "widget", "widget embutido no app"),
    ("challenges.cloudflare.com", "widget", "origem do widget Turnstile"),
    ("__cf_bm", "telemetria", "bot management; NAO e passe"),
    ("_cfuvid", "telemetria", "sessao de bot management"),
    ("jsd/main.js", "jsd", "JavaScript Detections"),
    ("ddos-guard", "outro-vendor", "DDoS-Guard"),
    ("_Incapsula_", "outro-vendor", "Imperva/Incapsula"),
    ("hcaptcha", "outro-vendor", "hCaptcha"),
    ("recaptcha", "outro-vendor", "reCAPTCHA"),
    ("proofofwork", "gate-site", "exige proof-of-work"),
    ("sentinel", "gate-site", "desafio do proprio site"),
]

SITEKEY = re.compile(r"0x4AAAAAA[A-Za-z0-9_\-]{5,45}")
BORDA_HDRS = ("server", "cf-ray", "cf-mitigated", "cf-cache-status",
              "content-type", "x-powered-by")


def fetch_urllib(url, timeout=25):
    """Le uma URL com o TLS do Python. HTTPError tambem traz corpo."""
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"cliente": "urllib", "status": r.status,
                    "headers": {k.lower(): v for k, v in r.headers.items()},
                    "corpo": r.read().decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"cliente": "urllib", "status": e.code,
                "headers": {k.lower(): v for k, v in e.headers.items()},
                "corpo": e.read().decode("utf-8", "replace")}
    except Exception as e:  # noqa: BLE001
        return {"cliente": "urllib", "erro": (type(e).__name__ + ": " + str(e))[:160]}


def fetch_curl(url, timeout=25):
    """Le a mesma URL com o TLS do sistema, para comparar handshake."""
    if not shutil.which("curl"):
        return None
    out = subprocess.run(
        ["curl", "-sS", "-o", "-", "-w", "\n---META---%{http_code}",
         "--max-time", str(timeout), url,
         "-H", "User-Agent: " + HEADERS["User-Agent"],
         "-H", "Accept: " + HEADERS["Accept"],
         "-H", "Accept-Language: " + HEADERS["Accept-Language"]],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if out.returncode != 0:
        return {"cliente": "curl", "erro": (out.stderr or "falhou").strip()[:160]}
    corpo, _, status = out.stdout.rpartition("\n---META---")
    try:
        status = int(status.strip())
    except ValueError:
        status = 0
    return {"cliente": "curl", "status": status, "headers": {}, "corpo": corpo}


def marcadores(corpo):
    baixo = (corpo or "").lower()
    achados = []
    for marcador, camada, nota in MARKERS:
        if marcador.lower() in baixo:
            achados.append({"marcador": marcador, "camada": camada, "nota": nota})
    return achados


def classificar(status, achados):
    camadas = {a["camada"] for a in achados}
    if "interstitial" in camadas:
        return ("interstitial",
                "cf_clearance e a rota: mesmo IP + MESMA string de UA. "
                "TTL efetivo ~30 min; o Expires do cookie e 1 ano e mente.")
    if "widget" in camadas:
        return ("widget_turnstile",
                "token single-use de ~300 s resolvido no browser. Resolver o widget "
                "NAO emite cf_clearance — colher o cookie nao serve.")
    if "gate-site" in camadas:
        return ("gate_site",
                "o desafio vem do proprio site, nao da borda. Nenhum bypass de "
                "Cloudflare resolve: falta o header que o servidor espera.")
    if status in (403, 429):
        return ("borda_seca",
                "403/429 sem marcador: re-tente com espera antes de rotular. "
                "Se persistir, e fingerprint TLS, nao geobloqueio — troque de fonte.")
    if status and 200 <= status < 300:
        return ("sem_desafio_de_borda",
                "a rota entrega conteudo a cliente HTTP puro. Se ha bloqueio, ele "
                "acontece depois do render, no submit.")
    return ("indefinido", "releia headers e corpo a mao.")


def sondar(url, usar_curl=True):
    resultado = {"url": url, "clientes": [], "sitekeys": [], "achados": [],
                 "borda": {}, "camada": None, "remedio": None}
    principal = fetch_urllib(url)
    resultado["clientes"].append({k: v for k, v in principal.items() if k != "corpo"})
    if usar_curl:
        do_curl = fetch_curl(url)
        if do_curl:
            resultado["clientes"].append(
                {k: v for k, v in do_curl.items() if k != "corpo"})
    corpo = principal.get("corpo") or ""
    resultado["achados"] = marcadores(corpo)
    resultado["sitekeys"] = sorted(set(SITEKEY.findall(corpo)))[:5]
    status = principal.get("status") or 0
    hdr = principal.get("headers") or {}
    resultado["borda"] = {k: hdr[k] for k in BORDA_HDRS if k in hdr}
    resultado["camada"], resultado["remedio"] = classificar(status, resultado["achados"])
    return resultado


def imprimir(resultado):
    print("=" * 72)
    print(resultado["url"])
    for c in resultado["clientes"]:
        if "erro" in c:
            print("  %-8s ERRO  %s" % (c["cliente"], c["erro"]))
        else:
            print("  %-8s %s" % (c["cliente"], c["status"]))
    if resultado.get("borda"):
        print("  headers: " + json.dumps(resultado["borda"], ensure_ascii=False))
    if resultado["sitekeys"]:
        print("  sitekeys: " + ", ".join(resultado["sitekeys"]))
    if resultado["achados"]:
        vistos = set()
        for a in resultado["achados"]:
            chave = (a["marcador"], a["camada"])
            if chave in vistos:
                continue
            vistos.add(chave)
            print("  - %-28s [%s] %s" % (a["marcador"], a["camada"], a["nota"]))
    else:
        print("  marcadores: nenhum")
    print("  => CAMADA: " + str(resultado["camada"]))
    print("     " + str(resultado["remedio"]))


def main(argv):
    alvos = [a for a in argv[1:] if not a.startswith("-")]
    como_json = "--json" in argv
    sem_curl = "--no-curl" in argv
    if not alvos:
        print(__doc__)
        return 2
    resultados = [sondar(u, usar_curl=not sem_curl) for u in alvos]
    if como_json:
        print(json.dumps(resultados, ensure_ascii=False, indent=1))
    else:
        for r in resultados:
            imprimir(r)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
