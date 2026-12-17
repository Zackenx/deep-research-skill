#!/usr/bin/env python3
"""
research_fetch.py — camada de rede da skill deep-research.

Resolve o problema real de pesquisa: metade dos sites bloqueia por User-Agent,
outra parte por geobloqueio, e o resto abre normal. Este script tenta nessa ordem
e para no primeiro que funcionar:

  1. direto com headers de browser   (grátis, resolve a maioria)
  2. via SOCKS5 local                (geobloqueio; usa o túnel se houver config)
  3. nada — reporta bloqueio

Uso:
    python research_fetch.py get URL [URL...] [--proxy-country us] [--json]
    python research_fetch.py batch arquivo.txt [--out saida.jsonl]
    python research_fetch.py probe URL [URL...]

Variáveis de ambiente (opcionais):
    MULLVAD_STATE_DIR             diretório de estado do túnel (padrão: ~/.deep-research/mullvad)
    MULLVAD_SCRIPT                caminho do mullvad_socks.py (padrão: ao lado deste script)
    RESEARCH_BLOCKED_COUNTRIES    lista separada por vírgula de países que o proxy não deve usar
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import os
import random
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

BLOCKED_COUNTRIES = {c.strip().lower() for c in os.environ.get("RESEARCH_BLOCKED_COUNTRIES", "").split(",") if c.strip()}
DEFAULT_SOCKS_PORT = 25344
STATE_DIR = Path(os.environ.get("MULLVAD_STATE_DIR", Path.home() / ".deep-research" / "mullvad"))
TUNNEL_SCRIPT = Path(os.environ.get("MULLVAD_SCRIPT", Path(__file__).resolve().parent / "mullvad_socks.py"))
TIMEOUT = 25

UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
]

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,pt-BR;q=0.8",
    "Accept-Encoding": "gzip, deflate",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Cache-Control": "no-cache",
    "DNT": "1",
}

# hosts que respondem 403 para qualquer IP (anti-bot puro, não vale tentar proxy)
ANTIBOT_HINTS = ("cloudflare", "just a moment", "cf-browser-verification",
                 "access denied", "attention required")


class FetchResult(dict):
    @property
    def ok(self):
        return self.get("status") == 200 and bool(self.get("body"))


def _decompress(raw: bytes, encoding: str) -> bytes:
    enc = (encoding or "").lower()
    try:
        if "gzip" in enc:
            return gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
        if "deflate" in enc:
            return zlib.decompress(raw)
    except Exception:
        return raw
    return raw


def _request_curl(url: str, proxy: str, timeout: int = TIMEOUT) -> FetchResult:
    """urllib não fala SOCKS; curl fala. Usado só na rota de proxy."""
    import subprocess
    started = time.time()
    cmd = [
        "curl", "-sS", "-L", "--compressed",
        "--max-time", str(timeout),
        "--proxy", proxy,
        "-A", random.choice(UAS),
        "-H", "Accept-Language: en-US,en;q=0.9,pt-BR;q=0.8",
        "-w", "\n__META__%{http_code}|%{size_download}|%{url_effective}",
        url,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout + 10)
        out = r.stdout.decode("utf-8", errors="replace")
        if "__META__" in out:
            body, meta = out.rsplit("\n__META__", 1)
            code_s, size_s, final = (meta.split("|") + ["", "", ""])[:3]
            code = int(code_s or 0)
        else:
            body, code, final = out, 0, url
        if code == 0:
            err = r.stderr.decode("utf-8", errors="replace").strip()[:200]
            return FetchResult(url=url, status=0, bytes=0,
                               elapsed=round(time.time() - started, 2),
                               via="proxy", error=f"curl: {err or 'sem resposta'}")
        return FetchResult(url=url, final_url=final, status=code,
                           bytes=len(body.encode()), elapsed=round(time.time() - started, 2),
                           via="proxy", body=body,
                           content_type="", error=None if code == 200 else f"HTTP {code}")
    except subprocess.TimeoutExpired:
        return FetchResult(url=url, status=0, bytes=0,
                           elapsed=round(time.time() - started, 2),
                           via="proxy", error="curl: timeout")
    except Exception as e:
        return FetchResult(url=url, status=0, bytes=0,
                           elapsed=round(time.time() - started, 2),
                           via="proxy", error=f"{type(e).__name__}: {e}")


def _request(url: str, proxy: str | None = None, timeout: int = TIMEOUT,
             retries: int = 2) -> FetchResult:
    """Direto com retry em 403/429 transitório (rate-limit de borda)."""
    res = _request_curl(url, proxy, timeout) if proxy else _request_urllib(url, timeout)
    if proxy:
        return res
    for i in range(retries):
        if res.get("status") not in (403, 429):
            return res
        if is_antibot(res):
            return res
        time.sleep(2.5 * (i + 1) + random.uniform(0, 1.5))
        res = _request_urllib(url, timeout)
    return res


def _request_urllib(url: str, timeout: int = TIMEOUT) -> FetchResult:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ctx),
    )
    req = urllib.request.Request(url, headers={**HEADERS, "User-Agent": random.choice(UAS)})

    started = time.time()
    try:
        with opener.open(req, timeout=timeout) as r:
            raw = r.read()
            body = _decompress(raw, r.headers.get("Content-Encoding", ""))
            text = body.decode(r.headers.get_content_charset() or "utf-8", errors="replace")
            return FetchResult(
                url=url, final_url=r.geturl(), status=r.status,
                bytes=len(body), elapsed=round(time.time() - started, 2),
                via="direct", body=text,
                content_type=r.headers.get("Content-Type", ""),
            )
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")[:4000]
        except Exception:
            pass
        return FetchResult(url=url, status=e.code, bytes=0,
                           elapsed=round(time.time() - started, 2),
                           via="direct",
                           error=f"HTTP {e.code}", body=body)
    except Exception as e:
        return FetchResult(url=url, status=0, bytes=0,
                           elapsed=round(time.time() - started, 2),
                           via="direct",
                           error=f"{type(e).__name__}: {e}")


def is_antibot(res: FetchResult) -> bool:
    """Só é anti-bot quando há marcador explícito. 403 'seco' pode ser geobloqueio."""
    status = res.get("status")
    body = (res.get("body") or "").lower()
    if status == 429:
        return True
    if status in (403, 503):
        markers = ("cloudflare", "just a moment", "cf-browser-verification",
                   "access denied", "attention required", "captcha",
                   "enable javascript and cookies", "checking your browser",
                   "ddos-guard", "ddos guard", "ddg-l10n")
        if any(m in body for m in markers):
            return True
        # 403 com corpo minúsculo/vazio = bloqueio de borda; vale tentar proxy
        return len(body) < 500 and status == 503
    return False


def proxy_url(port: int = DEFAULT_SOCKS_PORT) -> str:
    return f"socks5h://127.0.0.1:{port}"


def proxy_alive(port: int = DEFAULT_SOCKS_PORT) -> bool:
    with socket.socket() as s:
        s.settimeout(0.6)
        return s.connect_ex(("127.0.0.1", port)) == 0


def proxy_country(port: int = DEFAULT_SOCKS_PORT) -> str | None:
    """País do túnel ativo, lido do estado do mullvad_socks.py."""
    try:
        st = json.loads((STATE_DIR / "state.json").read_text(encoding="utf-8"))
        if st.get("port") == port:
            return st.get("country")
    except Exception:
        pass
    return None


def tunnel_ready(port: int = DEFAULT_SOCKS_PORT, tries: int = 8) -> bool:
    """Confirma que o SOCKS encaminha de verdade (porta aberta != túnel pronto)."""
    import subprocess
    for _ in range(tries):
        try:
            r = subprocess.run(
                ["curl", "-s", "-o", os.devnull, "--max-time", "6",
                 "--proxy", proxy_url(port), "https://example.com/"],
                capture_output=True, timeout=12,
            )
            if r.returncode == 0:
                return True
        except Exception:
            pass
        time.sleep(1.2)
    return False


def ensure_proxy(country: str = "us", port: int = DEFAULT_SOCKS_PORT) -> dict:
    """Sobe o túnel se necessário (respeita BLOCKED_COUNTRIES)."""
    cc = (country or "us").lower()
    if cc in BLOCKED_COUNTRIES:
        return {"status": "refused", "reason": "país bloqueado por configuração (RESEARCH_BLOCKED_COUNTRIES)"}
    script = TUNNEL_SCRIPT
    if not script.is_file():
        return {"status": "missing", "reason": f"não achei {script} (defina MULLVAD_SCRIPT)"}
    import subprocess
    r = subprocess.run([sys.executable, str(script), "up", "-c", cc, "-p", str(port)],
                       capture_output=True, text=True, timeout=120)
    try:
        state = json.loads(r.stdout.strip() or "{}")
    except Exception:
        return {"status": "error", "raw": (r.stdout or r.stderr)[:400]}
    if state.get("status") in ("up", "already-up"):
        if not tunnel_ready(port):
            return {"status": "not-ready", "reason": "túnel abriu a porta mas não encaminha"}
    return state


# Ordem de países tentados quando o alvo bloqueia.
PROXY_ROTATION = ["us", "de", "nl", "gb", "pl", "tr", "se", "ca"]


def fetch(url: str, country: str | None = None, allow_proxy: bool = True,
          port: int = DEFAULT_SOCKS_PORT) -> FetchResult:
    """Tenta direto; se falhar, tenta proxy rotacionando países. Para no primeiro 200."""
    direct = _request(url)
    if direct.ok:
        return direct

    if not allow_proxy:
        return direct
    if (country or "").lower() in BLOCKED_COUNTRIES:
        direct["blocked_reason"] = "país do proxy bloqueado por configuração"
        return direct
    if is_antibot(direct):
        direct["blocked_reason"] = "anti-bot (proxy não resolve)"
        return direct

    # monta a fila de países (o pedido primeiro, depois a rotação)
    queue: list[str] = []
    if country:
        queue.append(country.lower())
    for c in PROXY_ROTATION:
        if c not in queue and c not in BLOCKED_COUNTRIES:
            queue.append(c)

    attempts = []
    for cc in queue[:4]:
        cur = proxy_country(port)
        if cur != cc:
            state = ensure_proxy(cc, port)
            if state.get("status") not in ("up", "already-up"):
                attempts.append({"country": cc, "error": state.get("reason") or state.get("status")})
                continue
        res = _request(url, proxy=proxy_url(port))
        res["proxy_country"] = cc
        res["fallback_from"] = direct.get("status")
        if res.ok:
            return res
        attempts.append({"country": cc, "status": res.get("status"), "error": res.get("error")})

    direct["blocked_reason"] = f"todas as rotas falharam ({len(attempts)} países tentados)"
    direct["attempts"] = attempts
    return direct


def strip_html(html: str) -> str:
    """Texto limpo, sem menu/script/style/nav."""
    html = re.sub(r"(?is)<(script|style|noscript|svg|iframe)[^>]*>.*?</\1>", " ", html)
    html = re.sub(r"(?is)<(nav|header|footer|aside)[^>]*>.*?</\1>", " ", html)
    html = re.sub(r"(?is)<!--.*?-->", " ", html)
    html = re.sub(r"(?i)<br\s*/?>", "\n", html)
    html = re.sub(r"(?i)</(p|div|li|tr|h[1-6])>", "\n", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    import html as _h
    text = _h.unescape(text)
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def cmd_get(args) -> int:
    out = []
    for url in args.urls:
        res = fetch(url, country=args.proxy_country, allow_proxy=not args.no_proxy, port=args.port)
        if args.json:
            item = {k: v for k, v in res.items() if k != "body"}
            if res.get("body") and args.include_body:
                item["text"] = strip_html(res["body"])[:args.max_chars]
            out.append(item)
        else:
            print(f"\n=== {url}")
            print(f"    status={res.get('status')} via={res.get('via')} "
                  f"{res.get('bytes',0)}b {res.get('elapsed')}s")
            if res.get("error"):
                print(f"    erro: {res['error']}")
            if res.get("blocked_reason"):
                print(f"    bloqueio: {res['blocked_reason']}")
            if res.get("body") and not args.headers_only:
                txt = strip_html(res["body"])
                print("\n" + txt[:args.max_chars])
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_batch(args) -> int:
    src = Path(args.file)
    urls = [l.strip() for l in src.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]
    out_path = Path(args.out) if args.out else src.with_suffix(".jsonl")
    seen = set()
    with open(out_path, "a", encoding="utf-8") as fh:
        for url in urls:
            key = url.split("#")[0].strip()
            if key in seen:
                continue
            seen.add(key)
            res = fetch(url, country=args.proxy_country, allow_proxy=not args.no_proxy, port=args.port)
            rec = {k: v for k, v in res.items() if k != "body"}
            if res.get("body"):
                rec["text"] = strip_html(res["body"])[:args.max_chars]
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            flag = "OK " if res.ok else ("403" if res.get("status") == 403 else "ERR")
            print(f"{flag} {res.get('status')} {res.get('via'):6s} {url}", flush=True)
    print(f"\nsalvo em: {out_path} ({len(seen)} URLs)")
    return 0


def cmd_probe(args) -> int:
    rows = []
    for url in args.urls:
        r = fetch(url, country=args.proxy_country, allow_proxy=not args.no_proxy, port=args.port)
        rows.append({
            "url": url, "status": r.get("status"), "via": r.get("via"),
            "blocked": r.get("blocked_reason"), "error": r.get("error"),
        })
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Fetch de pesquisa com fallback de proxy SOCKS5")
    p.add_argument("--proxy-country", default="us",
                   help="país do proxy quando necessário")
    p.add_argument("--port", type=int, default=DEFAULT_SOCKS_PORT)
    p.add_argument("--no-proxy", action="store_true", help="nunca usar proxy")

    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("get", help="baixa e mostra o texto")
    g.add_argument("urls", nargs="+")
    g.add_argument("--json", action="store_true")
    g.add_argument("--include-body", action="store_true")
    g.add_argument("--headers-only", action="store_true")
    g.add_argument("--max-chars", type=int, default=4000)
    g.set_defaults(func=cmd_get)

    b = sub.add_parser("batch", help="processa lista de URLs, grava .jsonl")
    b.add_argument("file")
    b.add_argument("--out", default=None)
    b.add_argument("--max-chars", type=int, default=12000)
    b.set_defaults(func=cmd_batch)

    pr = sub.add_parser("probe", help="só classifica status/via de cada URL")
    pr.add_argument("urls", nargs="+")
    pr.set_defaults(func=cmd_probe)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
