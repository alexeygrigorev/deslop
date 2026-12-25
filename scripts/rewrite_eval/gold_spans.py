"""Do Alexey's gold-marked tells survive a rewrite? Counts the gold spans (data_gold/alexey_marks.jsonl, labels tell and
missed) that occur verbatim in a source text and are still verbatim in its rewrite.

A weak check: a span can be reworded and keep its pattern, so read the outputs too.
Usage: python scripts/rewrite_eval/gold_spans.py SOURCE.md:REWRITE.md [SOURCE.md:REWRITE.md ...]
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def main():
    gold = [json.loads(l) for l in open(REPO / "data_gold" / "alexey_marks.jsonl", encoding="utf-8")]
    n = k = 0
    for pair in sys.argv[1:]:
        src, out = (Path(x).read_text(encoding="utf-8") for x in pair.split(":"))
        for g in gold:
            if g["label"] in ("tell", "missed") and g["span"] in src:
                n += 1
                still = g["span"] in out
                k += still
                print(f"{'STILL THERE' if still else 'gone       '} {Path(pair.split(':')[0]).stem} | {g['span'][:80]}")
    print(f"{n} gold tell spans in the sources; {k} still verbatim in the rewrites")


if __name__ == "__main__":
    main()
