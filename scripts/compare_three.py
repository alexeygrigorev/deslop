"""Score original / deslop / humanizer side by side: slop, facts, invention, length, added markdown.

Usage: python compare_three.py THREE_WAY.jsonl OUT.json
"""
import json
import re
import statistics as st
import sys

from common import TOKEN_FACT_RE, _is_fact, read_jsonl, same_fact_present, slop_score

MD = re.compile(r"^\s*#{1,6}\s|\*\*|__|^\s*\*\s|\[[^\]]+\]\(|`|^\s*>", re.M)
SIDES = ("original", "deslop", "humanizer")


def facts(t):
    return {m.group(0).rstrip(".,") for m in TOKEN_FACT_RE.finditer(t) if _is_fact(t, m)} - {""}


def main(src, dst):
    out = []
    for r in read_jsonl(src):
        o = r["original"]
        fo = facts(o)
        res = {"id": r["id"], "source": r["source"], "title": r["title"]}
        for k in SIDES:
            t = r[k]
            ft = facts(t)
            res[k] = {"slop": slop_score(t), "words": len(t.split()),
                      "missing": sum(not same_fact_present(f, t) for f in fo),
                      "invented": sum(not same_fact_present(f, o) for f in ft - fo),
                      "md_added": max(0, len(MD.findall(t)) - len(MD.findall(o))), "changed": t != o}
        out.append(res)
    json.dump(out, open(dst, "w"))
    for source in ("frontier", "pipeline"):
        rs = [x for x in out if x["source"] == source]
        print(f"== {source} (n={len(rs)})")
        for k in SIDES:
            s = [x[k]["slop"] for x in rs]
            ratio = st.median(x[k]["words"] / x["original"]["words"] for x in rs)
            print(f"  {k:9s} median {st.median(s):.3f} mean {st.mean(s):.3f} below 0.2: {sum(v < 0.2 for v in s):2d}"
                  f" | changed {sum(x[k]['changed'] for x in rs):2d} | length {ratio:.2f}"
                  f" | missing {sum(x[k]['missing'] for x in rs)} invented {sum(x[k]['invented'] for x in rs)}"
                  f" md+ {sum(x[k]['md_added'] for x in rs)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
