"""Regex tell hits per 1k words for a JSONL corpus, using catalog/tells.yaml `pattern` fields.

Usage: python scripts/tell_rate.py FILE.jsonl [--field text]
"""
import json, re, sys
import yaml

def load_patterns(path="catalog/tells.yaml"):
    pats = []
    for t in yaml.safe_load(open(path, encoding="utf-8"))["tells"]:
        ps = t.get("pattern") or []
        for rx in ps if isinstance(ps, list) else [ps]:
            try: pats.append((t["id"], re.compile(rx, re.I | re.M)))
            except (re.error, TypeError): pass
    return pats

def tell_rate(rows, field="text", pats=None):
    pats = pats or load_patterns()
    hits, words, docs_hit = {}, 0, 0
    for r in rows:
        words += len(r[field].split()); any_hit = False
        for tid, rx in pats:
            k = len(rx.findall(r[field]))
            if k: hits[tid] = hits.get(tid, 0) + k; any_hit = True
        docs_hit += any_hit
    return hits, words, docs_hit, len(pats)

if __name__ == "__main__":
    field = sys.argv[sys.argv.index("--field") + 1] if "--field" in sys.argv else "text"
    rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
    hits, words, docs_hit, npat = tell_rate(rows, field)
    tot = sum(hits.values())
    print(f"{npat} patterns; {tot} hits in {words} words = {1000*tot/words:.2f}/1k words; docs with a hit: {docs_hit}/{len(rows)}")
    print("top:", sorted(hits.items(), key=lambda x: -x[1])[:10])
