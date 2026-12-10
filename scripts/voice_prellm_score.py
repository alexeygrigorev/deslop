"""Score pre-LLM candidates (from voice_prellm_extract.py + voice_stackexchange_fetch.py)."""
import statistics
import sys
from collections import defaultdict

from common import read_jsonl, slop_score, write_jsonl

SRC = "../data/voice/prellm_candidates.jsonl"
OUT = "../data/voice/prellm.jsonl"


def main():
    rows = read_jsonl(SRC)
    for i, r in enumerate(rows):
        r["slop"] = slop_score(r["text"])
        print(i, r["id"], r["slop"], file=sys.stderr, flush=True)
    write_jsonl(OUT, rows)
    by = defaultdict(list)
    for r in rows:
        by[r["source"]].append(r)
    by["ALL"] = rows
    for src, rs in by.items():
        s = sorted(x["slop"] for x in rs)
        print(f"{src}: n={len(s)} words={sum(x['words'] for x in rs)} median={statistics.median(s):.3f} "
              f"<0.1={sum(v < 0.1 for v in s)} <0.2={sum(v < 0.2 for v in s)} "
              f"<0.3={sum(v < 0.3 for v in s)} words<0.2={sum(x['words'] for x in rs if x['slop'] < 0.2)}")


if __name__ == "__main__":
    main()
