"""Compare runs on the prose subset of the eval inputs.

Keeps inputs that read as AI (input_slop >= 0.5) and are mostly prose (at least
60% of words in paragraph lines, not list items, headings or link lines).
Usage: python eval_report.py INPUTS.jsonl RUN.jsonl [RUN.jsonl ...]
"""
import collections
import statistics
import sys

from common import fact_keep, read_jsonl


def prose_share(text):
    total = prose = 0
    for line in text.splitlines():
        n = len(line.split())
        total += n
        s = line.strip()
        if s and not s.startswith(("-", "*", "#", "|", ">", "http")) and not s[:3].rstrip(".").isdigit():
            prose += n
    return prose / max(1, total)


def main(inputs, *runs):
    inp = {r["id"]: r for r in read_jsonl(inputs)}
    keep = {i for i, r in inp.items() if r["input_slop"] >= 0.5 and prose_share(r["text"]) >= 0.6}
    print(f"prose subset: {len(keep)}/{len(inp)} inputs")
    for run in runs:
        groups = collections.defaultdict(list)
        for r in read_jsonl(run):
            if r["id"] in keep:
                groups[r["id"]].append(r)
        single = [g[0]["slop"] for g in groups.values()]
        best = [min(g, key=lambda r: r["slop"]) for g in groups.values()]
        facts = [fact_keep(inp[b["id"]]["text"], b["output"]) for b in best]
        print(f"{run}: n={len(groups)} single median {statistics.median(single):.3f} "
              f"<0.2 {sum(s < 0.2 for s in single)} | best-of-{len(next(iter(groups.values())))} median "
              f"{statistics.median(b['slop'] for b in best):.3f} <0.2 {sum(b['slop'] < 0.2 for b in best)} "
              f"| facts {statistics.median(facts):.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
