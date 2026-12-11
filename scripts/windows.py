"""Split long texts into windows of consecutive paragraphs (<= MAX_WORDS, under one detector chunk)
so per-span gains are measured locally, and merge fixable.py output back into whole documents.

Usage: python windows.py split LONG.jsonl WINDOWS.jsonl
       python windows.py merge LONG.jsonl WINDOWS_FIXED.jsonl OUT.jsonl
"""
import json
import sys

MAX_WORDS = 350


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def split(src, dst):
    out = []
    for r in load(src):
        pars, cur, n, k = r["text"].split("\n\n"), [], 0, 0
        for p in pars + [None]:
            w = len(p.split()) if p is not None else 0
            if cur and (p is None or n + w > MAX_WORDS):
                out.append({"id": f"{r['id']}#{k}", "doc": r["id"], "k": k, "title": r.get("title", ""),
                            "text": "\n\n".join(cur), "n_pars": len(cur)})
                cur, n, k = [], 0, k + 1
            if p is not None:
                cur.append(p)
                n += w
    open(dst, "w", encoding="utf-8").write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out))
    print(f"{len(out)} windows")


def merge(src, fixed, dst):
    wins = {}
    for w in load(fixed):
        doc, k = w["id"].rsplit("#", 1)
        wins.setdefault(doc, {})[int(k)] = w
    out = []
    for r in load(src):
        ws = [wins[r["id"]][k] for k in sorted(wins.get(r["id"], {}))]
        if not ws:
            continue
        texts, finals, hl, pos = [], [], [], 0
        for w in ws:
            for h in w.get("highlights", []):
                hl.append({**h, "start": h["start"] + pos, "end": h["end"] + pos,
                           **({"sent_span": [x + pos for x in h["sent_span"]]} if h.get("sent_span") else {}),
                           **({"del": [x + pos for x in h["del"]]} if h.get("del") else {})})
            texts.append(w["text"])
            finals.append(w["final_text"])
            pos += len(w["text"]) + 2
        out.append({"id": r["id"], "title": r.get("title", ""), "text": "\n\n".join(texts),
                    "final_text": "\n\n".join(finals), "highlights": hl,
                    "window_scores": [[w.get("score_before"), w.get("score_after")] for w in ws]})
    open(dst, "w", encoding="utf-8").write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out))
    print(f"{len(out)} docs merged")


if __name__ == "__main__":
    {"split": split, "merge": merge}[sys.argv[1]](*sys.argv[2:])
