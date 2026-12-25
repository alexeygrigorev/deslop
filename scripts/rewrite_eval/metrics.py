"""Deterministic metrics and the result table for the rewrite eval.

Per text and system: names/numbers/links lost and invented (fix.facts), stylint findings and new ones (per tag, more
than the original has), detector score as written and with commas stripped, the credited gain (holds both ways), words
and words changed. With judge/pairs.jsonl and judge/audit.jsonl it adds the blind pairwise tallies and the audit counts.

Usage (from the repo root): uv run --project unslop python scripts/rewrite_eval/metrics.py OUT_DIR --systems v3 v2 humanizer
Writes OUT_DIR/metrics.json and prints the tables (markdown).
"""
import argparse
import collections
import itertools
import json
import statistics
from pathlib import Path

from unslop import check as chk  # importing unslop puts scripts/ on sys.path
from unslop import fix as fx
from unslop import remote

from common import same_fact_present  # noqa: E402


def tags(text):
    return collections.Counter(f["tag"] for f in remote.stylint(chk.normalize(text)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--systems", nargs="+", default=["v3", "v2", "humanizer"])
    ap.add_argument("--judge-dir", default="judge")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    rows = [json.loads(l) for l in open(out / "set.jsonl", encoding="utf-8")]
    cache = out / "metrics.json"
    M = json.loads(cache.read_text()) if cache.exists() else {}
    for r in rows:
        m = M.setdefault(r["slug"], {})
        orig = chk.normalize(r["text"])
        if "original" not in m:
            s, nc = fx.doc_score2(orig)
            m["original"] = {"score": s, "score_nc": nc, "stylint": dict(tags(orig)), "words": len(orig.split())}
        for sysn in a.systems:
            if sysn in m:
                continue
            new = chk.normalize((out / sysn / f"{r['slug']}.md").read_text(encoding="utf-8"))
            s, nc = fx.doc_score2(new)
            t = tags(new)
            b = m["original"]
            lost = sorted(f for f in fx.facts(orig) if not same_fact_present(f, new))
            inv = sorted(f for f in fx.facts(new) if not same_fact_present(f, orig))
            m[sysn] = {"score": s, "score_nc": nc, "credited": round(max(0.0, min(b["score"] - s, b["score_nc"] - nc)), 4),
                       "stylint": dict(t), "stylint_new": {k: v - b["stylint"].get(k, 0) for k, v in t.items()
                                                           if v > b["stylint"].get(k, 0)},
                       "facts_lost": lost, "facts_invented": inv, "words": len(new.split()),
                       "words_changed": round(fx.words_changed(orig, new), 1)}
            js = out / sysn / f"{r['slug']}.json"
            if js.exists() and "paragraphs" in js.read_text(encoding="utf-8")[:200000]:
                d = json.loads(js.read_text(encoding="utf-8"))
                st = collections.Counter(p["status"] for p in d["paragraphs"])
                modes = collections.Counter(p.get("mode") for p in d["paragraphs"] if p["status"] == "rewritten")
                m[sysn].update({"status": dict(st), "modes": dict(modes), "cost": d["cost"], "sec": d.get("total_sec"),
                                "repairs": sum(p.get("repairs", 0) for p in d["paragraphs"]),
                                "style_repaired": sum(bool(p.get("style_repaired")) for p in d["paragraphs"]),
                                "read_fixed": sum(bool(p.get("read_fixed")) for p in d["paragraphs"]),
                                "read_flagged": sum(len(x["flagged"]) for x in (d.get("read_through") or {}).get("rounds", [])),
                                "stylint_gate": d.get("stylint_gate")})
                if d.get("whole"):  # v4: did the whole-text rewrite ship, or the v3 fallback
                    w = d["whole"]
                    m[sysn]["whole"] = {k: w.get(k) for k in ("status", "reason", "repairs", "style_repairs", "blocks_before", "blocks_after")}
        cache.write_text(json.dumps(M, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"metrics {r['slug']}", flush=True)

    n = len(rows)
    med = statistics.median
    print(f"\nn = {n} texts\n")
    print("| System | Detector median (as written) | < 0.2 | Median with commas stripped | Credited gain, median | Score up (texts) | Stylint findings, total | New stylint findings (texts) | Names/numbers/links lost | invented | Words vs original, median | Words changed, median |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    o = [M[r["slug"]]["original"] for r in rows]
    print(f"| original | {med(x['score'] for x in o):.3f} | {sum(x['score'] < 0.2 for x in o)}/{n} | {med(x['score_nc'] for x in o):.3f} | | | "
          f"{sum(sum(x['stylint'].values()) for x in o)} | | | | 1.00 | |")
    for sysn in a.systems:
        x = [M[r["slug"]][sysn] for r in rows]
        up = sum(v["score"] > b["score"] + 1e-9 for v, b in zip(x, o))
        print(f"| {sysn} | {med(v['score'] for v in x):.3f} | {sum(v['score'] < 0.2 for v in x)}/{n} | {med(v['score_nc'] for v in x):.3f} | "
              f"{med(v['credited'] for v in x):.3f} | {up} | {sum(sum(v['stylint'].values()) for v in x)} | "
              f"{sum(sum(v['stylint_new'].values()) for v in x)} ({sum(bool(v['stylint_new']) for v in x)}) | "
              f"{sum(len(v['facts_lost']) for v in x)} | {sum(len(v['facts_invented']) for v in x)} | "
              f"{med(v['words'] / b['words'] for v, b in zip(x, o)):.2f} | {med(v['words_changed'] for v in x):.0f}% |")

    pj = out / a.judge_dir / "pairs.jsonl"
    if pj.exists():
        P = [json.loads(l) for l in open(pj, encoding="utf-8") if l.strip()]
        print("\n| Pair (X vs Y) | n | Overall X-Y-tie | Natural X-Y-tie | Info X-Y-tie | Items lost X / Y | Items invented X / Y | X shown as A |")
        print("|---|---|---|---|---|---|---|---|")
        for x, y in itertools.combinations(a.systems, 2):
            q = [p for p in P if p["x"] == x and p["y"] == y]
            if not q:
                continue
            t = lambda k: f"{sum(p[k] == x for p in q)}-{sum(p[k] == y for p in q)}-{sum(p[k] == 'tie' for p in q)}"
            c = lambda k, s: sum(len(p[k].get(s) or []) for p in q)
            print(f"| {x} vs {y} | {len(q)} | {t('overall')} | {t('natural')} | {t('info')} | {c('lost', x)} / {c('lost', y)} | "
                  f"{c('invented', x)} / {c('invented', y)} | {sum(p['a'] == x for p in q)}/{len(q)} |")
        for src in sorted({r["source"] for r in rows}):
            sl = {r["slug"] for r in rows if r["source"] == src}
            for x, y in itertools.combinations(a.systems, 2):
                q = [p for p in P if p["x"] == x and p["y"] == y and p["slug"] in sl]
                if q:
                    print(f"  {src}: {x} vs {y} overall {sum(p['overall'] == x for p in q)}-{sum(p['overall'] == y for p in q)}-"
                          f"{sum(p['overall'] == 'tie' for p in q)} (n={len(q)})")
    aj = out / a.judge_dir / "audit.jsonl"
    if aj.exists():
        A = [json.loads(l) for l in open(aj, encoding="utf-8") if l.strip()]
        print("\n| System | Audit: items lost | changed | invented | Texts with no loss, change or invention |")
        print("|---|---|---|---|---|")
        for sysn in a.systems:
            q = [x for x in A if x["system"] == sysn]
            print(f"| {sysn} | {sum(len(x['lost']) for x in q)} | {sum(len(x['changed']) for x in q)} | "
                  f"{sum(len(x['invented']) for x in q)} | {sum(not (x['lost'] or x['changed'] or x['invented']) for x in q)}/{len(q)} |")
    print("\n| System | Blocks rewritten | of them bold / conservative | fell back to the original | unchanged | info repairs | style repaired | read-through flagged / fixed | Claude cost | median sec/text |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for sysn in a.systems:
        x = [M[r["slug"]][sysn] for r in rows if "status" in M[r["slug"]][sysn]]
        if not x:
            continue
        s = lambda k: sum(v["status"].get(k, 0) for v in x)
        print(f"| {sysn} | {s('rewritten')} | {sum(v['modes'].get('bold', 0) for v in x)} / {sum(v['modes'].get('conservative', 0) for v in x)} | "
              f"{s('fallback')} | {s('unchanged')} | {sum(v['repairs'] for v in x)} | {sum(v['style_repaired'] for v in x)} | "
              f"{sum(v.get('read_flagged', 0) for v in x)} / {sum(v.get('read_fixed', 0) for v in x)} | "
              f"${sum(v['cost'] for v in x):.2f} | {med(v['sec'] or 0 for v in x):.0f} |")


if __name__ == "__main__":
    main()
