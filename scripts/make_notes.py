"""Make notes -> text training pairs: extract plain notes from each low-slop target.

Pairs whose notes miss the target's facts (fact_keep(target, notes) < MIN_FACTS) are
dropped later in build_sft, or the model learns to invent details.
Usage: python make_notes.py --url URL --model M --inputs TARGETS.jsonl --out PAIRS.jsonl [--workers 32]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor

from common import fact_keep, read_jsonl, write_jsonl
from notes_test import notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=32)
    args = ap.parse_args()
    rows = read_jsonl(args.inputs)

    def one(r):
        try:
            return notes(args.url, args.model, r["text"])
        except Exception as e:  # one failed request should not kill a long run
            print("request failed:", e)
            return None

    with ThreadPoolExecutor(args.workers) as ex:
        outs = list(ex.map(one, rows))
    pairs = [{"id": r["id"], "source": r.get("source", ""), "kind": r.get("kind", ""), "draft": n,
              "draft_slop": 1.0, "target": r["text"], "target_slop": r["slop"],
              "notes_facts": round(fact_keep(r["text"], n), 3)}
             for r, n in zip(rows, outs) if n]
    write_jsonl(args.out, pairs)
    ok = sum(p["notes_facts"] >= 0.8 for p in pairs)
    print(f"{len(pairs)} notes, {ok} keep >= 0.8 of the target's facts")


if __name__ == "__main__":
    main()
