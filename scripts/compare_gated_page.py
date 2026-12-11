"""Before/after page for deslop_gated.py output: original, pre-cleaned and final side by side.

Pre-cleaned shows what the pre-clean removed (struck) and added; final shows what the local edits changed
against the pre-cleaned text. Each post lists its gate decisions. Skipped units (notes, not copy) are left out.
Usage: python compare_gated_page.py GATED_OUT.jsonl TEMPLATE.html OUT.html
"""
import difflib
import json
import re
import sys


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def segs(a, b):
    """Word-level diff of b against a: [[op, text]] with op '=', '+', '-'."""
    ta, tb = re.findall(r"\s+|[^\s]+", a), re.findall(r"\s+|[^\s]+", b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(["=", "".join(tb[j1:j2])])
        else:
            if i2 > i1:
                out.append(["-", "".join(ta[i1:i2])])
            if j2 > j1:
                out.append(["+", "".join(tb[j1:j2])])
    return out


def why(c):
    r = c.get("rejected")
    if r is None:
        return "accepted"
    if isinstance(r, str):
        return {"score": "no score drop"}.get(r, r)
    k, v = next(iter(r.items()))
    if k == "cheap":
        return "; ".join(f"{g}: {x if not isinstance(x, dict) else ', '.join(f'{a} {b}' for a, b in x.items() if b)}"
                         for g, x in v.items())
    if k == "coverage_missing":
        return "coverage: missing " + "; ".join(v)
    return f"{k}: {v}"


def gate_log(r):
    out = []
    for t in r.get("preclean_tried", []):
        out.append({"k": "pre-clean", "ok": t["ok"], "o": "; ".join(f'"{e["old"]}" -> "{e["new"]}"' for e in t["edits"]),
                    "n": "accepted" if t["ok"] else why({"rejected": {"cheap": t["gates"]["cheap"]}} if t["gates"].get("cheap")
                                                         else {"rejected": {"coverage_missing": t["gates"]["coverage_missing"]}}
                                                         if t["gates"].get("coverage_missing") else {"rejected": "pairwise"})})
    for s in r.get("steps", []):
        best = next((c for c in s["candidates"] if c.get("accepted")), None)
        judged = [c for c in s["candidates"] if c.get("rejected") != "score"]
        shown = best or (judged[0] if judged else (s["candidates"][0] if s["candidates"] else None))
        out.append({"k": s["kind"], "ok": s.get("result") == "accepted", "o": s["original"],
                    "c": shown["text"] if shown else "", "n": (why(shown) if shown else s.get("result", "")) +
                    (f' ({s["before"]:.2f} -> {s["after"]:.2f})' if best else "")})
    fc = r.get("final_check")
    if fc:
        out.append({"k": "final", "ok": fc["ok"], "o": "whole text vs pre-cleaned",
                    "n": "passed" if fc["ok"] else json.dumps({k: v for k, v in fc.items() if k not in ("ok", "votes")})[:300]})
    return out


def main(inp, template, out):
    rows = []
    for r in load(inp):
        if r.get("skipped"):
            continue
        rows.append({"t": r["title"], "o": r["orig_score"], "p": r["preclean_score"], "f": r["final_score"],
                     "acc": r["edits_accepted"], "tried": r["edits_tried"], "mode": r["mode"],
                     "ox": r["original"], "pd": segs(r["original"], r["preclean"]), "fd": segs(r["preclean"], r["final"]),
                     "log": gate_log(r)})
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    open(out, "w", encoding="utf-8").write(open(template, encoding="utf-8").read().replace("__DATA__", data))
    print(f"{len(rows)} posts -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
