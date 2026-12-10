"""Build the held-out eval inputs from real AI drafts.

Sources: unedited telegram-writing-assistant articles and podwiki pages.
Each input is cut to about MAX_WORDS at a paragraph boundary.
Usage: python build_eval.py SRC_DIR OUT_JSONL
"""
import random
import sys
from pathlib import Path

from common import clean_markdown, slop_score, take_words, write_jsonl

MAX_WORDS = 450
PER_SOURCE = 30


def collect(paths, source):
    rows = []
    for p in paths:
        text = take_words(clean_markdown(p.read_text(encoding="utf-8")), MAX_WORDS)
        if len(text.split()) < 150:
            continue
        rows.append({"id": f"{source}/{p.stem}", "source": source, "path": str(p), "text": text})
    return rows


def main(src, out):
    src = Path(src)
    twa = [
        p for p in (src / "telegram-writing-assistant/articles").rglob("*.md")
        if not p.name.startswith("_") and "_meta" not in p.parts
    ]
    wiki = [
        p for p in (src / "podwiki").rglob("*.md")
        if any(part in {"_wiki", "_podcast_summaries", "_course_wiki"} for part in p.parts)
    ]
    rng = random.Random(42)
    rows = []
    for source, paths in (("twa", twa), ("podwiki", wiki)):
        cands = collect(sorted(paths), source)
        rng.shuffle(cands)
        rows += cands[:PER_SOURCE]
        print(source, len(paths), "files,", len(cands), "usable")
    for r in rows:
        r["input_slop"] = slop_score(r["text"])
    write_jsonl(out, rows)
    for source in ("twa", "podwiki"):
        s = sorted(r["input_slop"] for r in rows if r["source"] == source)
        print(source, "n", len(s), "median input slop", s[len(s) // 2])


if __name__ == "__main__":
    main(*sys.argv[1:])
