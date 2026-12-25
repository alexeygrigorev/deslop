"""unslop rewrite v4: the whole-text pass.

v3 rewrites block by block and keeps the block layout of the AI draft (a label line per paragraph, a closer, the same
shape in every section). v4 rewrites the whole text in one go and may merge, split, reorder and drop blocks. The
guardrail is the same information diff in both directions as in v3, computed on the whole text:

  1. one rewrite of the whole text (code, tables and quotes are placeholders and stay verbatim)
  2. deterministic gates on the whole text, one retry: names, numbers, links and hashtags kept and none invented,
     no markdown, lists or headings added, no dashes, semicolons or filler, length 0.5-1.25x, not a punctuation-only change
  3. house style + grammar pass
  4. information diff, both directions: every unit of the original is stated somewhere in the rewrite, and the rewrite
     states nothing the original doesn't (an invented causal link counts). Long texts are judged in parts against
     the whole other side
  5. repair loop: a minimal edit restores lost units and removes additions, until the diff is clean or the cap
  6. stylint on the whole text: no tag may have more findings than in the original; repairs are rechecked by 2 and 4
  7. one read-through by an editor, with one repair that is adopted only when 2, 4 and 6 still pass
  8. if the whole-text rewrite fails a gate or the diff stays unclean, the text goes through v3 (block by block)

Decision on record (2026-12-25, Developer, delegated by Alexey): the rewriter may restructure across blocks; the
information diff is the guardrail.
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor

import fixable
from common import same_fact_present

from . import check as chk
from . import commas, remote, tells
from . import fix as fx
from . import rewrite as rw

MAX_REPAIRS = 4        # information repair rounds
STYLE_REPAIRS = 2      # stylint repair rounds
READ_ROUNDS = 1        # editor read-through rounds
READ_FIXES = 2         # targeted fixes of the read-through repair when a check rejects it
WHOLE_MAX_WORDS = 1800  # longer texts go through v3: one call for the whole text is not tested beyond this
PART_WORDS = 300       # the information diff judges a long text in parts of about this many words
SINGLE_JUDGE_WORDS = 400
FIXED = ("code", "table", "quote")
PH_RE = re.compile(r"\[\[BLOCK (\d+)\]\]")
HASHTAG_RE = re.compile(r"(?<!\w)#[A-Za-z]\w+")

_KEEP_REMOVE = rw.RULES[rw.RULES.index("Keep (a strict judge"):rw.RULES.index("How it should read:")]

WHOLE = """You rewrite a whole {kind} by Alexey Grigorev (software engineer, runs DataTalks.Club, writes for practitioners). It was drafted with AI and reads like it. Write it again so it reads like a person wrote it: plain, direct and natural, the way Alexey would tell it to a colleague. Every piece of information stays.

You work on the whole text, so you may restructure it:
- Merge paragraphs that belong together, split one that does two jobs, and reorder when the text reads better, for example say what the reader gets before the anecdote that led to it.
- The layout of an AI draft is a tell in itself: a hook line, then "Let me explain", a label line in front of every paragraph ("The problem:", "Why it matters", "The result?"), one-sentence paragraphs for drama, every section in the same shape, a closing moral. Don't keep that layout. Write the paragraphs a person would write from the same facts.
- Drop blocks that carry no information: closers and morals that only restate, courtesy lines ("Hope this helps!", "Happy coding!"), label lines that only name what follows, teasers, a point said a second time. If such a block carries a fact, an opinion or a request to the reader, move that into another sentence. A real call to action (register, reply, comment, a link) is information and stays.
- A paragraph has at most 5 sentences. When merging would make a longer one, start a new paragraph at a natural point.
- A list of real items (steps, agenda points, requirements, options) stays a list with all its items. A list that is prose chopped into bullets may become a paragraph. Never turn prose into a list.
{structure}
- Blocks written as [[BLOCK n]] are code, tables or quotes. Keep each one exactly as written, on its own line, once, and keep them in the same order.

""" + _KEEP_REMOVE + """How it should read:
- Write the parts that read like AI fresh. Do not copy their sentences or phrasing.
- A sentence that is already plain, short and direct stays as it is: a plain fact, a date or deadline, an instruction, a link line, a plain list item. Changing it only makes it wordier. Never pad: no added lead-in or label line, no "You can find X here" around a link, no connective the text doesn't need.
- Every sentence must read at least as well as the one it replaces. Don't chop a flowing sentence into short stiff ones, and don't glue clauses together without the comma or the connective a reader needs.
- Keep the voice of the original: if it says "we", don't switch to "I". Same language, same person, same tense.
- Cut clichés, slogans and stock phrases and say the claim behind them in plain, specific words. The point stays, the packaging goes.
- Natural rhythm: vary sentence length, a longer sentence with a clause next to a short one. No choppy fragments, no telegraph style, no tidy parallel structures. Full sentences with articles and pronouns.
- Plain, common words and concrete verbs. Say who does what. Contractions (I'm, don't, it's, we're).
- Join statements with "so", "because" or "since" only where the original itself states or clearly implies that cause. A new causal link is new information. Otherwise use "and", a period or a restructured sentence.
- No filler or slang: just, actually, really, pretty, super, basically, simply, honestly, truly, kick off, dive in, wrap up, folks, stuff, gonna.
- No dashes as punctuation, no semicolons, no bold, italics or emoji.
- Shorter is good when the length came from staging, hype, repetition and empty blocks. It is never good when it comes from dropping information: every fact, number, qualifier, opinion, punchline and request must still be there.

Paragraphs are separated by one blank line. No markdown except what the original has (headings, list markers, links, inline code).

""" + commas.COMMA_STYLE + """

Answer with JSON only, no code fence: {{"dropped": ["<a block or line you dropped or merged away, a few words each>"], "text": "<the rewritten text>"}}"""

STRUCTURE = {
    "article": "- Headings stay markdown headings with the same # marks, in the same order. Reword a heading only to make it short and plain (no clever titles, no \"X: Y\" slogans). Keep a heading's wording when another part of the text refers to it. Don't add headings.",
    "post": "- No headings and no markdown. A line of hashtags or a line with only a link stays as it is.",
}

_NOT_INFO = ("The REWRITE was made on the whole text: it may merge, split, reorder and drop paragraphs, turn a chopped-up "
             "list into prose and reword headings. A unit is kept when the REWRITE states it anywhere, in any order. "
             "Also not information: closers and morals that only restate what the text already says, courtesy lines "
             "(\"Hope this helps!\", \"Happy coding!\", \"Thanks for reading\"), label lines and headings that only name "
             "what follows (\"Key takeaways:\", \"Why it matters\", \"The problem:\"), and a statement made twice (it is "
             "kept when the REWRITE states it once). A call to action, a request to the reader and a link are information. "
             "Blocks written as [[BLOCK n]] are code, tables or quotes kept verbatim: ignore them.")

WJUDGE = (rw.JUDGE.replace("of a paragraph keeps", "of a text keeps")
          .replace("\n\nAnswer with JSON only", "\n" + _NOT_INFO + "\n\nAnswer with JSON only"))
assert WJUDGE != rw.JUDGE and _NOT_INFO in WJUDGE

_STEP3 = WJUDGE[WJUDGE.index("Step 3."):WJUDGE.index("Information is what a reader learns")]
_TAIL = WJUDGE[WJUDGE.index("Information is what a reader learns"):WJUDGE.index("\n\nAnswer with JSON only")]
_STEP12 = WJUDGE[WJUDGE.index("Step 1."):WJUDGE.index("Step 3.")]

WJUDGE_LOST = ("You check whether a REWRITE of a text keeps the information of one PART of the ORIGINAL text. Be strict and "
               "complete. You get the PART and the whole REWRITE.\n\n"
               + _STEP12.replace("Split the ORIGINAL into", "Split the PART into")
               + "Judge only the units of the PART. Do not list what the REWRITE adds.\n" + _TAIL
               + "\n\nAnswer with JSON only, no code fence: {\"units\": [{\"unit\": \"<short>\", \"status\": \"kept|lost|changed\", "
                 "\"note\": \"<for lost or changed: what the rewrite says instead>\"}]}")

WJUDGE_ADDED = ("You check whether one PART of a REWRITE says anything the ORIGINAL text does not. Be strict and complete. "
                "You get the whole ORIGINAL and the PART of the REWRITE.\n\n"
                + _STEP3.replace("Step 3. List everything the REWRITE says", "List everything the PART says")
                + "Do not list what the REWRITE lost.\n" + _TAIL
                + "\n\nAnswer with JSON only, no code fence: {\"added\": [{\"text\": \"<words from the PART>\", \"why\": \"<why it is new>\"}]}")

WREPAIR = """You fix a REWRITE of a text so it keeps exactly the information of the ORIGINAL. A judge found problems: units of the ORIGINAL that the rewrite lost or changed, and things the rewrite added. Edit the REWRITE minimally: put each lost or changed unit back with the ORIGINAL's meaning and strength, in the paragraph where it fits, and remove each addition. Leave everything else in the REWRITE as it is: its structure, its paragraphs and its wording. Weave each unit back naturally in the rewrite's own style: a word, a clause or a short sentence. Never paste the ORIGINAL's sentence back, and never bring back its clichés, slogans, staging, hype, label lines, bold, emoji, dashes or semicolons; a slogan comes back as the plain point it makes. When the judge says a causal link was added ("so", "because", "since"), keep both statements and join them with "and" or make them two sentences. Never add markdown. Contractions and the light comma style stay. Blocks written as [[BLOCK n]] stay exactly as they are.
Answer with JSON only, no code fence: {"text": "<the fixed rewrite>"}"""

WSTYLE = """You fix style problems in a REWRITE of a text by Alexey Grigorev. A linter found more problems of some kinds in the REWRITE than the ORIGINAL has. Edit the REWRITE minimally so the listed problems are gone: reword or restructure the sentence each finding points at, following the linter's advice where it fits (never turn prose into a bullet list, never add markdown or headings). When a finding is about a paragraph (too many sentences), split that paragraph in two at a natural point with a blank line and change no words. The information must not change: every fact, number, name, link, qualifier, opinion and request stays, at the same strength, and nothing is added. Leave the other sentences as they are. When the linter asks to join short sentences, join them with "and" or restructure them: use "so", "because" or "since" only where the ORIGINAL itself states that cause, because a new causal link is new information. No dashes as punctuation, no semicolons, no filler words, contractions stay. Blocks written as [[BLOCK n]] stay exactly as they are.
Answer with JSON only, no code fence: {"text": "<the fixed rewrite>"}"""

WREAD = """You are the editor doing the last read of a REWRITE before it is published. The ORIGINAL was drafted with AI. The REWRITE is a fresh version of the whole text that should read like a person wrote it and keep all the information. Find what still reads badly in the REWRITE.

List a place in the REWRITE when a reader would stumble there:
- a sentence that reads badly or worse than its counterpart in the ORIGINAL: stiff, clumsy, wordier with nothing gained, chopped into short stiff sentences, a run-on, clauses glued together without the comma or connective they need, the same word or opening repeated, an unnatural word order. When the ORIGINAL sentence was plain and fine, say so: the fix is to put it back;
- padding: a lead-in or label line, filler around a link, a sentence that repeats the one before it;
- structure that still looks like the AI draft: a label line in front of a paragraph, a one-line paragraph for drama, a paragraph that belongs with its neighbour, the same thing said in two places, a closer or moral that only restates;
- a line that no longer fits: a stray former heading or label, "Second," with no "First", a reference to something the rewrite removed, a jump where a reordered sentence lost its lead-in;
- an inconsistency: the voice switches (we, then I), list items or headings styled differently from their siblings;
- an AI tell that is still there: staging ("Here's the thing", "The short answer"), a rhetorical question with its answer, a slogan or tidy contrast ("not X, but Y"), hype, a list of three for rhythm, an em dash, bold or emoji.
Do not list information problems and never ask to cut information: every fact, number, name, link, qualifier, opinion and request must stay. Do not list what is fine, and do not ask for changes of taste. Blocks written as [[BLOCK n]] cannot change.

Answer with JSON only, no code fence: {"problems": [{"quote": "<the words in the REWRITE>", "problem": "<what is wrong, a few words>", "fix": "<what to do, one short instruction>"}]}"""

WREAD_REPAIR = """You fix a REWRITE of a text after the editor's last read. The ORIGINAL was drafted with AI; the REWRITE is a fresh version in plain prose by Alexey Grigorev's rules. The editor listed what still reads badly. Fix exactly those things and leave the rest of the REWRITE as it is.
- When the editor says a sentence got worse than the ORIGINAL's and the ORIGINAL sentence is plain, use the ORIGINAL sentence (without bold, emoji or dashes).
- Otherwise rewrite the sentence so it reads naturally: plain words, a normal word order, commas and connectives where a reader needs them.
- Remove padding, stray lines and restating closers the editor points at, and merge paragraphs where the editor asks, but keep any information they carry by moving it into another sentence.
- The information must not change: every fact, number, name, link, qualifier, opinion and request of the ORIGINAL stays at the same strength, and nothing is added. No new causal links ("so", "because") that the ORIGINAL doesn't state.
- No bold, italics, emoji, dashes as punctuation, semicolons, new markdown or filler words. Contractions stay. Blocks written as [[BLOCK n]] stay exactly as they are.
Answer with JSON only, no code fence: {"text": "<the fixed rewrite>"}"""


# ---------------------------------------------------------------- the text with placeholders

def mask(bl: list[dict]) -> tuple[str, str, dict]:
    """(original with placeholders, the same with formatting stripped, {n: fixed block text})."""
    fixed, raw, clean = {}, [], []
    for b in bl:
        if b["kind"] == "empty":
            continue
        if b["kind"] in FIXED:
            n = len(fixed) + 1
            fixed[n] = b["text"]
            raw.append(f"[[BLOCK {n}]]")
            clean.append(f"[[BLOCK {n}]]")
            continue
        raw.append(b["text"])
        if b["kind"] in ("prose", "list"):
            clean.append(rw.strip_format(b["text"], bullets=b["kind"] == "list"))
        elif b["kind"] == "heading":
            prefix, body = rw._body(b)
            clean.append(prefix + rw.strip_format(body))
        else:
            clean.append(b["text"])
    return "\n\n".join(raw), "\n\n".join(c for c in clean if c.strip()), fixed


def unmask(text: str, fixed: dict) -> str:
    return PH_RE.sub(lambda m: fixed.get(int(m.group(1)), m.group(0)), text)


def tidy(text: str) -> str:
    """Normalize the model's whitespace: one blank line between paragraphs, placeholders on their own lines."""
    text = PH_RE.sub(lambda m: f"\n\n{m.group(0)}\n\n", text.replace("\r\n", "\n"))
    text = "\n".join(l.rstrip() for l in text.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


# ---------------------------------------------------------------- deterministic gates on the whole text

def _sentence_initial_only(word: str, text: str) -> bool:
    """True when every occurrence of word in text starts a line or a sentence: its capital letter comes from the
    position ("Need", "Zero", "How" in label lines), so it is not a name."""
    hits = list(re.finditer(rf"(?<!\w){re.escape(word)}(?!\w)", text))
    return bool(hits) and all(re.search(r"(?:^|\n|[.!?:]\s+|[-*•]\s+|\d[.)]\s+|#\s+)[\"'“(]?$", text[:m.start()]) for m in hits)


def _nums(s: str) -> set[str]:
    return set(fixable.NUM_RE.findall(re.sub(r"(?m)^\s*\d+[.)]\s+", "", PH_RE.sub("", s))))


def _headings(s: str) -> list[str]:
    return [l for l in s.split("\n") if rw.HEADING_RE.match(l)]


def wgates(old: str, new: str, fixed: dict) -> list[str]:
    """Reasons a whole-text rewrite is rejected before the judge. old: the original with formatting stripped and
    fixed blocks as placeholders."""
    out = []
    if not new.strip():
        return ["empty"]
    ph = [int(n) for n in PH_RE.findall(new)]
    if ph != sorted(fixed):
        out.append(f"code/table/quote blocks: expected [[BLOCK n]] for n = {sorted(fixed)} once each and in order, got {ph}")
    lost = [f for f in fx.facts(old) if not same_fact_present(f, new)
            and not (f.isalpha() and (_sentence_initial_only(f, old) or re.search(rf"(?<!\w){re.escape(f.lower())}(?!\w)", new.lower())))]
    if lost:
        out.append("lost names/numbers/links: " + ", ".join(sorted(lost)[:8]))
    added = [f for f in fx.facts(new) if not same_fact_present(f, old)
             and not (f.isalpha() and (_sentence_initial_only(f, new) or re.search(rf"(?<!\w){re.escape(f.lower())}(?!\w)", old.lower())))]
    if added:
        out.append("names/numbers not in the original: " + ", ".join(sorted(added)[:8]))
    if _nums(old) != _nums(new):
        d = sorted(_nums(old) ^ _nums(new))
        out.append("numbers differ: " + ", ".join(d[:8]))
    if set(fx.URL_RE.findall(old)) != set(fx.URL_RE.findall(new)):
        out.append("links differ")
    if set(HASHTAG_RE.findall(old)) != set(HASHTAG_RE.findall(new)):
        out.append("hashtags differ")
    if rw._md_count(new) > rw._md_count(old):
        out.append("markdown added")
    if rw._items(new) > rw._items(old):
        out.append(f"list items added ({rw._items(old)} -> {rw._items(new)})")
    if len(_headings(new)) > len(_headings(old)):
        out.append("headings added")
    if fx.DASH_RE.search(re.sub(r"(?<=\d)[–-](?=\d)", "", rw._unmark(new))):
        out.append("dash as punctuation")
    if fx.SEMICOLON_RE.search(new):
        out.append("semicolon")
    for rx in fixable.FILLER_RE:
        if len(rx.findall(new)) > len(rx.findall(old)):
            out.append(f"filler: {rx.findall(new)[0].strip()}")
            break
    if rw.EMOJI_RE.search(new) and len(rw.EMOJI_RE.findall(new)) > len(rw.EMOJI_RE.findall(old)):
        out.append("emoji added")
    ratio = len(new.split()) / max(1, len(old.split()))
    if len(old.split()) >= 30 and not 0.5 <= ratio <= 1.25:
        out.append(f"length {ratio:.2f}x of the original")
    if rw.punct_only(old, new):
        out.append("only punctuation changed")
    return out


# ---------------------------------------------------------------- stylint on the whole text

def tag_counts(findings: list[dict]) -> dict:
    out = {}
    for f in findings:
        if f["tag"] not in rw.STYLINT_IGNORE:
            out.setdefault(f["tag"], []).append(f)
    return out


def stylint_new(before: dict, text: str) -> list[dict]:
    """The findings of every tag that the rewritten text has more of than the original (before: tag_counts)."""
    lines = text.split("\n")
    new = []
    for tag, fs in tag_counts(remote.stylint(text + "\n")).items():
        if len(fs) > len(before.get(tag, [])):
            for f in fs:
                ln = f["line"] - 1
                new.append({**f, "text": lines[ln] if 0 <= ln < len(lines) else ""})
    return new


# ---------------------------------------------------------------- Claude steps

def _parts(text: str, size: int = PART_WORDS) -> list[str]:
    """Consecutive paragraphs grouped into parts of about `size` words."""
    out, cur, n = [], [], 0
    for p in text.split("\n\n"):
        if not p.strip() or PH_RE.fullmatch(p.strip()):
            continue
        w = len(p.split())
        if cur and n + w > size * 1.3:
            out.append("\n\n".join(cur))
            cur, n = [], 0
        cur.append(p)
        n += w
    if cur:
        out.append("\n\n".join(cur))
    return out


def wjudge(original: str, rewrite: str, model: str | None = None, workers: int = 3) -> tuple[dict, float]:
    """The information diff of the whole text, both directions. A short text takes one call. A long one is judged in
    parts: each part of the original against the whole rewrite (lost, changed), each part of the rewrite against the
    whole original (added)."""
    if len(original.split()) <= SINGLE_JUDGE_WORDS:
        r = fx.run_claude_json(WJUDGE, f"ORIGINAL:\n<<<\n{original.strip()}\n>>>\n\nREWRITE:\n<<<\n{rewrite.strip()}\n>>>",
                               model, timeout=600)
        units = [u for u in r["data"].get("units", []) if isinstance(u, dict)]
        added = [a for a in r["data"].get("added", []) if isinstance(a, dict)]
        cost = r.get("cost") or 0.0
    else:
        jobs = [("lost", p) for p in _parts(original)] + [("added", p) for p in _parts(rewrite)]

        def run(job):
            what, part = job
            if what == "lost":
                user = f"PART of the ORIGINAL:\n<<<\n{part}\n>>>\n\nREWRITE (whole text):\n<<<\n{rewrite.strip()}\n>>>"
                return what, fx.run_claude_json(WJUDGE_LOST, user, model, timeout=600)
            user = f"ORIGINAL (whole text):\n<<<\n{original.strip()}\n>>>\n\nPART of the REWRITE:\n<<<\n{part}\n>>>"
            return what, fx.run_claude_json(WJUDGE_ADDED, user, model, timeout=600)

        with ThreadPoolExecutor(max(1, min(workers, len(jobs)))) as ex:
            res = list(ex.map(run, jobs))
        units = [u for what, r in res if what == "lost" for u in r["data"].get("units", []) if isinstance(u, dict)]
        added = [a for what, r in res if what == "added" for a in r["data"].get("added", []) if isinstance(a, dict)]
        cost = sum(r.get("cost") or 0.0 for _, r in res)
    if not units:  # an empty answer is a failed check, not a clean diff
        raise RuntimeError("the information judge returned no units")
    bad = [u for u in units if str(u.get("status", "kept")).lower() != "kept"]
    return {"units": units, "added": added, "n": len(units), "kept": len(units) - len(bad), "bad": bad,
            "ok": not bad and not added}, cost


def _hints(r: dict, bl: list[dict], scope: str) -> tuple[list[str], list[str]]:
    hit_ids = [t["id"] for f in r["flagged"] for t in f["tells"]]
    for f in r["flagged"]:
        hit_ids += [t["id"] for s in f["stylint"] for t in tells.by_stylint_tag(s["tag"])]
    hints = [f'- "{f["text"]}": {f["why"]}' for f in r["flagged"]][:40]
    for b in bl:
        if b["kind"] in ("prose", "list", "heading"):
            body = rw._body(b)[1]
            for n in rw.house_tells(body, b["kind"]):
                hints.append(f'- house tell in "{" ".join(body.split())[:60]}": {n}')
            for t in tells.alexey_hits(body, scope):
                hints.append(f'- marked by Alexey in "{" ".join(body.split())[:60]}": {t["name"]} ({t["id"]})')
    return hit_ids, hints[:70]


def whole_call(original: str, hit_ids: list[str], hints: list[str], doc_kind: str, model: str | None,
               retry: list[str] | None = None, last: str | None = None) -> tuple[str, list, float]:
    scope = "articles" if doc_kind == "article" else "posts"
    own = tells.alexey_tells(scope)
    tl = [t for t in tells.prompt_tells(hit_ids, scope, n_general=25) if t["id"] not in {x["id"] for x in own}]
    system = (WHOLE.format(kind=doc_kind, structure=STRUCTURE["article" if doc_kind == "article" else "post"])
              + ("\n\nTells Alexey marked himself when he reviewed earlier rewrites. A rewrite that still has one failed. "
                 "Reword them so the pattern is gone, and keep the information they carry:\n"
                 + "\n".join(tells.brief(t) for t in own) if own else "")
              + "\n\nAI-writing tells to look for (from our catalog):\n" + "\n".join(tells.brief(t) for t in tl))
    user = ["TEXT to rewrite:", "<<<", original, ">>>", ""]
    if hints:
        user.append("What our highlighter and rules found in it (hints; fix every AI tell, not only these):")
        user += hints
    if retry:
        user += ["", "Your previous rewrite was rejected:", "<<<", last or "", ">>>",
                 "Reasons: " + "; ".join(retry) + ". Rewrite again from the original and avoid these."]
    r = fx.run_claude_json(system, "\n".join(user), model, timeout=900)
    return tidy(str(r["data"].get("text") or "")), r["data"].get("dropped", []), r.get("cost") or 0.0


def _edit_call(system: str, original: str, rewrite: str, title: str, lines: list[str], model: str | None) -> tuple[str, float]:
    user = (f"ORIGINAL:\n<<<\n{original.strip()}\n>>>\n\nREWRITE:\n<<<\n{rewrite.strip()}\n>>>\n\n{title}\n" + "\n".join(lines))
    r = fx.run_claude_json(system, user, model, timeout=900)
    return tidy(str(r["data"].get("text") or "")), r.get("cost") or 0.0


def wrepair(original: str, rewrite: str, j: dict, model: str | None = None) -> tuple[str, float]:
    probs = [f'- {u.get("status")}: {u.get("unit")} ({u.get("note", "")})' for u in j["bad"]]
    probs += [f'- added: "{a.get("text")}" ({a.get("why", "")})' for a in j["added"]]
    return _edit_call(WREPAIR, original, rewrite, "Problems:", probs, model)


def _passes(text: str, model: str | None) -> tuple[str, float, list]:
    """House style + grammar on the whole text. List markers are masked so "- " is not read as a dash."""
    masked = re.sub(r"(?m)^(\s*)- ", r"\1• ", text)
    hs = fx.house_style_pass(masked, model)
    gp = fx.grammar_pass(hs["text"], model, masked)
    out = re.sub(r"(?m)^(\s*)• ", r"\1- ", gp["text"].strip())
    return tidy(out), hs["cost"] + gp["cost"], [f for f in hs["fixes"] + gp["fixes"] if f.get("applied")]


def _nprob(j: dict) -> int:
    return len(j["bad"]) + len(j["added"])


# ---------------------------------------------------------------- the pipeline

def _whole(text: str, bl: list[dict], r: dict, doc_kind: str, model: str | None, workers: int, log) -> dict:
    """The whole-text rewrite. Returns {ok, text (with placeholders restored), steps, cost, info, reason, ...}."""
    scope = "articles" if doc_kind == "article" else "posts"
    raw, clean, fixed = mask(bl)
    rec = {"ok": False, "steps": [], "cost": 0.0, "repairs": 0, "style_repairs": 0, "read": []}

    def cost(c):
        rec["cost"] += c

    def step(name, **kw):
        rec["steps"].append({"step": name, **kw})

    hit_ids, hints = _hints(r, bl, scope)
    new, dropped, c = whole_call(raw, hit_ids, hints, doc_kind, model)
    cost(c)
    g = wgates(clean, new, fixed)
    step("rewrite", text=new, gates=g, dropped=dropped)
    if g:
        log(f"  whole-text rewrite rejected by the gates ({'; '.join(g)[:200]}); one retry")
        new, dropped, c = whole_call(raw, hit_ids, hints, doc_kind, model, retry=g, last=new)
        cost(c)
        g = wgates(clean, new, fixed)
        step("retry", text=new, gates=g, dropped=dropped)
        if g:
            return {**rec, "reason": "gates: " + "; ".join(g)}
    rec["dropped"] = dropped
    try:
        p, c, fixes = _passes(new, model)
        cost(c)
        if p != new and not wgates(clean, p, fixed):
            step("house style + grammar", text=p, fixes=len(fixes))
            new = p
    except RuntimeError as ex:
        step("house style + grammar", error=str(ex))
    j, c = wjudge(clean, new, model, workers)
    cost(c)
    step("judge", n=j["n"], kept=j["kept"], bad=j["bad"], added=j["added"])
    log(f"  information diff: {j['kept']}/{j['n']} units kept, {len(j['added'])} added")
    while not j["ok"] and rec["repairs"] < MAX_REPAIRS:
        rec["repairs"] += 1
        cand, c = wrepair(clean, new, j, model)
        cost(c)
        g = wgates(clean, cand, fixed)
        if g:
            step("repair", text=cand, gates=g, adopted=False)
            continue
        j2, c = wjudge(clean, cand, model, workers)
        cost(c)
        adopted = _nprob(j2) <= _nprob(j)
        step("repair", text=cand, n=j2["n"], kept=j2["kept"], bad=j2["bad"], added=j2["added"], adopted=adopted)
        log(f"  repair {rec['repairs']}: {j2['kept']}/{j2['n']} units kept, {len(j2['added'])} added"
            + ("" if adopted else " (worse, not adopted)"))
        if adopted:
            new, j = cand, j2
    rec["info"] = j
    if not j["ok"]:
        return {**rec, "text_tried": new, "reason": f"information diff not clean after {rec['repairs']} repairs: "
                f"{len(j['bad'])} lost or changed, {len(j['added'])} added"}

    def checked(cand: str) -> tuple[dict | None, str]:
        """(the judge result, "") when cand passes the gates and the information diff, else (None, why)."""
        if not cand.strip() or cand == new:
            return None, "no change"
        g = wgates(clean, cand, fixed)
        if g:
            return None, "gates: " + "; ".join(g)
        jj, c = wjudge(clean, cand, model, workers)
        cost(c)
        if jj["ok"]:
            return jj, ""
        why = [f'{u.get("status")}: {u.get("unit")}' for u in jj["bad"]] + [f'added: "{a.get("text")}"' for a in jj["added"]]
        return None, "information: " + "; ".join(why)

    before = None
    if not r.get("stylint_error"):
        try:
            before = tag_counts(r["stylint"])
            found = stylint_new(before, unmask(new, fixed))
            rec["stylint"] = {"ran": True, "new": sorted({f["tag"] for f in found})}
            while found and rec["style_repairs"] < STYLE_REPAIRS:
                rec["style_repairs"] += 1
                log(f"  stylint: more findings than the original for {', '.join(sorted({f['tag'] for f in found}))}; repair {rec['style_repairs']}")
                lines = [f'- [{f["tag"]}] {f["message"]} In: "{f["text"][:200]}"' for f in found]
                cand, c = _edit_call(WSTYLE, clean, new, "Linter findings in the REWRITE:", lines, model)
                cost(c)
                jj, why = checked(cand)
                if jj is None:
                    step("style repair", text=cand, adopted=False, why=why)
                    continue
                found2 = stylint_new(before, unmask(cand, fixed))
                adopted = len(found2) < len(found)
                step("style repair", text=cand, adopted=adopted, left=sorted({f["tag"] for f in found2}))
                if adopted:
                    new, j, found = cand, jj, found2
            rec["stylint"]["left"] = sorted({f["tag"] for f in found})
            if found:
                return {**rec, "info": j, "text_tried": new, "reason": "stylint: more findings than the original for "
                        + ", ".join(rec["stylint"]["left"])}
        except remote.RemoteError as ex:
            rec["stylint"] = {"ran": False, "error": str(ex)}
            before = None
    for k in range(READ_ROUNDS):
        try:
            own = tells.alexey_tells(scope)
            system = WREAD + ("\n\nTells Alexey marked himself in earlier reviews. Always list a place that still has one:\n"
                              + "\n".join(tells.brief(t) for t in own) if own else "")
            rr = fx.run_claude_json(system, f"ORIGINAL:\n<<<\n{raw}\n>>>\n\nREWRITE:\n<<<\n{new}\n>>>", model, timeout=600)
            cost(rr.get("cost") or 0.0)
            probs = [{q: str(x.get(q) or "") for q in ("quote", "problem", "fix")} for x in rr["data"].get("problems", [])
                     if isinstance(x, dict)]
            if not probs:
                rec["read"].append({"flagged": 0, "adopted": False})
                break
            log(f"  read-through: {len(probs)} places flagged; repairing")
            lines = [f'- "{x["quote"]}": {x["problem"]}. Fix: {x["fix"]}' for x in probs]
            cand, c = _edit_call(WREAD_REPAIR, clean, new, "The editor's notes on the REWRITE:", lines, model)
            cost(c)
            ok, why, jj = False, "", None
            for k2 in range(READ_FIXES + 1):  # the repaired text is checked; what a check finds gets a targeted fix
                g = wgates(clean, cand, fixed) if cand.strip() and cand != new else ["no change"]
                if g:
                    why = "gates: " + "; ".join(g)
                    step("read-through", problems=probs, text=cand, adopted=False, why=why)
                    break
                jj, c = wjudge(clean, cand, model, workers)
                cost(c)
                if not jj["ok"]:
                    why = "information: " + "; ".join([f'{u.get("status")}: {u.get("unit")}' for u in jj["bad"]]
                                                      + [f'added: "{a.get("text")}"' for a in jj["added"]])
                    step("read-through", problems=probs, text=cand, adopted=False, why=why)
                    if k2 == READ_FIXES:
                        break
                    cand, c = wrepair(clean, cand, jj, model)
                    cost(c)
                    continue
                found = stylint_new(before, unmask(cand, fixed)) if before is not None else []
                if found:
                    why = "linter: " + ", ".join(sorted({f["tag"] for f in found}))
                    step("read-through", problems=probs, text=cand, adopted=False, why=why)
                    if k2 == READ_FIXES:
                        break
                    fl = [f'- [{f["tag"]}] {f["message"]} In: "{f["text"][:200]}"' for f in found]
                    cand, c = _edit_call(WSTYLE, clean, cand, "Linter findings in the REWRITE:", fl, model)
                    cost(c)
                    continue
                ok, why = True, ""
                step("read-through", problems=probs, text=cand, adopted=True)
                break
            rec["read"].append({"flagged": len(probs), "adopted": ok})
            if not ok:
                break
            new, j = cand, jj
        except (RuntimeError, remote.RemoteError) as ex:
            rec["read"].append({"error": str(ex)})
            break
    rec["info"] = j
    return {**rec, "ok": True, "text": unmask(new, fixed), "clean": unmask(clean, fixed)}


def rewrite(text: str, model: str | None = None, doc_kind: str | None = None, workers: int = 3, log=print,
            report: dict | None = None, score: bool = True) -> dict:
    """The whole-text rewrite of text (normalized). Returns the same keys as rewrite.rewrite, with `whole` for the
    whole-text record. When the whole-text rewrite fails, the result is the v3 (block by block) rewrite with
    whole["status"] == "fallback"."""
    bl = rw.blocks(text)
    if doc_kind is None:
        doc_kind = "article" if len(text.split()) > 400 or any(b["kind"] == "heading" for b in bl) else "social media post"
    log(f"highlighting ({len(text.split())} words)...")
    r = report or chk.analyze(text)
    scope = "articles" if doc_kind == "article" else "posts"
    editable = [b for b in bl if b["kind"] in ("prose", "list", "heading")]
    has_tells = bool(r["flagged"]) or any(rw.house_tells(rw._body(b)[1], b["kind"]) or tells.alexey_hits(rw._body(b)[1], scope)
                                          for b in editable)
    rep = {k: v for k, v in r.items() if k != "local"}
    base = {"version": "v4", "doc_kind": doc_kind, "report": rep, "typos": []}
    if not has_tells or not editable:
        return {**base, "text": text, "paragraphs": [], "cost": 0.0, "words_changed": 0.0,
                "whole": {"status": "unchanged", "reason": "no tells found", "cost": 0.0}}
    w = None
    if len(text.split()) > WHOLE_MAX_WORDS:
        reason = f"{len(text.split())} words: over the whole-text limit of {WHOLE_MAX_WORDS}"
    else:
        log("rewriting the whole text (v4)...")
        try:
            w = _whole(text, bl, r, doc_kind, model, workers, log)
            reason = w.get("reason", "")
        except RuntimeError as ex:
            w, reason = {"ok": False, "steps": [], "cost": 0.0}, f"Claude call failed: {ex}"
    if w and w["ok"]:
        out = w["text"]
        whole = {"status": "rewritten", "cost": round(w["cost"], 3), "repairs": w["repairs"],
                 "style_repairs": w["style_repairs"], "read": w["read"], "stylint": w.get("stylint"),
                 "dropped": w.get("dropped", []), "steps": w["steps"],
                 "info": {k: w["info"][k] for k in ("n", "kept", "bad", "added", "ok")},
                 "blocks_before": sum(b["kind"] != "empty" for b in bl),
                 "blocks_after": sum(bool(p.strip()) for p in out.split("\n\n"))}
        if score:
            sc = fx.score2([text, out])
            whole.update({"score_before": round(sc[0][0], 4), "score_before_nc": round(sc[0][1], 4),
                          "score_after": round(sc[1][0], 4), "score_after_nc": round(sc[1][1], 4),
                          "credited": rw.credited(sc[0][0], sc[1][0], sc[0][1], sc[1][1])})
        return {**base, "text": out, "paragraphs": [], "whole": whole, "cost": round(w["cost"], 3),
                "words_changed": round(fx.words_changed(text, out), 1)}
    log(f"whole-text rewrite not used ({reason}); rewriting block by block (v3)...")
    res = rw.rewrite(text, model, doc_kind, workers, log, report=r, score=score, version="v3")
    wc = round((w or {}).get("cost", 0.0), 3)
    return {**res, "version": "v4", "cost": round(res["cost"] + wc, 3),
            "whole": {"status": "fallback", "reason": reason, "cost": wc, "repairs": (w or {}).get("repairs", 0),
                      "steps": (w or {}).get("steps", []),
                      **({"info": {k: w["info"][k] for k in ("n", "kept", "bad", "added", "ok")}} if w and w.get("info") else {})}}


def summary(res: dict) -> str:
    w = res["whole"]
    L = []
    if w["status"] == "rewritten":
        i = w["info"]
        L.append(f"whole text rewritten (v4): {w['blocks_before']} blocks -> {w['blocks_after']}; info: {i['kept']}/{i['n']} units "
                 f"kept, {len(i['added'])} added; {w['repairs']} information repairs, {w['style_repairs']} style repairs")
        if w.get("dropped"):
            L.append("dropped or merged away: " + "; ".join(str(d) for d in w["dropped"][:12]))
        st = w.get("stylint") or {}
        if st.get("ran"):
            L.append("stylint on the whole text: no tag has more findings than the original"
                     + (f" (after repairing {', '.join(st['new'])})" if st.get("new") else ""))
        elif st.get("error"):
            L.append(f"stylint gate not run: {st['error']}")
        for rd in w.get("read", []):
            if "error" in rd:
                L.append(f"read-through failed: {rd['error']}")
            else:
                L.append(f"read-through: {rd['flagged']} places flagged, repair {'adopted' if rd['adopted'] else 'not adopted'}")
        if "score_before" in w:
            L.append(f"score {w['score_before']:.2f} -> {w['score_after']:.2f} (no commas {w['score_before_nc']:.2f} -> "
                     f"{w['score_after_nc']:.2f}, credited gain {w['credited']:.2f})")
        L.append(f"words changed {res['words_changed']}%; Claude ${res['cost']:.2f}. The score is a signal, not the goal.")
        return "\n".join(L) + "\n"
    if w["status"] == "unchanged":
        return f"unchanged (v4): {w['reason']}\n"
    return (f"whole-text rewrite (v4) not used: {w['reason']} (${w['cost']:.2f}). Block-by-block rewrite (v3) instead:\n\n"
            + rw.summary({**{k: v for k, v in res.items() if k != "whole"}, "version": "v3"}))
