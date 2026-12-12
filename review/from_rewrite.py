"""Build review sets from `unslop rewrite` outputs (data_local/rewrite_eval): long prose as a paragraph table,
social posts as a simple side-by-side. Highlights come from `unslop/add_highlights.py` afterwards.

Usage: python review/from_rewrite.py [EVAL_DIR]
Writes review/sets/rewrite-long-v1.jsonl and review/sets/rewrite-posts-v1.jsonl.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
D = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "data_local" / "rewrite_eval"
LEGEND = "ORIGINAL = the AI-written text as it came in; UNSLOP = `unslop rewrite`: same paragraphs and information, normal prose. Highlights = phrases the detector or rules flag as AI-written."


def paras(text):
    """Blank-line paragraphs with their start offsets."""
    out, pos = [], 0
    for block in text.split("\n\n"):
        start = text.index(block, pos) if block else pos
        if block.strip():
            out.append((block, start))
        pos = start + len(block)
    return out


def version(name, text, score=None):
    return {"name": name, "text": text, "score": score, "words": []}


def main():
    longs, posts = [], []
    for inp in sorted((D / "inputs").glob("*.md")):
        out = D / "out" / inp.name
        if not out.exists() or not out.read_text(encoding="utf-8").strip():
            print(f"  skip {inp.stem}: no output", file=sys.stderr)
            continue
        a, b = inp.read_text(encoding="utf-8"), out.read_text(encoding="utf-8")
        rep = {}
        js = out.with_suffix(".json")
        if js.exists():
            try:
                rep = json.loads(js.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                rep = {}
        name = inp.stem.split("--", 1)[1]
        meta = {"notes": [LEGEND]}
        sb, sa = rep.get("score_before"), rep.get("score_after") or rep.get("score")
        if inp.stem.startswith("long--"):
            bp, ap = paras(a), paras(b)
            if len(bp) != len(ap):  # paragraphs must stay 1:1; otherwise show it as a plain side-by-side
                print(f"  {name}: {len(bp)} vs {len(ap)} paragraphs, shown without the table", file=sys.stderr)
                longs.append({"id": name, "title": name, "kind": "post", "source": "unslop rewrite",
                              "versions": [version("original", a, sb), version("unslop", b, sa)], "meta": meta})
                continue
            rows = [{"i": i, "before": x, "after": y, "before_start": xs, "after_start": ys, "before_score": None,
                     "after_score": None, "changed": x.strip() != y.strip(), "gain": 0, "fixes": []}
                    for i, ((x, xs), (y, ys)) in enumerate(zip(bp, ap))]
            meta.update({"paragraphs": len(rows), "rewritten": sum(r["changed"] for r in rows)})
            longs.append({"id": name, "title": name, "kind": "long", "source": "unslop rewrite",
                          "versions": [version("original", a, sb), version("unslop", b, sa)], "paragraphs": rows,
                          "meta": meta})
        else:
            posts.append({"id": name, "title": name, "kind": "post", "source": "unslop rewrite",
                          "versions": [version("original", a, sb), version("unslop", b, sa)], "meta": meta})
    for fn, rows in (("rewrite-long-v1.jsonl", longs), ("rewrite-posts-v1.jsonl", posts)):
        with open(ROOT / "sets" / fn, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{fn}: {len(rows)}")


if __name__ == "__main__":
    main()
