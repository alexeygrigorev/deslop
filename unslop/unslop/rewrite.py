"""unslop rewrite: a paragraph of AI slop in, the same paragraph in normal prose out, with all its information.

Alexey, 2026-12-12: "I want a model that turns a paragraph of AI slop into normal text without losing information
there." The text keeps its paragraphs (split on blank lines, 1:1 in the output): headings, code blocks, lists, tables,
quotes and image/link-only lines stay as they are. Each prose paragraph goes through:

1. highlight: `unslop check` on the whole text once; its flagged sentences are hints for the paragraph they are in;
2. rewrite: Claude rewrites the whole paragraph in Alexey's voice rules, keeping its role (an article paragraph stays
   an article paragraph), with the neighbouring paragraphs as read-only context;
3. deterministic gates: links, numbers, names kept and none invented, no markdown, dashes, semicolons, list markers or
   paragraph breaks added, length within 0.5-1.4x (one retry with the reasons, else the original stays);
4. house style (contractions, dashes, semicolons) and the grammar pass with the light comma style;
5. information gate: a strict Claude judge lists every information unit of the original (facts, claims, numbers,
   names, links, qualifiers, opinions, reasons) and checks each one in the rewrite, and lists what the rewrite adds.
   Any loss, change or addition gets a minimal repair (up to 2) and a recheck; if it still fails, the original stays.

The detector score of each paragraph (as written and with commas stripped) is reported, never optimized.
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor

import fixable
from common import same_fact_present

from . import check as chk
from . import commas, remote, tells
from . import fix as fx

FENCE_RE = re.compile(r"^\s*(```|~~~)")
LIST_RE = re.compile(r"^\s*(?:[-*+•]\s+|\d+[.)]\s+)")
HEADING_RE = re.compile(r"^\s*#{1,6}\s")
TABLE_RE = re.compile(r"^\s*\|")
QUOTE_RE = re.compile(r"^\s*>")
ONLY_LINK_RE = re.compile(r"^\s*(?:!?\[[^\]]*\]\([^)]*\)|\[[^\]]*\]|https?://\S+)\s*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\([^)]+\)")
MIN_WORDS = 8  # shorter paragraphs are rewritten only when the highlighter flagged them

RULES = """You rewrite one paragraph of a text by Alexey Grigorev (software engineer, runs DataTalks.Club, writes for practitioners). The paragraph reads like AI writing. Rewrite it so it reads like normal prose he wrote himself, and keep every piece of its information.

The paragraph keeps its place and role. It is one paragraph of a longer {kind}: an article paragraph stays an article paragraph, an intro stays an intro, a closing line stays a closing line, a paragraph that leads into a list still leads into it. Do not turn it into a post, a summary, a headline or a list. Same language, same person (I, we, you), same tense.

Information (checked by a strict judge, claim by claim, both ways):
- Keep everything: every fact, claim, event, number, date, price, name, product, link, technical term, example, list item, reason, result, opinion, plan and condition, and who does what.
- Keep every qualifier as strong or as weak as it is: roughly, most, some, many, only, still, may, might, usually, I think, a few, for years. Do not make a claim more general, more specific, stronger or weaker.
- Add nothing: no new detail, reason, consequence, example, opinion, emphasis or summary line.
- Links and inline code stay exactly as they are, including markdown link syntax already in the paragraph.
- A rhetorical question goes: say the claim it implies as a plain statement ("What could possibly go wrong?" after a risky setup is "A lot can go wrong."), or drop it when the next sentence already says it.
- Pure staging carries no information and should go: teasers and announcements of what follows ("Here's how.", "The bigger lesson for me?", "Here's the thing:"), decorative emoji, bold labels, hype words. A question to the reader that asks for something (comments, replies) stays as a plain request.

How Alexey writes:
- Plain words, first person, contractions (I'm, don't, it's). Concrete verbs; say who does what.
- He explains like a colleague at the next desk: what, why and how, with because, since, so, but. Sentence length varies: a longer sentence with a clause next to a short one. Full sentences with articles and pronouns, no fragments, no telegraph style, no slogans, no tidy compressed summaries.
- No hype, no marketing register, no dramatic setup or reveal, no tidy contrasts ("not X, but Y", "X isn't A, it's B"), no triads for rhythm, no lead-ins that announce what follows, no rhetorical questions, no closing moral.
- No filler or slang: just, actually, really, pretty, super, basically, simply, honestly, truly, kick off, dive in, wrap up, folks, stuff, gonna.
- No markdown added (no bold, italics, headings, bullets), no dashes as punctuation (no em dash, en dash, " - " or "--" between clauses), no semicolons. Use a period, a comma, "and", "because", "so" or parentheses.

""" + commas.COMMA_STYLE + """

Rewrite the whole paragraph, not only the sentences the highlighter flagged (the flags show where it found AI tells; use them as hints). A sentence that is already plain may stay as it is. The result is one paragraph with no blank lines in it; if the original has line breaks inside (a short multi-line block), you may keep them.

Answer with JSON only, no code fence: {{"tells": ["<what read as AI, a few words each>"], "paragraph": "<the rewritten paragraph>"}}"""

JUDGE = """You check whether a REWRITE of a paragraph keeps exactly the information of the ORIGINAL. Be strict and complete.

Step 1. Split the ORIGINAL into atomic information units: each fact, claim, event, number, date, price, name, product, link, technical term, example, list item, reason or cause, result, opinion, plan, condition, contrast, request to the reader, and each qualifier or hedge that limits a claim ("roughly", "most", "may", "still", "only", "for years", "I think"). A compound sentence gives several units. Pure staging is not a unit: teasers that announce what follows ("Here's how."), a rhetorical question that the text answers right away, decorative emoji, bold, hype words that add no claim ("game-changer" is a claim only when nothing else in the paragraph says the same).
Step 2. For each unit say if the REWRITE states it with the same meaning: "kept"; "lost" (missing); "changed" (different meaning, actor, number, a weaker or stronger claim, a lost or added hedge, more general or more specific).
Step 3. List everything the REWRITE says that the ORIGINAL does not: an added detail, reason, consequence, example, opinion, hedge or summary. Rewording, reordering, splitting or merging sentences, contractions and dropping staging are fine.
Information is what a reader learns, not how it is said. Tone, irony, sarcasm, drama, emphasis and rhetorical form are not information: a rhetorical question counts only for the claim it implies ("What could possibly go wrong?" after a risky setup implies "a lot can go wrong", and a plain statement of that keeps it). Saying plainly what the ORIGINAL clearly implies is kept, not added. Do flag real changes of meaning, even small ones: a new label or category ("this attack" where the original never called it an attack), a wider or narrower scope, a changed actor, number or hedge.

Answer with JSON only, no code fence: {"units": [{"unit": "<short>", "status": "kept|lost|changed", "note": "<for lost or changed: what the rewrite says instead>"}], "added": [{"text": "<words from the rewrite>", "why": "<why it is new>"}]}"""

REPAIR = """You fix a REWRITE of a paragraph so it keeps exactly the information of the ORIGINAL. A judge found problems: units of the ORIGINAL that the rewrite lost or changed, and things the rewrite added. Edit the REWRITE minimally: put each lost or changed unit back with the ORIGINAL's meaning and strength, and remove each addition. Put a unit back as a plain statement in the rewrite's style; never bring back the ORIGINAL's AI phrasing (a rhetorical question, a "not X but Y" contrast, a teaser, a promise like "you'll leave knowing", hype). If the judge only complains about lost tone, irony or emphasis, say the claim plainly. Keep everything else in the REWRITE word for word. No markdown added, no dashes as punctuation, no semicolons, contractions, one paragraph.
Answer with JSON only, no code fence: {"paragraph": "<the fixed rewrite>"}"""


# ---------------------------------------------------------------- blocks

def blocks(text: str) -> list[dict]:
    """text.split("\\n\\n") with a kind for each piece: prose, heading, code, list, table, quote, link, short, empty.
    Pieces inside a fenced code block (which may contain blank lines) are code."""
    out, pos, in_code = [], 0, False
    for piece in text.split("\n\n"):
        lines = [l for l in piece.split("\n") if l.strip()]
        fences = sum(bool(FENCE_RE.match(l)) for l in piece.split("\n"))
        if in_code or fences:
            kind = "code"
            if fences % 2:
                in_code = not in_code
        elif not lines:
            kind = "empty"
        elif all(HEADING_RE.match(l) for l in lines):
            kind = "heading"
        elif any(LIST_RE.match(l) for l in lines):
            kind = "list"
        elif any(TABLE_RE.match(l) for l in lines):
            kind = "table"
        elif all(QUOTE_RE.match(l) for l in lines):
            kind = "quote"
        elif all(ONLY_LINK_RE.match(l) for l in lines):
            kind = "link"
        else:
            kind = "prose"
        out.append({"i": len(out), "start": pos, "end": pos + len(piece), "text": piece, "kind": kind})
        pos += len(piece) + 2
    return out


# ---------------------------------------------------------------- deterministic gates

def _md_count(s: str) -> int:
    return len(re.findall(r"\*\*|__|(?<!\w)_(?=\w)|`|^\s*#{1,6}\s|^\s*>", s, re.M)) + len(MD_LINK_RE.findall(s))


def gates(old: str, new: str, rest: str) -> list[str]:
    """Reasons a rewrite is rejected before the judge. rest: the text outside this paragraph (for invented names)."""
    out = []
    if not new.strip():
        return ["empty"]
    if "\n\n" in new.strip():
        out.append("split into several paragraphs")
    lost = [f for f in fx.facts(old) if not same_fact_present(f, new)]
    if lost:
        out.append("lost names/numbers/links: " + ", ".join(sorted(lost)[:6]))
    added = [f for f in fx.facts(new) if not same_fact_present(f, old) and not same_fact_present(f, rest)]
    if added:
        out.append("names/numbers not in the text: " + ", ".join(sorted(added)[:6]))
    if sorted(fixable.NUM_RE.findall(old)) != sorted(fixable.NUM_RE.findall(new)):
        out.append("numbers differ")
    if set(fx.URL_RE.findall(old)) != set(fx.URL_RE.findall(new)) or len(MD_LINK_RE.findall(new)) < len(MD_LINK_RE.findall(old)):
        out.append("links differ")
    if _md_count(new) > _md_count(old):
        out.append("markdown added")
    if LIST_RE.search(new) and not LIST_RE.search(old):
        out.append("list markers added")
    if fx.DASH_RE.search(re.sub(r"(?<=\d)[–-](?=\d)", "", new)):
        out.append("dash as punctuation")
    if fx.SEMICOLON_RE.search(new):
        out.append("semicolon")
    for rx in fixable.FILLER_RE:
        if len(rx.findall(new)) > len(rx.findall(old)):
            out.append(f"filler: {rx.findall(new)[0].strip()}")
            break
    ratio = len(new.split()) / max(1, len(old.split()))
    if len(old.split()) >= 15 and not 0.5 <= ratio <= 1.4:
        out.append(f"length {ratio:.2f}x of the original")
    return out


# ---------------------------------------------------------------- Claude steps

def _ctx(bl: list[dict], i: int) -> tuple[str, str]:
    prev = next((b["text"] for b in reversed(bl[:i]) if b["kind"] != "empty"), "")
    nxt = next((b["text"] for b in bl[i + 1:] if b["kind"] != "empty"), "")
    return prev, nxt


def rewrite_call(b: dict, prev: str, nxt: str, flags: list[dict], doc_kind: str, model: str | None,
                 retry: list[str] | None = None, last: str | None = None) -> tuple[str, list, float]:
    hit_ids = [t["id"] for f in flags for t in f["tells"]]
    for f in flags:
        hit_ids += [t["id"] for s in f["stylint"] for t in tells.by_stylint_tag(s["tag"])]
    tl = tells.prompt_tells(hit_ids, "articles" if doc_kind == "article" else "posts", n_general=25)
    system = RULES.format(kind=doc_kind) + "\n\nAI-writing tells to look for (from our catalog):\n" + "\n".join(tells.brief(t) for t in tl)
    user = []
    if prev:
        user += ["Previous paragraph (context only, do not rewrite):", "<<<", prev, ">>>", ""]
    if nxt:
        user += ["Next paragraph (context only, do not rewrite):", "<<<", nxt, ">>>", ""]
    user += ["PARAGRAPH to rewrite:", "<<<", b["text"], ">>>", ""]
    if flags:
        user.append("Highlighted sentences in it:")
        user += [f'- "{f["text"]}": {f["why"]}' for f in flags]
    else:
        user.append("The highlighter flagged no single sentence here; look at the whole paragraph.")
    if retry:
        user += ["", "Your previous rewrite was rejected:", "<<<", last or "", ">>>",
                 "Reasons: " + "; ".join(retry) + ". Rewrite again from the original paragraph and avoid these."]
    r = fx.run_claude_json(system, "\n".join(user), model)
    return str(r["data"].get("paragraph") or "").strip(), r["data"].get("tells", []), r.get("cost") or 0.0


def judge(original: str, rewrite: str, model: str | None = None) -> tuple[dict, float]:
    user = f"ORIGINAL:\n<<<\n{original.strip()}\n>>>\n\nREWRITE:\n<<<\n{rewrite.strip()}\n>>>"
    r = fx.run_claude_json(JUDGE, user, model)
    units = [u for u in r["data"].get("units", []) if isinstance(u, dict)]
    added = [a for a in r["data"].get("added", []) if isinstance(a, dict)]
    bad = [u for u in units if str(u.get("status", "kept")).lower() != "kept"]
    return {"units": units, "added": added, "n": len(units), "kept": len(units) - len(bad), "bad": bad,
            "ok": not bad and not added}, r.get("cost") or 0.0


def repair(original: str, rewrite: str, j: dict, model: str | None = None) -> tuple[str, float]:
    probs = [f'- {u.get("status")}: {u.get("unit")} ({u.get("note", "")})' for u in j["bad"]]
    probs += [f'- added: "{a.get("text")}" ({a.get("why", "")})' for a in j["added"]]
    user = (f"ORIGINAL:\n<<<\n{original.strip()}\n>>>\n\nREWRITE:\n<<<\n{rewrite.strip()}\n>>>\n\nProblems:\n"
            + "\n".join(probs))
    r = fx.run_claude_json(REPAIR, user, model)
    return str(r["data"].get("paragraph") or "").strip(), r.get("cost") or 0.0


def _passes(text: str, model: str | None) -> tuple[str, float, list]:
    hs = fx.house_style_pass(text, model)
    gp = fx.grammar_pass(hs["text"], model, text)
    return gp["text"].strip(), hs["cost"] + gp["cost"], [f for f in hs["fixes"] + gp["fixes"] if f.get("applied")]


def one_paragraph(b: dict, bl: list[dict], text: str, flags: list[dict], doc_kind: str, model: str | None,
                  log=None) -> dict:
    """Rewrite one prose paragraph through all gates. Returns the paragraph record."""
    rest = text[:b["start"]] + text[b["end"]:]
    prev, nxt = _ctx(bl, b["i"])
    rec = {"i": b["i"], "before": b["text"], "flags": [{"text": f["text"], "why": f["why"], "source": f["source"],
                                                       "gain": f["gain"]} for f in flags],
           "steps": [], "cost": 0.0}
    try:
        new, tl, c = rewrite_call(b, prev, nxt, flags, doc_kind, model)
        rec["cost"] += c
        rec["tells"] = tl
        why = gates(b["text"], new, rest)
        rec["steps"].append({"step": "rewrite", "text": new, "gates": why})
        if why:
            new2, tl, c = rewrite_call(b, prev, nxt, flags, doc_kind, model, retry=why, last=new)
            rec["cost"] += c
            why2 = gates(b["text"], new2, rest)
            rec["steps"].append({"step": "rewrite retry", "text": new2, "gates": why2})
            if why2:
                return {**rec, "after": b["text"], "status": "fallback", "reason": "gates: " + "; ".join(why2)}
            new = new2
        new, c, pf = _passes(new, model)
        rec["cost"] += c
        rec["steps"].append({"step": "house style + grammar", "text": new, "fixes": pf})
        j, c = judge(b["text"], new, model)
        rec["cost"] += c
        rec["steps"].append({"step": "judge", "info": j})
        for k in range(2):
            if j["ok"]:
                break
            fixed, c = repair(b["text"], new, j, model)
            rec["cost"] += c
            why = gates(b["text"], fixed, rest)
            rec["steps"].append({"step": f"repair {k + 1}", "text": fixed, "gates": why})
            if why:
                continue
            fixed, c, pf = _passes(fixed, model)
            rec["cost"] += c
            j2, c = judge(b["text"], fixed, model)
            rec["cost"] += c
            rec["steps"].append({"step": f"judge {k + 2}", "info": j2})
            new, j = fixed, j2
        rec["info"] = j
        if not j["ok"]:
            return {**rec, "after": b["text"], "status": "fallback",
                    "reason": "info: " + "; ".join([f'{u.get("status")} {u.get("unit")}' for u in j["bad"]]
                                                   + [f'added "{a.get("text")}"' for a in j["added"]])}
        if fx._words(new) == fx._words(b["text"]):
            return {**rec, "after": b["text"], "status": "unchanged", "reason": "same words"}
        return {**rec, "after": new, "status": "rewritten"}
    except RuntimeError as ex:
        return {**rec, "after": b["text"], "status": "fallback", "reason": f"error: {ex}"}
    finally:
        if log:
            log(f"  p{b['i'] + 1}: done")


def rewrite(text: str, model: str | None = None, doc_kind: str | None = None, workers: int = 6, log=print,
            report: dict | None = None, score: bool = True) -> dict:
    """Rewrite every prose paragraph of text (normalized). Returns {text, doc_kind, paragraphs, report, cost}."""
    bl = blocks(text)
    if doc_kind is None:
        doc_kind = "article" if len(text.split()) > 400 or any(b["kind"] == "heading" for b in bl) else "social media post"
    log(f"highlighting ({len(text.split())} words)...")
    r = report or chk.analyze(text)
    real = [f for f in r["flagged"] if f["source"] != "style" or f["tells"] or f["stylint"]]
    todo = []
    for b in bl:
        fl = [f for f in real if b["start"] <= f["start"] < b["end"]]
        b["flags"] = fl
        if b["kind"] == "prose" and (len(b["text"].split()) >= MIN_WORDS or any(f["source"] != "style" for f in fl)):
            todo.append(b)
    log(f"{len(todo)} of {len(bl)} paragraphs are prose to rewrite; rewriting with {workers} workers...")
    with ThreadPoolExecutor(workers) as ex:
        recs = list(ex.map(lambda b: one_paragraph(b, bl, text, b["flags"], doc_kind, model, log), todo))
    by_i = {x["i"]: x for x in recs}
    pars = []
    for b in bl:
        x = by_i.get(b["i"]) or {"i": b["i"], "before": b["text"], "after": b["text"], "status": "kept",
                                 "reason": b["kind"] if b["kind"] != "prose" else "short, not flagged", "cost": 0.0}
        pars.append({**x, "kind": b["kind"]})
    out = "\n\n".join(p["after"] for p in pars)
    if score:
        prose = [p for p in pars if p["status"] in ("rewritten", "fallback", "unchanged")]
        sc = fx.score2([p["before"] for p in prose] + [p["after"] for p in prose])
        n = len(prose)
        for p, a, z in zip(prose, sc[:n], sc[n:]):
            p["score_before"], p["score_before_nc"] = round(a[0], 4), round(a[1], 4)
            p["score_after"], p["score_after_nc"] = round(z[0], 4), round(z[1], 4)
    return {"text": out, "doc_kind": doc_kind, "paragraphs": pars, "report": {k: v for k, v in r.items() if k != "local"},
            "cost": round(sum(p.get("cost") or 0 for p in pars), 3),
            "words_changed": round(fx.words_changed(text, out), 1)}


def summary(res: dict) -> str:
    L = []
    for p in res["paragraphs"]:
        if p["status"] == "kept":
            continue
        sc = (f" score {p['score_before']:.2f} -> {p['score_after']:.2f} (no commas {p['score_before_nc']:.2f} -> "
              f"{p['score_after_nc']:.2f})" if "score_before" in p else "")
        info = p.get("info")
        inf = (f"; info: {info['kept']}/{info['n']} units kept, {len(info['added'])} added" if info else "")
        L.append(f"== p{p['i'] + 1}: {p['status']}{' (' + p['reason'] + ')' if p.get('reason') else ''}{sc}{inf}")
        if p["status"] == "rewritten":
            L += [f"  - {p['before']}", f"  + {p['after']}",
                  f"    words changed {fx.words_changed(p['before'], p['after']):.0f}%"]
        else:
            L.append(f"    {p['before'][:200]}")
        L.append("")
    n = {s: sum(p["status"] == s for p in res["paragraphs"]) for s in ("rewritten", "fallback", "unchanged", "kept")}
    L.append(f"{len(res['paragraphs'])} paragraphs ({res['doc_kind']}): {n['rewritten']} rewritten, {n['fallback']} kept "
             f"after a failed gate, {n['unchanged']} unchanged, {n['kept']} not prose or too short; words changed "
             f"{res['words_changed']}%; Claude ${res['cost']:.2f}. The score is a signal, not the goal.")
    return "\n".join(L) + "\n"
