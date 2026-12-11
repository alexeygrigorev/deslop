"""Calls to pgx2 over ssh: the unslop service (highlighter + GPU scorer, remote/server.py) and stylint."""
from __future__ import annotations

import json
import os
import re
import subprocess

HOST = os.environ.get("UNSLOP_HOST", "pgx2")
PORT = int(os.environ.get("UNSLOP_PORT", "8010"))
STYLINT = os.environ.get("UNSLOP_STYLINT", "cd ~/deslop/stylint && .venv/bin/stylint --no-next")


class RemoteError(RuntimeError):
    pass


def _ssh(cmd: str, data: bytes, timeout: int) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", HOST, cmd], input=data,
                              capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as ex:
        raise RemoteError(f"ssh {HOST} timed out after {timeout}s") from ex


def call(path: str, payload: dict, timeout: int = 1800) -> dict:
    """POST payload to the unslop service on HOST (curl on the box, so only ssh access is needed)."""
    cmd = (f"curl -s --max-time {timeout} -X POST localhost:{PORT}{path} "
           f"-H 'Content-Type: application/json' --data-binary @-")
    p = _ssh(cmd, json.dumps(payload, ensure_ascii=False).encode(), timeout + 30)
    out = p.stdout.decode("utf-8", "replace").strip()
    if p.returncode != 0 or not out:
        raise RemoteError(f"unslop service on {HOST}:{PORT} did not answer (ssh rc {p.returncode}: "
                          f"{p.stderr.decode(errors='replace').strip()[:300]}). Start it: bash unslop/remote/deploy.sh")
    res = json.loads(out)
    if "error" in res:
        raise RemoteError(f"unslop service: {res['error']}")
    return res


def check(texts: list[str], opts: dict | None = None) -> dict:
    return call("/check", {"texts": texts, "opts": opts or {}})


def score(texts: list[str]) -> list[float]:
    return call("/score", {"texts": texts}, timeout=600)["scores"] if texts else []


FINDING_RE = re.compile(r"^\s+(\d+): \[([\w-]+)\] (.*)$")


def stylint(text: str) -> list[dict]:
    """stylint findings [{line, tag, message}] for text (written to a temp .md file on HOST)."""
    cmd = f"f=$(mktemp --suffix=.md); cat > $f; ({STYLINT} $f); rm -f $f"
    p = _ssh(cmd, text.encode("utf-8"), 300)
    out = []
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        m = FINDING_RE.match(line)
        if m:
            out.append({"line": int(m.group(1)), "tag": m.group(2), "message": m.group(3).strip()})
    if p.returncode not in (0, 1):
        raise RemoteError(f"stylint failed (rc {p.returncode}): {p.stderr.decode(errors='replace')[:300]}")
    return out
