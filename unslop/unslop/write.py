"""unslop write: draft a post from Alexey's own material, then check -> fix rounds until clean.

1. Plan: Claude lists the points the post has to make, from SOURCE (and the brief), each with its specifics.
2. Best of k: k drafts in parallel (Claude), each from the same prompt: the plan, voice rules distilled from
   Alexey's pre-2023 written prose, and those examples (examples/voice/examples.jsonl, pre-Dec 2022, detector
   0.004-0.05). Transcripts are source material only, never the style target. Each draft must pass the draft
   gates: no names, numbers or links that are not in SOURCE, no markdown, no list unless the brief asks for one
   (or the source has a long one), no dashes as punctuation, no lead-in lines ("Here is how it would work:"), no
   filler, not too long. A draft that fails gets one redraft told what failed. Then one coverage call checks every
   draft against the plan (a point that is missing or got vaguer is lost). The detector scores the drafts that
   pass everything and the lowest one wins. The score only picks among drafts that already passed the gates.
3. Up to 3 rounds of `check` + `fix` (gated) on the winner. Stop when nothing is flagged, nothing was applied, or
   the score stops improving. After each round the coverage check runs again; a round that loses a point is undone.
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import same_fact_present

from . import check as chk
from . import fix as fx
from . import remote
from . import tells

VOICE = Path(__file__).resolve().parents[1] / "examples" / "voice" / "examples.jsonl"

KINDS = {
    "linkedin": "A LinkedIn post: 80-220 words, short paragraphs separated by blank lines, plain text. "
                "No hashtags, no emoji, no headline formatting. Links go on their own line.",
    "x": "An X post: at most 280 characters, one or two plain sentences, no hashtags, no emoji.",
    "telegram": "A Telegram channel post: 40-150 words, short paragraphs, plain text, no emoji.",
    "newsletter": "A newsletter section: 200-500 words in paragraphs, plain text, no headings.",
}
MAX_WORDS = {"linkedin": 220, "x": 55, "telegram": 150, "newsletter": 500}

WRITE_RULES = """You write a post for Alexey Grigorev (software engineer, runs DataTalks.Club) from his own material. The goal is a post he would approve without rewriting.

How to use the SOURCE:
- Everything in the post must come from the SOURCE: every claim, example, name, number and link. Add nothing: no invented results, no opinions he did not state, no calls to action he did not give.
- Make every point of the PLAN, with its specifics (the concrete steps, tools, numbers, examples). Leave out side remarks rather than compressing everything into abstractions.
- Stay close to his own words and sentence shapes. Keep his phrasing where it already works and only clean up what a voice transcript breaks (fillers, false starts, repeated words, run-on sentences). A light edit beats a rewrite. If the SOURCE is in Russian, write in English and keep his way of saying things.
"""

# Distilled from the pre-2023 examples (DTC blog, course READMEs, his StackExchange answers). Our own wording.
VOICE_GUIDE = """How Alexey writes (study the examples, they are prose he wrote himself before AI tools):
- He starts with his situation or the plain fact, not a hook: "I was looking for X, but...", "I don't know much about X, but to me it looks like Y.", "Our job doesn't end when the model is deployed." No teaser, no question to the reader, no "Here's the thing".
- He explains like a colleague at the next desk: what he wants, why, and how it would work, in that order. He gives the reason with because, since, so, that's why.
- Sentence length varies a lot. A long sentence with a clause or two ("Although it's quite hard to do it with just 4 training examples, I'll try.") sits next to a short one ("But that's not enough."). Do not write every sentence short, and do not write sentence fragments.
- Steps go in prose with plain connectors: first of all, then, once, after that, also, for example, in some cases. He does not number them unless there are many and the reader has to follow them.
- He hedges the way people do in conversation: I think, I would try, it may, it should be enough, usually it's not a big deal. He does not oversell.
- Full sentences with articles and pronouns. No telegraph style, no tidy compressed summaries ("The business keeps running and things keep happening."), no slogans.
- He does not announce what comes next ("Here is how it would work:", "Here's what I learned:", "The idea is simple:"). He just says it.
- He stops when the content ends. If there is a practical last line (a link, where the code is, what to do if you're interested), that's the end. No closing moral, no recap, no question to drive comments.
- Plain words, first person, contractions. Concrete verbs; say who does what. No hype, no marketing register, no dramatic setup or reveal, no takeaway promises ("you'll leave with"), no tidy contrasts ("not X, but Y"), no triads for rhythm.
- No filler or slang (just, actually, really, pretty, super, basically, honestly, kick off, dive in, folks, stuff, gonna).
- No markdown at all (no bold, italics, headings, bullet or numbered lists) and no dashes as punctuation (no em dash, en dash or " - " between clauses). Use a comma, a period or a new sentence.
"""

PLAN = """You plan a short post for Alexey Grigorev from his own material (notes or a voice transcript, possibly in Russian). List the points the post has to make, in the order a reader needs them. Each point is one short line in English and keeps its specifics: the concrete step, tool, name, number or example from the SOURCE. Take only what the SOURCE says, and write names, products and numbers exactly as the SOURCE has them (do not expand or correct a name); leave out side remarks, false starts and things he says he is unsure about unless they matter to the point. Usually 3-7 points.
Answer with JSON only, no code fence: {"points": ["..."]}"""


# Drafts differ by one instruction each, all inside his voice, so best-of-k picks among real alternatives instead
# of near copies. None of them asks for anything the voice rules forbid.
ANGLES = [
    "Stay as close to the SOURCE wording and order as you can; change only what a transcript breaks.",
    "Tell it in the first person, as what he has and what he wants (\"I have\", \"I want\", \"I would\"), and use "
    "\"you\" for the reader only where the SOURCE does.",
    "Write it like his StackExchange answers in the examples: a few longer sentences that give the reasoning "
    "(because, since, so, although) next to short ones, in 2-4 paragraphs.",
    "Write it like his DTC blog examples: explain the idea plainly to a colleague who hasn't heard it, in the order "
    "situation, what he wants, how it would work, what's next.",
]


def voice_examples() -> list[dict]:
    return [json.loads(l) for l in open(VOICE, encoding="utf-8") if l.strip()]


def build_prompt(source: str, kind: str, brief: str | None, points: list[str] | None = None) -> tuple[str, str]:
    tl = tells.prompt_tells([], "posts", n_general=25)
    ex = "\n\n".join(f"Example {i} ({e['date']}):\n<<<\n{e['text']}\n>>>" for i, e in enumerate(voice_examples(), 1))
    system = (WRITE_RULES + "\n" + VOICE_GUIDE + "\nAI-writing tells to avoid (from our catalog):\n"
              + "\n".join(tells.brief(t) for t in tl)
              + "\n\nStyle examples, Alexey's own writing (match the register and rhythm, not the topics):\n\n" + ex
              + '\n\nAnswer with JSON only, no code fence: {"post": "<the post>", "key_points": ["<each point from the '
              'SOURCE that the post makes, one short line each>"]}')
    user = f"Kind: {KINDS[kind]}\n"
    if brief:
        user += f"Brief from Alexey: {brief}\n"
    if points:
        user += "\nPLAN (the points to make):\n" + "\n".join(f"- {p}" for p in points) + "\n"
    user += f"\nSOURCE:\n<<<\n{source.strip()}\n>>>"
    return system, user


def _ask(system: str, user: str, model: str | None) -> tuple[dict, dict]:
    cl = fx.run_claude_json(system, user, model)
    return cl["data"], cl


def unsupported(post: str, source: str) -> list[str]:
    """Names, numbers and links in the post that the source does not have."""
    return sorted(f for f in fx.facts(post) if not same_fact_present(f, source))


# ---------------------------------------------------------------- draft gates

LIST_LINE_RE = re.compile(r"^\s*(?:[-*+•]\s+|\d+[.)]\s+)", re.M)
MD_RE = re.compile(r"\*\*|__|^#{1,6}\s|\[[^\]]+\]\([^)]+\)|`", re.M)
LEADIN_RE = re.compile(r"(?:^|\n)[^\n]{0,80}:\s*(?:\n|$)")  # a line that ends with a colon and leads into what follows
LEADIN_PHRASE_RE = re.compile(r"\bhere(?:'s| is| are)\s+(?:how|what|why|the)\b|\bthe idea is simple\b|\bhere's the thing\b", re.I)
DRAFT_FILLER_RE = re.compile(r"\b(?:just|actually|really|basically|honestly|pretty much|super|gonna|wanna|folks|stuff"
                             r"|kick(?:s|ed|ing)? off|dive in|deep dive)\b", re.I)


def list_allowed(source: str, brief: str | None) -> bool:
    """Lists only when the brief asks for one or the source has a long one (6+ items), which prose can't carry."""
    if brief and re.search(r"\b(?:list|bullets?|numbered|steps)\b", brief, re.I):
        return True
    return len(LIST_LINE_RE.findall(source)) >= 6


def draft_gates(post: str, source: str, kind: str, allow_lists: bool) -> list[str]:
    """Reasons a draft is rejected before scoring (empty = passes)."""
    out = []
    bad = unsupported(post, source)
    if bad:
        out.append("facts not in the source: " + ", ".join(bad))
    if not allow_lists and LIST_LINE_RE.search(post):
        out.append("list: write the steps as prose, the source and brief don't need a list")
    if MD_RE.search(post):
        out.append("markdown")
    if fx.DASH_RE.search(post):
        out.append("dash used as punctuation")
    lead = [m.group(0).strip() for m in LEADIN_RE.finditer(post) if not re.search(r"https?://", m.group(0))]
    lead += [m.group(0) for m in LEADIN_PHRASE_RE.finditer(post)]
    if lead:
        out.append("lead-in that announces what follows: " + "; ".join(lead[:3]))
    fill = sorted({m.group(0).lower() for m in DRAFT_FILLER_RE.finditer(post)})
    if fill:
        out.append("filler: " + ", ".join(fill))
    words = len(post.split())
    if words > MAX_WORDS[kind] * 1.2:
        out.append(f"too long: {words} words, the kind allows about {MAX_WORDS[kind]}")
    return out


COVERAGE = """You check whether an edited post still makes every key point of an earlier version. A point counts as kept when a reader of the edited post still learns it, with its specifics (the concrete step, tool, number or example), in any wording. A point that became vaguer or more abstract is lost.
Answer with JSON only, no code fence: {"lost": ["<each key point that is missing or flattened>"]}"""

COVERAGE_MANY = """You check several drafts of one post against the plan of points it has to make. A point counts as made when a reader of the draft learns it, with its specifics (the concrete step, tool, name, number or example), in any wording. A point that is missing, got vaguer or more abstract, or changed its meaning is lost. Also list any claim in a draft that the SOURCE does not support (an invented result, opinion, reason or call to action).
Answer with JSON only, no code fence: {"drafts": [{"id": <draft id>, "lost": ["<point>"], "invented": ["<claim>"]}]}"""


def coverage_lost(points: list[str], before: str, after: str, model: str | None) -> list[str]:
    if not points or before == after:
        return []
    user = ("Key points:\n" + "\n".join(f"- {p}" for p in points) + f"\n\nEarlier version:\n<<<\n{before}\n>>>"
            f"\n\nEdited post:\n<<<\n{after}\n>>>")
    data, _ = _ask(COVERAGE, user, model)
    return [str(x) for x in data.get("lost", [])]


def coverage_many(points: list[str], source: str, drafts: dict[int, str], model: str | None) -> tuple[dict, dict]:
    user = ("Plan:\n" + "\n".join(f"- {p}" for p in points) + f"\n\nSOURCE:\n<<<\n{source.strip()}\n>>>\n\n"
            + "\n\n".join(f"Draft {i}:\n<<<\n{t}\n>>>" for i, t in drafts.items()))
    data, cl = _ask(COVERAGE_MANY, user, model)
    out = {}
    for d in data.get("drafts", []):
        try:
            out[int(d.get("id"))] = {"lost": [str(x) for x in d.get("lost", [])],
                                     "invented": [str(x) for x in d.get("invented", [])]}
        except (TypeError, ValueError):
            continue
    return out, cl


def _one_draft(system, user, source, kind, allow_lists, model, angle=None) -> dict:
    """One draft; one redraft told what failed when the first fails the draft gates."""
    cost, sec = [], []
    if angle:
        user += "\n\nFor this draft: " + angle
    data, cl = _ask(system, user, model)
    cost.append(cl.get("cost") or 0.0)
    sec.append(cl["sec"])
    post = chk.normalize(str(data.get("post", "")))
    gates = draft_gates(post, source, kind, allow_lists)
    tries = [{"post": post, "gates": gates}]
    if gates:
        data, cl = _ask(system, user + "\n\nYour previous draft:\n<<<\n" + post + "\n>>>\nIt failed these checks: "
                        + "; ".join(gates) + ". Write it again from the SOURCE and fix them.", model)
        cost.append(cl.get("cost") or 0.0)
        sec.append(cl["sec"])
        post = chk.normalize(str(data.get("post", "")))
        gates = draft_gates(post, source, kind, allow_lists)
        tries.append({"post": post, "gates": gates})
    return {"post": post, "gates": gates, "tries": tries, "cost": sum(cost), "sec": sum(sec)}


def best_draft(source: str, kind: str, brief: str | None, points: list[str], k: int, model: str | None,
               log=print) -> dict:
    """k drafts in parallel, gated, coverage-checked, scored; returns the winner and all candidates."""
    allow_lists = list_allowed(source, brief)
    system, user = build_prompt(source, kind, brief, points)
    with ThreadPoolExecutor(max_workers=k) as ex:
        cands = list(ex.map(lambda i: _one_draft(system, user, source, kind, allow_lists, model, ANGLES[i % len(ANGLES)]),
                            range(k)))
    for i, c in enumerate(cands, 1):
        c["id"], c["angle"] = i, (i - 1) % len(ANGLES)
    cost = [c["cost"] for c in cands]
    cov, cl = coverage_many(points, source, {c["id"]: c["post"] for c in cands}, model)
    cost.append(cl.get("cost") or 0.0)
    scores = remote.score([c["post"] for c in cands])
    for c, s in zip(cands, scores):
        c["score"] = s
        cv = cov.get(c["id"], {"lost": ["coverage check gave no answer"], "invented": []})
        c["lost"], c["invented"] = cv["lost"], cv["invented"]
        c["ok"] = not c["gates"] and not c["lost"] and not c["invented"]
        log(f"draft {c['id']}: score {s:.3f}, {len(c['post'].split())} words, "
            + ("passes" if c["ok"] else f"fails: gates {c['gates']} lost {c['lost']} invented {c['invented']}"))
    # passing drafts by score; if none passes, the one with the fewest problems (facts and coverage weigh most)
    def badness(c):
        return (0 if c["ok"] else 1, 3 * len(c["lost"]) + 3 * len(c["invented"]) + len(c["gates"]), c["score"])
    win = min(cands, key=badness)
    return {"winner": win, "candidates": cands, "allow_lists": allow_lists, "cost": sum(cost)}


PARAGRAPHS = """You rewrite the paragraphs of a post by Alexey Grigorev, in his voice, so that each reads like he wrote it himself. For every paragraph write 3 alternative versions. Each alternative:
- says the same things with the same specifics: every name, number, link, step, example, hedge (can, might, I think, some, only) and who does what stays; nothing is added (no new claims, reasons, opinions, examples or calls to action) and nothing is dropped;
- reads well between the paragraphs around it, without repeating them;
- differs from the original in how the sentences are built, not by one word: join two sentences with because, so, but or although, split a long one, reorder a clause, put a step into a plain sentence, or go back to the SOURCE's own wording where the original made it tidier;
- follows the voice rules below. No markdown, no lists, no dashes as punctuation, no filler or slang, no lead-in lines that announce what follows.
If a paragraph is a single short practical line (a link, where to find something), give it back unchanged three times.

""" + VOICE_GUIDE + """
Answer with JSON only, no code fence: {"paragraphs": [{"p": <paragraph number>, "alts": ["...", "...", "..."]}]}"""


def paragraph_pass(post: str, points: list[str], source: str, kind: str, allow_lists: bool, model: str | None,
                   min_gain: float = 0.01, log=print) -> dict:
    """Best-of-n per paragraph: Claude writes 3 alternatives for each paragraph; an alternative counts only when it
    keeps the paragraph's facts, adds none that the SOURCE lacks and passes the draft gates. The detector rescores the
    post with each gated alternative in place; the best ones are applied greedily while the post score keeps going
    down by at least min_gain each. Then one coverage check against the plan; if it loses a point, the pass is undone."""
    pars = post.rstrip("\n").split("\n\n")
    user = ("Plan of the post:\n" + "\n".join(f"- {p}" for p in points) + f"\n\nSOURCE:\n<<<\n{source.strip()}\n>>>\n\n"
            + "Post, by paragraph:\n" + "\n\n".join(f"[{i}] {p}" for i, p in enumerate(pars, 1)))
    data, cl = _ask(PARAGRAPHS, user, model)
    cost, sec = [cl.get("cost") or 0.0], [cl["sec"]]
    alts, rejected = [], []
    for item in data.get("paragraphs", []):
        try:
            i = int(item.get("p")) - 1
        except (TypeError, ValueError):
            continue
        if not 0 <= i < len(pars):
            continue
        old = pars[i]
        for a in item.get("alts", []):
            a = " ".join(str(a).split())
            if not a or a == " ".join(old.split()):
                continue
            why = []
            lost = sorted(f for f in fx.facts(old) if not same_fact_present(f, a))
            if lost:
                why.append("drops " + ", ".join(lost))
            gates = [g for g in draft_gates(a, source, kind, allow_lists) if not g.startswith("too long")]
            why += gates
            if len(a.split()) > 1.5 * len(old.split()) + 5:
                why.append("much longer")
            (rejected if why else alts).append({"p": i, "old": old, "new": a, "why": why})
    base = remote.score([post])[0]
    if not alts:
        return {"text": post, "applied": [], "rejected": rejected, "tried": 0, "cost": sum(cost), "sec": sum(sec),
                "score_before": base, "score_after": base}
    texts = []
    for a in alts:
        ps = list(pars)
        ps[a["p"]] = a["new"]
        texts.append("\n\n".join(ps) + "\n")
    for a, s in zip(alts, remote.score(texts)):
        a["score"] = s
    best = {}
    for a in alts:  # best alternative per paragraph
        if a["score"] < base - min_gain and (a["p"] not in best or a["score"] < best[a["p"]]["score"]):
            best[a["p"]] = a
    cur, cur_s, applied = list(pars), base, []
    for a in sorted(best.values(), key=lambda x: x["score"]):
        trial = list(cur)
        trial[a["p"]] = a["new"]
        s = remote.score(["\n\n".join(trial) + "\n"])[0]
        if s < cur_s - min_gain / 2:
            cur, cur_s = trial, s
            applied.append({**a, "post_score": s})
    text = "\n\n".join(cur) + "\n"
    if applied:
        lost = coverage_lost(points, post, text, model)
        if lost:
            log(f"paragraph pass undone, it lost key points {lost}")
            return {"text": post, "applied": [], "rejected": rejected + [{**a, "why": ["coverage"]} for a in applied],
                    "tried": len(alts), "cost": sum(cost), "sec": sum(sec), "score_before": base, "score_after": base}
    log(f"paragraph pass: {len(alts)} gated alternatives ({len(rejected)} rejected), applied {len(applied)}, "
        f"score {base:.3f} -> {cur_s:.3f}")
    return {"text": text, "applied": [{k: a[k] for k in ("p", "old", "new", "score", "post_score")} for a in applied],
            "rejected": rejected, "tried": len(alts), "cost": sum(cost), "sec": sum(sec), "score_before": base,
            "score_after": cur_s}


def write(source: str, kind: str = "linkedin", brief: str | None = None, model: str | None = None, rounds: int = 3,
          check_opts: dict | None = None, log=print, k: int = 4, par_pass: bool = False) -> dict:
    check_opts = check_opts or {}
    plan_user = (f"Kind: {KINDS[kind]}\n" + (f"Brief from Alexey: {brief}\n" if brief else "")
                 + f"\nSOURCE:\n<<<\n{source.strip()}\n>>>")
    pdata, cl = _ask(PLAN, plan_user, model)
    cost, claude_sec = [cl.get("cost") or 0.0], [cl["sec"]]
    points = [str(p) for p in pdata.get("points", [])]
    bad = unsupported("\n".join(points), source)
    if bad:  # the plan must not bring in names the drafts are not allowed to use
        log(f"plan has facts not in the source: {bad}; replanning once")
        pdata, cl = _ask(PLAN, plan_user + "\n\nYour previous plan used names or numbers that are not in the SOURCE: "
                         + ", ".join(bad) + ". Write names and numbers only as the SOURCE has them.", model)
        cost.append(cl.get("cost") or 0.0)
        points = [str(p) for p in pdata.get("points", [])]
    log(f"plan: {len(points)} points")
    bd = best_draft(source, kind, brief, points, k, model, log=log)
    cost.append(bd["cost"])
    claude_sec.append(max(c["sec"] for c in bd["candidates"]))
    win = bd["winner"]
    post = draft = win["post"]
    log(f"picked draft {win['id']} ({win['score']:.3f}{'' if win['ok'] else ', no draft passed every gate'})")
    pp = {"applied": [], "tried": 0}
    if par_pass and len(post.split("\n\n")) > 1:
        pp = paragraph_pass(post, points, source, kind, bd["allow_lists"], model, log=log)
        cost.append(pp["cost"])
        claude_sec.append(pp["sec"])
        post = pp["text"]
    allow = bd["allow_lists"]

    def accept(before, after):
        new_gates = [g for g in draft_gates(after, source, kind, allow) if g not in draft_gates(before, source, kind, allow)]
        if new_gates:
            return "draft gates: " + "; ".join(new_gates)
        lost = coverage_lost(points, before, after, model)
        return ("lost key points: " + "; ".join(lost)) if lost else None

    lp = fx.loop(post, model, rounds, check_opts, accept=accept, log=log)
    cost.append(lp["cost"])
    claude_sec.append(lp["sec"])
    post, report, history, fixes = lp["text"], lp["report"], lp["rounds"], lp["fixes"]
    house = lp.get("house_style", {})
    cands = [{"id": c["id"], "angle": c["angle"], "score": c["score"], "ok": c["ok"], "gates": c["gates"], "lost": c["lost"],
              "invented": c["invented"], "post": c["post"], "redrafted": len(c["tries"]) > 1} for c in bd["candidates"]]
    return {"source": source, "kind": kind, "brief": brief, "draft": draft, "post": post, "key_points": points,
            "picked": win["id"], "candidates": cands, "draft_gates_final": draft_gates(post, source, kind, bd["allow_lists"]),
            "score_draft": win["score"], "score_checked": history[0]["score"], "score": remote.score([post])[0],
            "paragraph_pass": pp.get("applied", []), "rounds": history, "fixes": fixes,
            "checked_text": pp.get("text") or draft, "remaining": fx.highlights(report),
            "house_style": house, "words_changed_draft_final": round(fx.words_changed(draft, post), 1),
            "words_changed_source_final": round(fx.words_changed(source, post), 1),
            "unsupported_facts": unsupported(post, source), "claude_cost": round(sum(cost), 4),
            "claude_sec": round(sum(claude_sec), 1)}


def summary(r: dict) -> str:
    L = [r["post"].rstrip(), "", "-" * 60,
         f"score {r['score']:.3f} (draft {r['score_draft']:.3f}); rounds: "
         + ", ".join(f"{h['round']}: {h['score']:.3f}/{h['flagged']} flagged" for h in r["rounds"])]
    if r.get("candidates"):
        L.append("drafts: " + ", ".join(f"{c['id']}: {c['score']:.3f}{'' if c['ok'] else ' (failed)'}"
                                        + (" <- picked" if c["id"] == r["picked"] else "") for c in r["candidates"]))
    if r.get("draft_gates_final"):
        L.append(f"WARNING: final post fails draft gates: {'; '.join(r['draft_gates_final'])}")
    if r["unsupported_facts"]:
        L.append(f"WARNING: facts not in the source: {', '.join(r['unsupported_facts'])}")
    if r.get("paragraph_pass"):
        L.append(f"paragraph rewrites applied ({len(r['paragraph_pass'])}):")
        L += [f"  p{a['p'] + 1} - {a['old']}\n     + {a['new']}" for a in r["paragraph_pass"]]
    L.append(fx.loop_report(r["checked_text"], {"rounds": r["rounds"], "fixes": r["fixes"], "text": r["post"],
                                                "house_style": r.get("house_style")}).rstrip())
    if r["remaining"]:
        L.append(f"remaining highlights ({len(r['remaining'])}):")
        L += [f"  {f['n']}. {f['text']}\n     why: {f['why']}" for f in r["remaining"]]
    L.append(f"claude: {r['claude_sec']}s, ${r['claude_cost']:.3f}")
    return "\n".join(L) + "\n"


LEGEND = ("SOURCE = Alexey's raw material (the input: a note or voice transcript); DRAFT = unslop write's first "
          "version (best of 4 drafts); FINAL = after highlight -> fix rounds and the house-style pass. Highlights = "
          "what the highlighter still flags.")


def review_row(r: dict, rid: str, title: str) -> dict:
    """A review-tool row (review/sets/*.jsonl, post view): source, first draft and final post side by side."""
    return {"id": rid, "title": title, "kind": "post", "source": "unslop write",
            "versions": [{"name": "source", "text": r["source"], "score": None, "words": []},
                         {"name": "draft", "text": r["draft"], "score": r["score_draft"], "hl": "spans",
                          "words": fx.span_words(r["rounds"][0]["highlights"]) if r["checked_text"] == r["draft"] else []},
                         {"name": "final", "text": r["post"], "score": r["score"], "hl": "spans",
                          "words": fx.span_words(r["remaining"])}],
            "meta": {"notes": [LEGEND], "legend": LEGEND, "changed": r["post"] != r["draft"], "kind": r["kind"], "rounds": r["rounds"],
                     "invented": r["unsupported_facts"], "key_points": r["key_points"],
                     "picked": r.get("picked"), "drafts": [{k: c[k] for k in ("id", "angle", "score", "ok", "gates", "lost", "invented")}
                                                           for c in r.get("candidates", [])],
                     "draft_gates_final": r.get("draft_gates_final", []),
                     "fixes": [{"sentence": a["old"], "text": "", "fix": a["new"], "granularity": "paragraph",
                                "gain": None, "applied": True} for a in r.get("paragraph_pass", [])]
                              + [{"sentence": f["old"], "text": "", "fix": f["new"], "granularity": f"round {f['round']}",
                                "gain": -f["score_delta"] if f.get("score_delta") is not None else None, "applied": f["applied"]} for f in r["fixes"]],
                     "remaining": r["remaining"]}}
