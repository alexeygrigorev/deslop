"""Build a blind A/B voice-judging pack: our model vs a baseline, with reference texts by Alexey.

For N eval ids, take each run's lowest-slop sample, shuffle which is A and B,
and write a markdown pack for the judge plus a hidden key.
Usage: python voice_judge_pack.py OURS.jsonl BASELINE.jsonl OUT_PREFIX [--n 20]
"""
import argparse
import random

from common import read_jsonl

REFS = [  # Substack sections Alexey wrote that score below 0.2
    "substack/how-to-do-evals-in-2026#6",
    "substack/rebuilding-a-faq-system-for-datatalksclub#2",
    "substack/ai-migrated-my-apps-from-aws-to-vps#7",
]


def best(path):
    out = {}
    for r in read_jsonl(path):
        if r["id"] not in out or r["slop"] < out[r["id"]]["slop"]:
            out[r["id"]] = r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ours")
    ap.add_argument("baseline")
    ap.add_argument("out_prefix")
    ap.add_argument("--n", type=int, default=20)
    args = ap.parse_args()

    ours, base = best(args.ours), best(args.baseline)
    ids = sorted(set(ours) & set(base))
    rng = random.Random(3)
    rng.shuffle(ids)
    ids = ids[: args.n]

    chunks = {r["id"]: r["text"] for r in read_jsonl("../data/voice/substack_chunks_all.jsonl")}
    refs = [chunks[i] for i in REFS if i in chunks]
    if len(refs) < 3:  # fall back to the lowest-scoring chunks
        refs = [r["text"] for r in sorted(read_jsonl("../data/voice/substack_chunks.jsonl"),
                                          key=lambda r: r["slop"])[:3]]

    lines = ["# Reference texts written by Alexey", ""]
    for i, t in enumerate(refs, 1):
        lines += [f"## Reference {i}", "", t, ""]
    lines += ["# Pairs", "", "Each pair is two rewrites of the same draft. Judge only voice: which reads more like "
              "the author of the references (word choice, sentence rhythm, directness, how he explains things)?", ""]
    key = []
    for k, i in enumerate(ids, 1):
        a, b = (ours[i], base[i]) if rng.random() < 0.5 else (base[i], ours[i])
        key.append(f"{k}\t{i}\tA={'ours' if a is ours[i] else 'baseline'}")
        lines += [f"## Pair {k}", "", "### A", "", a["output"], "", "### B", "", b["output"], ""]
    open(args.out_prefix + "_pack.md", "w", encoding="utf-8").write("\n".join(lines))
    open(args.out_prefix + "_key.tsv", "w", encoding="utf-8").write("\n".join(key) + "\n")
    print(f"{len(ids)} pairs -> {args.out_prefix}_pack.md")


if __name__ == "__main__":
    main()
