"""Pool of real AI drafts for on-policy sampling (DPO and rejection-sampling rounds).

Writing-assistant articles and podwiki pages, minus every file used in the eval
set, cut into pieces of about MAX_WORDS at paragraph boundaries.
Usage: python build_draft_pool.py SRC_DIR EVAL_JSONL OUT_JSONL
"""
import sys
from pathlib import Path

from common import clean_markdown, read_jsonl, write_jsonl

MAX_WORDS = 450
MIN_WORDS = 150


def pieces(text):
    out, cur, n = [], [], 0
    for para in text.split("\n\n"):
        w = len(para.split())
        if cur and n + w > MAX_WORDS:
            out.append("\n\n".join(cur))
            cur, n = [], 0
        cur.append(para)
        n += w
    if cur:
        out.append("\n\n".join(cur))
    return [p for p in out if len(p.split()) >= MIN_WORDS]


def main(src, eval_path, out):
    src = Path(src)
    eval_paths = {r["path"] for r in read_jsonl(eval_path)}
    files = [("twa", p) for p in (src / "telegram-writing-assistant/articles").rglob("*.md")
             if not p.name.startswith("_") and "_meta" not in p.parts]
    files += [("podwiki", p) for p in (src / "podwiki").rglob("*.md")
              if any(part in {"_wiki", "_podcast_summaries", "_course_wiki"} for part in p.parts)]
    rows = []
    for source, p in sorted(files):
        if str(p) in eval_paths:
            continue
        for i, piece in enumerate(pieces(clean_markdown(p.read_text(encoding="utf-8")))):
            rows.append({"id": f"{source}/{p.stem}#{i}", "source": source, "text": piece})
    write_jsonl(out, rows)
    for source in ("twa", "podwiki"):
        print(source, sum(r["source"] == source for r in rows), "pieces")


if __name__ == "__main__":
    main(*sys.argv[1:])
