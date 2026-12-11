"""Convert fixable.py output into a review set (before = original with fixable spans shaded by gain,
after = text with the selected fixes applied; the fix list goes in meta).

Usage: python review/from_fixable.py FIXABLE.jsonl SET_NAME [--skip-notes]
"""
import json
import re
import sys
from pathlib import Path

NOTE_RE = re.compile(r"^(Angle|Source idea|Working title|Channel|Publish( day teaser)?|Sources to use)\s*:"
                     r"|Do not approve|Teaser text not written|not written yet|title after the draft", re.M | re.I)


def main(src, name, *flags):
    out = []
    for line in open(src, encoding="utf-8"):
        r = json.loads(line)
        if "--skip-notes" in flags and len(NOTE_RE.findall(r["text"])) >= 2:
            continue
        hl = [h for h in r.get("highlights", []) if h.get("selected")]
        words = [[h["start"], h["end"], round(h.get("gain") or 0, 3)] for h in hl]
        out.append({
            "id": r["id"], "title": r.get("title", r["id"]), "kind": "post", "source": f"fixable:{Path(src).name}",
            "versions": [
                {"name": "before", "text": r["text"], "score": r.get("score_before"), "words": words},
                {"name": "after", "text": r["final_text"], "score": r.get("score_after"), "words": []},
            ],
            "meta": {"changed": r["final_text"] != r["text"], "channel": r.get("channel"),
                     # fix is the whole rewritten sentence ('' deletes it); sentence is the original
                     "fixes": [{"text": h["text"], "sentence": h.get("sentence"), "fix": h.get("fix"),
                                "kind": h.get("kind"), "gain": h.get("gain"),
                                "granularity": h.get("granularity"), "applied": h.get("applied")} for h in hl]},
        })
    out.sort(key=lambda x: -(x["versions"][0]["score"] or 0))
    dst = Path(__file__).parent / "sets" / f"{name}.jsonl"
    dst.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out), encoding="utf-8")
    print(f"{len(out)} docs -> {dst}")


if __name__ == "__main__":
    main(*sys.argv[1:])


def long_rows(src):
    """fixable.py output on long texts -> long-kind rows with aligned paragraphs.

    Span fixes never cross a sentence, so splitting both texts on blank lines keeps paragraphs 1:1;
    documents where the counts differ are skipped."""
    rows = []
    for line in open(src, encoding="utf-8"):
        r = json.loads(line)
        before, after = r["text"], r["final_text"]
        bp, ap = before.split("\n\n"), after.split("\n\n")
        if len(bp) != len(ap):
            print(f"  skip {r['id']}: {len(bp)} vs {len(ap)} paragraphs", file=sys.stderr)
            continue
        hl = [h for h in r.get("highlights", []) if h.get("selected")]
        paragraphs, bpos, apos = [], 0, 0
        for i, (b, a) in enumerate(zip(bp, ap)):
            fx = [h for h in hl if h.get("applied") and bpos <= h["start"] < bpos + len(b)]
            paragraphs.append({"i": i, "before": b, "after": a, "before_start": bpos, "after_start": apos,
                               "before_score": None, "after_score": None, "changed": a != b,
                               "gain": round(sum(h.get("gain") or 0 for h in fx), 3),
                               "fixes": [{"text": h["text"], "fix": h.get("fix"), "gain": h.get("gain")} for h in fx]})
            bpos += len(b) + 2
            apos += len(a) + 2
        rows.append({
            "id": r["id"], "title": r.get("title", r["id"]), "kind": "long", "source": f"fixable:{Path(src).name}",
            "versions": [
                {"name": "before", "text": before, "score": r.get("score_before"),
                 "words": [[h["start"], h["end"], round(h.get("gain") or 0, 3)] for h in hl]},
                {"name": "after", "text": after, "score": r.get("score_after"), "words": []},
            ],
            "paragraphs": paragraphs,
            "meta": {"changed": after != before, "words": len(before.split()),
                     "paragraphs": len(bp), "rewritten": sum(p["changed"] for p in paragraphs),
                     "fixes": [{"text": h["text"], "fix": h.get("fix"), "gain": h.get("gain"),
                                "granularity": h.get("granularity"), "applied": h.get("applied")} for h in hl]},
        })
    return rows
