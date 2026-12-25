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

v3 (started 2026-12-12 after the v2 blind judge: humanizer 11, v2 7, tie 2; natural humanizer 13, tie 7, v2 0, "stays
stiff and close to the original"; finished and evaluated 2026-12-25): bold rewrite + information repair loop. Same
paragraph selection as v2. Each selected block goes through:

1. bold rewrite: Claude writes the block fresh for natural prose (restructure, merge or split sentences within the
   block, cut clichés, slogans and filler, plain words, varied rhythm, Alexey's voice), told not to copy the original's
   phrasing, but to keep every unit of information;
2. the v2 deterministic gates (one retry) and the house style + grammar passes;
3. information diff, both directions: the strict judge lists every fact, number, name, link, date, meaningful
   qualifier or intensifier, opinion and punchline of the original as kept/lost/changed, and lists what the rewrite
   adds. In v3 the judge sees the previous paragraphs as read-only context, so "The answer was no" and "We weren't
   getting that value" count as the same unit;
4. repair loop: a minimal edit that weaves each lost unit back in the rewrite's own style (not by pasting the original
   sentence) and removes additions, then the gates and the diff again, until the diff is clean or MAX_REPAIRS rounds
   are used (3 in v3). A repair that makes the diff worse is not adopted;
5. punctuation gate: a rewrite with the same words as the original gets no credit. If only commas differ, the original
   stays; if it only removes house-style punctuation (dashes, semicolons), it is kept but marked `punct_only`;
6. stylint gate (after all blocks are done, on the whole text): a block may not have more stylint findings of a tag
   than its original had. A block that does gets up to STYLE_REPAIRS minimal style repairs, each rechecked by the
   deterministic gates, the information diff and stylint;
7. if a block still fails: the v2 conservative rewrite of that block (same gates, judge, repairs and stylint gate),
   then the original with formatting stripped;
8. read-through (v3 only, added 2026-12-25 after the first v3 cut lost 7-10-3 to v2 on stiff sentences, padded
   lead-ins, orphaned label lines and voice switches): an editor call reads the whole rewritten text next to the
   original and lists the blocks where a reader would stumble (a sentence that got worse than its original, a line
   that no longer fits, an inconsistency between blocks, an AI tell that is still there). Each listed block gets one
   targeted repair, which may put a plain original sentence back, and is adopted only if it passes the deterministic
   gates, the information diff and the stylint gate. Up to READ_ROUNDS rounds.
A heading whose text other parts of the document refer to (by name or #anchor) is not renamed.

`version="v2"` runs only the conservative path with 2 repairs and no judge context, as on 2026-12-12; the punctuation
and stylint gates apply to both versions.

The detector score of each paragraph (as written and with commas stripped) is reported, never optimized. A score gain
is credited only when it holds with commas stripped too, and never for a punctuation-only rewrite (`credited`).
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor

import fixable
from common import same_fact_present

from . import check as chk
from . import commas, remote, tells
from . import fix as fx

VERSIONS = {"v4": ("whole",), "v3": ("bold", "conservative"), "v2": ("conservative",)}  # rewrite paths tried in order; v4 (the whole-text pass) is rewrite4.py
DEFAULT_VERSION = "v3"
MAX_REPAIRS = {"v3": 3, "v2": 2}  # information repair rounds per path
STYLE_REPAIRS = 2                 # stylint repair rounds per block
READ_ROUNDS = {"v3": 2, "v2": 0}  # document read-through rounds (editor call + targeted block repairs)
# stylint tags whose advice contradicts a paragraph rewrite (it asks for a bullet list where the role rule forbids one)
STYLINT_IGNORE = {"long-list-likely"}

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


def _inline_emoji(seg: str, m) -> bool:
    """An emoji between two words on one line ("a 👍 reaction on 61% of answers", "react with 🚩 to report it"). It may
    stand for a word, so deleting it can lose information (both cases lost it in the 2026-12-25 eval). strip_format
    leaves it in: the rewriter and the information judge see it and decide."""
    return bool(re.search(r"\w $", seg[:m.start()]) and re.match(r" \w", seg[m.end():]))


def strip_format(text: str, bullets: bool = False) -> str:
    """Remove bold/italic markers and decorative emoji outside code and URLs. bullets: an emoji at the start of a line
    becomes "- " (an emoji list becomes a plain list). An emoji between two words stays (_inline_emoji). Changes no
    words."""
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
        seg = EMOJI_RE.sub(lambda m: m.group(0) if _inline_emoji(seg, m) else "", seg)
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
- Formatting: no bold, no italics, no emoji (decorative, as bullets or as numbers like 1️⃣), no arrows as punctuation. An emoji the sentence needs, because it stands for a word or is the thing being named ("a 👍 reaction", "react with 🚩"), is information: keep it or write the word for it. A bold label ("**What I've learned:**") becomes a plain lead line ("A few things I've learned:").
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
- Write the parts that read like AI fresh, the way Alexey would tell it to a colleague at the next desk. Do not copy their sentences or phrasing: restructure them, merge or split sentences, reorder within the block when it reads better.
- A sentence that is already plain, short and direct stays as it is: a plain fact, a date or deadline, an instruction, a link line, a plain list item ("One window per agent task"). Changing it only makes it wordier. Never pad: no added lead-in or label line ("To create the app, do the following:", "A few tips:"), no "You can find X here" around a link, no connective the block doesn't need.
- Every sentence you write must read at least as well as the one it replaces. Don't chop a flowing sentence into short stiff ones, and don't glue clauses together without the comma or the connective a reader needs.
- Keep the voice of the original: if it says "we", don't switch to "I".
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
Step 3. List everything the REWRITE says that the ORIGINAL does not: an added detail, reason, consequence, example, opinion, hedge or summary. A causal or logical link is such an addition: when the ORIGINAL puts two statements side by side ("Indexed upload; use the original instead.") and the REWRITE joins them with "so", "because", "since", "which means" or "that's why", the REWRITE claims a cause the ORIGINAL does not state, unless the ORIGINAL clearly implies it. Rewording, reordering, splitting or merging sentences, contractions and dropping staging are fine.
Information is what a reader learns, not how it is said. Tone, irony, drama, emphasis, formatting (bold, decorative emoji, bullets) and rhetorical form are not information. An emoji that stands for a word or is the thing being named ("a 👍 reaction", "react with 🚩") is information: it is kept when the rewrite has the emoji or the word for it. Staging that only announces or frames ("Let me explain.", "Here's how.", "Here's what I learned:", "Here's my setup:", "It turns out", "The interesting thing is", "The bigger lesson?", "Of course,") is not information, and neither are list enumeration ("first", "a few") or filler adverbs used for emphasis only ("simply", "really", "honestly", "actually", "just" when it doesn't mean "recently" or "only"). Hype is not information either: for "X changed everything", "X is a superpower", "X is a game-changer", "X is everything" the unit is the plain point (X made a big difference, X is very useful, X matters most), and a plain statement of that point is kept; never require the hype's strength or wording back. A qualifier or intensifier that changes what is claimed is information ("critically lacking", "quietly", "real practitioners", "first-hand", "never", "most", "only"). An empty REWRITE is fine when the ORIGINAL is only staging. A rhetorical question counts only for the claim it implies ("Cost? Zero." implies "it costs nothing", and a plain statement of that keeps it). A fixed typo is not a change. Saying plainly what the ORIGINAL clearly implies is kept, not added. An opinion or punchline counts as kept when the rewrite makes the same point in plain words. Do flag real changes of meaning, however small.

Answer with JSON only, no code fence: {"units": [{"unit": "<short>", "status": "kept|lost|changed", "note": "<for lost or changed: what the rewrite says instead>"}], "added": [{"text": "<words from the rewrite>", "why": "<why it is new>"}]}"""

REPAIR = """You fix a REWRITE of a paragraph so it keeps exactly the information of the ORIGINAL. A judge found problems: units of the ORIGINAL that the rewrite lost or changed, and things the rewrite added. Edit the REWRITE minimally: put each lost or changed unit back with the ORIGINAL's meaning and strength, and remove each addition. Leave the rest of the REWRITE as it is. Weave each unit back naturally in the rewrite's own style and wording: a word, a clause or a short sentence where it fits. Never paste the ORIGINAL's sentence back, and never bring back its clichés, slogans, staging, hype, bold, emoji, dashes or semicolons; a slogan comes back as the plain point it makes. Never add markdown. Contractions and the light comma style stay. If the rewrite is a list, keep it a list with the same markers.
Answer with JSON only, no code fence: {"paragraph": "<the fixed rewrite>"}"""

STYLE_REPAIR = """You fix style problems in a REWRITE of a paragraph by Alexey Grigorev. A linter found problems in the REWRITE that the ORIGINAL paragraph did not have. Edit the REWRITE minimally so each listed problem is gone: reword or restructure the sentence the finding points at, following the linter's advice where it fits (never turn prose into a bullet list, never add markdown or headings). The information must not change: every fact, number, name, link, qualifier, opinion and request stays, at the same strength, and nothing is added. Leave the other sentences as they are. When the linter asks to join short sentences, join them with "and" or restructure them: use "so", "because" or "since" only where the ORIGINAL itself states that cause, because a new causal link is new information. No dashes as punctuation, no semicolons, no filler words, contractions stay. If the rewrite is a list, keep it a list with the same markers and items.
Answer with JSON only, no code fence: {"paragraph": "<the fixed rewrite>"}"""

READ = """You are the editor doing the last read of a REWRITE before it is published. The ORIGINAL was drafted with AI. The REWRITE went through it block by block (paragraphs, lists, headings; the blocks carry the same numbers in both) to make it read like a person wrote it, keeping all the information. Because it was done block by block, some blocks came out worse than they should. Find them.

List a block of the REWRITE when a reader would stumble there:
- a sentence that is worse than its ORIGINAL counterpart or reads badly: stiff, clumsy, wordier with nothing gained, chopped into short stiff sentences, a run-on, clauses glued together without the comma or connective they need, the same word or opening repeated, an unnatural word order. When the ORIGINAL sentence was plain and fine, say so: the fix is to put it back;
- padding: a lead-in or label line the ORIGINAL doesn't have ("To create the app, do the following:"), filler around a link ("You can find X here:"), a lead-in that repeats the sentence before it;
- a line that no longer fits: a former heading or bold label that became a stray sentence, a label line followed by another label line, "Second," with no "First", a reference to something the rewrite removed;
- an inconsistency between blocks: the voice switches (we, then I), headings or list items styled differently from their siblings, the same thing said in two blocks;
- an AI tell that is still there: staging ("Here's the thing", "The short answer"), a rhetorical question with its answer, a slogan or tidy contrast ("not X, but Y", "incredibly valuable and incredibly hard"), hype, a list of three for rhythm, a generic closer or moral, an em dash, bold or emoji.
Do not list information problems and never ask to cut information: every fact, number, name, link, qualifier, opinion and request must stay. Do not list a block that is fine, and do not ask for changes of taste. Blocks marked (fixed) are code, tables, quotes or links and cannot change.

Answer with JSON only, no code fence: {"blocks": [{"n": <block number>, "quote": "<the words in the REWRITE>", "problem": "<what is wrong, a few words>", "fix": "<what to do, one short instruction>"}]}"""

READ_REPAIR = """You fix one block of a REWRITE after the editor's last read. The ORIGINAL block was drafted with AI; the REWRITE block is its rewrite in plain prose by Alexey Grigorev's rules. The editor listed what still reads badly in the REWRITE block. Fix exactly those things and leave the rest of the block as it is.
- When the editor says a sentence got worse than the ORIGINAL's and the ORIGINAL sentence is plain, use the ORIGINAL sentence (without bold, emoji or dashes).
- Otherwise rewrite the sentence so it reads naturally: plain words, a normal word order, commas and connectives where a reader needs them.
- Remove padding and stray lines the editor points at, but keep any information they carry by moving it into another sentence. If the whole block is a stray line with no information, answer with an empty paragraph "".
- The information must not change: every fact, number, name, link, qualifier, opinion and request of the ORIGINAL block stays at the same strength, and nothing is added.
- No bold, italics, emoji, dashes as punctuation, semicolons, markdown or filler words. Contractions stay. A list stays a list with the same markers and items. One block in, one block out (no blank lines).
Answer with JSON only, no code fence: {"paragraph": "<the fixed block>"}"""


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
    scope = "articles" if doc_kind == "article" else "posts"
    own = tells.alexey_tells(scope)
    tl = [t for t in tells.prompt_tells(hit_ids, scope, n_general=25) if t["id"] not in {x["id"] for x in own}]
    role = ROLE[b["kind"]].format(kind=doc_kind)
    system = ((BOLD_RULES if mode == "bold" else RULES).format(kind=doc_kind, role=role)
              + ("\n\nTells Alexey marked himself when he reviewed earlier rewrites. A rewrite that still has one failed. "
                 "Reword them so the pattern is gone, and keep the information they carry:\n"
                 + "\n".join(tells.brief(t) for t in own) if own else "")
              + "\n\nAI-writing tells to look for (from our catalog):\n" + "\n".join(tells.brief(t) for t in tl))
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


def judge(original: str, rewrite: str, model: str | None = None, context: str = "") -> tuple[dict, float]:
    """The information diff, both directions. context (v3): the paragraphs before this one, read-only."""
    user = f"ORIGINAL:\n<<<\n{original.strip()}\n>>>\n\nREWRITE:\n<<<\n{rewrite.strip() or '(empty)'}\n>>>"
    if context.strip():
        user = ("CONTEXT (the paragraphs before this one; not judged, both versions follow it. Use it only to resolve "
                "what the paragraph refers to: when the ORIGINAL answers or points back to the context, a REWRITE that "
                f"states the same thing explicitly keeps the unit and adds nothing):\n<<<\n{context.strip()}\n>>>\n\n" + user)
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


def style_repair(original: str, rewrite: str, findings: list[dict], model: str | None = None) -> tuple[str, float]:
    probs = [f'- [{f["tag"]}] {f["message"]}' for f in findings]
    user = (f"ORIGINAL:\n<<<\n{original.strip()}\n>>>\n\nREWRITE:\n<<<\n{rewrite.strip()}\n>>>\n\n"
            "Linter findings in the REWRITE:\n" + "\n".join(probs))
    r = fx.run_claude_json(STYLE_REPAIR, user, model)
    return str(r["data"].get("paragraph") or "").strip(), r.get("cost") or 0.0


# ---------------------------------------------------------------- punctuation gate

_WORD_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")


def _wordseq(s: str) -> list[str]:
    return [w.lower().replace("’", "'") for w in _WORD_RE.findall(s)]


def punct_only(old: str, new: str) -> str | None:
    """"commas" when old and new have the same words and differ only in commas, "punct" when they have the same words
    and differ in other punctuation too, None when the words differ. old: the original with formatting stripped."""
    if _wordseq(old) != _wordseq(new):
        return None
    drop = lambda s: re.sub(r"\s+", " ", s.replace(",", "")).strip()
    return "commas" if drop(old) == drop(new) else "punct"


def credited(before: float, after: float, before_nc: float, after_nc: float, punct: bool = False) -> float:
    """The score gain that counts: it must hold as written and with commas stripped, and the words must differ."""
    return 0.0 if punct else round(max(0.0, min(before - after, before_nc - after_nc)), 4)


# ---------------------------------------------------------------- stylint gate

def _block_doc(parts: list[tuple[int, str]]) -> tuple[str, dict]:
    """(text, {line number: block index}) for blocks joined by blank lines."""
    line_of, ln = {}, 1
    for i, t in parts:
        n = t.count("\n") + 1
        for k in range(n):
            line_of[ln + k] = i
        ln += n + 1
    return "\n\n".join(t for _, t in parts), line_of


def _by_block(findings: list[dict], line_of: dict) -> dict:
    out = {}
    for f in findings:
        i = line_of.get(f["line"])
        if i is not None and f["tag"] not in STYLINT_IGNORE:
            out.setdefault(i, {}).setdefault(f["tag"], []).append(f)
    return out


def stylint_new(before: dict, afters: dict) -> dict:
    """{block index: [findings]} for the blocks of the rewritten text that have more stylint findings of a tag than the
    same block of the original (before: _by_block of the original). afters: {block index: text}; empty ones are left out."""
    doc, line_of = _block_doc([(i, t) for i, t in sorted(afters.items()) if t.strip()])
    new = {}
    for i, tags in _by_block(remote.stylint(doc + "\n"), line_of).items():
        for tag, fs in tags.items():
            if len(fs) > len(before.get(i, {}).get(tag, [])):
                new.setdefault(i, []).extend(fs)
    return new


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


def _nprob(j: dict) -> int:
    return len(j["bad"]) + len(j["added"])


def _attempt(b: dict, prev: str, nxt: str, flags: list[dict], doc_kind: str, model: str | None, clean: str, rest: str,
             rec: dict, mode: str, max_repairs: int = 2, ctx: str = "") -> tuple[str | None, dict | None, str]:
    """One rewrite path (mode "bold" or "conservative"): rewrite, gates (one retry), house style + grammar, information
    diff, then repairs with a new diff each until the diff is clean or max_repairs rounds are used. A repair that fails
    the gates or makes the diff worse is not adopted. Returns (text, judge, reason): text None when the gates failed;
    judge["ok"] False when information is still lost or added."""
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
    j, c = judge(clean, new, model, ctx)
    cost(c)
    rec["steps"].append({"step": f"{tag}judge", "info": j})
    for k in range(max_repairs):
        if j["ok"]:
            break
        fixed, c = repair(clean, new, j, model)
        cost(c)
        fixed = strip_format(fixed)
        why = gates(clean, fixed, rest, kind)
        rec["steps"].append({"step": f"{tag}repair {k + 1}", "text": fixed, "gates": why})
        if why or not fixed.strip():
            continue
        fixed, c, pf = _passes(fixed, model, kind)
        cost(c)
        j2, c = judge(clean, fixed, model, ctx)
        cost(c)
        rec["steps"].append({"step": f"{tag}judge {k + 2}", "info": j2, "adopted": _nprob(j2) <= _nprob(j)})
        if _nprob(j2) <= _nprob(j):
            new, j = fixed, j2
    rec["repairs"] = rec.get("repairs", 0) + sum(s["step"].startswith(f"{tag}repair") for s in rec["steps"])
    reason = "" if j["ok"] else (f"{tag}info: " + "; ".join([f'{u.get("status")} {u.get("unit")}' for u in j["bad"]]
                                                            + [f'added "{a.get("text")}"' for a in j["added"]]))
    return new, j, reason


def _setup(b: dict, bl: list[dict], text: str) -> dict:
    rest = text[:b["start"]] + text[b["end"]:]
    prev, nxt = _ctx(bl, b["i"])
    prefix, body = _body(b)
    clean = strip_format(body, bullets=b["kind"] == "list")  # the original without formatting: gates, judge, fallback
    return {"rest": rest, "prev": prev, "nxt": nxt, "prefix": prefix, "clean": clean, "fallback": prefix + clean}


def _accept(b: dict, rec: dict, su: dict, new: str, j: dict, mode: str, reasons: list[str]) -> dict:
    """The record for a rewrite that passed the gates and the information diff, after the punctuation gate."""
    rec["info"], rec["mode"] = j, mode
    after = su["prefix"] + new if new.strip() else ""
    why = {"reason": f"{'bold' if mode != 'bold' else 'first try'} failed: " + reasons[0]} if reasons else {}
    if after.strip() == b["text"].strip():
        return {**rec, "after": b["text"], "status": "unchanged", "reason": "same text"}
    po = punct_only(su["clean"], new) if after else None
    if po == "commas":  # the punctuation gate: a comma-only change is no rewrite
        return {**rec, "after": su["fallback"], "status": "unchanged", "reason": "only commas changed: original kept"}
    return {**rec, "after": after, "status": "rewritten" if after else "dropped", **why,
            **({"punct_only": True} if po else {})}


def one_paragraph(b: dict, bl: list[dict], text: str, flags: list[dict], doc_kind: str, model: str | None,
                  log=None, version: str = DEFAULT_VERSION, modes: tuple | None = None, rec: dict | None = None) -> dict:
    """Rewrite one block: the version's paths in order (v3: bold rewrite + repair loop, then the v2 conservative
    rewrite; v2: conservative only), else the original with formatting stripped. Returns the paragraph record."""
    su = _setup(b, bl, text)
    rec = rec or {"i": b["i"], "before": b["text"], "house": b.get("house", []),
                  "flags": [{"text": f["text"], "why": f["why"], "source": f["source"], "gain": f["gain"]} for f in flags],
                  "steps": [], "cost": 0.0}
    reasons = [rec.pop("_why")] if rec.get("_why") else []
    ctx = su["prev"] if version == "v3" else ""
    try:
        for mode in (modes or VERSIONS[version]):
            new, j, reason = _attempt(b, su["prev"], su["nxt"], flags, doc_kind, model, su["clean"], su["rest"], rec, mode,
                                      MAX_REPAIRS[version], ctx)
            if new is not None and j and j["ok"]:
                return _accept(b, rec, su, new, j, mode, reasons)
            if j:
                rec["info"] = j
            reasons.append(reason)
    except RuntimeError as ex:
        reasons.append(f"error: {ex}")
    finally:
        if log:
            log(f"  p{b['i'] + 1}: done")
    return {**rec, "after": su["fallback"], "status": "fallback",
            "fallback_changed": su["fallback"].strip() != b["text"].strip(), "reason": " | ".join(reasons)}


def style_fix(b: dict, p: dict, bl: list[dict], text: str, doc_kind: str, model: str | None, before: dict,
              afters: dict, findings: list[dict], version: str, log=None) -> dict:
    """The stylint gate for one rewritten block p that has new findings: up to STYLE_REPAIRS minimal style repairs,
    each checked by the deterministic gates, the information diff and stylint again. If the block still has new
    findings: the conservative path (v3 bold blocks only), with the same check and repairs; then the original with
    formatting stripped. afters: {block index: current text} of the whole document. Returns the new record."""
    su = _setup(b, bl, text)
    ctx = su["prev"] if version == "v3" else ""
    i, kind = b["i"], b["kind"]
    tags = lambda fs: ", ".join(sorted({f["tag"] for f in fs}))
    p = {**p, "stylint_new": [{"tag": f["tag"], "message": f["message"]} for f in findings]}

    def repairs(p, findings):
        cur = p["after"][len(su["prefix"]):] if su["prefix"] and p["after"].startswith(su["prefix"]) else p["after"]
        for k in range(STYLE_REPAIRS):
            fixed, c = style_repair(su["clean"], cur, findings, model)
            p["cost"] += c
            fixed = strip_format(fixed)
            why = gates(su["clean"], fixed, su["rest"], kind)
            step = {"step": f"style repair {k + 1}", "text": fixed, "gates": why, "findings": tags(findings)}
            p["steps"].append(step)
            if why or not fixed.strip() or punct_only(su["clean"], fixed) == "commas":
                continue
            j, c = judge(su["clean"], fixed, model, ctx)
            p["cost"] += c
            step["info"] = j
            if not j["ok"]:
                continue
            left = stylint_new(before, {**afters, i: su["prefix"] + fixed}).get(i, [])
            step["left"] = tags(left)
            if not left:
                return {**p, "after": su["prefix"] + fixed, "info": j, "style_repaired": True}, []
            cur, findings = fixed, left
        return None, findings

    try:
        done, left = repairs(p, findings)
        if done:
            return done
        if p.get("mode") == "bold" and "conservative" in VERSIONS[version]:
            rec = {k: p[k] for k in ("i", "before", "house", "flags", "steps", "cost", "stylint_new") if k in p}
            rec["_why"] = f"new stylint findings ({tags(left)})"
            q = one_paragraph(b, bl, text, b["flags"], doc_kind, model, None, version, ("conservative",), rec)
            q["kind"] = p.get("kind", kind)
            if q["status"] != "rewritten":
                return q
            left = stylint_new(before, {**afters, i: q["after"]}).get(i, [])
            if not left:
                return q
            done, left = repairs(q, left)
            if done:
                return done
            p = q
    except (RuntimeError, remote.RemoteError) as ex:
        left = [{"tag": f"error: {ex}"}]
    finally:
        if log:
            log(f"  p{i + 1}: stylint gate done")
    return {**{k: v for k, v in p.items() if k not in ("mode", "punct_only")}, "after": su["fallback"], "status": "fallback",
            "fallback_changed": su["fallback"].strip() != b["text"].strip(),
            "reason": f"new stylint findings: {tags(left)}"}


def read_through(bl: list[dict], afters: dict, model: str | None = None, scope: str = "posts") -> tuple[dict, float]:
    """The editor's read of the whole rewritten text: {block index: [{quote, problem, fix}]} for editable blocks."""
    edit = ("prose", "list", "heading")
    tag = lambda b: "" if b["kind"] in edit and not b.get("referenced") else " (fixed)"
    orig = "\n\n".join(f"[{b['i'] + 1}]{tag(b)} {b['text']}" for b in bl if b["kind"] != "empty")
    new = "\n\n".join(f"[{b['i'] + 1}]{tag(b)} {afters[b['i']]}" for b in bl if b["kind"] != "empty" and afters[b["i"]].strip())
    own = tells.alexey_tells(scope)
    system = READ + ("\n\nTells Alexey marked himself in earlier reviews. Always list a block that still has one:\n"
                     + "\n".join(tells.brief(t) for t in own) if own else "")
    r = fx.run_claude_json(system, f"ORIGINAL:\n<<<\n{orig}\n>>>\n\nREWRITE:\n<<<\n{new}\n>>>", model, timeout=600)
    out = {}
    for x in r["data"].get("blocks", []):
        try:
            i = int(x.get("n")) - 1
        except (TypeError, ValueError, AttributeError):
            continue
        if 0 <= i < len(bl) and bl[i]["kind"] in edit and not bl[i].get("referenced") and afters[i].strip():
            out.setdefault(i, []).append({k: str(x.get(k) or "") for k in ("quote", "problem", "fix")})
    return out, r.get("cost") or 0.0


def read_fix(b: dict, p: dict, bl: list[dict], text: str, model: str | None, before: dict | None, afters: dict,
             problems: list[dict], version: str, log=None) -> dict:
    """One targeted repair of block p for the editor's findings. Adopted only if it passes the deterministic gates, the
    information diff and (when before is given) the stylint gate; else the block stays as it was."""
    su = _setup(b, bl, text)
    i, kind = b["i"], b["kind"]
    p = {**p, "steps": list(p.get("steps", [])), "cost": p.get("cost") or 0.0}
    cur = p["after"][len(su["prefix"]):] if su["prefix"] and p["after"].startswith(su["prefix"]) else p["after"]
    step = {"step": "read-through repair", "problems": problems}
    p["steps"].append(step)
    try:
        prev = "\n\n".join([afters[x["i"]] for x in bl[:i] if afters[x["i"]].strip()][-2:])
        nxt = next((afters[x["i"]] for x in bl[i + 1:] if afters[x["i"]].strip()), "")
        user = []
        if prev:
            user += ["Blocks before it in the REWRITE (context only):", "<<<", prev, ">>>", ""]
        if nxt:
            user += ["Block after it in the REWRITE (context only):", "<<<", nxt, ">>>", ""]
        user += ["ORIGINAL block:", "<<<", su["clean"], ">>>", "", "REWRITE block:", "<<<", cur, ">>>", "",
                 "The editor's findings:"]
        user += [f'- "{x["quote"]}": {x["problem"]}. {x["fix"]}' for x in problems]
        r = fx.run_claude_json(READ_REPAIR, "\n".join(user), model)
        p["cost"] += r.get("cost") or 0.0
        fixed = strip_format(str(r["data"].get("paragraph") or "").strip())
        step["text"] = fixed
        step["gates"] = gates(su["clean"], fixed, su["rest"], kind)
        if step["gates"] or _wordseq(fixed) == _wordseq(cur):
            step["adopted"] = False
            return p
        j, c = judge(su["clean"], fixed, model, su["prev"] if version == "v3" else "")
        p["cost"] += c
        step["info"] = j
        after = su["prefix"] + fixed if fixed.strip() else ""
        left = stylint_new(before, {**afters, i: after}).get(i, []) if before is not None and after else []
        step["stylint"] = sorted({f["tag"] for f in left})
        step["adopted"] = bool(j["ok"] and not left)
        if not step["adopted"]:
            return p
        if after and punct_only(su["clean"], fixed) == "commas":  # the editor put the original back
            return {**{k: v for k, v in p.items() if k not in ("mode", "punct_only")}, "after": su["fallback"],
                    "status": "unchanged", "reason": "read-through: the original reads better, kept", "read_fixed": True}
        return {**p, "after": after, "info": j, "status": "rewritten" if after else "dropped", "read_fixed": True,
                **({"mode": p.get("mode") or "read-through"} if after else {})}
    except (RuntimeError, remote.RemoteError) as ex:
        step["error"] = str(ex)
        return p
    finally:
        if log:
            log(f"  p{i + 1}: read-through repair done")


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
            report: dict | None = None, score: bool = True, version: str = DEFAULT_VERSION,
            stylint_gate: bool = True) -> dict:
    """Rewrite every block of text (normalized) that has an AI tell. version: "v3" (bold rewrite + information repair
    loop, the default) or "v2" (conservative rewrite). Returns {text, doc_kind, paragraphs, report, cost, ...}."""
    if version not in VERSIONS:
        raise ValueError(f"unknown rewrite version {version!r}; use one of {sorted(VERSIONS)}")
    if version == "v4":
        from . import rewrite4
        return rewrite4.rewrite(text, model, doc_kind, workers, log, report, score)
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
        b["house"] += [f"marked by Alexey: {t['name']} ({t['id']})"
                       for t in tells.alexey_hits(_body(b)[1], "articles" if doc_kind == "article" else "posts")]
        b["typos"] = [t for t in tys if re.search(rf"(?<!\w){re.escape(t['word'])}(?!\w)", b["text"])]
        strong = [f for f in fl if f["source"] != "style"]  # lists and headings: rule notes alone are not enough
        if b["house"] or (strong if b["kind"] != "prose" else fl):
            todo.append(b)
    log(f"{len(todo)} of {len(bl)} blocks have AI tells; rewriting ({version}) with {workers} workers...")
    with ThreadPoolExecutor(workers) as ex:
        recs = list(ex.map(lambda b: one_paragraph(b, bl, text, b["flags"], doc_kind, model, log, version), todo))
    by_i = {x["i"]: x for x in recs}
    gate_info = {"ran": False}
    before = None
    if stylint_gate and by_i and not r.get("stylint_error"):
        try:
            _, line_of = _block_doc([(b["i"], b["text"]) for b in bl])
            before = _by_block(r["stylint"], line_of)
            afters = {b["i"]: (by_i[b["i"]]["after"] if by_i[b["i"]]["status"] != "dropped" else "") if b["i"] in by_i
                      else b["text"] for b in bl}
            new = {i: fs for i, fs in stylint_new(before, afters).items()
                   if i in by_i and by_i[i]["status"] == "rewritten"}
            gate_info = {"ran": True, "blocks": sorted(new), "tags": sorted({f["tag"] for fs in new.values() for f in fs})}
            if new:
                log(f"stylint gate: {len(new)} rewritten blocks have new findings ({', '.join(gate_info['tags'])}); repairing...")
                with ThreadPoolExecutor(workers) as ex:
                    fixed = list(ex.map(lambda i: style_fix(bl[i], by_i[i], bl, text, doc_kind, model, before, afters,
                                                            new[i], version, log), sorted(new)))
                for x in fixed:
                    by_i[x["i"]] = x
                gate_info["repaired"] = sorted(x["i"] for x in fixed if x.get("style_repaired"))
                gate_info["fallback"] = sorted(x["i"] for x in fixed if x["status"] == "fallback")
        except remote.RemoteError as ex:
            gate_info = {"ran": False, "error": str(ex)}
    read_info = {"rounds": []}
    rcost = 0.0
    if by_i:
        for k in range(READ_ROUNDS[version]):
            afters = {b["i"]: (by_i[b["i"]]["after"] if by_i[b["i"]]["status"] != "dropped" else "") if b["i"] in by_i
                      else b["text"] for b in bl}
            try:
                probs, c = read_through(bl, afters, model, "articles" if doc_kind == "article" else "posts")
            except RuntimeError as ex:
                read_info["error"] = str(ex)
                break
            rcost += c
            if not probs:
                read_info["rounds"].append({"flagged": [], "fixed": []})
                break
            log(f"read-through {k + 1}: {len(probs)} blocks flagged; repairing...")
            cur = {i: by_i.get(i) or {"i": i, "before": bl[i]["text"], "after": bl[i]["text"], "status": "kept",
                                      "steps": [], "cost": 0.0} for i in probs}
            with ThreadPoolExecutor(workers) as ex:
                fixed = list(ex.map(lambda i: read_fix(bl[i], cur[i], bl, text, model, before if gate_info.get("ran") else None,
                                                       afters, probs[i], version, log), sorted(probs)))
            for x in fixed:  # a block without tells enters the records only when its repair was adopted
                if x["i"] in by_i or x["steps"][-1].get("adopted"):
                    by_i[x["i"]] = x
            done = sorted(x["i"] for x in fixed if x["steps"][-1].get("adopted"))
            read_info["rounds"].append({"flagged": sorted(probs), "fixed": done})
            if not done:
                break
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
            p["credited"] = credited(a[0], z[0], a[1], z[1], bool(p.get("punct_only")))
    return {"text": out, "version": version, "doc_kind": doc_kind, "paragraphs": pars,
            "report": {k: v for k, v in r.items() if k != "local"}, "stylint_gate": gate_info,
            "read_through": read_info,
            "cost": round(tcost + rcost + sum(p.get("cost") or 0 for p in pars), 3), "typos": tys,
            "words_changed": round(fx.words_changed(text, out), 1)}


def summary(res: dict) -> str:
    if res.get("whole"):
        from . import rewrite4
        return rewrite4.summary(res)
    L = []
    for p in res["paragraphs"]:
        if p["status"] == "kept":
            continue
        sc = (f" score {p['score_before']:.2f} -> {p['score_after']:.2f} (no commas {p['score_before_nc']:.2f} -> "
              f"{p['score_after_nc']:.2f}, credited gain {p.get('credited', 0):.2f})" if "score_before" in p else "")
        info = p.get("info")
        inf = (f"; info: {info['kept']}/{info['n']} units kept, {len(info['added'])} added" if info else "")
        mode = f" [{p['mode']}]" if p.get("mode") else ""
        mode += " [punctuation only]" if p.get("punct_only") else ""
        mode += " [style repaired]" if p.get("style_repaired") else ""
        mode += " [read-through fixed]" if p.get("read_fixed") else ""
        L.append(f"== p{p['i'] + 1} ({p['kind']}): {p['status']}{mode}{' (' + p['reason'] + ')' if p.get('reason') else ''}{sc}{inf}")
        if p["status"] in ("rewritten", "dropped", "fallback"):
            L += [f"  - {p['before']}", f"  + {p['after']}",
                  f"    words changed {fx.words_changed(p['before'], p['after']):.0f}%"]
        else:
            L.append(f"    {p['before'][:200]}")
        L.append("")
    n = {s: sum(p["status"] == s for p in res["paragraphs"]) for s in ("rewritten", "dropped", "fallback", "unchanged", "kept")}
    g = res.get("stylint_gate") or {}
    if g.get("ran"):
        L.append(f"stylint gate: {len(g.get('blocks', []))} blocks had new findings"
                 + (f" ({', '.join(g['tags'])}): {len(g.get('repaired', []))} repaired, {len(g.get('fallback', []))} "
                    f"went back to the original" if g.get("blocks") else ""))
    elif g.get("error"):
        L.append(f"stylint gate not run: {g['error']}")
    for k, rd in enumerate((res.get("read_through") or {}).get("rounds", []), 1):
        L.append(f"read-through {k}: {len(rd['flagged'])} blocks flagged, {len(rd['fixed'])} repaired")
    L.append(f"{len(res['paragraphs'])} blocks ({res['doc_kind']}, rewrite {res.get('version', '')}): {n['rewritten']} rewritten, {n['dropped']} dropped as "
             f"pure staging, {n['fallback']} kept after a failed gate (formatting stripped), {n['unchanged']} unchanged, "
             f"{n['kept']} without tells or not prose; words changed {res['words_changed']}%; Claude ${res['cost']:.2f}. "
             "The score is a signal, not the goal.")
    return "\n".join(L) + "\n"
