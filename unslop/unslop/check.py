"""unslop check: detector-flagged sentences (fixable.py on pgx2) plus rule hits (stylint, catalog regex tells).

A text is cut into windows of whole paragraphs (scripts/windows.py, <= 350 words, under one detector chunk), so a
short post is one window and a long draft gets local, per-paragraph gains. For each window the highlighter samples
in-context rewrites of candidate units with base Qwen, gates them and rescores the window with the GPU scorer; a
sentence's gain is how much its best gated rewrite lowers the window's score.
"""
from __future__ import annotations

import re
import time

import windows  # scripts/windows.py

from . import remote, tells

LIST_MARK_RE = re.compile(r"^\s*(?:[-*+>]\s+|\d+[.)]\s+|#{1,6}\s+)")
SENT_SPLIT_RE = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])")
QUOTED_RE = re.compile(r"'([^']{2,60})'")
SENT_WORDS_RE = re.compile(r"sentence has (\d+) words")

# Saturated windows: a fully AI-written draft scores ~1.0 everywhere, so no single rewrite moves the window score
# and the gain-based flags come out empty. There the highlights come from local scores instead: each sentence with
# its neighbours (one before, one after, same window) is scored on its own. On frontier drafts this ranges 0.25-1.0
# where the single sentence alone stays near 0.5, so the 3-sentence window is the unit. Plus the rule tells that
# mark this kind of draft (bold, emoji bullets, lead-ins, prose questions, hype) count as AI tells there.
SATURATED = 0.9
LOCAL_FLAG = 0.75
LOCAL_MAX = 15
SAT_TELLS = {"bold", "bold-lead-in-bullets", "emoji-bullet", "emoji-heading", "lead-in", "lead-in-multi", "here-is-a",
             "prose-question", "hype-words", "grandiosity-hype", "pause-command-closer", "heres-the-catch",
             "this-is-where-it-gets-interesting", "cleft-this-is-where", "announcement-register", "em-dash",
             "exclamation-marks", "casual-filler-added"}


def local_contexts(text: str, sents: list[dict], win: dict) -> list[dict]:
    """[{start, end, text, ctx_start, ctx_end}] for the sentences of one window: the sentence and its neighbours."""
    ws = [x for x in sents if win["start"] <= x["start"] < win["end"]]
    out = []
    for i, x in enumerate(ws):
        a = ws[max(0, i - 1)]["start"]
        b = ws[min(len(ws) - 1, i + 1)]["end"]
        out.append({"start": x["start"], "end": x["end"], "text": x["text"], "ctx_start": a, "ctx_end": b,
                    "window": win["k"]})
    return out
LOCAL_WORDS = 60  # analyze(local=True): window size in words


def normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def split_windows(text: str, max_words: int | None = None) -> list[dict]:
    """[{k, start, end, text, pars: [(start, end)]}] in text coordinates."""
    out, pos = [], 0
    for k, pars in enumerate(windows.split_text(text.rstrip("\n"), max_words or windows.MAX_WORDS)):
        spans, p = [], pos
        for par in pars:
            spans.append((p, p + len(par)))
            p += len(par) + 2
        wt = "\n\n".join(pars)
        out.append({"k": k, "start": pos, "end": pos + len(wt), "text": wt, "pars": spans})
        pos += len(wt) + 2
    return out


def sentences(text: str) -> list[dict]:
    """Rough sentences (outside code fences) for mapping rule hits: [{start, end, text, line}]."""
    out, pos, in_code = [], 0, False
    for ln, line in enumerate(text.split("\n"), 1):
        if line.strip().startswith("```"):
            in_code = not in_code
        elif not in_code and line.strip():
            m = LIST_MARK_RE.match(line)
            s0 = m.end() if m else len(line) - len(line.lstrip())
            body = line[s0:].rstrip()
            cuts = [0] + [x.end() for x in SENT_SPLIT_RE.finditer(body)] + [len(body)]
            for a, b in zip(cuts, cuts[1:]):
                seg = body[a:b].rstrip()
                if seg:
                    out.append({"start": pos + s0 + a, "end": pos + s0 + a + len(seg), "text": seg, "line": ln})
        pos += len(line) + 1
    return out


def paragraph_of(wins, pos):
    n = 0
    for w in wins:
        for a, b in w["pars"]:
            n += 1
            if a <= pos <= b:
                return n
    return n


def analyze(text: str, *, scope: str | None = None, strict: bool = False, use_stylint: bool = True,
            min_gain: float | None = None, local: bool = False) -> dict:
    """The full check report for text (already normalized).

    local: windows of about LOCAL_WORDS words (paragraph groups) instead of 350, so gains and fix's score guard use
    local scores. A fully AI-written draft scores ~1.0 as a whole and no single rewrite shows a gain there."""
    t0 = time.time()
    wins = split_windows(text, LOCAL_WORDS if local else None)
    words = len(text.split())
    scope = scope or ("articles" if len(split_windows(text)) > 1 else "posts")
    opts = {"strict": strict}
    if min_gain is not None:
        opts["min_gain"] = min_gain
    res = remote.check([w["text"] for w in wins], opts)
    t_det = time.time() - t0

    # detector flags: best gated rewrite per sentence, in text coordinates
    flags = {}
    for w, r in zip(wins, res["results"]):
        w["score"] = r["score_before"]
        w["score_local_fix"] = r["score_after"]
        for h in r["highlights"]:
            s0, e0 = (x + w["start"] for x in h["sent_span"])
            key = (s0, e0)
            f = flags.get(key)
            if f is None or h["gain"] > f["gain"]:
                flags[key] = {"start": s0, "end": e0, "text": text[s0:e0], "window": w["k"], "gain": round(h["gain"], 4),
                              "unit": h["text"], "granularity": h["granularity"], "kind": h.get("kind"),
                              "hint": h.get("fix"), "tells": [], "stylint": [], "source": "detector"}

    # saturated windows: local highlights (see SATURATED)
    sents = sentences(text)
    sat = [w for w in wins if w["score"] >= SATURATED]
    local = [c for w in sat for c in local_contexts(text, sents, w)]
    if local:
        for c, sc in zip(local, remote.score([text[c["ctx_start"]:c["ctx_end"]] for c in local])):
            c["local"] = round(sc, 4)
        top = sorted([c for c in local if c["local"] >= LOCAL_FLAG], key=lambda c: -c["local"])
        per_win = {}
        for c in top:
            if per_win.get(c["window"], 0) >= LOCAL_MAX:
                continue
            if any(f["start"] < c["end"] and c["start"] < f["end"] for f in flags.values()):
                continue
            per_win[c["window"]] = per_win.get(c["window"], 0) + 1
            flags[(c["start"], c["end"])] = {"start": c["start"], "end": c["end"], "text": c["text"], "window": c["window"],
                                             "gain": 0.0, "unit": None, "granularity": "sentence", "kind": None, "hint": None,
                                             "tells": [], "stylint": [], "source": "local"}
    sat_k = {w["k"] for w in sat}

    # rule hits
    t1 = time.time()
    sty, sty_err = [], None
    if use_stylint:
        try:
            sty = remote.stylint(text)
        except remote.RemoteError as ex:
            sty_err = str(ex)
    rx = tells.regex_hits(text, scope, skip_stylint=use_stylint and sty_err is None)
    t_rules = time.time() - t1

    def owner(a, b):
        """The flagged sentence containing [a, b), else a new rule-only flag for the rough sentence there."""
        for f in flags.values():
            if f["start"] <= a < f["end"] or (a <= f["start"] < b):
                return f
        for s in sents:
            if s["start"] <= a < s["end"] or (a <= s["start"] < b):
                key = (s["start"], s["end"])
                if key not in flags:
                    flags[key] = {"start": s["start"], "end": s["end"], "text": s["text"],
                                  "window": next(w["k"] for w in wins if w["start"] <= s["start"] <= w["end"]),
                                  "gain": 0.0, "unit": None, "granularity": None, "kind": None, "hint": None,
                                  "tells": [], "stylint": [], "source": "rules"}
                return flags[key]
        return None

    for h in rx:
        f = owner(h["start"], h["end"])
        if f is not None and not any(x["id"] == h["id"] and x["match"] == h["match"] for x in f["tells"]):
            f["tells"].append({"id": h["id"], "name": h["name"], "match": h["match"], "tell": tells.is_tell(h["id"])})
    for s in sty:
        on_line = [x for x in sents if x["line"] == s["line"]]
        quoted = [q.lower() for q in QUOTED_RE.findall(s["message"])]
        pick = [x for x in on_line if any(q in x["text"].lower() for q in quoted)]
        m = SENT_WORDS_RE.search(s["message"])
        if not pick and m:  # "sentence has 31 words": the sentence of that length
            pick = [x for x in on_line if abs(len(x["text"].split()) - int(m.group(1))) <= 1][:1]
        if not pick and len(on_line) == 1:
            pick = on_line
        # otherwise a paragraph-level finding (paragraph-too-long, dense-paragraph-run): listed, not attached
        s["sentences"] = len(pick)
        for x in pick[:1]:
            f = owner(x["start"], x["end"])
            if f is not None:
                f["stylint"].append({"tag": s["tag"], "message": s["message"], "tell": tells.is_tell(s["tag"])})

    for f in flags.values():
        if f["window"] in sat_k:  # calibrated tells of fully AI-written drafts
            for x in f["tells"]:
                x["tell"] = x["tell"] or x["id"] in SAT_TELLS
            for x in f["stylint"]:
                x["tell"] = x["tell"] or x["tag"] in SAT_TELLS
            c = next((c for c in local if c["start"] < f["end"] and f["start"] < c["end"]), None)
            if c:
                f["local"], f["ctx"] = c["local"], [c["ctx_start"], c["ctx_end"]]
        if f["source"] not in ("detector", "local"):
            f["source"] = "tell" if any(x["tell"] for x in f["tells"] + f["stylint"]) else "style"
    rank = {"detector": 0, "local": 0, "tell": 1, "style": 2}
    out = sorted(flags.values(), key=lambda f: (rank[f["source"]], -f["gain"], -f.get("local", 0), f["start"]))
    for i, f in enumerate(out, 1):
        f["n"] = i
        f["paragraph"] = paragraph_of(wins, f["start"])
        f["why"] = why(f)
    return {
        "text": text, "words": words, "scope": scope, "long": len(wins) > 1,
        "score": max(w["score"] for w in wins),
        "windows": [{"k": w["k"], "start": w["start"], "end": w["end"], "score": w["score"],
                     "score_local_fix": w["score_local_fix"],
                     "paragraphs": [paragraph_of(wins, a) for a, _ in w["pars"]]} for w in wins],
        "saturated": sorted(sat_k), "local": local,
        "flagged": out, "stylint": sty, "stylint_error": sty_err, "regex_hits": rx,
        "timing": {"detector_sec": round(t_det, 1), "rules_sec": round(t_rules, 1), "total_sec": round(time.time() - t0, 1)},
        "min_gain": min_gain if min_gain is not None else (0.035 if strict else 0.03),
    }


def why(f: dict) -> str:
    parts = []
    if f["source"] == "local":
        parts.append(f"local: this sentence with its neighbours scores {f['local']:.2f} (the window is saturated, "
                     f"so no single rewrite moves its score)")
    if f["gain"] > 0:
        what = "the whole sentence" if f["granularity"] == "sentence" else f'"{f["unit"]}"'
        parts.append(f"detector: rewriting {what} lowers the score by {f['gain']:.3f}")
    for t in f["tells"]:
        parts.append(f'{"AI tell" if t["tell"] else "house style"} {t["id"]}: "{t["match"]}"')
    for s in f["stylint"]:
        parts.append(f"{'AI tell' if s['tell'] else 'house style'} [{s['tag']}] {s['message'].split(';')[0].split('. ')[0]}")
    return "; ".join(parts)


# ---------------------------------------------------------------- plain-text report

def marked(text: str, flags: list[dict]) -> str:
    """The text with flagged sentences wrapped as [[n: ...]]."""
    out, pos = [], 0
    for f in sorted(flags, key=lambda f: f["start"]):
        if f["start"] < pos:
            continue
        out += [text[pos:f["start"]], f"[[{f['n']}: ", text[f["start"]:f["end"]], "]]"]
        pos = f["end"]
    out.append(text[pos:])
    return "".join(out)


def report(r: dict, show_text: bool = True) -> str:
    L = []
    n = {k: sum(f["source"] == k for f in r["flagged"]) for k in ("detector", "local", "tell", "style")}
    n["detector"] += n["local"]
    L.append(f"slop score {r['score']:.3f} ({r['words']} words, {len(r['windows'])} window(s), scope {r['scope']}); "
             f"a signal, not a verdict: 22-29% of human Simple Wikipedia texts score above 0.2")
    L.append(f"flagged: {n['detector']} by the detector, {n['tell']} by AI-tell rules; {n['style']} house-style notes")
    if r.get("saturated"):
        L.append(f"saturated: window(s) {', '.join(str(k + 1) for k in r['saturated'])} score >= {SATURATED}; flags come "
                 f"from local 3-sentence scores (>= {LOCAL_FLAG}) and calibrated tells")
        if r["score"] >= 0.97:
            L.append("the whole text reads as AI-written; if you have the source material, `unslop write SOURCE` "
                     "will likely get further than fixing sentences")
    if r.get("stylint_error"):
        L.append(f"stylint not run: {r['stylint_error']}")
    if not r["long"]:
        if show_text:
            L += ["", marked(r["text"], r["flagged"]).rstrip()]
        L += ["", "Flagged (most score gain first):"]
        L += [_item(f) for f in r["flagged"]] or ["  none"]
    else:
        for w in r["windows"]:
            fl = [f for f in r["flagged"] if f["window"] == w["k"]]
            ps = w["paragraphs"]
            L += ["", f"== paragraphs {ps[0]}-{ps[-1]} (window score {w['score']:.3f}) =="]
            if show_text:
                seg = r["text"][w["start"]:w["end"]]
                L.append(marked(seg, [{**f, "start": f["start"] - w["start"], "end": f["end"] - w["start"]} for f in fl]))
            L += [_item(f) for f in sorted(fl, key=lambda f: (-f["gain"], f["start"]))] or ["  none flagged"]
    L += ["", f"rule hits: {len(r['stylint'])} stylint, {len(r['regex_hits'])} catalog regex; "
              f"time {r['timing']['total_sec']}s (detector {r['timing']['detector_sec']}s)"]
    return "\n".join(L) + "\n"


def _item(f: dict) -> str:
    g = (f"+{f['gain']:.3f}" if f["gain"] > 0 else f"L {f['local']:.2f}" if f["source"] == "local"
         else (" tell " if f["source"] == "tell" else " style"))
    return f"  {f['n']:>2}. [{g}] p{f['paragraph']}: {f['text']}\n        why: {f['why']}"
