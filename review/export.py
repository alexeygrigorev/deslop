"""Turn review comments into training data.

Usage: python review/export.py [--comments data_gold/comments.jsonl] [--sets review/sets]
                              [--gold data_gold/alexey_marks.jsonl] [--out-dir data_gold]

Writes:
  (a) gold rows into --gold (alexey_marks.jsonl format + id/note/fix). Rows from earlier exports
      (id starting "review:") are replaced, so reruns dedupe and deleted comments disappear.
  (b) <out-dir>/review_dpo.jsonl: preference rows {id, system, prompt, chosen, rejected, unit, source_comment}
      - span or paragraph with a suggested fix: chosen = text with the fix applied, rejected = text as is
      - verdict "keep original" / "bad" / "makes no sense" / ... on a rewritten version: chosen = before
      - verdict "good" on a rewritten version: chosen = that version, rejected = before
      Long texts produce paragraph-level pairs (the unit restore.py rewrites); posts are whole-post pairs.
  (c) <out-dir>/review_tell_candidates.yaml: "tell" and "missed slop" spans in catalog/tells.yaml format,
      for review before merging; spans already in the catalog are skipped.
"""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comments_store as store  # noqa: E402

REPO = store.REPO
# verdicts that say the rewrite is worse than the original (tell / missed slop mark spans, not versions)
NEGATIVE = {"bad", "nonsense", "boring", "dropped", "invented", "markdown", "keep_original"}
GOLD_LABEL = {"missed": "missed", "tell": "tell", "nonsense": "makes-no-sense", "boring": "too-boring",
              "dropped": "dropped-content", "keep_original": "keep-original"}


def voice_system():
    try:
        sys.path.insert(0, str(REPO / "scripts"))
        from rewrite import SYSTEM
        return SYSTEM
    except Exception:
        return None


def level(c):
    if c["target"] == "version":
        return "post"
    if c["target"] == "paragraph":
        return "paragraph"
    s = (c["span"] or "").strip()
    n = len(s.split())
    if n <= 4:
        return "phrase"
    if re.search(r"[.!?]\s+\S", s):
        return "sentence-pair"
    if n >= 6 and s[-1:] in ".!?":
        return "sentence"
    return "clause"


def gold_rows(comments, docs):
    out = []
    for c in comments:
        d = docs.get((c["set"], c["doc_id"]), {})
        row = {"id": f"review:{c['id']}", "post": d.get("title") or c["doc_id"],
               "span": c["span"] if c["target"] != "version" else None,
               "label": GOLD_LABEL.get(c["label"], c["label"]), "level": level(c),
               "date": (c.get("created_at") or "")[:10] or date.today().isoformat(),
               "version": c["version"], "set": c["set"], "doc_id": c["doc_id"]}
        if c.get("note"):
            row["note"] = c["note"]
        if c.get("fix"):
            row["fix"] = c["fix"]
        out.append(row)
    return out


def write_gold(path, rows):
    path = Path(path)
    keep = []
    if path.exists():
        for l in path.read_text(encoding="utf-8").splitlines():
            if l.strip() and not str(json.loads(l).get("id", "")).startswith("review:"):
                keep.append(l)
    seen, new = set(), []
    for r in rows:
        if r["id"] not in seen:
            seen.add(r["id"])
            new.append(json.dumps(r, ensure_ascii=False))
    path.write_text("\n".join(keep + new) + "\n", encoding="utf-8", newline="\n")
    return len(keep), len(new)


def versions(d):
    return {v["name"]: v["text"] for v in d["versions"]}


def apply_fix(text, start, end, span, fix):
    if text[start:end] != span:
        i = text.find(span)
        if i < 0:
            return None
        start, end = i, i + len(span)
    return text[:start] + fix + text[end:]


def para_of(d, version, start):
    for p in d["paragraphs"]:
        s = p[f"{version}_start"]
        if s <= start <= s + len(p[version]):
            return p
    return None


def dpo_rows(comments, docs, system):
    out = []
    for c in comments:
        d = docs.get((c["set"], c["doc_id"]))
        if not d or not c.get("version"):
            continue
        vs = versions(d)
        names = [v["name"] for v in d["versions"]]
        base_name = names[0]
        long = bool(d.get("paragraphs"))
        fix = (c.get("fix") or "").strip()
        pair = None
        if fix and c["target"] in ("span", "paragraph") and c["start"] is not None:
            if long:
                p = d["paragraphs"][c["paragraph"]] if c["paragraph"] is not None else para_of(d, c["version"], c["start"])
                if p is None:
                    continue
                unit = p[c["version"]]
                off = p[f"{c['version']}_start"]
                fixed = fix if c["target"] == "paragraph" else apply_fix(unit, c["start"] - off, c["end"] - off, c["span"], fix)
                prompt, unit_kind = p[base_name], "paragraph"
            else:
                unit = vs[c["version"]]
                fixed = apply_fix(unit, c["start"], c["end"], c["span"], fix)
                prompt, unit_kind = vs[base_name], "post"
            if fixed and fixed != unit:
                pair = (prompt, fixed, unit, unit_kind)
        elif c["target"] in ("version", "paragraph") and c["version"] != base_name:
            if c["target"] == "paragraph" and long:
                p = d["paragraphs"][c["paragraph"]]
                before, after, unit_kind = p[base_name], p[c["version"]], "paragraph"
            else:
                before, after, unit_kind = vs[base_name], vs[c["version"]], "post"
            if before != after:
                if c["label"] == "good":
                    pair = (before, after, before, unit_kind)
                elif c["label"] in NEGATIVE:
                    pair = (before, before, after, unit_kind)
        if pair:
            prompt, chosen, rejected, unit_kind = pair
            out.append({"id": f"review:{c['id']}", "system": system, "prompt": prompt, "chosen": chosen,
                        "rejected": rejected, "unit": unit_kind, "source_comment": c})
    return out


def slug(s):
    return "-".join(re.findall(r"[a-z0-9]+", s.lower())[:6]) or "tell"


def yq(s):
    return json.dumps(s, ensure_ascii=False)  # JSON strings are valid YAML double-quoted scalars


def tell_candidates(comments, docs, catalog_text):
    out, seen = [], set()
    for c in comments:
        if c["label"] not in ("tell", "missed") or c["target"] != "span" or not c["span"]:
            continue
        span = c["span"].strip()
        if span.lower() in seen or span in catalog_text:
            continue
        seen.add(span.lower())
        d = docs.get((c["set"], c["doc_id"]), {})
        out.append({"id": f"review-{slug(span)}", "span": span, "note": c.get("note") or "",
                    "fix": c.get("fix") or "", "post": d.get("title") or c["doc_id"],
                    "date": (c.get("created_at") or "")[:10], "comment": c["id"], "level": level(c)})
    return out


def write_tells(path, cands):
    lines = ["# Tell candidates from review comments (label tell / missed slop). Review, fill category and",
             "# pattern, then move accepted entries into catalog/tells.yaml. Generated by review/export.py.", ""]
    for t in cands:
        lines += [f"- id: {t['id']}",
                  f"  name: {yq(t['note'] or t['span'][:60])}",
                  "  category: TODO",
                  f"  kind: {'phrase' if t['level'] in ('phrase', 'clause') else 'sentence'}",
                  "  scope:", "    - posts",
                  "  merged_from:", f"    - alexey-review:{t['comment']}",
                  f"  description: {yq(t['note'])}",
                  "  bad:", f"    - {yq(t['span'])}",
                  "  good:" + (f"\n    - {yq(t['fix'])}" if t["fix"] else " []"),
                  "  detect: llm-prompt",
                  "  source:", f"    - {yq('Alexey, ' + t['date'] + ', review tool (' + t['post'] + ')')}", ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description="Export review comments to gold rows, DPO pairs and tell candidates")
    ap.add_argument("--comments", default=str(store.DEFAULT_COMMENTS))
    ap.add_argument("--sets", default=str(store.DEFAULT_SETS))
    ap.add_argument("--gold", default=str(REPO / "data_gold" / "alexey_marks.jsonl"))
    ap.add_argument("--out-dir", default=str(REPO / "data_gold"))
    ap.add_argument("--catalog", default=str(REPO / "catalog" / "tells.yaml"))
    args = ap.parse_args()

    comments = store.current(args.comments)
    docs = {(name, r["id"]): r for name, rows in store.load_sets(args.sets).items() for r in rows}
    missing = [c for c in comments if (c["set"], c["doc_id"]) not in docs]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    gold = gold_rows(comments, docs)
    kept, added = write_gold(args.gold, gold)

    dpo = dpo_rows(comments, docs, voice_system())
    with open(out_dir / "review_dpo.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in dpo:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    cat = Path(args.catalog).read_text(encoding="utf-8") if Path(args.catalog).exists() else ""
    tells = tell_candidates(comments, docs, cat)
    write_tells(out_dir / "review_tell_candidates.yaml", tells)

    print(f"comments: {len(comments)} live ({dict(Counter(c['label'] for c in comments))})")
    if missing:
        print(f"  warn: {len(missing)} comments point at documents not in {args.sets}")
    print(f"gold rows: {added} from review + {kept} existing -> {args.gold}")
    print(f"preference pairs: {len(dpo)} ({dict(Counter(r['unit'] for r in dpo))}) -> {out_dir / 'review_dpo.jsonl'}")
    print(f"tell candidates: {len(tells)} -> {out_dir / 'review_tell_candidates.yaml'}")


if __name__ == "__main__":
    main()
