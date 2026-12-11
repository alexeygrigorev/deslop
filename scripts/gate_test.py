"""Measure the v4 strict meaning gate on labeled v3 fixes (data_local/fx/gate_labels_v3.jsonl).

Each row is a v3 applied fix with a hand label (good / meh / bad) and a group: 'drift' (meaning drift named in the
2026-12-11 rematch), 'slang' (filler/slang named there), 'good9' (the v3 report's good fixes minus 'jot down').
Prints, per row, the guard and judge outcome, then reject rates per group and label.

Usage (pgx2, image deslop-fixable): python gate_test.py LABELS.jsonl --url http://localhost:8006/v1 --model qwen35-9b [--no-judge]
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from fixable import StrictGuard, judge_strict


def passage_of(text, s0, e0):
    a = text.rfind("\n\n", 0, s0)
    b = text.find("\n\n", e0)
    return text[a + 2 if a >= 0 else 0: b if b >= 0 else len(text)].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels")
    ap.add_argument("--url", default="http://localhost:8006/v1")
    ap.add_argument("--model", default="qwen35-9b")
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--judge-all", action="store_true", help="also judge rows the guards reject")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.labels, encoding="utf-8")]
    guard = StrictGuard()
    for r in rows:
        s0, e0 = r["sent_span"]
        span = (r["start"] - s0, r["end"] - s0) if r["granularity"] != "sentence" else None
        r["guard"] = guard(r["sentence"], r["fix"], span, passage_of(r["text"], *r["sent_span"]))
    todo = ([r for r in rows if not r["guard"]] if not a.judge_all else rows) if not a.no_judge else []
    with ThreadPoolExecutor(32) as pool:
        res = list(pool.map(lambda r: judge_strict(a.url, a.model, passage_of(r["text"], *r["sent_span"]),
                                                   r["sentence"], r["fix"]), todo))
    for r, (ok, why) in zip(todo, res):
        r["judge"] = None if ok else why
    for r in rows:
        r["reject"] = bool(r["guard"] or r.get("judge"))
        r["judge_reject"] = bool(r.get("judge"))
        print(f"{r['n']:>2} {r['label']:<4} {r['group']:<5} {'REJECT' if r['reject'] else 'keep  '} "
              f"{str(r['guard'] or '')[:22]:<22} {str(r.get('judge') or '')[:90]:<90} | {r['fix'][:60]}")
    print()
    for key in ("group", "label"):
        vals = sorted({r[key] for r in rows})
        for v in vals:
            xs = [r for r in rows if r[key] == v]
            print(f"{key}={v}: {sum(r['reject'] for r in xs)}/{len(xs)} rejected (guards {sum(bool(r['guard']) for r in xs)}, "
                  f"judge {sum(r['judge_reject'] for r in xs)} of {sum('judge' in r for r in xs)} judged)")
    json.dump([{k: r[k] for k in ("n", "label", "group", "guard", "reject", "fix")} | {"judge": r.get("judge")} for r in rows],
              sys.stderr, ensure_ascii=False)


if __name__ == "__main__":
    main()
