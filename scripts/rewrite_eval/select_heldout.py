"""Pick the held-out rewrite eval set: texts that are not in the dev set (seeded).

One frontier draft per format, 4 pipeline posts (same filters as select_set.py) and one long article.
Usage (from the repo root): python scripts/rewrite_eval/select_heldout.py
Reads data_local/rewrite_eval_v3/inputs and data_local/rewrite_eval_v3/set.jsonl (the dev set), writes
data_local/rewrite_eval_v3_heldout/set.jsonl and texts/. Seed 20261226.
"""
import json, random, re, sys
from pathlib import Path
sys.path.insert(0, "scripts/rewrite_eval")
from select_set import slug, NOTES_RE, VARIANT_RE
inp = Path("data_local/rewrite_eval_v3/inputs"); out = Path("data_local/rewrite_eval_v3_heldout")
dev = {json.loads(l)["id"] for l in open("data_local/rewrite_eval_v3/set.jsonl")}
rng = random.Random(20261226)
load = lambda n: [json.loads(l) for l in open(inp / n, encoding="utf-8") if l.strip()]
rows = []
fr = [r for r in load("inputs_frontier.jsonl") if r["id"] not in dev]
for fmt in sorted({r["format"] for r in fr}):
    r = rng.choice(sorted((r for r in fr if r["format"] == fmt), key=lambda r: r["id"]))
    rows.append({"id": r["id"], "source": "frontier", "format": fmt, "kind": "article" if fmt in ("blog_post", "technical_explainer", "newsletter_section") else "post", "text": r["text"]})
pp = sorted((r for r in load("pipeline_posts.jsonl") if 80 <= len(r["text"].split()) <= 350 and not NOTES_RE.search(r["text"]) and not VARIANT_RE.search(r["text"])), key=lambda r: r["id"])
pp = [r for r in pp if "pipeline/" + slug(r["title"]) + "-" + r["id"][:6] not in dev]
for r in rng.sample(pp, 4):
    rows.append({"id": "pipeline/" + slug(r["title"]) + "-" + r["id"][:6], "source": "pipeline", "format": r["channel"], "kind": "post", "text": r["text"]})
r = next(r for r in load("long_twa.jsonl") if r["id"] == "twa-long/07-source-register-s33-p17")
rows.append({"id": r["id"], "source": "long_twa", "format": "article", "kind": "article", "text": r["text"]})
(out / "texts").mkdir(parents=True, exist_ok=True)
with open(out / "set.jsonl", "w") as f:
    for r in rows:
        r["slug"] = slug(r["id"]); r["words"] = len(r["text"].split())
        (out / "texts" / f"{r['slug']}.md").write_text(r["text"].strip() + "\n")
        f.write(json.dumps(r, ensure_ascii=False) + "\n"); print(r["slug"], r["source"], r["kind"], r["words"])
print(len(rows), "held-out texts, seed 20261226, none in the dev set")
