"""deslop: rewrite a draft into low-slop text with the local model, scored by stylint.

Splits the file into sections of about MAX_WORDS at headings and paragraph
boundaries, samples N rewrites per section, keeps the lowest-slop rewrite that
keeps the section's facts (fact_keep >= MIN_FACTS), then scores the whole result.
Fenced code blocks are passed through unchanged.

Usage: python deslop.py FILE.md [--url URL] [--model NAME] [--n 6] [--out OUT.md]
"""
import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from common import fact_keep, slop_score
from rewrite import call

MAX_WORDS = 450
MIN_FACTS = 0.8
FENCE_RE = re.compile(r"(```.*?```)", re.S)


def sections(text):
    """Split into (kind, text) parts: 'code' blocks verbatim, 'prose' chunks of about MAX_WORDS."""
    parts = []
    for block in FENCE_RE.split(text):
        if not block.strip():
            continue
        if block.startswith("```"):
            parts.append(("code", block))
            continue
        cur, n = [], 0
        for para in block.strip().split("\n\n"):
            w = len(para.split())
            # start a new chunk at a heading or when the chunk is full
            if cur and (n + w > MAX_WORDS or para.lstrip().startswith("#")) and n > 80:
                parts.append(("prose", "\n\n".join(cur)))
                cur, n = [], 0
            cur.append(para)
            n += w
        if cur:
            parts.append(("prose", "\n\n".join(cur)))
    return parts


def best_rewrite(args, extra, chunk):
    with ThreadPoolExecutor(args.n) as ex:
        outs = list(ex.map(lambda _: call(args.url, args.model, chunk, args.temperature, extra), range(args.n)))
    cands = [(slop_score(o), fact_keep(chunk, o), o) for o in outs if o]
    ok = [c for c in cands if c[1] >= MIN_FACTS]
    pool = ok or cands  # if nothing keeps the facts, still return the lowest-slop one, flagged
    s, f, o = min(pool, key=lambda c: c[0])
    return o, s, f, bool(ok)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--url", default="http://localhost:8003/v1")
    ap.add_argument("--model", default="deslop")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--out")
    args = ap.parse_args()
    extra = {"min_p": 0.05}

    text = open(args.file, encoding="utf-8").read()
    out_parts = []
    for kind, chunk in sections(text):
        if kind == "code":
            out_parts.append(chunk)
            continue
        o, s, f, ok = best_rewrite(args, extra, chunk)
        flag = "" if ok else "  [facts below threshold, check by hand]"
        print(f"section: {slop_score(chunk):.3f} -> {s:.3f}, facts {f:.2f}{flag}", file=sys.stderr)
        out_parts.append(o)
    result = "\n\n".join(out_parts) + "\n"
    print(f"document: {slop_score(text):.3f} -> {slop_score(result):.3f}", file=sys.stderr)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(result)
    else:
        sys.stdout.write(result)


if __name__ == "__main__":
    main()
