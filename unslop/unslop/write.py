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
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import same_fact_present

from . import check as chk
from . import commas
from . import fix as fx
from . import remote
from . import tells

VOICE = Path(__file__).resolve().parents[1] / "examples" / "voice" / "examples.jsonl"
# Many-shot voice (2026-12-12): 38 passages Alexey wrote before 2023 (19 LinkedIn posts, 12 Stack Exchange answers,
# DTC blog, course READMEs), each scoring < 0.2, picked from data_local/sft_voice/passages_scored.jsonl. They come
# from his data export, so they stay out of git (data_local/). Without the file, the 6 short examples above are used.
# Since write-v5 (2026-12-12) they are opt-in: with them, write-v4 scored worse than v3 (median 0.343 vs 0.303), so
# the default is v3's 6 short examples again. Set UNSLOP_VOICE_EXAMPLES=data_local/voice_manyshot/examples.jsonl.
VOICE_MANY = Path(os.environ["UNSLOP_VOICE_EXAMPLES"]) if os.environ.get("UNSLOP_VOICE_EXAMPLES") else None

KINDS = {
    "linkedin": "A LinkedIn post: 80-220 words, short paragraphs separated by blank lines, plain text. "
                "No hashtags, no emoji, no headline formatting. Links go on their own line.",
    "x": "An X post: at most 280 characters, one or two plain sentences, no hashtags, no emoji.",
    "telegram": "A Telegram channel post: 60-220 words, short paragraphs, plain text, no emoji.",
    "newsletter": "A newsletter section: 200-500 words in paragraphs, plain text, no headings.",
}
MAX_WORDS = {"linkedin": 220, "x": 55, "telegram": 220, "newsletter": 500}  # targets; a draft may run 1.2x
# hard platform limits in characters (Telegram message 4096, LinkedIn post 3000, X post 280; an X thread: per post)
MAX_CHARS = {"linkedin": 3000, "x": 280, "telegram": 4096, "newsletter": None}

WRITE_RULES = """You write a post for Alexey Grigorev (software engineer, runs DataTalks.Club) from his own material. The goal is a post he would approve without rewriting.

How to use the SOURCE:
- Everything in the post must come from the SOURCE: every claim, example, name, number and link. Add nothing: no invented results, no opinions he did not state, no calls to action he did not give.
- Make every point of the PLAN, with its specifics (the concrete steps, tools, numbers, examples). Leave out side remarks rather than compressing everything into abstractions.
- Stay close to his own words and sentence shapes. Keep his phrasing where it already works and only clean up what a voice transcript breaks (fillers, false starts, repeated words, run-on sentences). A light edit beats a rewrite. If the SOURCE is in Russian, write in English and keep his way of saying things.
- The post is written prose, not a transcript: correct written English, no phrasing that only works in speech or is translated word for word from Russian ("I can be not actively involved" is "I don't have to be actively involved").
- A name or term that a transcript clearly garbled (mixed scripts like "Data с подкаст", words that make no sense) is not to be copied: say it generally ("my podcast") or leave it out. Never guess the real name.
- Stay within the length of the kind. If the material doesn't fit, keep every required point of the PLAN and drop optional points and side remarks first.
- Notes often contain requests to whoever helps him write ("write this up", "you can already start suggesting questions", "help me with"). They are addressed to you, not to his readers: leave them out. Only when the request is part of the story, say it as his own next step in first person ("Next I want to put together a list of questions").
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

""" + commas.COMMA_STYLE

PLAN = """You plan a short post for Alexey Grigorev from his own material (notes or a voice transcript, possibly in Russian). List the points the post has to make, in the order a reader needs them. Each point is one short line in English and keeps its specifics: the concrete step, tool, name, number or example from the SOURCE. Take only what the SOURCE says, and write names, products and numbers exactly as the SOURCE has them (do not expand or correct a name); leave out side remarks, false starts and things he says he is unsure about unless they matter to the point. Leave out instructions and requests addressed to the assistant or collaborator who helps him write ("write this", "you can start suggesting...", "help me with..."); if one is part of the story, make it his own next step in first person. Usually 3-7 points.
Mark a point optional when the post can do without it: a side detail, or a point that rests on a name or term a voice transcript garbled (mixed scripts like "Data с подкаст", a word that makes no sense in context). Never require a garbled name: write the point in general words ("my podcast") so the post can make it without the name.
Answer with JSON only, no code fence: {"points": [{"point": "...", "optional": false}]}"""


# Drafts differ by one instruction each, all inside his voice, so best-of-k picks among real alternatives instead
# of near copies. None of them asks for anything the voice rules forbid.
ANGLES = [
    "Stay as close to the SOURCE wording and order as you can; change only what a transcript breaks.",
    "Write it like his LinkedIn posts in the examples: open with the plain news or situation in one sentence, then "
    "say what it is and why in a few short paragraphs, and end on the practical line (a link, what happens next).",
    "Write it like his StackExchange answers in the examples: a few longer sentences that give the reasoning "
    "(because, since, so, although) next to short ones, in 2-4 paragraphs.",
    "Write it like his DTC blog examples: explain the idea plainly to a colleague who hasn't heard it, in the order "
    "situation, what he wants, how it would work, what's next.",
]


def voice_examples() -> list[dict]:
    path = VOICE_MANY if VOICE_MANY and VOICE_MANY.exists() else VOICE
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


MANY_SHOT = """Below are {n} passages Alexey wrote himself before AI tools existed: LinkedIn posts first, then Stack Exchange answers, blog and course text. This is how he writes. Imitate how he writes, not what he wrote about:
- how he opens (the plain news, his situation or a direct answer in the first sentence),
- his sentence shapes: a longer sentence with because, so, but, although or a "which" clause next to a short one, full sentences with articles and pronouns, light commas as in the comma rules above,
- how plain and unpolished it is: everyday words, small hedges (I think, I believe, quite, usually), no tidy summary, no hook, and he stops when he's done.
Take no facts, names, links, numbers or phrases from them; the content comes only from the SOURCE. Where an example breaks the house rules above (a dash, an emoji, a list, a question to the reader, "=)"), the rules win."""


def build_prompt(source: str, kind: str, brief: str | None, points: list[dict] | None = None) -> tuple[str, str]:
    tl = tells.prompt_tells([], "posts", n_general=25)
    exs = voice_examples()
    ex = "\n\n".join(f"Example {i} ({e.get('source', 'prose')}, {e['date']}):\n<<<\n{e['text']}\n>>>"
                      for i, e in enumerate(exs, 1))
    intro = (MANY_SHOT.format(n=len(exs)) if len(exs) > 10
             else "Style examples, Alexey's own writing (match the register and rhythm, not the topics):")
    system = (WRITE_RULES + "\n" + VOICE_GUIDE + "\nAI-writing tells to avoid (from our catalog):\n"
              + "\n".join(tells.brief(t) for t in tl)
              + "\n\n" + intro + "\n\n" + ex
              + '\n\nAnswer with JSON only, no code fence: {"post": "<the post>", "key_points": ["<each point from the '
              'SOURCE that the post makes, one short line each>"]}')
    user = f"Kind: {KINDS[kind]}" + (f" At most {MAX_CHARS[kind]} characters." if MAX_CHARS.get(kind) else "") + "\n"
    if brief:
        user += f"Brief from Alexey: {brief}\n"
    if points:
        user += ("\nPLAN (the points to make; an optional point may be left out or said generally):\n"
                 + plan_lines(points) + "\n")
    user += f"\nSOURCE:\n<<<\n{source.strip()}\n>>>"
    return system, user


def _ask(system: str, user: str, model: str | None) -> tuple[dict, dict]:
    cl = fx.run_claude_json(system, user, model)
    return cl["data"], cl


CYR_RE = re.compile(r"[а-яё]", re.I)
PLAIN_NAME_RE = re.compile(r"^(?:[A-Z][a-z]+|[A-Z]{2,3})$")


def translated(source: str) -> bool:
    """Mostly Cyrillic source: the post translates it, so plain names (US, Canada, Saturday) can't match verbatim."""
    letters = re.findall(r"[^\W\d_]", source)
    return bool(letters) and sum(bool(CYR_RE.match(c)) for c in letters) > 0.5 * len(letters)


def unsupported(post: str, source: str) -> list[str]:
    """Names, numbers and links in the post that the source does not have. For a translated source, plain
    capitalized words (a translated country, weekday or common name) are left to the claim judge; numbers, links and
    product-like names (DataTalks.Club, GPT-5) still have to match."""
    tr = translated(source)
    return sorted(f for f in fx.facts(post) if not same_fact_present(f, source)
                  and not (tr and PLAIN_NAME_RE.match(f)))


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


def draft_gates(post: str, source: str, kind: str, allow_lists: bool, brief: str | None = None) -> list[str]:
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
    out += length_gates(post, kind, brief)
    out += [f"comma: {x['why']} ({x['sentence']})" for x in commas.issues(post, source)]
    return out


def length_gates(post: str, kind: str, brief: str | None = None) -> list[str]:
    """The per-kind length budget: the platform's character limit (hard) and the kind's word target (+20%).
    An X thread (brief says thread) is checked per post (paragraph)."""
    out = []
    words, lim = len(post.split()), MAX_CHARS.get(kind)
    thread = kind == "x" and bool(brief) and bool(re.search(r"\bthread\b", brief, re.I))
    if words > MAX_WORDS[kind] * 1.2 and not thread:
        out.append(f"too long: {words} words, the kind allows about {MAX_WORDS[kind]}")
    if lim:
        parts = post.strip().split("\n\n") if thread else [post.strip()]
        over = [len(p) for p in parts if len(p) > lim]
        if over:
            out.append(f"too long: {max(over)} characters, the {kind} limit is {lim}")
    return out


COVERAGE = """You check whether an edited post still makes every key point of an earlier version. A point counts as kept when a reader of the edited post still learns it, with its specifics (the concrete step, tool, number or example), in any wording. A point that became vaguer or more abstract is lost.
Answer with JSON only, no code fence: {"lost": ["<each key point that is missing or flattened>"]}"""

COVERAGE_MANY = """You check several drafts of one post against the plan of points it has to make. A point counts as made when a reader of the draft learns it, with its specifics (the concrete step, tool, name, number or example), in any wording. A point that is missing, got vaguer or more abstract, or changed its meaning is lost. Also list any claim in a draft that the SOURCE does not support (an invented result, opinion, reason or call to action).
Answer with JSON only, no code fence: {"drafts": [{"id": <draft id>, "lost": ["<point>"], "invented": ["<claim>"]}]}"""


def coverage_lost(points: list[str], before: str, after: str, model: str | None,
                  removed: list[str] | None = None) -> list[str]:
    """removed: claims an edit had to take out (unsupported by the SOURCE, or addressed to the assistant). A key point
    lost only because one of them went doesn't count: the plan itself can carry an invented framing (write-v5
    jobs-agent: "a simpler version"), and the repair was undone because it "lost" that point."""
    if not points or before == after:
        return []
    user = ("Key points:\n" + "\n".join(f"- {p}" for p in points) + f"\n\nEarlier version:\n<<<\n{before}\n>>>"
            f"\n\nEdited post:\n<<<\n{after}\n>>>")
    if removed:
        user += ("\n\nThe edit had to remove or correct these claims, because the SOURCE doesn't support them or they "
                 "are addressed to the assistant rather than the reader. A point that is lost or changed only because "
                 "one of these went is NOT lost, do not list it:\n" + "\n".join(f"- {c}" for c in removed))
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


META = """You check a post Alexey Grigorev wrote for his readers from his notes. Notes dictated to an assistant often contain lines addressed to that assistant or collaborator, not to the readers: instructions and requests such as "write this up", "you can already start suggesting what questions to ask", "help me with...", "let's put together a list", "make a post about it". Find every sentence of the post that is such a line: it asks the person writing or helping with the post to do something, or it switches to a "you" who is clearly the helper and not the reader. Ordinary second person addressed to the reader ("you can set it up", "if you have a problem") is fine, and so is the author's own plan in first person ("next I want to put together a list").
Answer with JSON only, no code fence: {"lines": [{"sentence": "<the words from the post>", "why": "<who it addresses and what it asks>"}]}"""


def assistant_lines(text: str, model: str | None) -> tuple[list[dict], float]:
    """Sentences addressed to the assistant who helps write the post, not to the reader (write-v5 problem-framework
    shipped "You can already start suggesting what kind of questions we can ask"). One Claude call."""
    data, cl = _ask(META, f"Post:\n<<<\n{text.strip()}\n>>>", model)
    out = [{"claim": str(x.get("sentence", "")),
            "why": "addressed to the assistant, not the reader: " + str(x.get("why", ""))}
           for x in data.get("lines", []) if isinstance(x, dict) and x.get("sentence")]
    return out, cl.get("cost") or 0.0


def fact_flags(source: str, text: str, model: str | None) -> tuple[list[dict], float]:
    """The claim check of a post: claims the SOURCE doesn't support plus lines addressed to the assistant, as one
    list of {claim, why} (two Claude calls in parallel)."""
    with ThreadPoolExecutor(max_workers=2) as ex:
        fc = ex.submit(fx.unsupported_claims, source, text, model)
        fm = ex.submit(assistant_lines, text, model)
        (claims, c1), (meta, c2) = fc.result(), fm.result()
    return claims + meta, c1 + c2


def plan_lines(points: list[dict]) -> str:
    return "\n".join(f"- {'(optional) ' if p['optional'] else ''}{p['point']}" for p in points)


def required(points: list[dict]) -> list[str]:
    return [p["point"] for p in points if not p["optional"]]


def parse_plan(data: dict) -> list[dict]:
    out = []
    for p in data.get("points", []):
        if isinstance(p, dict):
            out.append({"point": str(p.get("point", "")).strip(), "optional": bool(p.get("optional"))})
        else:
            out.append({"point": str(p).strip(), "optional": False})
    return [p for p in out if p["point"]]


SHORTEN = ("It is over the length budget. Shorten it: keep every required point of the PLAN with its specifics, drop "
           "the optional points and side remarks first, and merge sentences that say the same thing.")


def _one_draft(system, user, source, kind, allow_lists, model, angle=None, brief=None) -> dict:
    """One draft; one redraft told what failed when the first fails the draft gates."""
    cost, sec = [], []
    if angle:
        user += "\n\nFor this draft: " + angle
    data, cl = _ask(system, user, model)
    cost.append(cl.get("cost") or 0.0)
    sec.append(cl["sec"])
    post = chk.normalize(str(data.get("post", "")))
    gates = draft_gates(post, source, kind, allow_lists, brief)
    tries = [{"post": post, "gates": gates}]
    if [g for g in gates if not g.startswith("comma:")]:
        extra = (" " + SHORTEN) if any(g.startswith("too long") for g in gates) else ""
        data, cl = _ask(system, user + "\n\nYour previous draft:\n<<<\n" + post + "\n>>>\nIt failed these checks: "
                        + "; ".join(gates) + "." + extra + " Write it again from the SOURCE and fix them.", model)
        cost.append(cl.get("cost") or 0.0)
        sec.append(cl["sec"])
        post = chk.normalize(str(data.get("post", "")))
        gates = draft_gates(post, source, kind, allow_lists, brief)
        tries.append({"post": post, "gates": gates})
    return {"post": post, "gates": gates, "tries": tries, "cost": sum(cost), "sec": sum(sec)}


REPAIR = """You edit a post by Alexey Grigorev so that it says nothing its SOURCE doesn't support. You get the post and the claims a fact checker found unsupported. For each claim, change the fewest words: cut the added detail, or say only what the SOURCE says. A sentence addressed to the assistant rather than the reader (a request from the notes like "you can start suggesting...") goes, or becomes his own next step in first person when the story needs it. Keep everything else exactly as it is, including the wording, the voice and every other point. No markdown, no dashes as punctuation, no semicolons.
Answer with JSON only, no code fence: {"post": "<the edited post>"}"""


def repair_claims(post: str, claims: list[dict], source: str, model: str | None) -> tuple[str, float]:
    user = (f"SOURCE:\n<<<\n{source.strip()}\n>>>\n\nPost:\n<<<\n{post.strip()}\n>>>\n\nUnsupported claims:\n"
            + "\n".join(f"- {c['claim']} ({c['why']})" for c in claims))
    data, cl = _ask(REPAIR, user, model)
    return chk.normalize(str(data.get("post", "")) or post), cl.get("cost") or 0.0


REPAIR_TRIES = 3


def clean_final(post: str, flags: list[dict], source: str, accept, model: str | None, fallbacks: list[tuple[str, str]],
                log=print) -> tuple[str, list, dict]:
    """Never ship a post with flagged claims (write-v5 shipped 2 in jobs-agent and 1 in price-complaints).
    Up to REPAIR_TRIES minimal repair edits, each followed by house style + grammar and a new check (fact_flags:
    unsupported claims and lines addressed to the assistant). An edit is kept when it passes accept (draft gates,
    required points, where a point lost only because a flagged claim went doesn't count), even if the checker then
    finds something new: that goes into the next edit. If flags remain, the post falls back to the first of
    `fallbacks` ([(name, text)], latest first) that the checker finds clean. Facts come before the score here."""
    info = {"steps": [], "cost": 0.0, "fallback": None, "unfixed": False, "before": post, "flags_before": flags}
    cur = post
    for i in range(REPAIR_TRIES):
        if not flags:
            break
        new, c1 = repair_claims(cur, flags, source, model)
        info["cost"] += c1
        if new != cur:
            n = fx.normalize_passes(new, model, source)
            new = chk.normalize(n["text"])
            info["cost"] += n["cost"]
        if new == cur:
            info["steps"].append({"try": i + 1, "why": "no change"})
            continue
        why = accept(cur, new, removed=[c["claim"] for c in flags])
        left, c2 = fact_flags(source, new, model)
        info["cost"] += c2
        info["steps"].append({"try": i + 1, "flags": flags, "flags_after": left, "rejected": why,
                              "words_changed": round(fx.words_changed(cur, new), 1)})
        log(f"claim repair {i + 1}: {len(flags)} flagged -> {len(left)}" + (f", rejected: {why}" if why else ""))
        if not why:
            cur, flags = new, left
    if flags:
        for name, text in fallbacks:
            if not text or text == cur:
                continue
            fl, c3 = fact_flags(source, text, model)
            info["cost"] += c3
            log(f"fallback {name}: {len(fl)} flagged")
            if not fl:
                info["fallback"] = name
                return text, [], info
        info["unfixed"] = True
        log(f"FAILURE: {len(flags)} flagged claims left and no clean fallback")
    return cur, flags, info


NC_TOL = 0.05  # how much worse than the best comma-stripped score a draft may be and still win on its raw score


def best_draft(source: str, kind: str, brief: str | None, points: list[dict], k: int, model: str | None,
               log=print) -> dict:
    """k drafts in parallel, gated, coverage- and claim-checked, scored; returns the winner and all candidates.
    Coverage counts only the required points; the claim judge (fix.unsupported_claims) checks every claim of each
    draft against the SOURCE. If the winner still has unsupported claims, one minimal repair edit removes them."""
    allow_lists = list_allowed(source, brief)
    system, user = build_prompt(source, kind, brief, points)
    with ThreadPoolExecutor(max_workers=k) as ex:
        cands = list(ex.map(lambda i: _one_draft(system, user, source, kind, allow_lists, model,
                                                 ANGLES[i % len(ANGLES)], brief), range(k)))
    for i, c in enumerate(cands, 1):
        c["id"], c["angle"] = i, (i - 1) % len(ANGLES)
    cost = [c["cost"] for c in cands]
    # Every draft goes through the mandatory passes (house style, grammar with the light comma style and the splice
    # check) before it is judged and scored, so the draft score is the score of a publishable text and the passes at
    # the end of the loop can't push the final above it (write-v4 systemology: 0.342 -> 0.367 from "You'll").
    with ThreadPoolExecutor(max_workers=k) as ex:
        norm = list(ex.map(lambda c: fx.normalize_passes(c["post"], model, source), cands))
    for c, n in zip(cands, norm):
        c["raw"], c["post"] = c["post"], chk.normalize(n["text"])
        c["norm_fixes"] = [f for f in n["grammar"]["fixes"] + n["house_style"]["fixes"]
                           if f.get("applied") and f["rule"] != "contraction"]
        c["gates"] = draft_gates(c["post"], source, kind, allow_lists, brief)
        cost.append(n["cost"])
    with ThreadPoolExecutor(max_workers=k + 1) as ex:
        fcov = ex.submit(coverage_many, required(points), source, {c["id"]: c["post"] for c in cands}, model)
        fcl = [ex.submit(fact_flags, source, c["post"], model) for c in cands]
        cov, cl = fcov.result()
        claims = [f.result() for f in fcl]
    cost.append(cl.get("cost") or 0.0)
    cost += [x[1] for x in claims]
    # scored as published, no trailing newline (it moves the score by ~0.04); also with commas stripped
    scores = fx.score2([c["post"].strip() for c in cands])
    for c, (s, snc), (uc, _) in zip(cands, scores, claims):
        c["score"], c["score_nc"] = s, snc
        cv = cov.get(c["id"], {"lost": ["coverage check gave no answer"], "invented": []})
        c["lost"], c["invented"] = cv["lost"], cv["invented"]
        c["claims"] = uc
        c["ok"] = not c["gates"] and not c["lost"] and not c["invented"] and not c["claims"]
        log(f"draft {c['id']}: score {s:.3f} (no commas {snc:.3f}), {len(c['post'].split())} words, {len(c['post'])} chars, "
            + ("passes" if c["ok"] else f"fails: gates {c['gates']} lost {c['lost']} invented {c['invented']} "
               f"claims {[x['claim'] for x in c['claims']]}"))

    def tier(c):
        return (0 if c["ok"] else 1,
                3 * len(c["lost"]) + 3 * len(c["invented"]) + 3 * len(c["claims"]) + len(c["gates"]))
    # Punctuation guard: within the best tier the lowest raw score wins, but only among drafts whose comma-stripped
    # score is within NC_TOL of the tier's best. A draft whose raw lead disappears without commas can't win on it.
    # (Ranking by the comma-stripped score alone was tried: most drafts sit at 0.003-0.04 without commas, so it
    # picked on noise.)
    best = min(tier(c) for c in cands)
    nc_min = min(c["score_nc"] for c in cands if tier(c) == best)

    def badness(c):
        return (tier(c), 0 if c["score_nc"] <= nc_min + NC_TOL else 1, c["score"])
    win = min(cands, key=badness)
    repaired = None
    if win["claims"] or win["invented"]:
        bad = win["claims"] + [{"claim": x, "why": "not in the SOURCE"} for x in win["invented"]]
        post, rc = repair_claims(win["post"], bad, source, model)
        cost.append(rc)
        if post != win["post"]:
            n = fx.normalize_passes(post, model, source)
            post = chk.normalize(n["text"])
            cost.append(n["cost"])
        left, rc2 = fact_flags(source, post, model)
        cost.append(rc2)
        gates = draft_gates(post, source, kind, allow_lists, brief)
        log(f"repaired draft {win['id']}: {len(bad)} unsupported claims -> {len(left)}, gates {gates}")
        if len(left) < len(bad) and not [g for g in gates if g not in win["gates"]]:
            s, snc = fx.score2([post.strip()])[0]
            repaired = {"from": win["post"], "claims_before": bad, "claims_after": left, "score_before": win["score"]}
            win = {**win, "post": post, "score": s, "score_nc": snc, "claims": left, "invented": [], "gates": gates,
                   "ok": not gates and not win["lost"] and not left}
    return {"winner": win, "candidates": cands, "allow_lists": allow_lists, "cost": sum(cost), "repaired": repaired}


PARAGRAPHS = """You rewrite the paragraphs of a post by Alexey Grigorev, in his voice, so that each reads like he wrote it himself. For every paragraph write 3 alternative versions. Each alternative:
- says the same things with the same specifics: every name, number, link, step, example, hedge (can, might, I think, some, only) and who does what stays; nothing is added (no new claims, reasons, opinions, examples or calls to action) and nothing is dropped;
- reads well between the paragraphs around it, without repeating them;
- differs from the original in how the sentences are built, not by one word: join two sentences with because, so, but or although, split a long one, reorder a clause, put a step into a plain sentence, or go back to the SOURCE's own wording where the original made it tidier;
- follows the voice rules below. No markdown, no lists, no dashes as punctuation, no filler or slang, no lead-in lines that announce what follows.
If a paragraph is a single short practical line (a link, where to find something), give it back unchanged three times.

""" + VOICE_GUIDE + """
Answer with JSON only, no code fence: {"paragraphs": [{"p": <paragraph number>, "alts": ["...", "...", "..."]}]}"""


def paragraph_pass(post: str, points: list[dict], source: str, kind: str, allow_lists: bool, model: str | None,
                   min_gain: float = 0.01, log=print) -> dict:
    """Best-of-n per paragraph: Claude writes 3 alternatives for each paragraph; an alternative counts only when it
    keeps the paragraph's facts, adds none that the SOURCE lacks and passes the draft gates. The detector rescores the
    post with each gated alternative in place; the best ones are applied greedily while the post score keeps going
    down by at least min_gain each. Then one coverage check against the plan; if it loses a point, the pass is undone."""
    pars = post.rstrip("\n").split("\n\n")
    user = ("Plan of the post:\n" + plan_lines(points) + f"\n\nSOURCE:\n<<<\n{source.strip()}\n>>>\n\n"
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
    base = remote.score([post.strip()])[0]
    if not alts:
        return {"text": post, "applied": [], "rejected": rejected, "tried": 0, "cost": sum(cost), "sec": sum(sec),
                "score_before": base, "score_after": base}
    texts = []
    for a in alts:
        ps = list(pars)
        ps[a["p"]] = a["new"]
        texts.append("\n\n".join(ps).strip())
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
        s = remote.score(["\n\n".join(trial).strip()])[0]
        if s < cur_s - min_gain / 2:
            cur, cur_s = trial, s
            applied.append({**a, "post_score": s})
    text = "\n\n".join(cur) + "\n"
    if applied:
        lost = coverage_lost(required(points), post, text, model)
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
    points = parse_plan(pdata)
    bad = unsupported("\n".join(p["point"] for p in points), source)
    if bad:  # the plan must not bring in names the drafts are not allowed to use
        log(f"plan has facts not in the source: {bad}; replanning once")
        pdata, cl = _ask(PLAN, plan_user + "\n\nYour previous plan used names or numbers that are not in the SOURCE: "
                         + ", ".join(bad) + ". Write names and numbers only as the SOURCE has them.", model)
        cost.append(cl.get("cost") or 0.0)
        points = parse_plan(pdata)
    log(f"plan: {len(points)} points ({sum(p['optional'] for p in points)} optional)")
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

    def accept(before, after, removed=None):
        new_gates = [g for g in draft_gates(after, source, kind, allow, brief)
                     if g not in draft_gates(before, source, kind, allow, brief)]
        if new_gates:
            return "draft gates: " + "; ".join(new_gates)
        lost = coverage_lost(required(points), before, after, model, removed)
        return ("lost key points: " + "; ".join(lost)) if lost else None

    lp = fx.loop(post, model, rounds, check_opts, accept=accept, log=log, source=source)
    cost.append(lp["cost"])
    claude_sec.append(lp["sec"])
    post, report, history, fixes = lp["text"], lp["report"], lp["rounds"], lp["fixes"]
    # final check: unsupported claims + lines addressed to the assistant; never shipped flagged (clean_final)
    final_claims, c_cost = fact_flags(source, post, model)
    cost.append(c_cost)
    final_repair = None
    if final_claims:
        log(f"final post flagged: {[c['claim'] for c in final_claims]}")
        checked = pp.get("text") or draft
        fallbacks = ([("draft", checked)] if not win.get("claims") else []) + [
            (f"draft {c['id']}", c["post"]) for c in sorted(bd["candidates"], key=lambda c: c["score"])
            if c["ok"] and c["id"] != win["id"]]
        new, left, info = clean_final(post, final_claims, source, accept, model, fallbacks, log=log)
        cost.append(info["cost"])
        final_repair = info
        if new != post:
            post, final_claims = new, left
            report = chk.analyze(post, **check_opts)
            history.append({"round": "claim repair" if not info["fallback"] else f"fallback: {info['fallback']}",
                            "score": report["score"], "flagged": len(report["flagged"]),
                            "saturated": report.get("saturated", []), "highlights": fx.highlights(report)})
        else:
            final_claims = left
    score_draft = history[0]["score"]  # the detector score of the draft as checked in round 0
    final_guard = lp.get("guard")
    # the score guard goes back to the draft only when the draft itself is clean (facts before the score)
    if report["score"] > score_draft and post != draft and not win.get("claims"):
        log(f"score guard: final {report['score']:.3f} > draft {score_draft:.3f}; the final is the draft")
        final_guard = {"reverted": post, "score": report["score"], "base_score": score_draft}
        post, final_claims = pp.get("text") or draft, win.get("claims", [])
        report = chk.analyze(post, **check_opts)
        history.append({"round": "score guard", "score": report["score"], "flagged": len(report["flagged"]),
                        "saturated": report.get("saturated", []), "highlights": fx.highlights(report)})
    cands = [{"id": c["id"], "angle": c["angle"], "score": c["score"], "score_nc": c["score_nc"], "ok": c["ok"], "gates": c["gates"],
              "lost": c["lost"], "invented": c["invented"], "claims": c.get("claims", []), "post": c["post"],
              "raw": c.get("raw"), "norm_fixes": c.get("norm_fixes", []), "redrafted": len(c["tries"]) > 1} for c in bd["candidates"]]
    return {"source": source, "kind": kind, "brief": brief, "draft": draft, "post": post, "key_points": points,
            "picked": win["id"], "candidates": cands, "repaired": bd.get("repaired"),
            "draft_gates_final": draft_gates(post, source, kind, allow, brief),
            "score_draft": score_draft, "score_draft_pick": win["score"], "score_checked": history[0]["score"],
            "score": report["score"], "score_guard": final_guard,
            "comma_issues": {"draft": commas.issues(draft, source), "final": commas.issues(post, source)},
            "score_draft_nc": win["score_nc"], "score_nc": fx.doc_score2(post)[1],
            "commas_per_100w": {"draft": commas100(draft), "final": commas100(post)},
            "paragraph_pass": pp.get("applied", []), "rounds": history, "fixes": fixes,
            "checked_text": pp.get("text") or draft, "remaining": fx.highlights(report),
            "house_style": lp.get("house_style", {}), "grammar": lp.get("grammar", {}),
            "unsupported_claims": final_claims, "final_repair": final_repair, "chars": len(post.strip()),
            "words_changed_draft_final": round(fx.words_changed(draft, post), 1),
            "words_changed_source_final": round(fx.words_changed(source, post), 1),
            "unsupported_facts": unsupported(post, source), "claude_cost": round(sum(cost), 4),
            "claude_sec": round(sum(claude_sec), 1)}


def commas100(text: str) -> float:
    return round(100 * len(fx.COMMA_RE.findall(text)) / max(1, len(text.split())), 1)


def summary(r: dict) -> str:
    L = [r["post"].rstrip(), "", "-" * 60,
         f"score {r['score']:.3f} (draft {r['score_draft']:.3f}); rounds: "
         + ", ".join(f"{h['round']}: {h['score']:.3f}/{h['flagged']} flagged" for h in r["rounds"])]
    if r.get("candidates"):
        L.append("drafts: " + ", ".join(f"{c['id']}: {c['score']:.3f}{'' if c['ok'] else ' (failed)'}"
                                        + (" <- picked" if c["id"] == r["picked"] else "") for c in r["candidates"]))
    if r.get("score_guard"):
        g = r["score_guard"]
        L.append(f"score guard: the passes took the final to {g['score']:.3f}, above {g['base_score']:.3f}; reverted")
    ci = (r.get("comma_issues") or {}).get("final")
    if ci:
        L.append("WARNING: comma check: " + "; ".join(f"{x['why']} ({x['sentence']})" for x in ci))
    L.append(f"commas per 100 words: draft {r['commas_per_100w']['draft']}, final {r['commas_per_100w']['final']}")
    if r.get("draft_gates_final"):
        L.append(f"WARNING: final post fails draft gates: {'; '.join(r['draft_gates_final'])}")
    fr = r.get("final_repair") or {}
    if fr.get("steps") or fr.get("fallback"):
        L.append(f"final claim check: {len(fr.get('flags_before', []))} flagged, {len(fr.get('steps', []))} repair edits"
                 + (f", fell back to {fr['fallback']}" if fr.get("fallback") else ""))
    if r.get("unsupported_claims"):
        L.append("ERROR: shipped with flagged claims (no repair or clean fallback worked): " + "; ".join(c["claim"] for c in r["unsupported_claims"]))
    if r["unsupported_facts"]:
        L.append(f"WARNING: facts not in the source: {', '.join(r['unsupported_facts'])}")
    if r.get("paragraph_pass"):
        L.append(f"paragraph rewrites applied ({len(r['paragraph_pass'])}):")
        L += [f"  p{a['p'] + 1} - {a['old']}\n     + {a['new']}" for a in r["paragraph_pass"]]
    L.append(fx.loop_report(r["checked_text"], {"rounds": r["rounds"], "fixes": r["fixes"], "text": r["post"],
                                                "house_style": r.get("house_style"), "grammar": r.get("grammar")}).rstrip())
    if r["remaining"]:
        L.append(f"remaining highlights ({len(r['remaining'])}):")
        L += [f"  {f['n']}. {f['text']}\n     why: {f['why']}" for f in r["remaining"]]
    L.append(f"claude: {r['claude_sec']}s, ${r['claude_cost']:.3f}")
    return "\n".join(L) + "\n"


LEGEND = ("Columns: SOURCE = Alexey's raw material (the input: a note or voice transcript); DRAFT = unslop write's "
          "first version (best of 4 drafts, claim-checked against the source); FINAL = after the highlight -> fix "
          "rounds (each fix claim-checked, no score increase) and the house-style and grammar passes. Highlights = "
          "what the highlighter flags in that version (darker = bigger score gain from a rewrite). Score = slop "
          "score, a guide; the north star is below 0.2. From v5 (2026-12-12): light commas like Alexey's pre-2023 "
          "writing (no comma after short intro words like 'Sometimes' or 'In November', none before short and/but "
          "clauses; kept in lists, around non-restrictive clauses and after long intro clauses), no comma splices "
          "(a deterministic check flags them and the grammar pass splits them); every draft goes through house style "
          "and grammar before it is scored, and the final never scores above the draft (if the last passes raise it, "
          "the final is the draft). Every score comparison also scores both texts with commas stripped; meta.score_nc "
          "gives those scores, meta.commas_per_100w the comma rate, meta.comma_issues what the check still flags.")


def review_row(r: dict, rid: str, title: str) -> dict:
    """A review-tool row (review/sets/*.jsonl, post view): source, first draft and final post side by side."""
    return {"id": rid, "title": title, "kind": "post", "source": "unslop write",
            "versions": [{"name": "source", "text": r["source"], "score": None, "words": []},
                         {"name": "draft", "text": r["draft"], "score": r["score_draft"], "hl": "spans",
                          "words": fx.span_words(r["rounds"][0]["highlights"]) if r["checked_text"] == r["draft"] else []},
                         {"name": "final", "text": r["post"], "score": r["score"], "hl": "spans",
                          "words": fx.span_words(r["remaining"])}],
            "meta": {"notes": [LEGEND], "legend": LEGEND, "changed": r["post"] != r["draft"], "kind": r["kind"], "rounds": r["rounds"],
                     "score_nc": {"draft": r.get("score_draft_nc"), "final": r.get("score_nc")},
                     "commas_per_100w": r.get("commas_per_100w"),
                     "comma_issues": r.get("comma_issues"), "score_guard": r.get("score_guard"),
                     "invented": r["unsupported_facts"], "unsupported_claims": r.get("unsupported_claims", []),
                     "final_repair": {k: (r.get("final_repair") or {}).get(k) for k in ("flags_before", "steps", "fallback", "unfixed")},
                     "key_points": r["key_points"], "chars": r.get("chars"),
                     "words_changed_draft_final": r.get("words_changed_draft_final"),
                     "picked": r.get("picked"), "drafts": [{k: c.get(k) for k in ("id", "angle", "score", "score_nc", "ok", "gates", "lost", "invented", "claims")}
                                                           for c in r.get("candidates", [])],
                     "draft_gates_final": r.get("draft_gates_final", []),
                     "fixes": [{"sentence": a["old"], "text": "", "fix": a["new"], "granularity": "paragraph",
                                "gain": None, "applied": True} for a in r.get("paragraph_pass", [])]
                              + [{"sentence": f["old"], "text": "", "fix": f["new"], "granularity": f"round {f['round']}",
                                "gain": -f["score_delta"] if f.get("score_delta") is not None else None, "applied": f["applied"]} for f in r["fixes"]],
                     "remaining": r["remaining"]}}
