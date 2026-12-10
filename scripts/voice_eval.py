"""Stylometric voice check (Burrows' Delta on function-word frequencies).

For each output, compare its Delta distance to Alexey's texts with its distance to
generic human text (the human target corpus). Reports the share of outputs that
sit closer to Alexey, plus mean distances. Topic words barely matter because only
the most frequent words are used.
Usage: python voice_eval.py RUN.jsonl [RUN.jsonl ...] [--field output]
"""
import argparse
import collections
import math
import random
import re
import statistics

from common import read_jsonl

N_WORDS = 150
WORD_RE = re.compile(r"[a-z']+")


def words(text):
    return WORD_RE.findall(text.lower())


def freqs(text, vocab):
    w = words(text)
    c = collections.Counter(w)
    n = max(1, len(w))
    return [c[v] / n for v in vocab]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--field", default="output")
    args = ap.parse_args()

    voice = [r["text"] for r in read_jsonl("../data/targets_voice.jsonl")][::4]  # unique texts
    human = [r["text"] for r in read_jsonl("../data/targets_human_r1_part0.jsonl")]
    random.Random(0).shuffle(human)
    human = human[: len(voice) * 4]

    counts = collections.Counter()
    for t in voice + human:
        counts.update(words(t))
    vocab = [w for w, _ in counts.most_common(N_WORDS)]

    ref = [freqs(t, vocab) for t in voice + human]
    mu = [statistics.mean(col) for col in zip(*ref)]
    sd = [statistics.pstdev(col) or 1e-9 for col in zip(*ref)]

    def z(text):
        return [(f - m) / s for f, m, s in zip(freqs(text, vocab), mu, sd)]

    def centroid(texts):
        return [statistics.mean(col) for col in zip(*(z(t) for t in texts))]

    c_voice, c_human = centroid(voice), centroid(human)

    def delta(zv, c):
        return sum(abs(a - b) for a, b in zip(zv, c)) / len(c)

    for run in args.runs:
        rows = [r for r in read_jsonl(run) if r.get(args.field)]
        dv, dh = [], []
        for r in rows:
            zv = z(r[args.field])
            dv.append(delta(zv, c_voice))
            dh.append(delta(zv, c_human))
        closer = sum(a < b for a, b in zip(dv, dh))
        print(f"{run}: n={len(rows)} closer to Alexey {closer}/{len(rows)} "
              f"({closer / max(1, len(rows)):.0%}), delta voice {statistics.mean(dv):.3f}, "
              f"delta human {statistics.mean(dh):.3f}")


if __name__ == "__main__":
    main()
