"""Build a review set (review/sets/<name>.jsonl) from restore.py outputs.

Post set (whole-post restore.py output + highlight.py --batch runs on both sides, matched by id):
    python review/build_set.py post RESTORE_OUT.jsonl HL_BEFORE.jsonl HL_AFTER.jsonl --name posts-strict-r1
Long set (restore.py --unit paragraph output; highlights optional):
    python review/build_set.py long PAR_OUT.jsonl --name long-twa-r1 [--hl-before F --hl-after F]

Row: {id, title, kind, source, versions: [{name, text, score, words: [[start, end, weight], ...]}],
      paragraphs?: [{i, before, after, before_start, after_start, before_score, after_score, changed, ...}], meta}
In long sets before_score/after_score are the whole document's scores before and after that
paragraph's accepted rewrite (restore.py scores the document, not the paragraph alone).
"""
import argparse
import json
import sys
from pathlib import Path

SETS = Path(__file__).resolve().parent / "sets"


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def hl_words(hl_row, text):
    """Positive word weights from a highlight.py row, only if it was run on this exact text."""
    if not hl_row:
        return []
    if hl_row.get("text") != text:
        print(f"  warn: highlight text differs for {hl_row.get('id')}, no highlights", file=sys.stderr)
        return []
    return [[w["start"], w["end"], round(w["weight"], 4)] for w in hl_row["highlight"]["words"] if w["weight"] > 0]


def by_id(path):
    return {r["id"]: r for r in load(path)} if path else {}


def build_post(args):
    hb, ha = by_id(args.hl_before), by_id(args.hl_after)
    rows = []
    for r in load(args.restore):
        before, after = r["original"], r["final"]
        rows.append({
            "id": r["id"], "title": r.get("title", ""), "kind": "post", "source": args.source,
            "versions": [
                {"name": "before", "text": before, "score": r.get("orig_score"), "words": hl_words(hb.get(r["id"]), before)},
                {"name": "after", "text": after, "score": r.get("final_score"), "words": hl_words(ha.get(r["id"]), after)},
            ],
            "meta": {"changed": after != before, "rewrite_score": r.get("rewrite_score"),
                     "final_facts": r.get("final_facts"), "missing": r.get("missing", []),
                     "invented": r.get("invented", []), "clean_rewrites": r.get("clean_rewrites")},
        })
    return rows


def build_long(args):
    hb, ha = by_id(args.hl_before), by_id(args.hl_after)
    rows = []
    for r in load(args.restore):
        before, final = r["original"], r["final"]
        pars = before.split("\n\n")
        after = list(pars)
        info = {}
        for st in r.get("steps", []):
            i = st["paragraph"]
            info[i] = st
            if "rewrite" in st:
                after[i] = st["rewrite"]
        if "\n\n".join(after) != final:
            print(f"  warn: {r['id']}: steps do not rebuild the final text; aligning by blank lines", file=sys.stderr)
            after = final.split("\n\n")
            if len(after) != len(pars):
                print(f"  skip {r['id']}: {len(pars)} vs {len(after)} paragraphs", file=sys.stderr)
                continue
        paragraphs, bpos, apos = [], 0, 0
        for i, (b, a) in enumerate(zip(pars, after)):
            st = info.get(i, {})
            paragraphs.append({
                "i": i, "before": b, "after": a, "before_start": bpos, "after_start": apos,
                "before_score": st.get("before"), "after_score": st.get("after"), "changed": a != b,
                "tried": i in info, "reason": st.get("reason"),
            })
            bpos += len(b) + 2
            apos += len(a) + 2
        rows.append({
            "id": r["id"], "title": r.get("title", ""), "kind": "long", "source": args.source,
            "versions": [
                {"name": "before", "text": before, "score": r.get("orig_score"), "words": hl_words(hb.get(r["id"]), before)},
                {"name": "after", "text": final, "score": r.get("final_score"), "words": hl_words(ha.get(r["id"]), final)},
            ],
            "paragraphs": paragraphs,
            "meta": {"changed": final != before, "final_facts": r.get("final_facts"),
                     "paragraphs": len(pars), "rewritten": sum(p["changed"] for p in paragraphs),
                     "tried": len(info), "words": len(before.split())},
        })
    return rows


def main():
    ap = argparse.ArgumentParser(description="Build a review set from restore.py output")
    ap.add_argument("kind", choices=["post", "long"])
    ap.add_argument("restore")
    ap.add_argument("hl_before", nargs="?")
    ap.add_argument("hl_after", nargs="?")
    ap.add_argument("--hl-before", dest="hl_before_opt")
    ap.add_argument("--hl-after", dest="hl_after_opt")
    ap.add_argument("--name", required=True)
    ap.add_argument("--source", default="")
    ap.add_argument("--out-dir", default=str(SETS))
    args = ap.parse_args()
    args.hl_before = args.hl_before or args.hl_before_opt
    args.hl_after = args.hl_after or args.hl_after_opt
    if not args.source:
        args.source = Path(args.restore).name
    rows = build_post(args) if args.kind == "post" else build_long(args)
    out = Path(args.out_dir) / f"{args.name}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    changed = sum(r["meta"]["changed"] for r in rows)
    print(f"{len(rows)} docs ({changed} changed) -> {out}")


if __name__ == "__main__":
    main()
