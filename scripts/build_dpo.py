"""Build DPO pairs from on-policy samples of the SFT model.

Samples come from rewrite.py (n per input, scored into `slop`, input text in `input`).
- Real drafts (draft pool): chosen = lowest-slop sample below GATE that keeps facts,
  rejected = highest-slop sample above REJECT_MIN.
- Slopified human texts: chosen = the human target, rejected = the highest-slop sample.
Usage: python build_dpo.py OUT_JSONL --real SAMPLES.jsonl --human SAMPLES.jsonl --pairs SFT_PAIRS.jsonl
"""
import argparse
import collections
import random

from common import fact_keep, read_jsonl, write_jsonl
from rewrite import SYSTEM as VOICE_SYSTEM

GATE = 0.2
REJECT_MIN = 0.5
MIN_FACTS = 0.8


def by_id(path):
    groups = collections.defaultdict(list)
    for r in read_jsonl(path):
        if r.get("output") and r.get("slop") is not None:
            groups[r["id"]].append(r)
    return groups


def length_ok(src, out):
    ratio = len(out.split()) / max(1, len(src.split()))
    return 0.6 <= ratio <= 1.4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--real", help="samples on real AI drafts")
    ap.add_argument("--human", help="samples on slopified human drafts")
    ap.add_argument("--pairs", nargs="*", default=[], help="SFT pair files (draft/target) for --human")
    ap.add_argument("--margin", type=float, default=0.0,
                    help="relative mode for real drafts: chosen need not be below GATE, only MARGIN below rejected")
    args = ap.parse_args()

    rows, stats = [], collections.Counter()
    if args.real:
        for rid, samples in by_id(args.real).items():
            src = samples[0]["input"]
            ok = [s for s in samples if length_ok(src, s["output"]) and fact_keep(src, s["output"]) >= MIN_FACTS]
            if args.margin:
                good = ok
                bad = samples
            else:
                good = [s for s in ok if s["slop"] < GATE]
                bad = [s for s in samples if s["slop"] > REJECT_MIN]
            if not good or not bad:
                stats["real_skipped"] += 1
                continue
            chosen = min(good, key=lambda s: s["slop"])
            rejected = max(bad, key=lambda s: s["slop"])
            if rejected["slop"] - chosen["slop"] < max(args.margin, 1e-9):
                stats["real_skipped"] += 1
                continue
            rows.append({"id": rid, "kind": "real", "system": VOICE_SYSTEM, "prompt": src,
                         "chosen": chosen["output"], "rejected": rejected["output"],
                         "chosen_slop": chosen["slop"], "rejected_slop": rejected["slop"]})
            stats["real"] += 1
    if args.human:
        targets = {}
        for path in args.pairs:
            for p in read_jsonl(path):
                targets[p["draft"]] = p
        for rid, samples in by_id(args.human).items():
            src = samples[0]["input"]
            pair = targets.get(src)
            bad = [s for s in samples if s["slop"] > REJECT_MIN]
            if pair is None or not bad:
                stats["human_skipped"] += 1
                continue
            voice = "~" in pair["id"]
            rows.append({"id": rid, "kind": "voice" if voice else "human",
                         "system": VOICE_SYSTEM if voice else None, "prompt": src,
                         "chosen": pair["target"], "rejected": max(bad, key=lambda s: s["slop"])["output"]})
            stats["voice" if voice else "human"] += 1
    for r in rows:
        if r["system"] is None:
            del r["system"]
    random.Random(9).shuffle(rows)
    write_jsonl(args.out, rows)
    print(dict(stats), "total", len(rows))


if __name__ == "__main__":
    main()
