"""unslop service: the fixable.py highlighter and the GPU slop scorer behind a small HTTP API.

Runs on pgx2 in the deslop-fixable image (spaCy + torch scorer), host network, next to base Qwen on :8006
(candidate rewrites, LM fluency gate, meaning judge). Models load once; requests run one at a time.

  POST /score {"texts": [...]}                -> {"scores": [...]}
  POST /check {"texts": [...], "opts": {...}} -> {"results": [fixable.py result per text], "sec": ...}
  GET  /health

Started by remote/deploy.sh; clients reach it over ssh (curl on the box), so it listens on localhost only.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, "/srv/unslop/scripts")
import fixable  # noqa: E402
from gpu_score import GpuScorer  # noqa: E402

# fixable.py defaults (non-strict run: rule, LM and YES/NO meaning gates on the local rewrites; the rewrites only
# measure how much a sentence can drop, Claude writes the real fixes)
DEFAULTS = dict(field="text", url="http://localhost:8006/v1", model="qwen35-9b", k=4, top_sents=8, max_units=48,
                max_apply=8, min_gain=fixable.MIN_GAIN, min_step=0.005, min_total=0.0, strict=False, judge_votes=3,
                judge_tries=3, group=8, workers=64, lm_tol=fixable.LM_TOL, no_lm_gate=False, no_meaning_gate=False)
STRICT = dict(min_gain=0.035, min_step=0.03, lm_tol=0.15, min_total=0.05, max_apply=3)

LOCK = threading.Lock()
STATE = {}


def load():
    t = time.time()
    STATE["units"] = fixable.Units()
    STATE["scorer"] = GpuScorer(compile=False)
    STATE["scorer"].score(["warm up the scorer. " * 50])
    STATE["pool"] = ThreadPoolExecutor(DEFAULTS["workers"])
    STATE["guard"] = None
    print(f"loaded in {time.time() - t:.1f}s", flush=True)


def run_check(texts, opts):
    a = dict(DEFAULTS)
    if opts.get("strict"):
        a.update(STRICT)
    a.update({k: v for k, v in opts.items() if k in DEFAULTS})
    args = argparse.Namespace(**a)
    guard = None
    if args.strict:
        if STATE["guard"] is None:
            STATE["guard"] = fixable.StrictGuard()
        guard = STATE["guard"]
    gate = fixable.Gate(args, STATE["pool"], guard=guard)
    rows = [{"id": i, "text": t} for i, t in enumerate(texts)]
    out = []
    for i in range(0, len(rows), args.group):
        res = fixable.process_group(rows[i:i + args.group], args, STATE["units"], STATE["scorer"], STATE["pool"], gate)
        out += res
    return out, gate.counts


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(200, {"ok": True}) if self.path == "/health" else self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            texts = [str(t) for t in req.get("texts", [])]
            t0 = time.time()
            with LOCK:
                if self.path == "/score":
                    res = {"scores": [round(s, 4) for s in STATE["scorer"].score(texts)] if texts else []}
                elif self.path == "/check":
                    results, counts = run_check(texts, req.get("opts") or {})
                    res = {"results": results, "gate": counts}
                else:
                    return self._send(404, {"error": "not found"})
            res["sec"] = round(time.time() - t0, 2)
            self._send(200, res)
        except Exception as ex:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            self._send(500, {"error": f"{type(ex).__name__}: {ex}"})

    def log_message(self, fmt, *a):
        print(f"{time.strftime('%H:%M:%S')} {self.address_string()} {fmt % a}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8010)
    a = ap.parse_args()
    load()
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
