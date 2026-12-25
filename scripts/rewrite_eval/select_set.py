"""Pick the rewrite eval set (seeded): frontier drafts, pipeline posts and long articles.

Inputs (copied from pgx2 ~/deslop/data): eval/inputs_frontier.jsonl (30 Claude Opus drafts, 5 formats x 6),
pipeline_posts.jsonl (154 DataOps promotion units), long_twa.jsonl (5 long writing-assistant articles).
Output: OUT/set.jsonl (id, source, kind, words, text) and OUT/texts/<slug>.md.

Usage: python scripts/rewrite_eval/select_set.py IN_DIR OUT_DIR [--seed 20261225]
"""
import argparse
import json
import random
import re
from pathlib import Path

NOTES_RE = re.compile(r"^(?:Angle|Source idea|Do not approve|Teaser text not written)", re.M)
VARIANT_RE = re.compile(r"^(?:LinkedIn|X thread \d+|X|Twitter|Telegram|Bluesky|Mastodon|Threads|Slack)\s*:?\s*$", re.M | re.I)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=20261225)
    ap.add_argument("--per-format", type=int, default=2)
    ap.add_argument("--pipeline", type=int, default=8)
    ap.add_argument("--articles", nargs="*", default=["twa-long/community-observations", "twa-long/ai-engineer-role-survey"])
    a = ap.parse_args()
    rng = random.Random(a.seed)
    load = lambda n: [json.loads(l) for l in open(Path(a.inp) / n, encoding="utf-8") if l.strip()]
    rows = []
    fr = load("inputs_frontier.jsonl")
    for fmt in sorted({r["format"] for r in fr}):
        pool = sorted((r for r in fr if r["format"] == fmt), key=lambda r: r["id"])
        for r in rng.sample(pool, a.per_format):
            kind = "article" if fmt in ("blog_post", "technical_explainer", "newsletter_section") else "post"
            rows.append({"id": r["id"], "source": "frontier", "format": fmt, "kind": kind, "text": r["text"]})
    pp = [r for r in load("pipeline_posts.jsonl")
          if 80 <= len(r["text"].split()) <= 350 and not NOTES_RE.search(r["text"]) and not VARIANT_RE.search(r["text"])]
    pp.sort(key=lambda r: r["id"])
    n_pool = len(pp)
    for r in rng.sample(pp, a.pipeline):
        rows.append({"id": "pipeline/" + slug(r["title"]) + "-" + r["id"][:6], "source": "pipeline",
                     "format": r["channel"], "kind": "post", "text": r["text"]})
    for r in load("long_twa.jsonl"):
        if r["id"] in a.articles:
            rows.append({"id": r["id"], "source": "long_twa", "format": "article", "kind": "article", "text": r["text"]})
    out = Path(a.out)
    (out / "texts").mkdir(parents=True, exist_ok=True)
    with open(out / "set.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            r["slug"] = slug(r["id"])
            r["words"] = len(r["text"].split())
            (out / "texts" / f"{r['slug']}.md").write_text(r["text"].strip() + "\n", encoding="utf-8")
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{r['slug']:64s} {r['source']:9s} {r['format']:20s} {r['kind']:8s} {r['words']}")
    print(f"{len(rows)} texts, seed {a.seed}; pipeline pool after filters: {n_pool}")


if __name__ == "__main__":
    main()
