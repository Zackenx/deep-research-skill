#!/usr/bin/env python3
"""
mullvad_socks.py — abre um SOCKS5 local a partir de uma config WireGuard da Mullvad.

Uso:
    python mullvad_socks.py up --country us [--index 1] [--port 25344]
    python mullvad_socks.py status
    python mullvad_socks.py down
    python mullvad_socks.py list --country ru

O resto do PC continua no IP normal — só o proxy local passa pelo túnel.

Variáveis de ambiente (opcionais):
    MULLVAD_CONF_DIR              pasta com as configs WireGuard .conf (padrão: ~/mullvad)
    WIREPROXY_BIN                 binário do wireproxy (padrão: procurado no PATH)
    MULLVAD_STATE_DIR             diretório de estado (padrão: ~/.deep-research/mullvad)
    RESEARCH_BLOCKED_COUNTRIES    lista separada por vírgula de países a não usar
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CONF_DIR = Path(os.environ.get("MULLVAD_CONF_DIR", Path.home() / "mullvad"))
WIREPROXY = Path(os.environ.get("WIREPROXY_BIN", shutil.which("wireproxy") or "wireproxy"))
STATE_DIR = Path(os.environ.get("MULLVAD_STATE_DIR", Path.home() / ".deep-research" / "mullvad"))
STATE_FILE = STATE_DIR / "state.json"
DEFAULT_PORT = 25344

BLOCKED_COUNTRIES = {c.strip().lower() for c in os.environ.get("RESEARCH_BLOCKED_COUNTRIES", "").split(",") if c.strip()}

# Ordem de preferência quando o país pedido não existe na lista.
FALLBACK = ["us", "de", "nl", "pl", "tr", "ua", "kz", "hk", "sg", "jp", "gb", "se"]


def die(msg: str, code: int = 1):
    print(f"ERRO: {msg}", file=sys.stderr)
    sys.exit(code)


def available() -> dict[str, list[str]]:
    """country -> [arquivos .conf] (nunca inclui país bloqueado)."""
    if not CONF_DIR.is_dir():
        die(f"pasta de configs não encontrada: {CONF_DIR}")
    out: dict[str, list[str]] = {}
    for f in sorted(CONF_DIR.glob("*.conf")):
        cc = f.name.split("-")[0].lower()
        if cc in BLOCKED_COUNTRIES:
            continue
        out.setdefault(cc, []).append(f.name)
    return out


def parse_conf(path: Path) -> dict[str, dict[str, str]]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    blocks: dict[str, dict[str, str]] = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip().lower()
            blocks.setdefault(current, {})
            continue
        if current and "=" in line:
            k, v = line.split("=", 1)
            blocks[current][k.strip()] = v.strip()
    return blocks


def build_config(conf_path: Path, port: int) -> str:
    b = parse_conf(conf_path)
    iface = b.get("interface", {})
    peer = b.get("peer", {})
    priv = iface.get("PrivateKey")
    pub = peer.get("PublicKey")
    endpoint = peer.get("Endpoint")
    address = iface.get("Address", "")
    if not (priv and pub and endpoint and address):
        die(f"config incompleta: {conf_path.name} (faltam campos de Interface/Peer)")
    addr4 = address.split(",")[0].strip()
    return (
        "[Interface]\n"
        f"Address = {addr4}\n"
        f"PrivateKey = {priv}\n"
        "DNS = 1.1.1.1\n"
        "\n"
        "[Peer]\n"
        f"PublicKey = {pub}\n"
        f"Endpoint = {endpoint}\n"
        "AllowedIPs = 0.0.0.0/0\n"
        "\n"
        "[Socks5]\n"
        f"BindAddress = 127.0.0.1:{port}\n"
        "\n"
        "[http]\n"
        f"BindAddress = 127.0.0.1:{port + 2}\n"
    )


def port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.6)
        return s.connect_ex((host, port)) == 0


def read_state() -> dict:
    if STATE_FILE.is_file():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def write_state(d: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(d, indent=2), encoding="utf-8")


def pid_alive(pid: int) -> bool:
    try:
        if os.name == "nt":
            r = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                capture_output=True, text=True, timeout=10,
            )
            return str(pid) in (r.stdout or "")
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def cmd_up(args) -> int:
    cc = (args.country or "").lower()
    if cc in BLOCKED_COUNTRIES:
        die(f"país '{cc}' bloqueado por configuração (RESEARCH_BLOCKED_COUNTRIES).")

    confs = available()
    if not confs:
        die("nenhuma config .conf disponível")

    # se já está de pé no mesmo país, reaproveita
    st = read_state()
    if st.get("country") == cc and st.get("port") and pid_alive(st.get("pid", -1)) and port_open(st["port"]):
        print(json.dumps({"status": "already-up", **st}))
        return 0

    if cc and cc in confs:
        target = cc
    elif cc:
        # tenta vizinho mais próximo
        target = next((c for c in FALLBACK if c in confs), sorted(confs)[0])
        print(f"AVISO: país '{cc}' indisponível ou bloqueado; usando '{target}'.", file=sys.stderr)
    else:
        target = next((c for c in FALLBACK if c in confs), sorted(confs)[0])

    files = confs[target]
    idx = max(0, min(args.index - 1, len(files) - 1))
    conf_name = files[idx]
    conf_path = CONF_DIR / conf_name

    port = args.port
    # derruba o túnel anterior PRIMEIRO, senão a porta fica ocupada
    # e o script escolhe outra, quebrando quem espera porta fixa.
    cmd_down(silent=True)
    time.sleep(0.5)

    if port_open(port):
        for p in range(port, port + 40):
            if not port_open(p) and not port_open(p + 2):
                port = p
                break
        else:
            die(f"nenhuma porta livre perto de {args.port}")

    cfg_text = build_config(conf_path, port)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    cfg_file = STATE_DIR / f"wg-{target}-{port}.conf"
    cfg_file.write_text(cfg_text, encoding="utf-8")

    log_file = STATE_DIR / f"wireproxy-{target}-{port}.log"
    log = open(log_file, "wb")
    proc = subprocess.Popen(
        [str(WIREPROXY), "-c", str(cfg_file), "-s"],
        stdout=log, stderr=log,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    for _ in range(40):
        time.sleep(0.4)
        if port_open(port):
            break
    else:
        st = {"status": "failed", "log": str(log_file)}
        print(json.dumps(st))
        return 2

    state = {
        "status": "up",
        "pid": proc.pid,
        "country": target,
        "conf": conf_name,
        "port": port,
        "http_port": port + 2,
        "socks": f"socks5h://127.0.0.1:{port}",
        "http": f"http://127.0.0.1:{port + 2}",
        "since": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    write_state(state)
    print(json.dumps(state))
    return 0


def cmd_down(silent: bool = False) -> int:
    st = read_state()
    pid = st.get("pid")
    if pid and pid_alive(pid):
        subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                       capture_output=True, timeout=15)
    # limpeza de órfãos
    subprocess.run(["taskkill", "/F", "/IM", WIREPROXY.name],
                   capture_output=True, timeout=15)
    if STATE_FILE.is_file():
        STATE_FILE.unlink()
    if not silent:
        print(json.dumps({"status": "down"}))
    return 0


def cmd_status(_args) -> int:
    st = read_state()
    if not st:
        print(json.dumps({"status": "down"}))
        return 0
    alive = pid_alive(st.get("pid", -1)) and port_open(st.get("port", 0))
    st["status"] = "up" if alive else "stale"
    if not alive:
        st["warning"] = "processo não responde; rode 'down' e suba de novo"
    print(json.dumps(st))
    return 0


def cmd_list(args) -> int:
    confs = available()
    if args.country:
        cc = args.country.lower()
        if cc in BLOCKED_COUNTRIES:
            print(json.dumps({"error": f"país '{cc}' bloqueado por configuração"}))
            return 1
        print(json.dumps({cc: confs.get(cc, [])}, indent=2))
        return 0
    print(json.dumps({c: len(v) for c, v in sorted(confs.items())}, indent=2))
    return 0


def main() -> int:
    if not WIREPROXY.is_file():
        die(f"wireproxy não encontrado em {WIREPROXY} (defina WIREPROXY_BIN)")

    p = argparse.ArgumentParser(description="SOCKS5 local via config WireGuard (ex.: Mullvad)")
    sub = p.add_subparsers(dest="cmd", required=True)

    up = sub.add_parser("up", help="sobe o túnel")
    up.add_argument("--country", "-c", default="us")
    up.add_argument("--index", "-i", type=int, default=1)
    up.add_argument("--port", "-p", type=int, default=DEFAULT_PORT)
    up.set_defaults(func=cmd_up)

    sub.add_parser("down", help="derruba").set_defaults(func=lambda a: cmd_down())
    sub.add_parser("status", help="estado atual").set_defaults(func=cmd_status)

    ls = sub.add_parser("list", help="lista países/servidores")
    ls.add_argument("--country", "-c", default=None)
    ls.set_defaults(func=cmd_list)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
