"""unslop write: draft a post from Alexey's own material, then check -> fix rounds until clean.

1. Claude drafts from SOURCE (notes, transcript, draft, workshop description), staying close to his words, with
   few-shot style examples: prose Alexey wrote himself before AI drafting (examples/voice/examples.jsonl, pre-Dec
   2022, detector 0.004-0.04). Transcripts are source material only, never the style target.
2. Facts check: names, numbers and links in the draft must be in SOURCE; one redraft if not.
3. Up to 3 rounds of `check` + `fix` (gated). Stop when nothing is flagged, nothing was applied, or the score
   stops improving. After each round a coverage check (Claude) confirms every key point of the draft survives;
   a round that drops one is undone and the loop stops (no flattening).
"""
from __future__ import annotations

import json
from pathlib import Path

from common import same_fact_present

from . import check as chk
from . import fix as fx
from . import tells

VOICE = Path(__file__).resolve().parents[1] / "examples" / "voice" / "examples.jsonl"

KINDS = {
    "linkedin": "A LinkedIn post: 80-220 words, short paragraphs separated by blank lines, plain text. "
                "No hashtags, no emoji, no headline formatting. Links go on their own line.",
    "x": "An X post: at most 280 characters, one or two plain sentences, no hashtags, no emoji.",
    "telegram": "A Telegram channel post: 40-150 words, short paragraphs, plain text, no emoji.",
    "newsletter": "A newsletter section: 200-500 words in paragraphs, plain text, no headings.",
}

WRITE_RULES = """You write a post for Alexey Grigorev (software engineer, runs DataTalks.Club) from his own material. The goal is a post he would approve without rewriting.

How to use the SOURCE:
- Everything in the post must come from the SOURCE: every claim, example, name, number and link. Add nothing: no invented results, no opinions he did not state, no calls to action he did not give.
- Stay as close as you can to his own words and sentence shapes. Keep his phrasing where it already works and only clean up what a voice transcript breaks (fillers, false starts, repeated words, run-on sentences). A light edit beats a rewrite.
- Keep his argument and his specifics (the concrete steps, tools, numbers, examples). Pick the main point; leave out side remarks rather than compressing everything into abstractions.

Voice (see the style examples, which are prose he wrote himself before AI tools):
- Plain words, first person, contractions. Concrete verbs; say who does what.
- Short direct sentences. No hype, no marketing register, no dramatic setup or reveal, no takeaway promises ("you'll leave with"), no tidy contrasts ("not X, but Y"), no triads for rhythm, no closing moral.
- No filler or slang (just, actually, really, pretty, super, basically, honestly, kick off, dive in, folks, stuff, gonna).
- No markdown at all (no bold, italics, headings, bullet syntax unless the kind asks for a list) and no dashes as punctuation (no em dash, en dash or " - " between clauses).
"""


def voice_examples() -> list[dict]:
    return [json.loads(l) for l in open(VOICE, encoding="utf-8") if l.strip()]


def build_prompt(source: str, kind: str, brief: str | None) -> tuple[str, str]:
    tl = tells.prompt_tells([], "posts", n_general=25)
    ex = "\n\n".join(f"Example {i} ({e['date']}):\n<<<\n{e['text']}\n>>>" for i, e in enumerate(voice_examples(), 1))
    system = (WRITE_RULES + "\nAI-writing tells to avoid (from our catalog):\n" + "\n".join(tells.brief(t) for t in tl)
              + "\n\nStyle examples, Alexey's own writing (match the register, not the topics):\n\n" + ex
              + '\n\nAnswer with JSON only, no code fence: {"post": "<the post>", "key_points": ["<each point from the '
              'SOURCE that the post makes, one short line each>"]}')
    user = f"Kind: {KINDS[kind]}\n"
    if brief:
        user += f"Brief from Alexey: {brief}\n"
    user += f"\nSOURCE:\n<<<\n{source.strip()}\n>>>"
    return system, user


def _ask(system: str, user: str, model: str | None) -> tuple[dict, dict]:
    cl = fx.run_claude_json(system, user, model)
    return cl["data"], cl


def unsupported(post: str, source: str) -> list[str]:
    """Names, numbers and links in the post that the source does not have."""
    return sorted(f for f in fx.facts(post) if not same_fact_present(f, source))


COVERAGE = """You check whether an edited post still makes every key point of an earlier version. A point counts as kept when a reader of the edited post still learns it, with its specifics (the concrete step, tool, number or example), in any wording. A point that became vaguer or more abstract is lost.
Answer with JSON only, no code fence: {"lost": ["<each key point that is missing or flattened>"]}"""


def coverage_lost(points: list[str], before: str, after: str, model: str | None) -> list[str]:
    if not points or before == after:
        return []
    user = ("Key points:\n" + "\n".join(f"- {p}" for p in points) + f"\n\nEarlier version:\n<<<\n{before}\n>>>"
            f"\n\nEdited post:\n<<<\n{after}\n>>>")
    data, _ = _ask(COVERAGE, user, model)
    return [str(x) for x in data.get("lost", [])]


def write(source: str, kind: str = "linkedin", brief: str | None = None, model: str | None = None, rounds: int = 3,
          check_opts: dict | None = None, log=print) -> dict:
    check_opts = check_opts or {}
    system, user = build_prompt(source, kind, brief)
    data, cl = _ask(system, user, model)
    cost, claude_sec = [cl.get("cost") or 0.0], [cl["sec"]]
    post, points = chk.normalize(str(data.get("post", ""))), [str(p) for p in data.get("key_points", [])]
    bad = unsupported(post, source)
    if bad:
        log(f"draft has facts not in the source: {bad}; redrafting once")
        data, cl = _ask(system, user + "\n\nYour previous draft added facts that are not in the SOURCE: "
                        + ", ".join(bad) + ". Write it again using only the SOURCE.", model)
        cost.append(cl.get("cost") or 0.0)
        claude_sec.append(cl["sec"])
        post, points = chk.normalize(str(data.get("post", ""))), [str(p) for p in data.get("key_points", [])]
    draft = post
    history, fixes = [], []
    report = chk.analyze(post, **check_opts)
    history.append({"round": 0, "score": report["score"], "flagged": len(report["flagged"])})
    log(f"draft: score {report['score']:.3f}, {len(report['flagged'])} flagged")
    for rnd in range(1, rounds + 1):
        if not report["flagged"]:
            break
        res = fx.fix(report, model)
        if res.get("claude"):
            cost.append(res["claude"].get("cost") or 0.0)
            claude_sec.append(res["claude"]["sec"])
        if not res["applied"]:
            log(f"round {rnd}: nothing applied ({len(res['rejected'])} rejected)")
            fixes += [{**r, "round": rnd, "applied": False} for r in res["rejected"]]
            break
        lost = coverage_lost(points, post, res["text"], model)
        if lost:
            log(f"round {rnd}: undone, it lost key points {lost}")
            fixes += [{**a, "round": rnd, "applied": False, "gate": "coverage"} for a in res["applied"]]
            break
        new_report = chk.analyze(res["text"], **check_opts)
        if new_report["score"] > report["score"]:  # keep the better version
            log(f"round {rnd}: undone, score went up {report['score']:.3f} -> {new_report['score']:.3f}")
            fixes += [{**a, "round": rnd, "applied": False, "gate": "score_up"} for a in res["applied"]]
            break
        fixes += [{**a, "round": rnd, "applied": True} for a in res["applied"]]
        fixes += [{**r, "round": rnd, "applied": False} for r in res["rejected"]]
        improved = new_report["score"] < report["score"] - 0.005
        post, report = res["text"], new_report
        history.append({"round": rnd, "score": report["score"], "flagged": len(report["flagged"]),
                        "applied": len(res["applied"])})
        log(f"round {rnd}: applied {len(res['applied'])}, score {report['score']:.3f}, {len(report['flagged'])} flagged")
        if not improved:
            break
    return {"source": source, "kind": kind, "brief": brief, "draft": draft, "post": post, "key_points": points,
            "score_draft": history[0]["score"], "score": report["score"], "rounds": history, "fixes": fixes,
            "remaining": [{"n": f["n"], "text": f["text"], "why": f["why"], "gain": f["gain"]} for f in report["flagged"]],
            "unsupported_facts": unsupported(post, source), "claude_cost": round(sum(cost), 4),
            "claude_sec": round(sum(claude_sec), 1)}


def summary(r: dict) -> str:
    L = [r["post"].rstrip(), "", "-" * 60,
         f"score {r['score']:.3f} (draft {r['score_draft']:.3f}); rounds: "
         + ", ".join(f"{h['round']}: {h['score']:.3f}/{h['flagged']} flagged" for h in r["rounds"])]
    if r["unsupported_facts"]:
        L.append(f"WARNING: facts not in the source: {', '.join(r['unsupported_facts'])}")
    ap = [f for f in r["fixes"] if f["applied"]]
    if ap:
        L.append(f"fixes applied ({len(ap)}):")
        L += [f"  r{f['round']} - {f['old']}\n     + {f['new'] or '(deleted)'}" for f in ap]
    if r["remaining"]:
        L.append(f"remaining flags ({len(r['remaining'])}):")
        L += [f"  {f['n']}. {f['text']}\n     why: {f['why']}" for f in r["remaining"]]
    L.append(f"claude: {r['claude_sec']}s, ${r['claude_cost']:.3f}")
    return "\n".join(L) + "\n"


def review_row(r: dict, rid: str, title: str) -> dict:
    """A review-tool row (review/sets/*.jsonl, post view): source, first draft and final post side by side."""
    return {"id": rid, "title": title, "kind": "post", "source": "unslop write",
            "versions": [{"name": "source", "text": r["source"], "score": None, "words": []},
                         {"name": "draft", "text": r["draft"], "score": r["score_draft"], "words": []},
                         {"name": "final", "text": r["post"], "score": r["score"], "words": []}],
            "meta": {"changed": r["post"] != r["draft"], "kind": r["kind"], "rounds": r["rounds"],
                     "invented": r["unsupported_facts"], "key_points": r["key_points"],
                     "fixes": [{"sentence": f["old"], "text": "", "fix": f["new"], "granularity": f"round {f['round']}",
                                "gain": -f["score_delta"] if f.get("score_delta") is not None else None, "applied": f["applied"]} for f in r["fixes"]],
                     "remaining": r["remaining"]}}
