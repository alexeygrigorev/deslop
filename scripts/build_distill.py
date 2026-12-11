"""Build SFT r5 pairs from span-fixer output: draft -> draft with verified fixes applied.

The fixer edits only flagged spans and keeps the rest verbatim, so the model learns local
edits instead of whole rewrites (which dropped substance and invented details).
A pair is kept only if the fixed text keeps every fact, invents none, adds no markdown,
stays within 0.85-1.15 of the draft's length and lowers the score by at least MIN_DROP.
About KEEP_SHARE of drafts with nothing worth fixing become draft -> draft pairs, so the
model also learns to leave good text alone.
Usage: python build_distill.py OUT.jsonl FIXED.jsonl [FIXED.jsonl ...]
"""
import random
import re
import sys

from common import TOKEN_FACT_RE, _is_fact, read_jsonl, same_fact_present, write_jsonl

MIN_DROP = 0.05
KEEP_SHARE = 0.2
SYSTEM = ("Edit this text so it reads like a person wrote it. Change only the phrases and sentences that "
          "read as AI-written: stock phrases, hype, rhetorical set-ups, filler. Keep every other sentence "
          "exactly as it is. Keep every fact, name, number and link, and add none. Do not add headings, "
          "bold or other formatting. Return the full edited text.")
MD_RE = re.compile(r"^\s*#{1,6}\s|\*\*|__|^\s*\*\s|\[[^\]]+\]\(|`|^\s*>", re.M)


def facts(text):
    return {m.group(0).rstrip(".,") for m in TOKEN_FACT_RE.finditer(text) if _is_fact(text, m)} - {""}


def main(out, *paths):
    rows, keep_pool, stats = [], [], {"fixed": 0, "dropped": 0}
    for path in paths:
        for r in read_jsonl(path):
            src, dst = r["text"], r.get("final_text", r["text"])
            if dst == src:
                keep_pool.append({"id": r["id"], "system": SYSTEM, "draft": src, "target": src, "kind": "keep"})
                continue
            fs, fd = facts(src), facts(dst)
            ok = (all(same_fact_present(f, dst) for f in fs)
                  and not [f for f in fd - fs if not same_fact_present(f, src)]
                  and len(MD_RE.findall(dst)) <= len(MD_RE.findall(src))
                  and 0.85 <= len(dst.split()) / max(1, len(src.split())) <= 1.15
                  and (r.get("score_before") or 1) - (r.get("score_after") or 1) >= MIN_DROP)
            if ok:
                rows.append({"id": r["id"], "system": SYSTEM, "draft": src, "target": dst, "kind": "fix"})
                stats["fixed"] += 1
            else:
                stats["dropped"] += 1
    rng = random.Random(3)
    rng.shuffle(keep_pool)
    n_keep = int(len(rows) * KEEP_SHARE / (1 - KEEP_SHARE))
    rows += keep_pool[:n_keep]
    rng.shuffle(rows)
    write_jsonl(out, rows)
    print(f"{stats['fixed']} fix pairs, {min(n_keep, len(keep_pool))} keep pairs, {stats['dropped']} dropped -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
