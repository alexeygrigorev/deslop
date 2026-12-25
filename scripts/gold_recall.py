"""Highlighter vs Alexey's gold marks: does `unslop check` flag the sentences he marked as tells?

For each gold mark (data_gold/alexey_marks.jsonl, labels tell / missed) whose span is found verbatim in a pipeline
post with a matching title, runs the full check on that post (once per post, N runs for the stochastic sampler) and
looks for a flagged sentence that overlaps the span. Reports recall by flag source (detector gain, local score, AI-tell
rule, house-style note) and how much of each post gets flagged. The not-useful mark is a negative: it should not be
flagged by the detector.

Usage (from the repo root):
  uv run --project unslop python scripts/gold_recall.py PIPELINE_POSTS.jsonl OUT.json [--runs 3]
"""
import argparse
import json
import re
from pathlib import Path

from unslop import check as chk

REPO = Path(__file__).resolve().parents[1]
STOP = {"post", "the", "a", "for", "on", "of", "your", "should", "when", "can", "you", "ll", "maven", "lesson", "ai"}


def key(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("posts")
    ap.add_argument("out")
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    gold = [json.loads(l) for l in open(REPO / "data_gold" / "alexey_marks.jsonl", encoding="utf-8")]
    posts = [json.loads(l) for l in open(a.posts, encoding="utf-8")]
    marks, texts = [], {}
    for g in gold:
        if g["label"] not in ("tell", "missed", "not-useful"):
            continue
        cands = [p for p in posts if g["span"] in p["text"]]
        if not cands:
            continue
        p = max(cands, key=lambda p: (len(key(p["title"]) & key(g["post"])), p["title"].startswith("Post")))
        texts[p["id"]] = chk.normalize(p["text"])
        marks.append({**g, "post_id": p["id"], "title": p["title"]})
    print(f"{len(marks)} of {len(gold)} gold marks located in {len(texts)} pipeline posts", flush=True)
    runs = []
    for k in range(a.runs):
        reports = {}
        for pid, t in texts.items():
            reports[pid] = chk.analyze(t)
            r = reports[pid]
            print(f"run {k + 1} {pid[:8]} score {r['score']:.3f} flags {len(r['flagged'])} "
                  f"({r['timing']['total_sec']}s)", flush=True)
        res = []
        for m in marks:
            r, t = reports[m["post_id"]], texts[m["post_id"]]
            s0 = t.index(m["span"])
            s1 = s0 + len(m["span"])
            hit = [f for f in r["flagged"] if f["start"] < s1 and s0 < f["end"]]
            res.append({"span": m["span"], "label": m["label"], "title": m["title"],
                        "sources": sorted({f["source"] for f in hit}),
                        "gain": max([f["gain"] for f in hit], default=0.0),
                        "why": [f["why"] for f in hit]})
        stat = {pid: {"score": r["score"], "saturated": bool(r["saturated"]), "sentences": len(chk.sentences(texts[pid])),
                      **{s: sum(f["source"] == s for f in r["flagged"]) for s in ("detector", "local", "tell", "style")}}
                for pid, r in reports.items()}
        runs.append({"marks": res, "posts": stat})
    Path(a.out).write_text(json.dumps({"runs": runs}, ensure_ascii=False, indent=1), encoding="utf-8")
    pos = [i for i, m in enumerate(marks) if m["label"] in ("tell", "missed")]
    print(f"\n{len(pos)} tell marks, {a.runs} run(s)")
    print("| Run | Flagged by detector gain | by local score | by AI-tell rule | any of the three | only a house-style note | not flagged | Sentences flagged (detector+local+tell) / all |")
    print("|---|---|---|---|---|---|---|---|")
    for k, run in enumerate(runs, 1):
        ms = [run["marks"][i] for i in pos]
        c = lambda s: sum(s in m["sources"] for m in ms)
        strong = sum(bool(set(m["sources"]) & {"detector", "local", "tell"}) for m in ms)
        style = sum(m["sources"] == ["style"] for m in ms)
        fl = sum(p["detector"] + p["local"] + p["tell"] for p in run["posts"].values())
        al = sum(p["sentences"] for p in run["posts"].values())
        print(f"| {k} | {c('detector')}/{len(ms)} | {c('local')}/{len(ms)} | {c('tell')}/{len(ms)} | {strong}/{len(ms)} | {style} | "
              f"{len(ms) - strong - style} | {fl}/{al} |")
    for i, m in enumerate(marks):
        print(f"- [{m['label']}] \"{m['span'][:70]}\" ({m['title'][:45]}): " + "; ".join(
            ",".join(run["marks"][i]["sources"]) or "none" for run in runs))


if __name__ == "__main__":
    main()
