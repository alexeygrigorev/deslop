"""Fill empty highlight ranges (`words`) and scores in a review set with `unslop check`.

Usage (from unslop/): uv run python add_highlights.py ../review/sets/NAME.jsonl [--all]
Each flagged sentence becomes [start, end, weight]; weight = detector gain, else local score / 10, else 0.02 for a rule tell.
House-style-only flags are skipped. --all recomputes versions that already have highlights.
"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from unslop import check

path, redo = sys.argv[1], "--all" in sys.argv
rows = [json.loads(l) for l in open(path, encoding="utf-8")]

def fill(v):
    text = v["text"]
    r = check.analyze(check.normalize(text))
    out = []
    for f in r["flagged"]:
        if f["source"] == "style":
            continue
        s = text.find(f["text"])  # offsets into the stored text, which may differ from the normalized one
        if s < 0:
            continue
        w = f["gain"] or (f.get("local", 0) / 10) or 0.02
        out.append([s, s + len(f["text"]), round(w, 4)])
    v["words"] = sorted(out)
    if v.get("score") is None:
        v["score"] = round(r["score"], 4)
    return len(out)

todo = [v for row in rows for v in row["versions"] if v.get("text") and (redo or not v.get("words"))]
with ThreadPoolExecutor(4) as ex:
    counts = list(ex.map(fill, todo))
with open(path, "w", encoding="utf-8") as f:
    for row in rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print(f"{len(todo)} versions, {sum(counts)} highlights")
