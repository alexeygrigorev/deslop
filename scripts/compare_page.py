"""Build a before/after comparison page from a restore.py output plus highlighter runs on both sides.

Usage: python compare_page.py RESTORE_OUT.jsonl HL_BEFORE.jsonl HL_AFTER.jsonl TEMPLATE.html OUT.html
HL files come from `highlight.py --batch` over rows {id, text}; matched by id.
"""
import json
import sys


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def words(hl_row):
    return [[w["start"], w["end"], round(w["weight"], 3)] for w in hl_row["highlight"]["words"] if w["weight"] > 0]


def main(restore_out, hl_before, hl_after, template, out):
    before = {r["id"]: r for r in load(hl_before)}
    after = {r["id"]: r for r in load(hl_after)}
    rows = []
    for r in load(restore_out):
        b, a = before[r["id"]], after[r["id"]]
        changed = r["final"] != r["original"]
        rows.append({
            "t": r["title"], "bs": r["orig_score"], "as": r["final_score"], "changed": changed,
            "rs": r.get("rewrite_score"), "miss": r.get("missing", []), "inv": r.get("invented", []),
            "bx": r["original"], "bw": words(b), "ax": r["final"], "aw": words(a),
        })
    rows.sort(key=lambda x: (not x["changed"], x["as"] - x["bs"]))
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    open(out, "w", encoding="utf-8").write(open(template, encoding="utf-8").read().replace("__DATA__", data))
    print(f"{len(rows)} posts, {sum(x['changed'] for x in rows)} changed -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
