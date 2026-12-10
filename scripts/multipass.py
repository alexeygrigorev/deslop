"""Iterative rewriting: feed the best rewrite back in for more passes, keep the lowest score.

Usage: python multipass.py --url URL --model NAME --inputs IN.jsonl --out OUT.jsonl [--limit 10] [--passes 3] [--n 4]
"""
import argparse
import json
import statistics
from concurrent.futures import ThreadPoolExecutor

from common import fact_keep, read_jsonl, slop_score, write_jsonl
from rewrite import call


def run_doc(args, extra, row):
    text, history = row["text"], []
    best = {"text": text, "slop": row.get("input_slop") or slop_score(text)}
    for p in range(args.passes):
        with ThreadPoolExecutor(args.n) as ex:
            outs = list(ex.map(lambda _: call(args.url, args.model, best["text"], args.temperature, extra),
                               range(args.n)))
        scored = [{"text": o, "slop": slop_score(o)} for o in outs]
        cand = min(scored, key=lambda s: s["slop"])
        history.append(round(cand["slop"], 3))
        if cand["slop"] < best["slop"]:
            best = cand
        if best["slop"] < args.gate:
            break
    return {"id": row["id"], "input_slop": row.get("input_slop"), "passes": history, "slop": best["slop"],
            "facts": round(fact_keep(row["text"], best["text"]), 2), "output": best["text"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--gate", type=float, default=0.2)
    ap.add_argument("--extra", default='{"min_p": 0.05}')
    args = ap.parse_args()
    extra = json.loads(args.extra)
    rows = read_jsonl(args.inputs)[: args.limit]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda r: run_doc(args, extra, r), rows))
    write_jsonl(args.out, res)
    for r in res:
        print(r["id"], r["input_slop"], "->", r["passes"], "facts", r["facts"])
    s = [r["slop"] for r in res]
    print(f"median {statistics.median(s):.3f}, below {args.gate}: {sum(v < args.gate for v in s)}/{len(s)}, "
          f"facts median {statistics.median(r['facts'] for r in res):.2f}")


if __name__ == "__main__":
    main()
