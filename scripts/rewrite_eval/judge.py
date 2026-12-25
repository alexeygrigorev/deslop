"""Blind pairwise judge and information audit for the rewrite eval.

pairs: for each text and each pair of systems, Claude sees the ORIGINAL and the two rewrites as VERSION A / VERSION B
in a seeded random order (it never sees system names) and answers which is more natural, which keeps the information
better, which is the better rewrite overall, and what each version lost or invented.
audit: for each text and system, one call lists the information items the rewrite lost, changed or invented (the judge
sees one rewrite, no system name).

Usage (from the repo root):
  uv run --project unslop python scripts/rewrite_eval/judge.py pairs OUT_DIR --systems v3 v2 humanizer [--seed 20261225]
  uv run --project unslop python scripts/rewrite_eval/judge.py audit OUT_DIR --systems v3 v2 humanizer
Writes OUT_DIR/judge/pairs.jsonl (with the key) and OUT_DIR/judge/audit.jsonl; finished rows are skipped.
"""
import argparse
import itertools
import json
import random
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from unslop import fix as fx

PAIR = """You compare two rewrites of the same text. The ORIGINAL was drafted with AI and reads like it. The task of each rewrite was: turn it into normal text that reads like a person wrote it, without losing any information, and without changing what kind of text it is (a post stays a post, an article stays an article, same structure and purpose).

Judge three things, each as "A", "B" or "tie":
1. natural: which version reads more like a person wrote it: plain, direct, natural rhythm, no AI tells (staging like "Here's the thing", rhetorical question plus answer, hype, slogans, tidy contrasts, lists of three for rhythm, emoji bullets, bold labels, em dashes, generic closers), and also no stiff, clumsy or broken sentences.
2. info: which version keeps the information of the ORIGINAL better: every fact, number, name, link, example, reason, qualifier, opinion and request to the reader, with nothing invented. Staging, hype and formatting are not information.
3. overall: which version is the better result for the task. Both parts matter: a version that reads well but dropped or invented information failed half of the task, and so did a version that kept everything but still reads like AI or reads stiff.

Also list, for each version, the information items of the ORIGINAL it lost or changed (short phrases) and anything it invented (not in the ORIGINAL). Empty lists are fine. Say "tie" only when you really cannot separate them.

Answer with JSON only, no code fence:
{"natural": "A|B|tie", "info": "A|B|tie", "overall": "A|B|tie", "lost_a": ["..."], "lost_b": ["..."], "invented_a": ["..."], "invented_b": ["..."], "why": "<one or two sentences>"}"""

AUDIT = """You audit a REWRITE of a text against its ORIGINAL. The rewrite was supposed to change the style only and keep all the information.

List every information item of the ORIGINAL that the REWRITE lost (it is gone) or changed (different meaning, number, actor, a stronger or weaker claim, a dropped or added hedge), and every item the REWRITE invented (a detail, reason, example, claim or opinion that the ORIGINAL does not state or clearly imply).
An information item is something a reader learns: a fact, number, date, name, link, example, step, reason, result, condition, qualifier that limits a claim, opinion or judgment of the author, request to the reader. Not information: formatting (bold, emoji, bullets, headings style), staging and announcements ("Here's how", "Let me explain"), hype and emphasis words, rhetorical form, hashtags' order, wording and sentence order. An opinion or punchline counts as kept when the rewrite makes the same point in plain words.
Be complete and strict about real losses and inventions, and do not list style differences.

Answer with JSON only, no code fence:
{"lost": ["<short phrase>"], "changed": ["<short phrase: original -> rewrite>"], "invented": ["<short phrase>"]}"""

LOCK = threading.Lock()


def load(out, systems):
    rows = [json.loads(l) for l in open(out / "set.jsonl", encoding="utf-8")]
    for r in rows:
        r["out"] = {s: (out / s / f"{r['slug']}.md").read_text(encoding="utf-8").strip() for s in systems}
    return rows


def done_keys(path, key):
    if not path.exists():
        return set()
    return {tuple(json.loads(l)[k] for k in key) for l in open(path, encoding="utf-8") if l.strip()}


def append(path, row):
    with LOCK, open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def pairs(a, out):
    rows = load(out, a.systems)
    path = out / a.judge_dir / "pairs.jsonl"
    seen = done_keys(path, ("slug", "x", "y"))
    rng = random.Random(a.seed)
    jobs = []
    for r in rows:  # the order is drawn for every job, finished or not, so a rerun gives the same key
        for x, y in itertools.combinations(a.systems, 2):
            flip = rng.random() < 0.5
            if (r["slug"], x, y) not in seen:
                jobs.append((r, x, y, flip))

    def one(job):
        r, x, y, flip = job
        va, vb = (y, x) if flip else (x, y)
        user = (f"ORIGINAL:\n<<<\n{r['text'].strip()}\n>>>\n\nVERSION A:\n<<<\n{r['out'][va]}\n>>>\n\n"
                f"VERSION B:\n<<<\n{r['out'][vb]}\n>>>")
        res = fx.run_claude_json(PAIR, user, a.model, timeout=600)
        d = res["data"]
        name = {"A": va, "B": vb, "tie": "tie"}
        row = {"slug": r["slug"], "x": x, "y": y, "a": va, "b": vb, "seed": a.seed,
               **{k: name.get(str(d.get(k, "tie")).strip(), "tie") for k in ("natural", "info", "overall")},
               "lost": {va: d.get("lost_a", []), vb: d.get("lost_b", [])},
               "invented": {va: d.get("invented_a", []), vb: d.get("invented_b", [])},
               "why": d.get("why", ""), "raw": d, "cost": res.get("cost")}
        append(path, row)
        print(f"{r['slug']} {x} vs {y} (A={va}): overall {row['overall']}, natural {row['natural']}, info {row['info']}", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(one, jobs))


def audit(a, out):
    rows = load(out, a.systems)
    path = out / a.judge_dir / "audit.jsonl"
    seen = done_keys(path, ("slug", "system"))
    jobs = [(r, s) for r in rows for s in a.systems if (r["slug"], s) not in seen]

    def one(job):
        r, s = job
        user = f"ORIGINAL:\n<<<\n{r['text'].strip()}\n>>>\n\nREWRITE:\n<<<\n{r['out'][s]}\n>>>"
        res = fx.run_claude_json(AUDIT, user, a.model, timeout=600)
        d = res["data"]
        row = {"slug": r["slug"], "system": s, **{k: d.get(k, []) for k in ("lost", "changed", "invented")},
               "cost": res.get("cost")}
        append(path, row)
        print(f"{r['slug']} {s}: lost {len(row['lost'])}, changed {len(row['changed'])}, invented {len(row['invented'])}", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(one, jobs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pairs", "audit"])
    ap.add_argument("out")
    ap.add_argument("--systems", nargs="+", default=["v3", "v2", "humanizer"])
    ap.add_argument("--seed", type=int, default=20261225)
    ap.add_argument("--model")
    ap.add_argument("--judge-dir", default="judge", help="folder for the answers; one per judge model")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    (out / a.judge_dir).mkdir(exist_ok=True)
    (pairs if a.cmd == "pairs" else audit)(a, out)


if __name__ == "__main__":
    main()
