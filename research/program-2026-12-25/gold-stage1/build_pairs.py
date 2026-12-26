#!/usr/bin/env python3
"""Stage 1 gold-pair builder: gate every working-tier fix output, keep passes.

Reads gold-stage1/inputs/*.md (originals) and gold-stage1/outputs/*.md
(unslop fix outputs). For each pair runs preserve_gate.gate with
max_score=0.18. Writes:
  gold-stage1/results.md   - per-text table (score, per-gate verdicts)
  gold-stage1/gold-pairs.jsonl - accepted pairs only {id, genre, input, target,
                                 input_score, target_score}
Input/target bodies are header-stripped (same rule as the gate).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from preserve_gate import gate, strip_header  # noqa: E402

BASE = Path(__file__).resolve().parent
BASELINES = {}
for idx in ("INDEX-A.md", "INDEX-B.md"):
    for line in (BASE.parent / "bench" / idx).read_text().splitlines():
        if line.startswith("- bench-"):
            name, score = line[2:].split(": ")
            BASELINES[name] = float(score)


def main():
    rows = []
    pairs = []
    for inp in sorted((BASE / "inputs").glob("*.md")):
        out = BASE / "outputs" / inp.name
        src = inp.read_text(encoding="utf-8")
        genre = inp.name.split("-")[1] + "-" + inp.name.split("-")[2] if False else inp.stem.rsplit("-", 1)[0].replace("bench-", "")
        if not out.exists() or out.stat().st_size == 0:
            rows.append((inp.name, BASELINES.get(inp.name), None, "NO OUTPUT", {}))
            continue
        tgt = out.read_text(encoding="utf-8")
        passed, res = gate(src, tgt, max_score=0.18)
        score = res.get("score", {}).get("value")
        failed = [k for k, v in res.items() if v.get("pass") is False]
        rows.append((inp.name, BASELINES.get(inp.name), score,
                     "PASS" if passed else "fail: " + ",".join(failed), res))
        if passed:
            pairs.append({
                "id": inp.stem,
                "genre": genre,
                "input": strip_header(src),
                "target": strip_header(tgt),
                "input_score": BASELINES.get(inp.name),
                "target_score": score,
            })
    with open(BASE / "gold-pairs.jsonl", "w") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    lines = ["# Stage 1 gold-pair build: per-text results", "",
             "| text | baseline | fix score | verdict |",
             "|---|---|---|---|"]
    for name, base, score, verdict, _ in rows:
        lines.append(f"| {name} | {base} | {score} | {verdict} |")
    lines.append("")
    lines.append(f"Accepted gold pairs: {len(pairs)} of {len(rows)} "
                 f"({100.0 * len(pairs) / max(len(rows), 1):.1f}%)")
    (BASE / "results.md").write_text("\n".join(lines) + "\n")
    print(f"pairs {len(pairs)}/{len(rows)}")
    for name, base, score, verdict, _ in rows:
        print(name, base, "->", score, verdict)


if __name__ == "__main__":
    main()
