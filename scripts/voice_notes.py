"""Score Alexey's raw notes and voice transcripts from telegram-writing-assistant inbox/used.

Keeps only items by Alexey (usernames AlexeyDTC / alexey); drops photo
descriptions (AI-written image analyses), forwarded files, chat exports and
Valeriia's notes. Scores items with >= 120 words.
"""
import re
import statistics
import sys
from pathlib import Path

from common import clean_markdown, slop_score, write_jsonl

SRC = Path.home() / "deslop/src/telegram-writing-assistant/inbox/used"
OUT = "../data/voice/notes.jsonl"
NAME_RE = re.compile(r"^(\d{8})_\d{6}_(AlexeyDTC|alexey)_msg[0-9a-z]+?(_transcript)?\.(md|txt)$")
CYR = re.compile(r"[А-Яа-яЁё]")
LAT = re.compile(r"[A-Za-z]")


def lang(t):
    c, l = len(CYR.findall(t)), len(LAT.findall(t))
    if c + l == 0:
        return "?"
    r = c / (c + l)
    return "ru" if r > 0.6 else "en" if r < 0.2 else "mixed"


def main():
    rows, skipped = [], 0
    for p in sorted(SRC.iterdir()):
        m = NAME_RE.match(p.name)
        if not m:
            skipped += 1
            continue
        text = clean_markdown(p.read_text(encoding="utf-8", errors="replace"))
        w = len(text.split())
        if w < 120:
            continue
        rows.append({"id": f"notes/{p.stem}", "date": m.group(1),
                     "kind": "transcript" if m.group(3) else "text",
                     "lang": lang(text), "words": w, "text": text,
                     "slop": slop_score(text)})
        print(p.name, rows[-1]["slop"], file=sys.stderr, flush=True)
    write_jsonl(OUT, rows)
    print(f"skipped (not Alexey text/transcript): {skipped}; scored >=120 words: {len(rows)}")
    for key in ("kind", "lang"):
        for v in sorted({r[key] for r in rows}):
            sel = [r["slop"] for r in rows if r[key] == v]
            ws = sum(r["words"] for r in rows if r[key] == v)
            print(f"{key}={v}: n={len(sel)} words={ws} median={statistics.median(sel):.3f} "
                  f"<0.2={sum(s < 0.2 for s in sel)} <0.3={sum(s < 0.3 for s in sel)}")
    en = [r for r in rows if r["lang"] == "en"]
    print("en low:", [(r["id"], r["slop"]) for r in en if r["slop"] < 0.3])


if __name__ == "__main__":
    main()
