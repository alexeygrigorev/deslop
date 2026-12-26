#!/usr/bin/env python3
"""Select best candidates per source and run preserve_gate (local scorer decides).
Usage: select_and_gate.py SAMPLES_SCORED.jsonl [...] --tag 500 [--limit N] [--offset N]
Writes work/gate-<tag>.jsonl (one row per processed source) and work/pairs-<tag>.jsonl.
Resumable: sources already in gate-<tag>.jsonl are skipped."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "workspace/deslop-program"))
from preserve_gate import gate

ROOT = Path.home() / "workspace/deslop-program/gold-stage2"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
tag = sys.argv[sys.argv.index("--tag") + 1]
limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
offset = int(sys.argv[sys.argv.index("--offset") + 1]) if "--offset" in sys.argv else 0

sources = {}
for line in open(ROOT / "sources/sources.jsonl"):
    r = json.loads(line)
    sources[r["id"]] = r
order = [json.loads(l)["id"] for l in open(ROOT / "sources/sources.jsonl")]

cands = {}
for path in args:
    for line in open(path):
        r = json.loads(line)
        if r.get("slop") is None or not r.get("output"):
            continue
        cands.setdefault(r["id"], []).append(r)
for v in cands.values():
    v.sort(key=lambda r: (abs(r["len_ratio"] - 1.0) > 0.10, r["slop"]))

gate_path = ROOT / f"work/gate-{tag}.jsonl"
done = set()
if gate_path.exists():
    done = {json.loads(l)["id"] for l in open(gate_path)}
todo = [i for i in order if i in cands and i not in done][offset:]
if limit:
    todo = todo[:limit]
print(f"to gate: {len(todo)}", flush=True)

gf = open(gate_path, "a")
pf = open(ROOT / f"work/pairs-{tag}.jsonl", "a")
for n, sid in enumerate(todo, 1):
    src = sources[sid]
    row = {"id": sid, "genre": src["genre"], "stream": src["stream"],
           "source_score_gpu": None, "outcome": "no-candidate-pass", "attempts": []}
    accepted = None
    length_only = False
    for c in cands[sid][:4]:
        if c["slop"] >= 0.30:
            break
        passed, res = gate(src["text"], c["output"], max_score=0.18)
        failed = [k for k, v in res.items() if v.get("pass") is False]
        row["attempts"].append({"model": c.get("model", "?"), "sample": c["sample"],
                                "gpu_score": c["slop"], "len_ratio": c["len_ratio"],
                                "pass": passed, "failed": failed,
                                "local_score": res.get("score", {}).get("value")})
        if passed:
            accepted = c
            row["outcome"] = "accepted"
            break
        if failed == ["length"]:
            length_only = True
    if accepted is not None:
        pf.write(json.dumps({"id": sid, "genre": src["genre"], "stream": src["stream"],
                             "source": src["text"], "target": accepted["output"],
                             "target_model": accepted.get("model", "?"),
                             "target_sample": accepted["sample"]}, ensure_ascii=False) + "\n")
        pf.flush()
    elif length_only:
        row["outcome"] = "length-only"
    gf.write(json.dumps(row, ensure_ascii=False) + "\n")
    gf.flush()
    if n % 25 == 0:
        print(f"gated {n}/{len(todo)}", flush=True)
print("done")
