"""Run `unslop rewrite --version V` over the eval set, one text at a time (skips finished ones).

Usage: python scripts/rewrite_eval/run_rewrite.py OUT_DIR --version v3 [--lane 0 --lanes 2] [--workers 5] [--name v3h] [--model M]
Writes OUT_DIR/<name or version>/<slug>.md, .json and .log.
"""
import argparse
import json
import os
import subprocess
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--version", required=True)
    ap.add_argument("--lane", type=int, default=0)
    ap.add_argument("--lanes", type=int, default=1)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--name", help="output folder name (default: the version), e.g. v3h for a rerun at a later commit")
    ap.add_argument("--model", help="Claude model for the rewrite (default: the CLI's own default)")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    rows = [json.loads(l) for l in open(out / "set.jsonl", encoding="utf-8")]
    dst = out / (a.name or a.version)
    dst.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "__PYVENV_LAUNCHER__")}
    for n, r in enumerate(rows):
        if n % a.lanes != a.lane or (dst / f"{r['slug']}.json").exists():
            continue
        t0 = time.time()
        cmd = ["uv", "run", "unslop", "rewrite", str(out / "texts" / f"{r['slug']}.md"), "--kind", r["kind"],
               "--version", a.version, "--workers", str(a.workers), "--out", str(dst / f"{r['slug']}.md")]
        if a.model:
            cmd += ["--model", a.model]
        with open(dst / f"{r['slug']}.log", "w", encoding="utf-8") as log:
            p = subprocess.run(cmd, cwd=REPO / "unslop", stdout=log, stderr=subprocess.STDOUT, env=env)
        print(f"{time.strftime('%H:%M:%S')} {a.version} {r['slug']} rc={p.returncode} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
