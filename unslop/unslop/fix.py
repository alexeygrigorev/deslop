"""unslop fix: Claude rewrites the flagged sentences; only fixes that pass deterministic gates are applied.

Gates (reused from scripts/fixable.py and scripts/common.py where they exist): no cosmetic-only edit, no new
doubled word, no truncated sentence, every fact (names, numbers, links) kept, numbers and dates unchanged, no
added filler or slang, no added markdown, no added dashes, hedges and modals kept, not much longer. A deletion is
allowed only when the sentence's facts appear elsewhere in the text. Last, the detector is a guardrail: a fix that
raises the score is dropped (worst first, until the score is not higher than before).
"""
from __future__ import annotations

import random
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

import fixable  # scripts/fixable.py (pure functions only; spaCy is not loaded)
from common import TOKEN_FACT_RE, _is_fact, same_fact_present

from . import commas, remote, tells

SCORE_TOL = 0.02
# Punctuation guard (2026-12-12): the detector rewards deleted commas ("Sometimes," -> "Sometimes"), so a score
# gain only counts when it also holds with the commas stripped from both texts. Every score comparison (best-of-k
# pick, the per-window and whole-text fix guards, the round's gain) uses the raw score and the comma-stripped one.
# Commas inside numbers (1,000) stay. A fix whose words don't change (punctuation-only) is rejected by the gate.
COMMA_RE = re.compile(r",(?=\s|$)")


def strip_commas(text: str) -> str:
    return COMMA_RE.sub("", text)


def score2(texts: list[str]) -> list[tuple[float, float]]:
    """(raw score, comma-stripped score) for each text, in one call."""
    if not texts:
        return []
    s = remote.score(list(texts) + [strip_commas(t) for t in texts])
    return list(zip(s[:len(texts)], s[len(texts):]))
DASH_RE = re.compile(r"\s[-–—]\s|[—–]|--")
URL_RE = re.compile(r"https?://\S+")
# month and weekday names as whole words, case-sensitive (fixable.MONTH_DAY_RE also matches "Maybe", "Monitor")
DATE_WORD_RE = re.compile(r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?"
                          r"|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
                          r"|(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day|Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b")
# hedges and modals whose loss or addition changes a claim ("can" -> "will", "some" -> "all"); negation is left to
# the facts and the prompt, since "forgets" -> "doesn't remember" is a fine fix
HEDGE_KEEP = {c for c in set(fixable.HEDGE_CLASS.values()) if c not in ("not", "need")}

RULES = """You edit one text by Alexey Grigorev (software engineer, runs DataTalks.Club, writes for practitioners). Our highlighter marked the sentences that read like AI writing. Rewrite every highlighted sentence in Alexey's voice, properly, and leave the rest of the text alone.

Alexey's voice:
- Plain words, first person, contractions (I'm, don't, it's). Say who does what with a concrete verb.
- He explains like a colleague: what, why, how, with because, so, but. Sentence length varies; a longer sentence with a clause sits next to a short one. No fragments, no telegraph style.
- No hype, no marketing register, no dramatic setup or reveal, no takeaway promises, no tidy contrasts ("not X, but Y"), no triads for rhythm, no lead-ins that announce what follows ("Here's how:"), no question to the reader, no closing moral.
- No filler or slang: just, actually, really, pretty, super, basically, simply, honestly, kick off, dive in, wrap up, jot down, folks, stuff, gonna.
- No markdown (no bold, italics, headings, link syntax, emoji bullets) and no dashes as punctuation (no em dash, en dash, or " - " between clauses). Use a comma, a period or a new sentence.

""" + commas.COMMA_STYLE + """

What to do with each highlighted sentence:
- Name what makes it read as AI (template rhythm, abstract or meta framing, a list of three, a generic promise or takeaway, announcement or brochure voice, a stock phrase, a vague pointer, hype, bold label, emoji, a stiff construction). Then rewrite it substantively: change the structure and the wording, not one word. A swapped word or an added contraction is not a fix.
- You may cut it (fix "") when it is filler (a recap, a promise, a line that only announces what comes next, a hype closer, a question to drive comments) and its facts are stated elsewhere or don't matter.
- You may merge it with the sentence right after it (set "with_next": true; your fix then replaces both) when two short sentences read better as one.
- It may become two sentences.

Hard rules (these are checked):
- Keep every fact: names, product and course titles, numbers, dates, prices, links, technical terms, and who does each action. Keep the claim as strong or as hedged as it was.
- Add nothing: no new facts, results, opinions, reasons or examples.
- Each fix must read well between its neighbours.

Answer with JSON only, no prose and no code fence:
{"fixes": [{"n": <flag number>, "tell": "<what reads as AI>", "fix": "<new sentence(s), or \"\" to cut it>", "with_next": false, "why": "<a few words>"}]}
"House style" notes are not optional: Alexey doesn't want dashes, semicolons or expanded forms (do not, I am) in his writing, so fix every one.
Give one entry per highlighted sentence, house style notes included."""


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
        label = {"detector": "detector", "local": "detector", "tell": "AI tell", "style": "house style"}[f["source"]]
        lines.append(f'{f["n"]}. [{label}] "{f["text"]}"\n   why flagged: {f["why"]}')
    return system, "\n".join(lines)


def run_claude(system: str, user: str, model: str | None = None, timeout: int = 600) -> dict:
    """Fix request: returns {"fixes": [...], "cost": ..., "sec": ..., "model": ...}."""
    r = run_claude_json(system, user, model, timeout)
    fixes = r["data"].get("fixes", [])
    if not isinstance(fixes, list):
        raise RuntimeError(f"unexpected answer from Claude: {str(r['data'])[:300]}")
    return {"fixes": fixes, **{k: r[k] for k in ("cost", "sec", "model")}}


def run_claude_json(system: str, user: str, model: str | None = None, timeout: int = 300) -> dict:
    """run_claude_json_once, retried when the answer isn't parseable JSON (seen on write-v4 rule-of-100) or when
    concurrent `claude -p` runs corrupted ~/.claude.json (the CLI restores it from a backup; seen on the scale run)."""
    for attempt in range(4):
        try:
            return run_claude_json_once(system, user, model, timeout)
        except RuntimeError as ex:
            msg = str(ex)
            if attempt == 3 or not ("could not parse" in msg or "is corrupted" in msg or "timed out" in msg):
                raise
            time.sleep(2 + 3 * attempt + random.random() * 3)


def run_claude_json_once(system: str, user: str, model: str | None = None, timeout: int = 600) -> dict:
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
        try:
            p = subprocess.run(cmd, input=user.encode("utf-8"), capture_output=True, cwd=tmp, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"claude -p timed out after {timeout}s")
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
        try:  # the object followed by trailing text that has a brace
            data = json.JSONDecoder().raw_decode(body[body.index("{"):])[0]
        except (ValueError, json.JSONDecodeError):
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
    """Reason the fix is rejected, or None. Only meaning-protecting checks (facts, numbers, links, nothing invented,
    no markdown, no doubled words) plus Alexey's two hard style rules (no dashes as punctuation, no filler or slang).
    text_without: the full text minus the old sentence (for deletions and for "invented")."""
    if new == "":
        lost = [f for f in facts(old) if not same_fact_present(f, text_without)]
        if URL_RE.search(old):
            return "delete:link"
        return f"delete:fact {lost[0]}" if lost else None
    if _words(old) == _words(new):
        return "unchanged"
    r = fixable.gate_doubled(old, new)
    if r:
        return r
    lost = [f for f in facts(old) if not same_fact_present(f, new)]
    if lost:
        return f"fact:{lost[0]}"
    added = [f for f in facts(new) if not same_fact_present(f, old) and not same_fact_present(f, text_without)]
    if added:
        return f"invented:{added[0]}"
    if sorted(fixable.NUM_RE.findall(old)) != sorted(fixable.NUM_RE.findall(new)):
        return "number"
    if set(URL_RE.findall(old)) != set(URL_RE.findall(new)):
        return "link"
    if fixable.MD_ADDED_RE.search(new) and not fixable.MD_ADDED_RE.search(old):
        return "markdown"
    if len(DASH_RE.findall(new)) > len(DASH_RE.findall(old)):
        return "dash"
    if len(SEMICOLON_RE.findall(new)) > len(SEMICOLON_RE.findall(old)):
        return "semicolon"
    if len(commas.issues(new, old)) > len(commas.issues(old, old)):
        return "comma:" + commas.issues(new, old)[0]["rule"]
    for rx in fixable.FILLER_RE:
        if len(rx.findall(new)) > len(rx.findall(old)):
            return f"filler:{rx.findall(new)[0].strip()}"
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


def _next_sentence(text: str, end: int) -> dict | None:
    """The rough sentence that starts right after position end, in the same paragraph."""
    from . import check as chk
    for s in chk.sentences(text):
        if s["start"] >= end:
            gap = text[end:s["start"]]
            return s if "\n\n" not in gap else None
    return None


def fix(report: dict, model: str | None = None, vet=None) -> dict:
    """Claude rewrites every highlighted sentence; meaning gates; the text's score must not end up higher than the
    input (per window: the fixes that raise it most are dropped until it isn't). No per-fix score requirement."""
    text = report["text"]
    flags = {f["n"]: f for f in report["flagged"]}
    if not flags:
        return {"text": text, "applied": [], "rejected": [], "claude": None, "score_before": report["score"],
                "score_after": report["score"]}
    system, user = build_prompt(report)
    cl = run_claude(system, user, model)
    applied, rejected, used, vet_cost = [], [], [], [0.0]
    for x in cl["fixes"]:
        f = flags.get(x.get("n"))
        new = x.get("fix")
        if f is None or new is None:
            continue
        new = " ".join(str(new).split())
        start, end = f["start"], f["end"]
        if x.get("with_next"):
            nx = _next_sentence(text, end)
            if nx:
                end = nx["end"]
        old = text[start:end]
        item = {"n": f["n"], "paragraph": f["paragraph"], "window": f["window"], "start": start, "end": end,
                "old": old, "new": new, "merged": end != f["end"],
                "why": "; ".join(str(v) for v in (x.get("tell"), x.get("why")) if v)}
        if any(a < end and start < b for a, b in used):
            rejected.append({**item, "gate": "overlap"})
            continue
        r = gate(old, new, text[:start] + text[end:])
        if r:
            rejected.append({**item, "gate": r})
        else:
            applied.append(item)
            used.append((start, end))
    if vet and applied:  # claim-level check: a fix may not say anything the source does not support
        bad, vet_cost[0] = vet(text, applied)
        for a in list(applied):
            if a["n"] in bad:
                applied.remove(a)
                rejected.append({**a, "gate": "claim: " + bad[a["n"]]})
    # score as a guide: each fix's effect on its window, then per window drop the worst fixes while the window
    # scores higher than it did before
    wins = {w["k"]: w for w in report["windows"]}
    # punctuation guard: each window's comma-stripped score is a second baseline
    win_nc = {w["k"]: s for w, s in zip(report["windows"],
                                        remote.score([strip_commas(text[w["start"]:w["end"]]) for w in report["windows"]]))} if applied else {}
    if applied:
        jobs = []
        for a in applied:
            w = wins[a["window"]]
            jobs.append(apply_edits(text[w["start"]:w["end"]], [(a["start"] - w["start"], a["end"] - w["start"], a["new"])]))
        for a, (s, snc) in zip(applied, score2(jobs)):
            a["score_delta"] = round(s - wins[a["window"]]["score"], 4)
            a["score_delta_nc"] = round(snc - win_nc[a["window"]], 4)
    win_after = []
    for w in report["windows"]:
        mine = sorted([a for a in applied if a["window"] == w["k"]],
                      key=lambda a: max(a.get("score_delta", 0), a.get("score_delta_nc", 0)))
        base = text[w["start"]:w["end"]]
        s_after = w["score"]
        while mine:
            ed = [(a["start"] - w["start"], a["end"] - w["start"], a["new"]) for a in mine]
            s_after, nc_after = score2([apply_edits(base, ed)])[0]
            if s_after <= w["score"] and nc_after <= win_nc[w["k"]]:
                break
            worst = mine.pop()
            applied.remove(worst)
            why = (f"score_up_together:{s_after - w['score']:+.3f}" if s_after > w["score"]
                    else f"score_up_no_commas:{nc_after - win_nc[w['k']]:+.3f}")
            rejected.append({**worst, "gate": why})
            s_after = w["score"]
        win_after.append(s_after)
    final = apply_edits(text, [(a["start"], a["end"], a["new"]) for a in applied])
    return {"text": final, "applied": sorted(applied, key=lambda a: a["start"]),
            "rejected": sorted(rejected, key=lambda a: a["start"]),
            "claude": {"cost": (cl.get("cost") or 0.0) + vet_cost[0], "sec": cl["sec"], "model": cl["model"]},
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


# ---------------------------------------------------------------- the highlight -> fix -> re-highlight loop

def highlights(report: dict) -> list[dict]:
    """The flags of a check report as highlights: span, source, gain or local score, reason."""
    return [{"n": f["n"], "start": f["start"], "end": f["end"], "text": f["text"], "source": f["source"],
             "gain": f["gain"], "local": f.get("local"), "why": f["why"]} for f in report["flagged"]]


def _weight(h: dict) -> float:
    if h["gain"] > 0:
        return h["gain"]
    if h.get("local") is not None and h["source"] == "local":
        return round(h["local"] - 0.5, 4)
    return {"tell": 0.05, "style": 0.01}.get(h["source"], 0.03)


def span_words(hl: list[dict]) -> list[list]:
    """Review-tool span highlights ([start, end, weight], version hl='spans')."""
    return [[h["start"], h["end"], max(0.001, _weight(h))] for h in hl]


def _n_real(report):
    return sum(f["source"] in ("detector", "local", "tell") for f in report["flagged"])


def doc_score(text: str, local: bool = False) -> float:
    """The check score of text (max over its windows), without the highlighter."""
    from . import check as chk
    wins = chk.split_windows(text, chk.LOCAL_WORDS if local else None)
    return max(remote.score([w["text"] for w in wins]))


def doc_score2(text: str, local: bool = False) -> tuple[float, float]:
    """(raw, comma-stripped) check score of text, max over its windows."""
    from . import check as chk
    wins = chk.split_windows(text, chk.LOCAL_WORDS if local else None)
    s = score2([w["text"] for w in wins])
    return max(x[0] for x in s), max(x[1] for x in s)


def normalize_passes(text: str, model: str | None = None, ref: str = "") -> dict:
    """The mandatory passes: house style (contractions, no dashes or semicolons), then grammar with the light comma
    style and the splice check. Returns {text, house_style, grammar, cost}."""
    hs = house_style_pass(text, model)
    gp = grammar_pass(hs["text"], model, ref)
    return {"text": gp["text"], "house_style": hs, "grammar": gp, "cost": hs["cost"] + gp["cost"]}


def loop(text: str, model: str | None = None, rounds: int = 3, check_opts: dict | None = None, accept=None,
         log=print, report: dict | None = None, source: str | None = None, claims: bool = True,
         prenorm: bool = False) -> dict:
    """Highlight, fix only the highlighted sentences, highlight again; until nothing is highlighted, nothing is
    applied, or a round brings no gain (score down by 0.005, or fewer detector/local/tell highlights), max `rounds`.
    claims: every fix goes through the claim judge against `source` (default: the input text), so a fix can't add a
    detail, cause or result the source doesn't have.
    accept(before, after) -> reason or None: an extra check of a round (coverage, draft gates); a failed round is
    undone and the loop stops. Score: a round may not raise the score at all; the fixes that raised their window most
    are dropped one by one until the score is not higher than before the round (none left: nothing is applied).
    Then the house-style pass and the grammar pass.
    prenorm: run those two passes on the input first, so the baseline (round 0) is already in house style and
    grammatical (`unslop fix`; `write` normalizes its drafts itself).
    Score guard (2026-12-12): the output never scores above round 0. The mandatory passes at the end can raise the
    score (write-v4 systemology: "You will" -> "You'll" took 0.340 to 0.367, above the draft's 0.342); when they do,
    the output is the round-0 text, which already passed them."""
    from . import check as chk
    check_opts = check_opts or {}
    local = bool(check_opts.get("local"))
    source = source if source is not None else text
    pre = None
    if prenorm:
        pre = normalize_passes(text, model, source)
        if pre["text"] != text:
            log(f"pre-pass (house style + grammar): {words_changed(text, pre['text']):.0f}% of words changed")
            text, report = pre["text"], None
    report = report or chk.analyze(text, **check_opts)
    base_report = report
    base_text, base_score = report["text"], report["score"]
    vet = (lambda t, applied: vet_fixes(source, t, applied, model)) if claims else None
    hist = [{"round": 0, "score": report["score"], "flagged": len(report["flagged"]),
             "saturated": report.get("saturated", []), "highlights": highlights(report)}]
    fixes, cost, sec = [], [], []
    log(f"round 0: score {report['score']:.3f}, {len(report['flagged'])} highlighted"
        + (f" (saturated, local highlights)" if report.get("saturated") else ""))
    for rnd in range(1, rounds + 1):
        if not report["flagged"]:
            break
        res = fix(report, model, vet=vet)
        if res.get("claude"):
            cost.append(res["claude"].get("cost") or 0.0)
            sec.append(res["claude"]["sec"])
        rej = [{**r, "round": rnd, "applied": False} for r in res["rejected"]]
        applied = list(res["applied"])
        new_text = res["text"]
        # no-increase guard on the whole text, raw and with commas stripped: drop the worst fixes until neither score
        # is higher than before
        nc_old = doc_score2(report["text"], local)[1]
        s_new, nc_new = doc_score2(new_text, local) if applied else (report["score"], nc_old)
        while applied and (s_new > report["score"] or nc_new > nc_old):
            worst = max(applied, key=lambda a: max(a.get("score_delta", 0), a.get("score_delta_nc", 0)))
            applied.remove(worst)
            why = (f"score_up:{s_new - report['score']:+.3f}" if s_new > report["score"]
                    else f"score_up_no_commas:{nc_new - nc_old:+.3f}")
            rej.append({**worst, "round": rnd, "applied": False, "gate": why})
            new_text = apply_edits(report["text"], [(a["start"], a["end"], a["new"]) for a in applied])
            s_new, nc_new = doc_score2(new_text, local) if applied else (report["score"], nc_old)
        if not applied:
            log(f"round {rnd}: nothing applied ({len(rej)} rejected)")
            fixes += rej
            break
        why = accept(report["text"], new_text) if accept else None
        if why:
            log(f"round {rnd}: undone, {why}")
            fixes += [{**a, "round": rnd, "applied": False, "gate": why} for a in applied] + rej
            break
        new = chk.analyze(new_text, **check_opts)
        if new["score"] > report["score"]:
            log(f"round {rnd}: undone, score went up {report['score']:.3f} -> {new['score']:.3f}")
            fixes += [{**a, "round": rnd, "applied": False, "gate": "score_up"} for a in applied] + rej
            break
        fixes += [{**a, "round": rnd, "applied": True} for a in applied] + rej
        # a round counts as a gain only when the score also drops with commas stripped (nc_new was checked above)
        gain = ((new["score"] < report["score"] - 0.005 and nc_new < nc_old - 0.005)
                or _n_real(new) < _n_real(report))
        hist.append({"round": rnd, "score": new["score"], "flagged": len(new["flagged"]), "applied": len(applied),
                     "saturated": new.get("saturated", []), "highlights": highlights(new)})
        log(f"round {rnd}: applied {len(applied)}, score {new['score']:.3f}, {len(new['flagged'])} highlighted")
        report = new
        if not gain:
            break
    if pre:
        cost.append(pre["cost"])
    hs = house_style_pass(report["text"], model)
    cost.append(hs["cost"])
    gp = grammar_pass(hs["text"], model, source)
    cost.append(gp["cost"])
    if hs["text"] != report["text"]:
        log(f"house style: {sum(1 for f in hs['fixes'] if f.get('applied', True))} fixes, {len(hs['left'])} left")
    if gp["text"] != hs["text"]:
        log(f"grammar: {sum(1 for f in gp['fixes'] if f['applied'])} fixes")
    if gp["text"] != report["text"]:
        report = chk.analyze(gp["text"], **check_opts)
        hist.append({"round": "house style + grammar", "score": report["score"], "flagged": len(report["flagged"]),
                     "saturated": report.get("saturated", []), "highlights": highlights(report)})
    guard = None
    if report["score"] > base_score and report["text"] != base_text:
        guard = {"reverted": report["text"], "score": report["score"], "base_score": base_score}
        log(f"score guard: final {report['score']:.3f} > round 0 {base_score:.3f}; back to the round-0 text")
        fixes = [{**f, "applied": False, "gate": f"final_score_up:{report['score'] - base_score:+.3f}"}
                 if f.get("applied") else f for f in fixes]
        report = base_report
        hist.append({"round": "score guard", "score": report["score"], "flagged": len(report["flagged"]),
                     "saturated": report.get("saturated", []), "highlights": highlights(report)})
    return {"text": report["text"], "report": report, "rounds": hist, "fixes": fixes, "house_style": hs,
            "grammar": gp, "pre": pre, "guard": guard, "cost": sum(cost), "sec": sum(sec)}


def loop_report(text_before: str, res: dict) -> str:
    """Per round: the highlights, then what was applied or rejected."""
    L = []
    for h in res["rounds"]:
        sat = " saturated" if h.get("saturated") else ""
        L.append(f"== round {h['round']}: score {h['score']:.3f}, {h['flagged']} highlighted{sat} ==")
        for x in h["highlights"]:
            tag = (f"+{x['gain']:.3f}" if x["gain"] > 0 else f"L {x['local']:.2f}" if x["source"] == "local"
                   else x["source"])
            L.append(f"  [{tag}] {x['text']}")
        done = [f for f in res["fixes"] if isinstance(h["round"], int) and f["round"] == h["round"] + 1]
        for f in done:
            if f["applied"]:
                L.append(f"  - {f['old']}\n  + {f['new'] or '(deleted)'}")
            else:
                L.append(f"  x {f['new'] or '(delete)'}   [{f.get('gate')}]")
    hs = res.get("house_style") or {}
    for f in hs.get("fixes", []):
        if f["rule"] != "contraction":
            L.append(f"  house style {'applied' if f.get('applied') else 'REJECTED ' + str(f.get('gate'))}: "
                     f"{f['old']} -> {f['new']}")
    for f in (res.get("grammar") or {}).get("fixes", []):
        L.append(f"  grammar {'applied' if f.get('applied') else 'REJECTED ' + str(f.get('gate'))}: {f['old']} -> {f['new']}")
    if hs.get("left"):
        L.append("house style still to fix by hand: " + ", ".join(f"{h['rule']} '{h['match'].strip()}'" for h in hs["left"]))
    L.append(f"words changed: {words_changed(text_before, res['text']):.0f}% of {len(text_before.split())}")
    return "\n".join(L) + "\n"


def words_changed(before: str, after: str) -> float:
    """Percent of the words of `before` that are not kept, in order, in `after` (word-level diff)."""
    import difflib
    b, a = before.split(), after.split()
    sm = difflib.SequenceMatcher(a=b, b=a, autojunk=False)
    return 100 * (1 - sum(m.size for m in sm.get_matching_blocks()) / max(1, len(b)))


# ---------------------------------------------------------------- house style (mandatory, Alexey 2026-12-11)
# These rules also fire on human prose, so the calibration doesn't call them AI tells, but Alexey doesn't want them
# in his writing: no em or en dashes, no double hyphens, no " - " between clauses, no semicolons, contractions.
# Every fix and write output ends with this pass.

SEMICOLON_RE = re.compile(r";(?=\s)")
EXPANDED = {"i am": "I'm", "do not": "don't", "does not": "doesn't", "did not": "didn't", "is not": "isn't",
            "are not": "aren't", "was not": "wasn't", "were not": "weren't", "cannot": "can't", "can not": "can't",
            "will not": "won't", "would not": "wouldn't", "should not": "shouldn't", "could not": "couldn't",
            "have not": "haven't", "has not": "hasn't", "you are": "you're", "we are": "we're", "they are": "they're",
            "i will": "I'll", "i would": "I'd", "you will": "you'll", "we will": "we'll", "let us": "let's",
            "it is": "it's", "that is": "that's", "there is": "there's", "i have been": "I've been",
            "i have done": "I've done", "i have already": "I've already", "we have been": "we've been"}
# not before end punctuation ("that's what it is."), not "that is," (i.e.), not "is not only"
EXPANDED_RE = re.compile(r"\b(" + "|".join(sorted((re.escape(k) for k in EXPANDED), key=len, reverse=True))
                         + r")\b(?!\s*[.,;:!?)]|\s*$|\s+only\b)", re.I | re.M)
PREPOSITIONS = {"of", "in", "on", "for", "with", "about", "to", "from", "at", "by", "into", "than", "like", "without"}
_PROTECT_RE = re.compile(r"```.*?```|`[^`]*`|https?://\S+", re.S)


def _prose_spans(text):
    """[(a, b)] of text outside code and URLs."""
    out, pos = [], 0
    for m in _PROTECT_RE.finditer(text):
        out.append((pos, m.start()))
        pos = m.end()
    out.append((pos, len(text)))
    return out


def house_style_hits(text: str) -> list[dict]:
    hits = []
    for a, b in _prose_spans(text):
        seg = text[a:b]
        for rx, rule in ((DASH_RE, "dash"), (SEMICOLON_RE, "semicolon"), (EXPANDED_RE, "contraction")):
            for m in rx.finditer(seg):
                hits.append({"start": a + m.start(), "end": a + m.end(), "rule": rule, "match": m.group(0)})
    return sorted(hits, key=lambda h: h["start"])


def contract(text: str) -> str:
    """Expanded forms -> contractions, outside code and URLs, keeping a leading capital."""
    def rep(m):
        # "the core of it is" must not become "of it's": after a preposition the pronoun is an object, not a subject
        prev = re.search(r"(\w+)\W*$", m.string[:m.start()])
        if prev and prev.group(1).lower() in PREPOSITIONS and m.group(1).lower().split()[0] in ("it", "that", "you", "we", "they"):
            return m.group(0)
        c = EXPANDED[m.group(1).lower()]
        return c[0].upper() + c[1:] if m.group(1)[0].isupper() else c

    out, pos = [], 0
    for a, b in _prose_spans(text):
        out.append(text[pos:a])
        out.append(EXPANDED_RE.sub(rep, text[a:b]))
        pos = b
    out.append(text[pos:])
    return "".join(out)


HOUSE = """You fix house-style problems in sentences of a text by Alexey Grigorev. Rules: no em dash, en dash, double hyphen or " - " between clauses, and no semicolons. Rewrite each listed sentence so it has none of these: use a period and a new sentence, "and", "because", "so", a comma or parentheses, but never join two full sentences with a comma alone (a comma splice). Change nothing else: same words where possible, every fact, name, number and link kept, nothing added. No markdown.
Answer with JSON only, no code fence: {"fixes": [{"n": <number>, "fix": "<the sentence>"}]}"""


def house_style_pass(text: str, model: str | None = None) -> dict:
    """Mandatory last step: contract expanded forms (deterministic), then Claude rewrites the sentences that still
    have a dash or a semicolon, under the meaning gates. Returns {text, fixes, left, cost}."""
    from . import check as chk
    before = text
    text = contract(text)
    fixes = [{"rule": "contraction", "old": before, "new": text}] if text != before else []
    hits = [h for h in house_style_hits(text) if h["rule"] != "contraction"]
    cost = 0.0
    if hits:
        sents = [s for s in chk.sentences(text) if any(s["start"] <= h["start"] < s["end"] for h in hits)]
        user = "\n".join(f'{i}. "{s["text"]}"' for i, s in enumerate(sents, 1))
        r = run_claude_json(HOUSE, user, model)
        cost = r.get("cost") or 0.0
        edits = []
        for x in r["data"].get("fixes", []):
            try:
                s = sents[int(x.get("n")) - 1]
            except (TypeError, ValueError, IndexError):
                continue
            new = " ".join(str(x.get("fix") or "").split())
            why = gate(s["text"], new, text[:s["start"]] + text[s["end"]:]) if new else "empty"
            bad_left = DASH_RE.search(new) or SEMICOLON_RE.search(new)
            item = {"rule": "dash/semicolon", "old": s["text"], "new": new}
            if why or bad_left:
                fixes.append({**item, "applied": False, "gate": why or "still has a dash or semicolon"})
            else:
                fixes.append({**item, "applied": True})
                edits.append((s["start"], s["end"], new))
        text = apply_edits(text, edits)
    return {"text": text, "fixes": fixes, "left": house_style_hits(text), "cost": cost}


# ---------------------------------------------------------------- claims (no new facts): Claude as a strict judge

CLAIMS = """You check a text against its SOURCE (notes or a voice transcript by Alexey Grigorev, possibly in Russian). Go through the text claim by claim: every statement of fact, event, cause, reason, mechanism, result, number, detail, plan or opinion. A claim is supported when the SOURCE states it or it follows directly from what the SOURCE states; translation, paraphrase, shortening and making a claim less specific are fine. A claim is NOT supported when it adds anything: a detail, an explanation of how or why something works, a consequence, a result, a number, a name, an opinion or intention he didn't express, or when it is more specific or stronger than the SOURCE. Be strict: plausible, true-in-general and "obvious" additions count as unsupported when the SOURCE doesn't say them.
Answer with JSON only, no code fence: {"unsupported": [{"claim": "<the words from the text>", "why": "<what the SOURCE says instead, or that it says nothing about it>"}]}"""


def unsupported_claims(source: str, text: str, model: str | None = None) -> tuple[list[dict], float]:
    """Claims in text that the source doesn't support. Returns (claims, cost)."""
    user = f"SOURCE:\n<<<\n{source.strip()}\n>>>\n\nTEXT:\n<<<\n{text.strip()}\n>>>"
    r = run_claude_json(CLAIMS, user, model)
    out = [{"claim": str(x.get("claim", "")), "why": str(x.get("why", ""))}
           for x in r["data"].get("unsupported", []) if isinstance(x, dict)]
    return out, r.get("cost") or 0.0


VET = """You check edits to a text by Alexey Grigorev against the SOURCE it came from (notes or a voice transcript, possibly in Russian, or the original text itself). Each edit replaces an old sentence with a new one. An edit is bad when its new version says anything that neither the old sentence, the rest of the text, nor the SOURCE supports: a new detail, an explanation of how or why something works, a consequence, a result, a number, a name, an opinion or intention, or a claim that is more specific or stronger than before. Rewording, reordering, splitting, merging, cutting filler and making a claim less specific are fine. Be strict: plausible or true-in-general additions are bad when the SOURCE doesn't say them.
Answer with JSON only, no code fence: {"bad": [{"n": <edit number>, "claim": "<the added claim>"}]}"""


def vet_fixes(source: str, text: str, applied: list[dict], model: str | None = None) -> tuple[dict, float]:
    """({fix n: added claim}, cost) for the fixes whose new text the source doesn't support (one Claude call)."""
    edits = [a for a in applied if a["new"]]
    if not edits:
        return {}, 0.0
    user = (f"SOURCE:\n<<<\n{source.strip()}\n>>>\n\nText before the edits:\n<<<\n{text.strip()}\n>>>\n\nEdits:\n"
            + "\n".join(f'{a["n"]}. old: "{a["old"]}"\n   new: "{a["new"]}"' for a in edits))
    r = run_claude_json(VET, user, model)
    out = {}
    for x in r["data"].get("bad", []):
        try:
            out[int(x.get("n"))] = str(x.get("claim", "")) or "added claim"
        except (TypeError, ValueError):
            continue
    return out, r.get("cost") or 0.0


# ---------------------------------------------------------------- grammar (final pass, minimal edits)

# "an" before a consonant sound, "a" before a vowel sound. Conservative: lowercase or Capitalized words only (not
# acronyms like LLM or SQL, said letter by letter), and not h/u/eu/one words where spelling and sound differ.
AN_RE = re.compile(r"\b([Aa])n\s+(?=([b-df-gj-np-tv-z][a-z]*|[B-DF-GJ-NP-TV-Z][a-z]+)\b)")
A_RE = re.compile(r"\b([Aa])\s+(?=([aio][a-z]*|e(?!u)[a-z]*|[AIO][a-z]+|E(?!u)[a-z]+)\b)")
A_EXCEPT = {"one", "once", "oneself"}


def fix_articles(text: str) -> tuple[str, list[dict]]:
    """Deterministic a/an fixes ("an Substack" -> "a Substack"), outside code and URLs."""
    changes = []

    def an(m):
        changes.append({"old": m.group(0) + m.group(2), "new": m.group(1) + " " + m.group(2)})
        return m.group(1) + " "

    def a(m):
        prev = m.string[:m.start()].rstrip(" ")
        if m.group(2).lower() in A_EXCEPT or (m.group(1) == "A" and prev and prev[-1] not in ".!?\n\"'("):
            return m.group(0)  # capital A mid-sentence is a label ("option A or B"), not the article
        changes.append({"old": m.group(0) + m.group(2), "new": m.group(1) + "n " + m.group(2)})
        return m.group(1) + "n "

    out, pos = [], 0
    for x, y in _prose_spans(text):
        out.append(text[pos:x])
        out.append(A_RE.sub(a, AN_RE.sub(an, text[x:y])))
        pos = y
    out.append(text[pos:])
    return "".join(out), changes


GRAMMAR = """You proofread a short post by Alexey Grigorev before it is published. Find only real mistakes, the kind a careful native editor would mark as wrong (not as a matter of taste), and bring the commas to his light comma style:
- grammar errors (a missing or wrong article, a/an, agreement, broken tense, broken word order, a wrong preposition) and typos;
- phrasing carried over from speech, or translated word for word from Russian, that is not correct English, e.g. "I can be not actively involved" -> "I don't have to be actively involved", "Each next course" -> "Each new course";
- comma splices (two full sentences joined by a comma alone): always an error. Split them into two sentences, or join them with and, but or so;
- commas: add a missing one where leaving it out confuses the reader or breaks grammar, and drop an optional one his style leaves out (rules and examples below).
Casual, spoken-style English that is correct stays: "I thought it was fine and I'd pay", "has to be", "this was even before X", short sentences, starting with "So" or "And". Do not swap a correct word for a nicer one, do not change modal verbs or tense when the original is acceptable, do not restyle. Minimal edits only: change the fewest words, keep every fact, name, number and link, add nothing and remove nothing. No dashes as punctuation, no semicolons, no markdown, keep contractions. Most sentences need no change at all.

""" + commas.COMMA_STYLE + """
For each edit give its kind: "error" (wrong English, a comma splice included), "comma" (a comma added or dropped for the light comma style above, nothing else changed) or "style" (correct but could be better). Errors and comma edits are applied, style edits are not.
Answer with JSON only, no code fence: {"edits": [{"old": "<the whole sentence, copied exactly>", "new": "<the corrected sentence>", "kind": "error|comma|style", "why": "<a few words>"}]}"""


def _grammar_edits(text: str, data: dict, fixes: list, edits: list) -> None:
    """Gate Claude's grammar edits; appends to fixes (all) and edits (applied (start, end, new))."""
    for x in data.get("edits", []):
        if not isinstance(x, dict):
            continue
        old, new = str(x.get("old") or "").strip(), " ".join(str(x.get("new") or "").split())
        kind = str(x.get("kind", "error")).lower()
        item = {"rule": "grammar" if kind != "comma" else "comma", "old": old, "new": new, "why": str(x.get("why", ""))}
        if not old or not new or old == new:
            continue
        if kind not in ("error", "comma"):
            fixes.append({**item, "applied": False, "gate": "style, not an error"})
            continue
        i = text.find(old)
        if i < 0 or text.find(old, i + 1) >= 0:
            fixes.append({**item, "applied": False, "gate": "not found once"})
            continue
        why = gate(old, new, text[:i] + text[i + len(old):])
        if why == "unchanged":  # punctuation or case only
            why = None
        if kind == "comma" and not why and _words(old) != _words(new):
            why = "comma edit changed words"
        pct = words_changed(old, new)
        if not why and (abs(len(old.split()) - len(new.split())) > 4 or (pct > 40 and pct * len(old.split()) / 100 > 5)):
            why = "not minimal"
        if why or any(a < i + len(old) and i < b for a, b, _ in edits):
            fixes.append({**item, "applied": False, "gate": why or "overlap"})
            continue
        fixes.append({**item, "applied": True})
        edits.append((i, i + len(old), new))


def grammar_pass(text: str, model: str | None = None, ref: str = "") -> dict:
    """Last step: deterministic a/an, then Claude fixes grammar, typos, spoken or calqued phrasing and comma splices,
    and brings commas to the light comma style, with minimal edits. Each edit must be one sentence of the text found
    once, change only a few words, keep the facts, add none. The deterministic comma check (commas.issues: splices,
    missing list commas; ref = the source, for list items) goes into the request as must-fix flags; splices it still
    finds afterwards get one more focused request. Returns {text, fixes, cost, comma_issues (left)}."""
    text, art = fix_articles(text)
    fixes = [{"rule": "article", **c, "applied": True} for c in art]
    cost = 0.0
    for attempt in range(2):
        flags = commas.issues(text, ref)
        if attempt and not flags:
            break
        user = f"Text:\n<<<\n{text.strip()}\n>>>"
        if flags:
            user += ("\n\nOur comma checker flagged these; fix each one (they are errors):\n"
                     + "\n".join(f'- "{f["sentence"]}": {f["why"]}' for f in flags))
        if attempt:
            user += "\n\nOnly fix the flagged sentences this time."
        r = run_claude_json(GRAMMAR, user, model)
        cost += r.get("cost") or 0.0
        edits = []
        _grammar_edits(text, r["data"], fixes, edits)
        text = apply_edits(text, edits)
    text, art2 = fix_articles(text)
    fixes += [{"rule": "article", **c, "applied": True} for c in art2]
    return {"text": text, "fixes": fixes, "cost": cost, "comma_issues": commas.issues(text, ref)}
