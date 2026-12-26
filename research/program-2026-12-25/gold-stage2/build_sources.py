#!/usr/bin/env python3
"""Assemble stage-2 source corpus: fleet-1000 + Mira-143 + working tier 40 + draft_pool.
Output: sources.jsonl {id, genre, stream, text} interleaved round-robin by genre."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "workspace/deslop-program"))
from preserve_gate import strip_header

ROOT = Path.home() / "workspace/deslop-program"
OUT = ROOT / "gold-stage2/sources/sources.jsonl"
groups = {}  # genre -> list of (stream, text)

def add(genre, stream, text):
    text = text.strip()
    if len(text.split()) < 50:
        return
    groups.setdefault(genre, []).append((stream, text))

# fleet (hetzner bench1000 sync)
for f in sorted((ROOT / "gold-stage2/sources/fleet").glob("gen-*.md")):
    raw = f.read_text(encoding="utf-8")
    m = re.search(r"^Genre:\s*(.+)$", raw, re.M)
    genre = m.group(1).strip() if m else f.stem.split("-")[2]
    add(genre, "fleet", strip_header(raw))
# mira 143
for f in sorted((ROOT / "bench1000").glob("gen-mira-*.md")):
    parts = f.stem.split("-")  # gen-mira-<genre...>-nnn
    genre = "-".join(parts[2:-1])
    add(genre, "mira", strip_header(f.read_text(encoding="utf-8")))
# working tier 40 (explicit list from bench-tiers.md)
working = """blog-howto:01,04,05,06 blog-opinion:01,04,05,06 course-lesson:01,04,05,06
email-newsletter:02,04,05,06 faq-answer:01,04,05,06 linkedin-post:01,04,05,06
marketing-landing:01,02,05,06 report-summary:03,04,05,06 technical-docs:03,04,05,06
wiki-definition:03,04,05,06"""
for chunk in working.split():
    genre, nums = chunk.split(":")
    for n in nums.split(","):
        f = ROOT / f"bench/bench-{genre}-{n}.md"
        add(genre, "working-tier", strip_header(f.read_text(encoding="utf-8")))
# draft pool (real AI drafts, pgx1)
for line in open(ROOT / "gold-stage2/sources/draft_pool.jsonl"):
    r = json.loads(line)
    add(f"draft-{r['source']}", "draft-pool", r["text"])

# round-robin interleave by genre for a representative first-500
genres = sorted(groups)
rows, i = [], 0
while any(groups[g] for g in genres):
    for g in genres:
        if groups[g]:
            stream, text = groups[g].pop(0)
            i += 1
            rows.append({"id": f"s2-{i:05d}", "genre": g, "stream": stream, "text": text})
with open(OUT, "w") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
from collections import Counter
print("total sources:", len(rows))
print(Counter(r["stream"] for r in rows))
print(Counter(r["genre"] for r in rows))
