"""unslop fix: Claude rewrites the flagged sentences; only fixes that pass deterministic gates are applied.

Gates (reused from scripts/fixable.py and scripts/common.py where they exist): no cosmetic-only edit, no new
doubled word, no truncated sentence, every fact (names, numbers, links) kept, numbers and dates unchanged, no
added filler or slang, no added markdown, no added dashes, hedges and modals kept, not much longer. A deletion is
allowed only when the sentence's facts appear elsewhere in the text. Last, the detector is a guardrail: a fix that
raises its window's score by more than SCORE_TOL is dropped.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time

import fixable  # scripts/fixable.py (pure functions only; spaCy is not loaded)
from common import TOKEN_FACT_RE, _is_fact, same_fact_present

from . import remote, tells

SCORE_TOL = 0.02
DASH_RE = re.compile(r"\s[-–—]\s|[—–]|--")
URL_RE = re.compile(r"https?://\S+")
# month and weekday names as whole words, case-sensitive (fixable.MONTH_DAY_RE also matches "Maybe", "Monitor")
DATE_WORD_RE = re.compile(r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?"
                          r"|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
                          r"|(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day|Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b")
# hedges and modals whose loss or addition changes a claim ("can" -> "will", "some" -> "all"); negation is left to
# the facts and the prompt, since "forgets" -> "doesn't remember" is a fine fix
HEDGE_KEEP = {c for c in set(fixable.HEDGE_CLASS.values()) if c not in ("not", "need")}

RULES = """You edit one text by Alexey Grigorev (software engineer, runs DataTalks.Club, writes for practitioners). Some sentences were flagged as possibly reading like AI writing. Your job is to rewrite the flagged sentences that really read as AI, in Alexey's voice, and leave the rest alone.

Alexey's voice:
- Plain words, first person, contractions (I'm, don't, it's). Say who does what with a concrete verb.
- Short, direct sentences. No hype, no marketing register, no dramatic setup, no takeaway promises, no tidy contrasts or triads.
- No filler or slang: just, actually, really, pretty, super, basically, simply, honestly, kick off, dive in, wrap up, jot down, folks, stuff, gonna.
- No markdown in a sentence (no bold, italics, headings, links syntax) and no dashes as punctuation (no em dash, en dash, or " - " between clauses). Use a comma, a period or a new sentence.

Hard rules:
- Keep every fact exactly: names, product and course titles, numbers, dates, times, prices, links, technical terms (a "regression eval" stays a "regression eval"), who does each action, and every hedge or strength word (can, might, some, only, all, no guarantee).
- Do not add facts, opinions, examples or emphasis that the original does not have.
- Rewrite only flagged sentences. Each fix replaces exactly that sentence and must read well between its neighbours. It may become two short sentences.
- Sentences marked "detector" measurably read as AI to our detector. For each of them, first name what makes it read as AI: template rhythm, abstract or meta framing, a list of three, a generic promise or takeaway, announcement or brochure voice, a stock phrase, a vague pointer ("this", "those two sources"), a stiff or broken construction. Then rewrite it properly in Alexey's voice: change the structure, not one word. Swapping a single word or adding a contraction is not a fix for these. Leave one unchanged only when it clearly reads like a person wrote it, and say so.
- You may cut a flagged sentence (fix "") when it is filler (a recap, a promise, a line that only announces what comes next) and every fact in it is stated elsewhere in the text.
- Rule flags ("AI tell") point at a specific pattern; fix it if it is there. "House style" notes are preferences that human writers break too: fix them only when the fix is a plain improvement.

Answer with JSON only, no prose and no code fence:
{"fixes": [{"n": <flag number>, "tell": "<what reads as AI, or 'reads fine'>", "fix": "<new sentence, \"\" to cut it, or null to keep it>", "why": "<a few words>"}]}
Give one entry per "detector" flag; for rule flags list only the sentences you change."""


def build_prompt(report: dict) -> tuple[str, str]:
    """(system prompt, user message) for the flagged sentences of a check report."""
    hit_ids = [t["id"] for f in report["flagged"] for t in f["tells"]]
    for f in report["flagged"]:
        for s in f["stylint"]:
            hit_ids += [t["id"] for t in tells.by_stylint_tag(s["tag"])]
    tl = tells.prompt_tells(hit_ids, report["scope"])
    system = RULES + "\n\nAI-writing tells to look for (from our catalog):\n" + "\n".join(tells.brief(t) for t in tl)
    lines = [f"Text ({report['words']} words):", "<<<", report["text"].rstrip(), ">>>", "", "Flagged sentences:"]
    for f in report["flagged"]:
        label = {"detector": "detector", "tell": "AI tell", "style": "house style"}[f["source"]]
        lines.append(f'{f["n"]}. [{label}] "{f["text"]}"\n   why flagged: {f["why"]}')
    return system, "\n".join(lines)


def run_claude(system: str, user: str, model: str | None = None, timeout: int = 600) -> dict:
    """Fix request: returns {"fixes": [...], "cost": ..., "sec": ..., "model": ...}."""
    r = run_claude_json(system, user, model, timeout)
    fixes = r["data"].get("fixes", [])
    if not isinstance(fixes, list):
        raise RuntimeError(f"unexpected answer from Claude: {str(r['data'])[:300]}")
    return {"fixes": fixes, **{k: r[k] for k in ("cost", "sec", "model")}}


def run_claude_json(system: str, user: str, model: str | None = None, timeout: int = 600) -> dict:
    """Claude Code CLI (`claude -p`), non-interactive, no tools, no CLAUDE.md/skills (--safe-mode, empty cwd).
    The answer must be one JSON object; returns {"data": obj, "cost": ..., "sec": ..., "model": ...}."""
    exe = shutil.which("claude") or "claude"
    tmp = tempfile.mkdtemp(prefix="unslop-")
    try:
        sp = os.path.join(tmp, "system.txt")
        open(sp, "w", encoding="utf-8").write(system)
        cmd = [exe, "-p", "--output-format", "json", "--system-prompt-file", sp, "--tools", "",
               "--no-session-persistence", "--safe-mode"]
        if model:
            cmd += ["--model", model]
        t0 = time.time()
        p = subprocess.run(cmd, input=user.encode("utf-8"), capture_output=True, cwd=tmp, timeout=timeout)
        sec = time.time() - t0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    raw = p.stdout.decode("utf-8", "replace").strip()
    try:
        env = json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude -p failed (rc {p.returncode}): {raw[:300]} {p.stderr.decode(errors='replace')[:300]}")
    if env.get("is_error"):
        raise RuntimeError(f"claude -p error: {str(env.get('result'))[:300]}")
    body = (env.get("result") or "").strip()
    m = re.search(r"\{.*\}", body, re.S)
    try:
        data = json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        raise RuntimeError(f"could not parse Claude's answer: {body[:300]}")
    return {"data": data, "cost": env.get("total_cost_usd"), "sec": round(sec, 1), "model": model or "default"}


# ---------------------------------------------------------------- gates

def facts(s: str) -> set[str]:
    out = {m.group(0).rstrip(".,") for m in TOKEN_FACT_RE.finditer(s) if _is_fact(s, m)}
    return {f for f in out if len(f) > 1}


def _hedges(s: str) -> dict:
    s = s.lower().replace("’", "'")
    s = re.sub(r"\bcan't\b|\bcannot\b", "can not", s)
    s = re.sub(r"\bwon't\b", "will not", s)
    s = re.sub(r"n't\b", " not", s)  # couldn't -> could not
    out = {}
    for w in re.findall(r"[a-z]+", s):
        c = fixable.HEDGE_CLASS.get(w)
        if c in HEDGE_KEEP:
            out[c] = out.get(c, 0) + 1
    return out


def _words(s):
    return re.findall(r"[a-z0-9']+", s.lower())


def gate(old: str, new: str, text_without: str) -> str | None:
    """Reason the fix is rejected, or None. text_without: the full text minus the old sentence (for deletions)."""
    if new == "":
        lost = [f for f in facts(old) if not same_fact_present(f, text_without)]
        if URL_RE.search(old):
            return "delete:link"
        return f"delete:fact {lost[0]}" if lost else None
    if _words(old) == _words(new):
        return "unchanged"
    if fixable.cosmetic(old, new):
        return "cosmetic"
    r = fixable.gate_doubled(old, new) or fixable.gate_truncated(old, new, {"granularity": "sentence", "text": old})
    if r:
        return r
    lost = [f for f in facts(old) if not same_fact_present(f, new)]
    if lost:
        return f"fact:{lost[0]}"
    if sorted(fixable.NUM_RE.findall(old)) != sorted(fixable.NUM_RE.findall(new)):
        return "number"
    if set(URL_RE.findall(old)) != set(URL_RE.findall(new)):
        return "link"
    if sorted(m.lower() for m in DATE_WORD_RE.findall(old)) != sorted(m.lower() for m in DATE_WORD_RE.findall(new)):
        return "date_format"
    for rx in fixable.FILLER_RE:
        if len(rx.findall(new)) > len(rx.findall(old)):
            return f"filler:{rx.findall(new)[0].strip()}"
    if fixable.MD_ADDED_RE.search(new) and not fixable.MD_ADDED_RE.search(old):
        return "markdown"
    if len(DASH_RE.findall(new)) > len(DASH_RE.findall(old)):
        return "dash"
    ho, hn = _hedges(old), _hedges(new)
    # quantifiers like all/every may be added ("every call gets slower"), never dropped; modals must match
    diff = sorted(k for k in set(ho) | set(hn) if ho.get(k, 0) != hn.get(k, 0) and not (k == "all" and hn.get(k, 0) > ho.get(k, 0)))
    if diff:
        return "hedge:" + ",".join(diff)
    if len(_words(new)) > 1.6 * len(_words(old)) + 6:
        return "longer"
    return None


def apply_edits(text: str, edits: list[tuple[int, int, str]]) -> str:
    """edits: non-overlapping (start, end, replacement); a deletion also drops the space after the sentence."""
    out, pos = [], 0
    for s, e, r in sorted(edits):
        out.append(text[pos:s])
        out.append(r)
        pos = e
        if r == "":
            while pos < len(text) and text[pos] == " ":
                pos += 1
    out.append(text[pos:])
    return "".join(out)


def fix(report: dict, model: str | None = None) -> dict:
    """Ask Claude for fixes to report's flagged sentences, gate them, score-check them, return the result."""
    text = report["text"]
    flags = {f["n"]: f for f in report["flagged"]}
    if not flags:
        return {"text": text, "applied": [], "rejected": [], "claude": None, "score_before": report["score"],
                "score_after": report["score"]}
    system, user = build_prompt(report)
    cl = run_claude(system, user, model)
    applied, rejected = [], []
    for x in cl["fixes"]:
        f = flags.get(x.get("n"))
        new = x.get("fix")
        if f is None or new is None:
            continue
        new = " ".join(str(new).split())
        item = {"n": f["n"], "paragraph": f["paragraph"], "window": f["window"], "start": f["start"], "end": f["end"],
                "old": f["text"], "new": new, "why": "; ".join(str(v) for v in (x.get("tell"), x.get("why")) if v)}
        r = gate(f["text"], new, text[:f["start"]] + text[f["end"]:])
        if r:
            rejected.append({**item, "gate": r})
        else:
            applied.append(item)

    # detector guardrail per window: each fix alone must not raise its window's score
    wins = {w["k"]: w for w in report["windows"]}
    if applied:
        jobs = []
        for a in applied:
            w = wins[a["window"]]
            jobs.append(apply_edits(text[w["start"]:w["end"]], [(a["start"] - w["start"], a["end"] - w["start"], a["new"])]))
        for a, s in zip(applied, remote.score(jobs)):
            a["score_delta"] = round(s - wins[a["window"]]["score"], 4)
        keep = [a for a in applied if a["score_delta"] <= SCORE_TOL]
        rejected += [{**a, "gate": f"score_up:+{a['score_delta']:.3f}"} for a in applied if a["score_delta"] > SCORE_TOL]
        applied = keep
    # window scores after; a window that ends up above its starting score drops its worst fix until it doesn't
    win_after = []
    for w in report["windows"]:
        mine = sorted([a for a in applied if a["window"] == w["k"]], key=lambda a: a.get("score_delta", 0))
        base = text[w["start"]:w["end"]]
        s_after = w["score"]
        while mine:
            ed = [(a["start"] - w["start"], a["end"] - w["start"], a["new"]) for a in mine]
            s_after = remote.score([apply_edits(base, ed)])[0]
            if s_after <= w["score"]:
                break
            worst = mine.pop()
            applied.remove(worst)
            rejected.append({**worst, "gate": f"score_up_together:{s_after - w['score']:+.3f}"})
            s_after = w["score"]
        win_after.append(s_after)
    final = apply_edits(text, [(a["start"], a["end"], a["new"]) for a in applied])
    return {"text": final, "applied": sorted(applied, key=lambda a: a["start"]),
            "rejected": sorted(rejected, key=lambda a: a["start"]), "claude": {k: cl[k] for k in ("cost", "sec", "model")},
            "n_proposed": len(cl["fixes"]), "score_before": report["score"], "score_after": max(win_after),
            "window_scores": [[w["score"], s] for w, s in zip(report["windows"], win_after)]}


def diff_report(report: dict, res: dict) -> str:
    L = [f"slop score {res['score_before']:.3f} -> {res['score_after']:.3f}; {len(report['flagged'])} flagged, "
         f"Claude proposed {res.get('n_proposed', 0)}, applied {len(res['applied'])}, rejected {len(res['rejected'])}"]
    by_par = {}
    for a in res["applied"]:
        by_par.setdefault(a["paragraph"], []).append(("applied", a))
    for a in res["rejected"]:
        by_par.setdefault(a["paragraph"], []).append(("rejected", a))
    for p in sorted(by_par):
        if report["long"]:
            L += ["", f"== paragraph {p} =="]
        for kind, a in by_par[p]:
            L.append("")
            if kind == "applied":
                d = f", window score {a['score_delta']:+.3f}" if "score_delta" in a else ""
                L += [f"  {a['n']}. ({a['why']}{d})", f"  - {a['old']}", f"  + {a['new'] or '(deleted)'}"]
            else:
                L += [f"  {a['n']}. REJECTED by gate {a['gate']} ({a['why']})", f"  - {a['old']}",
                      f"  x {a['new'] or '(deleted)'}"]
    if not by_par:
        L += ["", "  no changes: the flagged sentences read fine to Claude or no fix passed the gates"]
    if res.get("claude"):
        c = res["claude"]
        L += ["", f"claude: {c['sec']}s" + (f", ${c['cost']:.3f}" if c.get("cost") else "")]
    return "\n".join(L) + "\n"
