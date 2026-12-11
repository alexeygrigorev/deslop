"""Actionable slop feedback: concrete replacements that are verified to lower the document score.

1. Rank sentences by how much deleting each one lowers the document score.
2. For the top sentences, sample replacements from the deslop model.
3. Score the whole document with each replacement (GPU scorer); keep a replacement only if it
   lowers the document score by at least MIN_GAIN and keeps the sentence's facts.
4. Apply the best replacement, then move to the next sentence (edits interact).

Usage (pgx1, inside deslop-slopgpu with --network=host):
  python suggest.py IN.jsonl OUT.jsonl --field text --url http://localhost:8004/v1 --model deslop-dpo-r1 [--top 5] [--n 6]
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from common import fact_keep, read_jsonl, write_jsonl
from gpu_score import GpuScorer
from rewrite import call

SENT_RE = re.compile(r"[^.!?\n]+(?:[.!?]+|$)")
MIN_GAIN = 0.02
MIN_WORDS = 5


def sentences(text):
    """(start, end) spans of sentences with at least MIN_WORDS words; code blocks are skipped."""
    spans, in_code = [], False
    pos = 0
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
        elif not in_code:
            for m in SENT_RE.finditer(line):
                s = m.group(0)
                if len(s.split()) >= MIN_WORDS:
                    lead = len(s) - len(s.lstrip())
                    spans.append((pos + m.start() + lead, pos + m.end()))
        pos += len(line) + 1
    return spans


def suggest(text, scorer, args, extra):
    base = scorer.score([text])[0]
    steps = []
    done = set()
    for _ in range(args.top):
        spans = [sp for sp in sentences(text) if text[sp[0]:sp[1]] not in done]
        if not spans:
            break
        # rank sentences by the score drop when deleting them
        drops = scorer.score([text[:s] + text[e:] for s, e in spans])
        ranked = sorted(zip(spans, drops), key=lambda x: x[1])
        (s, e), _ = ranked[0]
        sent = text[s:e]
        done.add(sent)
        with ThreadPoolExecutor(args.n) as ex:
            cands = list(ex.map(lambda _: call(args.url, args.model, sent, 1.0, extra), range(args.n)))
        cands = [c.strip() for c in cands if c and c.strip() and c.strip() != sent
                 and fact_keep(sent, c) >= 0.8 and len(c.split()) <= 2 * len(sent.split()) + 5]
        if not cands:
            continue
        scores = scorer.score([text[:s] + c + text[e:] for c in cands])
        best_c, best_s = min(zip(cands, scores), key=lambda x: x[1])
        if base - best_s < MIN_GAIN:
            continue
        steps.append({"original": sent, "suggestion": best_c, "before": round(base, 4), "after": round(best_s, 4)})
        text = text[:s] + best_c + text[e:]
        base = best_s
    return text, steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--field", default="text")
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--n", type=int, default=6)
    args = ap.parse_args()
    extra = {"min_p": 0.05}
    scorer = GpuScorer()
    rows = read_jsonl(args.inp)
    out = []
    for r in rows:
        start = scorer.score([r[args.field]])[0]
        final, steps = suggest(r[args.field], scorer, args, extra)
        end = scorer.score([final])[0]
        out.append({**{k: v for k, v in r.items() if k != "highlight"}, "score_before": round(start, 4),
                    "score_after": round(end, 4), "suggestions": steps, "edited": final})
        print(f"{r.get('id', '')}: {start:.3f} -> {end:.3f} with {len(steps)} edits", flush=True)
    write_jsonl(args.out, out)


if __name__ == "__main__":
    main()
