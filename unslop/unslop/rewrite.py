"""unslop rewrite: a paragraph of AI slop in, the same paragraph in normal prose out, with all its information.

Alexey, 2026-12-12: "I want a model that turns a paragraph of AI slop into normal text without losing information
there." The text keeps its paragraphs (split on blank lines, 1:1 in the output; a paragraph that is pure staging,
like "Let me explain.", may become empty and is dropped). Code blocks, tables, quotes, hashtag lines and
image/link-only lines stay as they are.

v2 (2026-12-12, after the blind judge lost 1-19 to Claude + humanizer on naturalness): every paragraph with any AI tell
is rewritten, not only the detector-flagged ones. A tell is a detector or rule flag from `unslop check`, or one of the
house tells below (emoji, bold/italic, dashes, "Here's", rhetorical Q&A, hype words, triads, generic closers, "it
turns out", "the truth is", staging lead-ins, repeated sentence openings). Paragraphs with no tell stay as they are.
Lists are rewritten as lists (plain "-" or numbered markers, same items), headings as headings.

Each selected block goes through:

1. rewrite: Claude rewrites the whole block for natural prose (varied rhythm, plain words, no filler, choppy fragments
   merged), keeping its role and every fact, qualifier, opinion and punchline, with the neighbouring paragraphs as
   read-only context and the detector/rule flags as hints;
2. deterministic gates: links, numbers, names kept and none invented, no markdown, dashes, semicolons or paragraph
   breaks added, list items kept, length within 0.5-1.4x (one retry with the reasons);
3. house style (contractions, dashes, semicolons) and the grammar pass with the light comma style;
4. information gate: a strict Claude judge lists every information unit of the original and checks each one in the
   rewrite, and lists what the rewrite adds. Any loss, change or addition gets a minimal repair (up to 2) and a
   recheck; if it still fails, the original stays, with only its bold/italic markers and emoji removed (no words
   change, so no information can be lost).

v3 (2026-12-12, after the v2 blind judge: humanizer 11, v2 7, tie 2; natural humanizer 13, tie 7, v2 0, "stays stiff
and close to the original", keeps clichés like "Isolation is everything", "it just works"): bold rewrite + information
repair. Same paragraph selection as v2. Each selected block goes through:

1. bold rewrite: Claude writes the block fresh for natural prose (restructure, merge or split sentences within the
   block, cut clichés, slogans and filler, plain words, varied rhythm, Alexey's voice), told not to copy the original's
   phrasing, but to keep every unit of information;
2. the v2 deterministic gates (one retry) and the house style + grammar passes;
3. information diff: the strict judge lists every fact, number, name, link, date, meaningful qualifier or intensifier
   ("critically", "quietly", "real", "first-hand"), opinion and punchline of the original as kept/lost/changed, and
   lists what the rewrite adds;
4. repair: a minimal edit that weaves each lost unit back in the rewrite's own style (not by pasting the original
   sentence) and removes additions, then the diff again; up to 2 rounds;
5. if still lossy: the v2 conservative rewrite of that block (same gates, judge and repairs), then the original with
   formatting stripped.
A heading whose text other parts of the document refer to (by name or #anchor) is not renamed.

The detector score of each paragraph (as written and with commas stripped) is reported, never optimized.
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor

import fixable
from common import same_fact_present

from . import check as chk
from . import commas, tells
from . import fix as fx

FENCE_RE = re.compile(r"^\s*(```|~~~)")
LIST_RE = re.compile(r"^\s*(?:[-*+•]\s+|\d+[.)]\s+)")
HEADING_RE = re.compile(r"^\s*#{1,6}\s")
TABLE_RE = re.compile(r"^\s*\|")
QUOTE_RE = re.compile(r"^\s*>")
HASHTAGS_RE = re.compile(r"^\s*(?:#\w+[ \t]*)+$")
ONLY_LINK_RE = re.compile(r"^\s*(?:!?\[[^\]]*\]\([^)]*\)|\[[^\]]*\]|https?://\S+)\s*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\([^)]+\)")

# decorative emoji (pictographs, dingbats, symbols, keycap digits); arrows are a tell but carry meaning, never stripped
EMOJI = "[\U0001F000-\U0001FAFF☀-➿⬀-⯿⌀-⏿✀-➿]"
KEYCAP = r"[0-9#*]️?⃣"
EMOJI_RE = re.compile(f"(?:{KEYCAP}|{EMOJI})[️‍]?(?:{EMOJI}[️]?)*")
EMOJI_BULLET_RE = re.compile(rf"^\s*(?:{KEYCAP}|{EMOJI})")
ITEM_RE = re.compile(rf"^\s*(?:[-*+•]\s+|\d+[.)]\s+|(?:{KEYCAP}|{EMOJI})️?\s*)")

# house tells: AI patterns the detector and catalog miss (from the v1 blind judge's reasons). name -> regex
HOUSE_TELLS = {
    "emoji": EMOJI_RE,
    "bold": re.compile(r"\*\*[^*\n]+\*\*|(?<!\w)__[^_\n]+__(?!\w)"),
    "italic": re.compile(r"(?<![\w*])\*(?![\s*])[^*\n]+(?<![\s*])\*(?![\w*])|(?<![\w_/])_(?![\s_])[^_\n]+(?<![\s_])_(?![\w_])"),
    "arrow": re.compile(r"[→⇒➡]|->"),
    "here's": re.compile(r"\bhere(?:'|’)?s\b|\bhere (?:is|are)\b", re.I),
    "staging": re.compile(r"\blet me (?:explain|show|tell|walk|break|be honest)\b|\b(?:the|my) (?:bigger |real |key |main )?"
                          r"(?:lesson|takeaway|result|catch|kicker|answer|twist|problem|secret)\s*[?:]"
                          r"|\bthe bottom line\b|\bin short\b|\bhere's (?:the thing|why|how|what)", re.I),
    "truth": re.compile(r"\bthe (?:truth|reality|real (?:\w+ )?(?:question|bottleneck|problem|issue|lesson|value|work))\b"
                        r"|\bit turns out\b|\bturns out\b|\bthe interesting (?:thing|part)\b|\bthe funny thing\b", re.I),
    "hype": re.compile(r"\b(?:game[- ]?changer|game[- ]?changing|superpowers?|supercharge\w*|unlock(?:s|ed|ing)?|"
                       r"revolutioni[sz]\w+|seamless(?:ly)?|leverag(?:e|es|ed|ing)|robust|powerful|cutting[- ]edge|"
                       r"transformative|incredible|amazing|thrilled|excited to|delve|dive (?:in|into|deep)|deep dive|"
                       r"journey|landscape|elevate|empower\w*|effortless(?:ly)?|next[- ]level|changed everything|"
                       r"must[- ]have|no fluff|this is your sign|massive|huge|crucial|essential|vital|"
                       r"key (?:insight|takeaway)s?|in today's|ever[- ]evolving|fast[- ]paced)\b", re.I),
    "closer": re.compile(r"\b(?:happy (?:coding|learning|building|shipping|hacking)|what do you think\??|drop a comment|"
                         r"let me know (?:in the comments|what you think)|thoughts\?|stay tuned|see you there|"
                         r"don't miss|share this post|tag (?:someone|a friend|them)|maybe next year|could be you|"
                         r"will be yours)\b", re.I),
    "not-x-but-y": re.compile(r"\bnot (?:just |only |about )?[\w' -]{1,40}[,.;:]? (?:but|it's|it is|just)\b"
                              r"|\b(?:isn't|is not|aren't|wasn't)\b[^.?!\n]{0,60}[.?!]\s+(?:It's|It is|They're|It was)\b"),
    "triad": re.compile(r"\b[\w'-]+(?: [\w'-]+){0,3}, [\w'-]+(?: [\w'-]+){0,3},? (?:and|or) [\w'-]+"),
    "dash": re.compile(r"\s[-–—]\s|[—–]|--"),
}
QA_RE = re.compile(r"\?[\"'”)*]*\s+\S")  # a question followed by more text in the same paragraph (Q, then A)
SHORT_Q_RE = re.compile(r"^\W*[\w' ,-]{1,40}\?\W*(?:\S.{0,40})?$")  # "Who is it for?", "**Cost?** Zero."
# lists and headings: only the format and register tells (their questions and enumerations are usually real)
LIST_TELLS = {"emoji", "bold", "italic", "arrow", "here's", "staging", "truth", "hype", "closer", "dash"}

MIN_WORDS = 0  # v2: any length; a paragraph is rewritten when it has a tell


def house_tells(text: str, kind: str = "prose") -> list[str]:
    """Names of the house tells in a block (prose, list or heading)."""
    body = "\n".join(re.sub(r"^\s*(?:[-*+•]\s+|\d+[.)]\s+|#{1,6}\s+)", "", l) for l in text.split("\n"))
    body = re.sub(r"(?<=\d)\s?[–-]\s?(?=\d)", "", body)  # number ranges are not dashes
    body = re.sub(r"`[^`]*`|https?://\S+|\[[^\]]*\]\([^)]*\)", "x", body)
    names = [n for n, rx in HOUSE_TELLS.items() if rx.search(body)]
    if kind == "prose":
        if QA_RE.search(body) or SHORT_Q_RE.match(strip_format(body).strip()):
            names.append("rhetorical-qa")
        starts = [" ".join(s.split()[:2]).lower() for s in re.split(r"(?<=[.!?])\s+", strip_format(body)) if len(s.split()) > 3]
        if any(starts.count(s) >= 2 for s in set(starts)):
            names.append("repeated-opening")
    else:
        names = [n for n in names if n in LIST_TELLS]
    return names


def strip_format(text: str, bullets: bool = False) -> str:
    """Remove bold/italic markers and decorative emoji outside code and URLs. bullets: an emoji at the start of a line
    becomes "- " (an emoji list becomes a plain list). Changes no words."""
    out, pos = [], 0
    for a, b in fx._prose_spans(text):
        out.append(text[pos:a])
        seg = text[a:b]
        if bullets:
            seg = re.sub(rf"(?m)^(\s*)(?:{KEYCAP}|{EMOJI})[️‍]?(?:{EMOJI}[️]?)*\s*", r"\1- ", seg)
        seg = re.sub(r"\*\*([^*\n]+?)\*\*", r"\1", seg)
        seg = re.sub(r"(?<!\w)__([^_\n]+?)__(?!\w)", r"\1", seg)
        seg = re.sub(r"(?<![\w*])\*(?![\s*])([^*\n]+?)(?<![\s*])\*(?![\w*])", r"\1", seg)
        seg = re.sub(r"(?<![\w_/])_(?![\s_])([^_\n]+?)(?<![\s_])_(?![\w_])", r"\1", seg)
        seg = EMOJI_RE.sub("", seg)
        out.append(seg)
        pos = b
    out.append(text[pos:])
    lines = [re.sub(r"[ \t]{2,}", " ", l).rstrip() for l in "".join(out).split("\n")]
    lines = [re.sub(r"^(\s*)\s(?=\S)", r"\1", l) if not LIST_RE.match(l) else l for l in lines]
    lines = [l.strip() if not l.strip().startswith(("-", "*", "+")) else l for l in lines]
    lines = [re.sub(r"\s+([.,!?:])", r"\1", l) for l in lines]
    return "\n".join(l for l in lines if l.strip() not in ("", "-")) if text.strip() else text


def _items(text: str) -> int:
    return sum(bool(ITEM_RE.match(l)) for l in text.split("\n") if l.strip())


ROLE = {
    "prose": "The paragraph keeps its place and role in the {kind}: an intro stays an intro, a closing line stays a closing "
             "line, a paragraph that leads into a list still leads into it, a lead line like \"My setup:\" stays a short lead "
             "line. Do not turn it into a list, a headline or a summary. One paragraph in, one paragraph out (no blank lines). "
             "If the original has line breaks inside (a short multi-line block), you may keep them.",
    "list": "This block is a list in the {kind} (it may start with a plain lead line). Keep it a list: the same items in the "
            "same order, one line per item, each item starting with \"- \" (or \"1. \", \"2. \" if the original is "
            "numbered), never an emoji or bold label. The lead line, if any, stays a plain line before the items. Rewrite "
            "the wording of the lead line and of each item by the rules below; short items without a verb are fine in a list.",
    "heading": "This block is a heading of the {kind}. Return only the heading text, without the # marks: short and plain, "
               "naming the same thing. No clever titles, no \"X: Y\" slogans, no \"Here's\".",
}

RULES = """You edit one block of a {kind} by Alexey Grigorev (software engineer, runs DataTalks.Club, writes for practitioners). It was drafted with AI and reads like it. Rewrite it so it reads like a person wrote it: plain, direct and natural, the way Alexey would tell it to a colleague. Every piece of information stays.

{role}

Keep (a strict judge checks every unit of information, both ways):
- Every fact, claim, event, number, date, price, name, product, link, technical term, example, list item, reason, result, plan, condition and request to the reader, and who does what.
- Every qualifier at the same strength: roughly, most, some, only, still, may, usually, I think, a few, for years, gradually, exactly, finally, all. No claim gets more general, more specific, stronger or weaker.
- The author's opinions, judgments and punchlines, in substance. If the block says "being pragmatic beats being dogmatic" or "context switching is the real bottleneck", the rewrite still makes that point, in plain words if the original is a slogan. Evaluative words that carry meaning stay ("critically lacking", "not bad, just slow", "biggest", "real practitioners").
- Add nothing: no new detail, reason, example, opinion, emphasis, summary or transition the original doesn't have.
- Links, inline code, @handles, hashtags and placeholders like [link] exactly as they are.

Remove or change:
- Formatting: no bold, no italics, no emoji (decorative, as bullets or as numbers like 1️⃣), no arrows as punctuation. A bold label ("**What I've learned:**") becomes a plain lead line ("A few things I've learned:").
- Staging that carries no information: "Let me explain.", "Here's the thing:", "Here's what I learned", "Here's my setup", "The truth is", "The truth here is", "It turns out", "The result?", "The interesting thing is", teasers of what comes next, a bold one-line summary in front of the explanation. Say the point directly. If the whole block is staging with no information (for example only "Let me explain."), answer with an empty paragraph "".
- Rhetorical question plus answer ("Cost? Zero.", "Who is it for?", "The catch? It's slow."): state it plainly ("It costs nothing.", "The course is for..."). A real question to the reader (asking for comments, or whether a video would be useful) stays a question or becomes a plain request.
- Hype and marketing register (game-changer, superpower, unlock, seamless, powerful, amazing, journey, changed everything, no fluff, this is your sign), slogans, tidy contrasts ("not X, but Y", "X isn't A. It's B."), lists of three added for rhythm, generic closers and morals. Keep the underlying claim, drop the packaging.
- Repetition: the same opening again and again ("You need... You also need... You need"), the same point said twice in one block (say it once, with all its details).
- Dashes as punctuation (em dash, en dash, " - ", "--") and semicolons: use a period, a comma, "and", "because", "so" or parentheses. A number range like "4–6" becomes "4 to 6".
- Typos, grammar errors and doubled words: fix them.

How it should read:
- Natural rhythm: vary sentence length, a longer sentence with a clause next to a short one. Merge choppy fragments ("Not bad, just slow.", "I was... waiting.") into full sentences. Full sentences with articles and pronouns, no telegraph style, no slogans.
- Plain, common words and concrete verbs. Say who does what. First person where the original has it, contractions (I'm, don't, it's).
- Explain like a colleague at the next desk: because, since, so, but. No filler or slang: just, actually, really, pretty, super, basically, simply, honestly, truly, kick off, dive in, wrap up, folks, stuff, gonna.
- Shorter is good when the length came from staging, hype and repetition. It is never good when it comes from dropping information.
- A sentence that is already plain and natural stays as it is. Don't swap good words for synonyms, and don't add polish.

Same language, same person (I, we, you), same tense. No markdown, no headings.

""" + commas.COMMA_STYLE + """

Answer with JSON only, no code fence: {{"tells": ["<what read as AI, a few words each>"], "paragraph": "<the rewritten block>"}}"""

# v3: the same keep/remove rules, but the block is written fresh instead of edited
_V2_READ = RULES[RULES.index("How it should read:"):RULES.index("Same language, same person")]
BOLD_READ = """How it should read (this is a rewrite, not an edit):
- Write the block fresh, the way Alexey would tell it to a colleague at the next desk. Do not copy the original's sentences or phrasing: restructure them, merge or split sentences, reorder within the block when it reads better. Reuse the original's words only for names, technical terms, numbers and short plain facts (a plain list item like "One window per agent task" can stay).
- Cut clichés, slogans and stock phrases and say the claim behind them in plain, specific words: "Isolation is everything" -> separate worktrees matter most; "With them, it just works" -> with them the agents don't get in each other's way; "This may sound familiar." -> drop it or state the situation; "X is a superpower", "changed everything", "the real bottleneck", "game-changer", "the catch", "the bigger lesson", "beats". The point stays, the packaging goes.
- Drop sentences that only restate the previous one, announce what comes next or wrap up with a moral, but move any information they carry into another sentence.
- Natural rhythm: vary sentence length, a longer sentence with a clause next to a short one. No choppy fragments, no telegraph style, no tidy parallel structures. Full sentences with articles and pronouns.
- Plain, common words and concrete verbs. Say who does what. First person where the original has it, contractions (I'm, don't, it's, we're).
- Explain with because, since, so, but. No filler or slang: just, actually, really, pretty, super, basically, simply, honestly, truly, kick off, dive in, wrap up, folks, stuff, gonna.
- No dashes, no semicolons, no bold, italics or emoji.
- Shorter is good when the length came from staging, hype and repetition. It is never good when it comes from dropping information: every fact, number, qualifier, opinion and punchline must still be there.

"""
BOLD_RULES = RULES.replace(_V2_READ, BOLD_READ)
assert BOLD_RULES != RULES

JUDGE = """You check whether a REWRITE of a paragraph keeps exactly the information of the ORIGINAL. Be strict and complete.

Step 1. Split the ORIGINAL into atomic information units: each fact, claim, event, number, date, price, name, product, link, technical term, example, list item, reason or cause, result, opinion or judgment, plan, condition, contrast, request to the reader, and each qualifier or hedge that limits a claim ("roughly", "most", "may", "still", "only", "for years", "I think"). Each qualifier or intensifier that carries meaning is its own unit ("critically", "quietly", "real", "first-hand", "huge", "almost", "never", "fully", "completely"). Each opinion and punchline is a unit for the point it makes ("Isolation is everything" = separate worktrees matter most; "Being pragmatic beats being dogmatic" = the reason for a choice). A compound sentence gives several units.
Step 2. For each unit say if the REWRITE states it with the same meaning: "kept"; "lost" (missing); "changed" (different meaning, actor, number, a weaker or stronger claim, a lost or added hedge, more general or more specific).
Step 3. List everything the REWRITE says that the ORIGINAL does not: an added detail, reason, consequence, example, opinion, hedge or summary. Rewording, reordering, splitting or merging sentences, contractions and dropping staging are fine.
Information is what a reader learns, not how it is said. Tone, irony, drama, emphasis, formatting (bold, emoji, bullets) and rhetorical form are not information. Staging that only announces or frames ("Let me explain.", "Here's how.", "Here's what I learned:", "Here's my setup:", "It turns out", "The interesting thing is", "The bigger lesson?", "Of course,") is not information, and neither are list enumeration ("first", "a few") or filler adverbs used for emphasis only ("simply", "really", "honestly", "actually", "just" when it doesn't mean "recently" or "only"). Hype is not information either: for "X changed everything", "X is a superpower", "X is a game-changer", "X is everything" the unit is the plain point (X made a big difference, X is very useful, X matters most), and a plain statement of that point is kept; never require the hype's strength or wording back. A qualifier or intensifier that changes what is claimed is information ("critically lacking", "quietly", "real practitioners", "first-hand", "never", "most", "only"). An empty REWRITE is fine when the ORIGINAL is only staging. A rhetorical question counts only for the claim it implies ("Cost? Zero." implies "it costs nothing", and a plain statement of that keeps it). A fixed typo is not a change. Saying plainly what the ORIGINAL clearly implies is kept, not added. An opinion or punchline counts as kept when the rewrite makes the same point in plain words. Do flag real changes of meaning, however small.

Answer with JSON only, no code fence: {"units": [{"unit": "<short>", "status": "kept|lost|changed", "note": "<for lost or changed: what the rewrite says instead>"}], "added": [{"text": "<words from the rewrite>", "why": "<why it is new>"}]}"""

REPAIR = """You fix a REWRITE of a paragraph so it keeps exactly the information of the ORIGINAL. A judge found problems: units of the ORIGINAL that the rewrite lost or changed, and things the rewrite added. Edit the REWRITE minimally: put each lost or changed unit back with the ORIGINAL's meaning and strength, and remove each addition. Leave the rest of the REWRITE as it is. Weave each unit back naturally in the rewrite's own style and wording: a word, a clause or a short sentence where it fits. Never paste the ORIGINAL's sentence back, and never bring back its clichés, slogans, staging, hype, bold, emoji, dashes or semicolons; a slogan comes back as the plain point it makes. Never add markdown. Contractions and the light comma style stay. If the rewrite is a list, keep it a list with the same markers.
Answer with JSON only, no code fence: {"paragraph": "<the fixed rewrite>"}"""


# ---------------------------------------------------------------- blocks

def blocks(text: str) -> list[dict]:
    """text.split("\\n\\n") with a kind for each piece: prose, heading, code, list, table, quote, link, hashtags, empty.
    Pieces inside a fenced code block (which may contain blank lines) are code. An emoji-bullet block of two or more
    lines is a list."""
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
        elif any(LIST_RE.match(l) for l in lines) or sum(bool(EMOJI_BULLET_RE.match(l)) for l in lines) >= 2:
            kind = "list"
        elif any(TABLE_RE.match(l) for l in lines):
            kind = "table"
        elif all(QUOTE_RE.match(l) for l in lines):
            kind = "quote"
        elif all(ONLY_LINK_RE.match(l) for l in lines):
            kind = "link"
        elif all(HASHTAGS_RE.match(l) for l in lines):
            kind = "hashtags"
        else:
            kind = "prose"
        out.append({"i": len(out), "start": pos, "end": pos + len(piece), "text": piece, "kind": kind})
        pos += len(piece) + 2
    return out


# ---------------------------------------------------------------- deterministic gates

def _md_count(s: str) -> int:
    return len(re.findall(r"\*\*|__|(?<!\w)_(?=\w)|`|^\s*#{1,6}\s|^\s*>", s, re.M)) + len(MD_LINK_RE.findall(s))


def _unmark(s: str) -> str:
    return "\n".join(re.sub(r"^\s*(?:[-*+•]\s+|\d+[.)]\s+)", "", l) for l in s.split("\n"))


def gates(old: str, new: str, rest: str, kind: str = "prose") -> list[str]:
    """Reasons a rewrite is rejected before the judge. old: the original with formatting stripped (strip_format).
    rest: the text outside this paragraph (for invented names)."""
    out = []
    if not new.strip():
        return [] if kind == "prose" and len(old.split()) <= 12 else ["empty"]
    if "\n\n" in new.strip():
        out.append("split into several paragraphs")
    if kind == "heading" and "\n" in new.strip():
        out.append("heading on several lines")
    lost = [f for f in fx.facts(old) if not same_fact_present(f, new)]
    if lost:
        out.append("lost names/numbers/links: " + ", ".join(sorted(lost)[:6]))
    added = [f for f in fx.facts(new) if not same_fact_present(f, old) and not same_fact_present(f, rest)]
    if added:
        out.append("names/numbers not in the text: " + ", ".join(sorted(added)[:6]))
    num = lambda s: sorted(fixable.NUM_RE.findall(re.sub(r"(?m)^\s*\d+[.)]\s+", "", s)))
    if num(old) != num(new):
        out.append("numbers differ")
    if set(fx.URL_RE.findall(old)) != set(fx.URL_RE.findall(new)) or len(MD_LINK_RE.findall(new)) < len(MD_LINK_RE.findall(old)):
        out.append("links differ")
    if _md_count(new) > _md_count(old):
        out.append("markdown added")
    if kind == "list":
        if _items(new) != _items(old):
            out.append(f"list items {_items(old)} -> {_items(new)}")
    elif LIST_RE.search(new) and not LIST_RE.search(old):
        out.append("list markers added")
    if fx.DASH_RE.search(re.sub(r"(?<=\d)[–-](?=\d)", "", _unmark(new))):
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

TYPOS = """List the spelling mistakes (typos) in this text: misspelled words only, such as "webiste" or "finshes". Not style, not grammar, not commas, not names, product names, code, hashtags, URLs or British vs American spelling.
Answer with JSON only, no code fence: {"typos": [{"word": "<as written>", "fix": "<correct spelling>"}]}"""


def typos(text: str, model: str | None = None) -> tuple[list[dict], float]:
    """Misspelled words in the text (one Claude call), as [{word, fix}] found verbatim in the text."""
    r = fx.run_claude_json(TYPOS, text, model)
    out = []
    for t in r["data"].get("typos", []):
        w, f = str(t.get("word") or "").strip(), str(t.get("fix") or "").strip()
        if w and f and w != f and re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text) and " " not in w:
            out.append({"word": w, "fix": f})
    return out, r.get("cost") or 0.0


def fix_typos(s: str, ts: list[dict]) -> str:
    for t in ts:
        s = re.sub(rf"(?<!\w){re.escape(t['word'])}(?!\w)", lambda m, f=t["fix"]: f, s)
    return s


def _ctx(bl: list[dict], i: int) -> tuple[str, str]:
    prev = [b["text"] for b in bl[:i] if b["kind"] != "empty"][-2:]
    nxt = next((b["text"] for b in bl[i + 1:] if b["kind"] != "empty"), "")
    return "\n\n".join(prev), nxt


def _body(b: dict) -> tuple[str, str]:
    """(prefix, text to rewrite): a heading's # marks stay outside the rewrite."""
    if b["kind"] == "heading":
        m = re.match(r"^(\s*#{1,6}\s+)", b["text"])
        return m.group(1), b["text"][m.end():]
    return "", b["text"]


def rewrite_call(b: dict, prev: str, nxt: str, flags: list[dict], doc_kind: str, model: str | None,
                 retry: list[str] | None = None, last: str | None = None, mode: str = "bold") -> tuple[str, list, float]:
    hit_ids = [t["id"] for f in flags for t in f["tells"]]
    for f in flags:
        hit_ids += [t["id"] for s in f["stylint"] for t in tells.by_stylint_tag(s["tag"])]
    tl = tells.prompt_tells(hit_ids, "articles" if doc_kind == "article" else "posts", n_general=25)
    role = ROLE[b["kind"]].format(kind=doc_kind)
    system = ((BOLD_RULES if mode == "bold" else RULES).format(kind=doc_kind, role=role) + "\n\nAI-writing tells to look for (from our catalog):\n"
              + "\n".join(tells.brief(t) for t in tl))
    user = []
    if prev:
        user += ["Previous paragraphs (context only, do not rewrite):", "<<<", prev, ">>>", ""]
    if nxt:
        user += ["Next paragraph (context only, do not rewrite):", "<<<", nxt, ">>>", ""]
    user += [f"{'HEADING' if b['kind'] == 'heading' else 'LIST' if b['kind'] == 'list' else 'PARAGRAPH'} to rewrite:",
             "<<<", _body(b)[1], ">>>", ""]
    hints = [f'- "{f["text"]}": {f["why"]}' for f in flags]
    hints += [f"- house tell: {n}" for n in b.get("house", [])]
    hints += [f'- typo: "{t["word"]}" -> "{t["fix"]}"' for t in b.get("typos", [])]
    if hints:
        user.append("What our highlighter and rules found in it (hints; fix every AI tell, not only these):")
        user += hints
    if retry:
        user += ["", "Your previous rewrite was rejected:", "<<<", last or "", ">>>",
                 "Reasons: " + "; ".join(retry) + ". Rewrite again from the original and avoid these."]
    r = fx.run_claude_json(system, "\n".join(user), model)
    return str(r["data"].get("paragraph") or "").strip(), r["data"].get("tells", []), r.get("cost") or 0.0


def judge(original: str, rewrite: str, model: str | None = None) -> tuple[dict, float]:
    user = f"ORIGINAL:\n<<<\n{original.strip()}\n>>>\n\nREWRITE:\n<<<\n{rewrite.strip() or '(empty)'}\n>>>"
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


def _passes(text: str, model: str | None, kind: str = "prose") -> tuple[str, float, list]:
    """House style + grammar. List markers are masked so "- " is not read as a dash."""
    if not text.strip():
        return text, 0.0, []
    masked = re.sub(r"(?m)^(\s*)- ", r"\1• ", text) if kind == "list" else text
    hs = fx.house_style_pass(masked, model)
    gp = fx.grammar_pass(hs["text"], model, masked)
    out = gp["text"].strip()
    if kind == "list":
        out = re.sub(r"(?m)^(\s*)• ", r"\1- ", out)
        if _items(out) != _items(text):
            out = text  # the passes broke the list: keep the rewrite as it was
    return out, hs["cost"] + gp["cost"], [f for f in hs["fixes"] + gp["fixes"] if f.get("applied")]


def _attempt(b: dict, prev: str, nxt: str, flags: list[dict], doc_kind: str, model: str | None, clean: str, rest: str,
             rec: dict, mode: str) -> tuple[str | None, dict | None, str]:
    """One rewrite path (mode "bold" for v3, "conservative" for v2): rewrite, gates (one retry), house style + grammar,
    information diff, up to 2 repairs with a new diff each. Returns (text, judge, reason): text None when the gates
    failed; judge["ok"] False when information is still lost or added."""
    kind = b["kind"]
    tag = "" if mode == "bold" else "v2 "

    def cost(c):
        rec["cost"] += c

    new, tl, c = rewrite_call(b, prev, nxt, flags, doc_kind, model, mode=mode)
    cost(c)
    rec.setdefault("tells", tl)
    new = strip_format(new)
    why = gates(clean, new, rest, kind)
    rec["steps"].append({"step": f"{tag}rewrite", "text": new, "gates": why})
    if why:
        new2, tl, c = rewrite_call(b, prev, nxt, flags, doc_kind, model, retry=why, last=new, mode=mode)
        cost(c)
        new2 = strip_format(new2)
        why2 = gates(clean, new2, rest, kind)
        rec["steps"].append({"step": f"{tag}rewrite retry", "text": new2, "gates": why2})
        if why2:
            return None, None, f"{tag}gates: " + "; ".join(why2)
        new = new2
    new, c, pf = _passes(new, model, kind)
    cost(c)
    rec["steps"].append({"step": f"{tag}house style + grammar", "text": new, "fixes": pf})
    j, c = judge(clean, new, model)
    cost(c)
    rec["steps"].append({"step": f"{tag}judge", "info": j})
    for k in range(2):
        if j["ok"]:
            break
        fixed, c = repair(clean, new, j, model)
        cost(c)
        fixed = strip_format(fixed)
        why = gates(clean, fixed, rest, kind)
        rec["steps"].append({"step": f"{tag}repair {k + 1}", "text": fixed, "gates": why})
        if why:
            continue
        fixed, c, pf = _passes(fixed, model, kind)
        cost(c)
        j2, c = judge(clean, fixed, model)
        cost(c)
        rec["steps"].append({"step": f"{tag}judge {k + 2}", "info": j2})
        new, j = fixed, j2
    reason = "" if j["ok"] else (f"{tag}info: " + "; ".join([f'{u.get("status")} {u.get("unit")}' for u in j["bad"]]
                                                            + [f'added "{a.get("text")}"' for a in j["added"]]))
    return new, j, reason


def one_paragraph(b: dict, bl: list[dict], text: str, flags: list[dict], doc_kind: str, model: str | None,
                  log=None) -> dict:
    """Rewrite one block: bold rewrite + repair, else the v2 conservative rewrite, else the original with formatting
    stripped. Returns the paragraph record."""
    rest = text[:b["start"]] + text[b["end"]:]
    prev, nxt = _ctx(bl, b["i"])
    prefix, body = _body(b)
    clean = strip_format(body, bullets=b["kind"] == "list")  # the original without formatting: gates, judge, fallback
    fallback = prefix + clean
    rec = {"i": b["i"], "before": b["text"], "house": b.get("house", []),
           "flags": [{"text": f["text"], "why": f["why"], "source": f["source"], "gain": f["gain"]} for f in flags],
           "steps": [], "cost": 0.0}
    reasons = []
    try:
        for mode in ("bold", "conservative"):
            new, j, reason = _attempt(b, prev, nxt, flags, doc_kind, model, clean, rest, rec, mode)
            if new is not None and j and j["ok"]:
                rec["info"], rec["mode"] = j, mode
                after = prefix + new if new.strip() else ""
                if after.strip() == b["text"].strip():
                    return {**rec, "after": b["text"], "status": "unchanged", "reason": "same text"}
                return {**rec, "after": after, "status": "rewritten" if after else "dropped",
                        **({"reason": "bold failed: " + reasons[0]} if reasons else {})}
            if j:
                rec["info"] = j
            reasons.append(reason)
    except RuntimeError as ex:
        reasons.append(f"error: {ex}")
    finally:
        if log:
            log(f"  p{b['i'] + 1}: done")
    return {**rec, "after": fallback, "status": "fallback", "fallback_changed": fallback.strip() != b["text"].strip(),
            "reason": " | ".join(reasons)}


def _heading_referenced(body: str, rest: str) -> bool:
    """A heading that other text names (its title in quotes or prose, or a #anchor link) keeps its wording."""
    plain = " ".join(strip_format(body).split()).strip().lower()
    if not plain:
        return False
    slug = re.sub(r"\s+", "-", re.sub(r"[^\w\s-]", "", plain))
    low = " ".join(rest.split()).lower()
    quoted = any(f"{q}{plain}{e}" in low for q, e in (('"', '"'), ("“", "”"), ("'", "'"), ("«", "»")))
    return (len(plain.split()) >= 2 and plain in low) or quoted or f"#{slug}" in low


def rewrite(text: str, model: str | None = None, doc_kind: str | None = None, workers: int = 6, log=print,
            report: dict | None = None, score: bool = True) -> dict:
    """Rewrite every block of text (normalized) that has an AI tell. Returns {text, doc_kind, paragraphs, report, cost}."""
    bl = blocks(text)
    if doc_kind is None:
        doc_kind = "article" if len(text.split()) > 400 or any(b["kind"] == "heading" for b in bl) else "social media post"
    log(f"highlighting ({len(text.split())} words)...")
    r = report or chk.analyze(text)
    try:
        tys, tcost = typos(text, model)
    except RuntimeError:
        tys, tcost = [], 0.0
    todo = []
    for b in bl:
        fl = [f for f in r["flagged"] if b["start"] <= f["start"] < b["end"]]
        b["flags"] = fl
        if b["kind"] not in ("prose", "list", "heading"):
            continue
        if b["kind"] == "heading" and _heading_referenced(_body(b)[1], text[:b["start"]] + text[b["end"]:]):
            b["referenced"] = True
            continue
        b["house"] = house_tells(_body(b)[1], b["kind"])
        b["typos"] = [t for t in tys if re.search(rf"(?<!\w){re.escape(t['word'])}(?!\w)", b["text"])]
        strong = [f for f in fl if f["source"] != "style"]  # lists and headings: rule notes alone are not enough
        if b["house"] or (strong if b["kind"] != "prose" else fl):
            todo.append(b)
    log(f"{len(todo)} of {len(bl)} blocks have AI tells; rewriting with {workers} workers...")
    with ThreadPoolExecutor(workers) as ex:
        recs = list(ex.map(lambda b: one_paragraph(b, bl, text, b["flags"], doc_kind, model, log), todo))
    by_i = {x["i"]: x for x in recs}
    pars = []
    for b in bl:
        x = by_i.get(b["i"])
        if x is None:
            ty = b.get("typos") or []
            x = {"i": b["i"], "before": b["text"], "after": fix_typos(b["text"], ty) if ty else b["text"],
                 "status": "kept", "cost": 0.0, "typos": ty,
                 "reason": ("heading referenced elsewhere" if b.get("referenced") else
                            ("no tells" + (", typos fixed" if ty else "")) if b["kind"] in ("prose", "list", "heading") else b["kind"])}
        elif x["status"] == "fallback" and b.get("typos"):
            x["after"] = fix_typos(x["after"], b["typos"])
        pars.append({**x, "kind": b["kind"]})
    out = "\n\n".join(p["after"] for p in pars if not (p["status"] == "dropped"))
    if score:
        prose = [p for p in pars if p["status"] in ("rewritten", "fallback", "unchanged") and p["kind"] == "prose"]
        sc = fx.score2([p["before"] for p in prose] + [p["after"] for p in prose])
        n = len(prose)
        for p, a, z in zip(prose, sc[:n], sc[n:]):
            p["score_before"], p["score_before_nc"] = round(a[0], 4), round(a[1], 4)
            p["score_after"], p["score_after_nc"] = round(z[0], 4), round(z[1], 4)
    return {"text": out, "doc_kind": doc_kind, "paragraphs": pars, "report": {k: v for k, v in r.items() if k != "local"},
            "cost": round(tcost + sum(p.get("cost") or 0 for p in pars), 3), "typos": tys,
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
        mode = f" [{p['mode']}]" if p.get("mode") else ""
        L.append(f"== p{p['i'] + 1} ({p['kind']}): {p['status']}{mode}{' (' + p['reason'] + ')' if p.get('reason') else ''}{sc}{inf}")
        if p["status"] in ("rewritten", "dropped", "fallback"):
            L += [f"  - {p['before']}", f"  + {p['after']}",
                  f"    words changed {fx.words_changed(p['before'], p['after']):.0f}%"]
        else:
            L.append(f"    {p['before'][:200]}")
        L.append("")
    n = {s: sum(p["status"] == s for p in res["paragraphs"]) for s in ("rewritten", "dropped", "fallback", "unchanged", "kept")}
    L.append(f"{len(res['paragraphs'])} blocks ({res['doc_kind']}): {n['rewritten']} rewritten, {n['dropped']} dropped as "
             f"pure staging, {n['fallback']} kept after a failed gate (formatting stripped), {n['unchanged']} unchanged, "
             f"{n['kept']} without tells or not prose; words changed {res['words_changed']}%; Claude ${res['cost']:.2f}. "
             "The score is a signal, not the goal.")
    return "\n".join(L) + "\n"
