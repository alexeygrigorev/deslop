"""Score substack posts at chunk level; keep chunks below 0.2 as voice targets.

Chunks: ## sections; sections over 450 words split into ~300-450-word paragraph
groups; pieces under 150 words merge into the next piece of the same post.
"""
import re
import statistics
import sys
from collections import Counter

from common import read_jsonl, slop_score, write_jsonl

SRC = "../data/substack.jsonl"
ALL_OUT = "../data/voice/substack_chunks_all.jsonl"
OUT = "../data/voice/substack_chunks.jsonl"


def words(t):
    return len(t.split())


def split_groups(section, lo=300, hi=450):
    paras = [p for p in section.split("\n\n") if p.strip()]
    out, cur, n = [], [], 0
    for p in paras:
        w = words(p)
        if cur and n + w > hi and n >= lo // 2:
            out.append("\n\n".join(cur))
            cur, n = [], 0
        cur.append(p)
        n += w
        if n >= lo:
            out.append("\n\n".join(cur))
            cur, n = [], 0
    if cur:
        if out and n < 150:
            out[-1] += "\n\n" + "\n\n".join(cur)
        else:
            out.append("\n\n".join(cur))
    return out


def chunk_post(text):
    sections = re.split(r"\n(?=#{1,3} )", text)
    pieces = []
    for s in sections:
        pieces.extend(split_groups(s) if words(s) > 450 else [s])
    merged, buf = [], ""
    for p in pieces:
        buf = (buf + "\n\n" + p).strip() if buf else p
        if words(buf) >= 150:
            merged.append(buf)
            buf = ""
    if buf:
        if merged and words(buf) < 150:
            merged[-1] += "\n\n" + buf
        else:
            merged.append(buf)
    return merged


def main():
    rows = read_jsonl(SRC)
    out = []
    for r in rows:
        for i, c in enumerate(chunk_post(r["text"])):
            out.append({"id": f"{r['id']}#{i}", "post_id": r["id"], "title": r["title"],
                        "date": r["date"], "words": words(c), "text": c,
                        "slop": slop_score(c)})
        print(r["id"], len(out), file=sys.stderr, flush=True)
    write_jsonl(ALL_OUT, out)
    low = [c for c in out if c["slop"] < 0.2]
    write_jsonl(OUT, low)
    s = [c["slop"] for c in out]
    print(f"chunks {len(out)} words {sum(c['words'] for c in out)} median {statistics.median(s):.3f}")
    for t in (0.1, 0.2, 0.3, 0.5):
        sel = [c for c in out if c["slop"] < t]
        print(f"<{t}: {len(sel)} chunks, {sum(c['words'] for c in sel)} words, "
              f"{len({c['post_id'] for c in sel})} posts")
    for pid, n in Counter(c["post_id"] for c in low).most_common():
        print(f"  {n:3d} {pid}")


if __name__ == "__main__":
    main()
