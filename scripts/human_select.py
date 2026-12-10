"""Select human targets: slop < threshold, dedupe, cap any source at 50% of the total.

Usage: python human_select.py OUT.jsonl SCORED.jsonl [SCORED2.jsonl ...] [--max-slop 0.2]
"""
import argparse
import hashlib
import json
import random
import re
import statistics


def h(text):
    return hashlib.md5(re.sub(r"\W+", " ", text.lower())[:400].encode()).hexdigest()


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("scored", nargs="+")
    ap.add_argument("--max-slop", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    rows, seen = [], set()
    for path in args.scored:
        with open(path, encoding="utf-8") as f:
            for l in f:
                r = json.loads(l)
                key = h(r["text"])
                if key in seen:
                    continue
                seen.add(key)
                rows.append(r)

    by_src = {}
    for r in rows:
        by_src.setdefault(r["source"], []).append(r)
    kept = {s: [r for r in rs if r["slop"] < args.max_slop] for s, rs in by_src.items()}

    # cap: no source above 50% of the final set
    rng = random.Random(args.seed)
    counts = {s: len(v) for s, v in kept.items()}
    for s in sorted(counts, key=counts.get, reverse=True):
        others = sum(c for t, c in counts.items() if t != s)
        if counts[s] > others:
            counts[s] = others
    final = []
    for s, v in kept.items():
        rng.shuffle(v)
        final += sorted(v[: counts[s]], key=lambda r: r["id"])

    with open(args.out, "w", encoding="utf-8") as f:
        for r in final:
            f.write(json.dumps({k: r[k] for k in ("id", "source", "text", "words", "slop")},
                               ensure_ascii=False) + "\n")

    print(f"{'source':12} {'scored':>7} {'<thr':>6} {'pass%':>6} {'final':>6}  "
          f"slop p10/p50/p90 (all)   mean words (final)")
    for s, rs in by_src.items():
        sc = [r["slop"] for r in rs]
        fin = [r for r in final if r["source"] == s]
        print(f"{s:12} {len(rs):7} {len(kept[s]):6} {100*len(kept[s])/len(rs):6.1f} {len(fin):6}  "
              f"{q(sc,.1):.3f}/{q(sc,.5):.3f}/{q(sc,.9):.3f}         "
              f"{statistics.mean(r['words'] for r in fin):.0f}")
    fs = [r["slop"] for r in final]
    print(f"total final {len(final)}; final slop p50 {q(fs,.5):.3f} p90 {q(fs,.9):.3f} max {max(fs):.3f}")


if __name__ == "__main__":
    main()
