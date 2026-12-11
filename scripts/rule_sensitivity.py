"""Detector sensitivity per stylint rule (Highlighter v2, step 3).

inject: 300 low-slop human texts; per rule, one realistic violation per text
        at a natural spot; delta = score(injected) - score(original).
        An injection counts only if rule_spans() then finds one more span of
        the target tag (validated by the rules themselves).
fix:    AI drafts where the tag fires; apply the mechanical fix to every span
        of that tag; drop = score(original) - score(fixed). Counted only if
        the tag's span count goes down.
Scores: GpuScorer (bf16) from scripts/gpu_score.py.

Run (pgx2):
  docker run --rm --device=nvidia.com/gpu=all --ipc=host \
    -v ~/.cache/huggingface:/root/.cache/huggingface -v ~/deslop:/deslop \
    deslop-slopgpu python /deslop/scripts/rule_sensitivity.py
Writes data/rule_sensitivity_inject.jsonl, data/rule_sensitivity_fix.jsonl,
data/rule_sensitivity_summary.json.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
import time
import zlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rule_spans import rule_spans, sentence_spans  # noqa: E402
from stylint import patterns as P  # noqa: E402
from stylint.text import contraction_is_stranded  # noqa: E402

DATA = HERE.parent / "data"

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def paragraphs(text: str) -> list[tuple[int, int]]:
    """Prose paragraphs (start, end): blank-line separated, not list/heading/
    quote/table/code, at least 2 sentences."""
    out, pos = [], 0
    in_code = False
    for block in re.split(r"(\n\s*\n)", text):
        a, b = pos, pos + len(block)
        pos = b
        if not block.strip() or re.fullmatch(r"\n\s*\n", block):
            continue
        if block.count("```") % 2:
            in_code = not in_code
            continue
        if in_code:
            continue
        first = block.lstrip()
        if re.match(r"(#|[-*] |\d+\. |>|\||<|```)", first):
            continue
        if "\n" in block.strip():  # hard-wrapped or mixed block: skip
            continue
        if len(sentence_spans(block)) < 2:
            continue
        lead = len(block) - len(block.lstrip())
        out.append((a + lead, a + len(block.rstrip())))
    return out


def sentences(text: str, para: tuple[int, int]) -> list[tuple[int, int]]:
    a0, b0 = para
    return [(a0 + a, a0 + b) for a, b in sentence_spans(text[a0:b0])]


COMMON_FIRST = {"The", "This", "That", "It", "We", "They", "There", "A", "An", "In", "On", "At", "For",
                "When", "If", "But", "And", "So", "As", "After", "Before", "Our", "My", "His", "Her",
                "Their", "Its", "These", "Those", "Some", "Many", "Most", "All", "You", "He", "She",
                "Each", "Every", "One", "Once", "While", "Since", "Because", "Now", "Then", "Here",
                "Even", "Still", "Both", "No", "Not", "With", "By", "From", "To", "Of", "Most"}


def declarative(s: str) -> bool:
    """A plain statement whose first word is a common (lowercase-able) word."""
    return (s.endswith(".") and s.split(" ", 1)[0] in COMMON_FIRST | {"I"}
            and '"' not in s and "“" not in s and len(s.split()) >= 5)


def lower_first(s: str) -> str:
    if not s:
        return s
    w = s.split(" ", 1)[0]
    if w not in COMMON_FIRST:
        return s
    return s[0].lower() + s[1:]


def upper_first(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def count_tag(text: str, tag: str) -> int:
    return sum(1 for s in rule_spans(text) if s["tag"] == tag)


# ---------------------------------------------------------------------------
# injections: fn(text, rng) -> new text or None
# ---------------------------------------------------------------------------


def _pick_sentence(text, rng, cond=lambda s: True, not_first=True):
    cands = []
    for k, p in enumerate(paragraphs(text)):
        for j, (a, b) in enumerate(sentences(text, p)):
            if not_first and k == 0 and j == 0:
                continue
            if cond(text[a:b]):
                cands.append((a, b, j, p))
    return rng.choice(cands) if cands else None


def _replace_in_sentence(old, new, first_only=True):
    def f(text, rng):
        hit = _pick_sentence(text, rng, lambda s: old in s[3:])
        if not hit:
            return None
        a, b, _, _ = hit
        s = text[a:b]
        i = s.find(old, 3)
        return text[:a] + s[:i] + new + s[i + len(old):] + text[b:]
    return f


def inj_dash_pair(dash):
    def f(text, rng):
        hit = _pick_sentence(text, rng, lambda s: re.search(r"\w, [^,]{3,60}, \w", s) is not None)
        if not hit:
            return None
        a, b, _, _ = hit
        s = text[a:b]
        m = re.search(r"(\w), ([^,]{3,60}), (\w)", s)
        s2 = s[:m.start()] + m.group(1) + f" {dash} " + m.group(2) + f" {dash} " + m.group(3) + s[m.end():]
        return text[:a] + s2 + text[b:]
    return f


def inj_join(sep, lower=True):
    def f(text, rng):
        cands = []
        for p in paragraphs(text):
            ss = sentences(text, p)
            for (a1, b1), (a2, b2) in zip(ss, ss[1:]):
                if text[b1 - 1] == "." and text[a2:a2 + 1].isupper():
                    cands.append((a1, b1, a2, b2))
        if not cands:
            return None
        a1, b1, a2, b2 = rng.choice(cands)
        nxt = text[a2:b2]
        return text[:b1 - 1] + sep + (lower_first(nxt) if lower else nxt) + text[b2:]
    return f


def inj_prefix_sentence(prefixes, cond=declarative, para_start=False, lower=True):
    def f(text, rng):
        if para_start:
            ps = paragraphs(text)[1:] or paragraphs(text)
            if not ps:
                return None
            ps = [(a, b) for a, b in ps if cond(text[a:b][:text[a:b].find(".") + 1] or text[a:b])]
            if not ps:
                return None
            a, b = rng.choice(ps)
            first = sentences(text, (a, b))[0]
            a, b = first
        else:
            hit = _pick_sentence(text, rng, cond)
            if not hit:
                return None
            a, b = hit[0], hit[1]
        s = text[a:b]
        if not s[:1].isupper():
            return None
        return text[:a] + rng.choice(prefixes) + (lower_first(s) if lower else s) + text[b:]
    return f


def inj_append_sentence(templates, new_para=False):
    def f(text, rng):
        if new_para:
            ps = paragraphs(text)
            if not ps:
                return None
            a, b = rng.choice(ps)
            return text[:b] + "\n\n" + rng.choice(templates) + text[b:]
        hit = _pick_sentence(text, rng, lambda s: s.endswith("."), not_first=False)
        if not hit:
            return None
        b = hit[1]
        return text[:b] + " " + rng.choice(templates) + text[b:]
    return f


SWAPS = [(r"\buse\b", "leverage"), (r"\bimportant\b", "crucial"), (r"\bshow\b", "showcase"),
         (r"\bimprove\b", "enhance"), (r"\blook at\b", "delve into"), (r"\bget\b", "garner"),
         (r"\bstrengthen\b", "bolster"), (r"\bbuild\b", "foster")]


def inj_word_swap(text, rng):
    ps = paragraphs(text)
    if not ps:
        return None
    lo, hi = ps[0][0], ps[-1][1]
    opts = []
    for rx, new in SWAPS:
        for m in re.finditer(rx, text[lo:hi]):
            opts.append((lo + m.start(), lo + m.end(), new))
    if not opts:
        return None
    a, b, new = rng.choice(opts)
    return text[:a] + new + text[b:]


def inj_intensifier(text, rng):
    hit = _pick_sentence(text, rng, lambda s: re.search(r"\b(?:is|was|are|were) (?!not\b|a\b|an\b|the\b)[a-z]{3,}", s) is not None)
    if not hit:
        return None
    a, b, _, _ = hit
    s = text[a:b]
    m = re.search(r"\b(?:is|was|are|were) (?=(?!not\b|a\b|an\b|the\b)[a-z]{3,})", s)
    return text[:a] + s[:m.end()] + rng.choice(["really ", "very "]) + s[m.end():] + text[b:]


def inj_in_order_to(text, rng):
    hit = _pick_sentence(text, rng, lambda s: re.search(r"\w \bto (?:get|make|see|find|keep|use|help|build|avoid|check|have|take|run|do|give|move|pay|save|start|stop|reduce|add)\b", s) is not None)
    if not hit:
        return None
    a, b, _, _ = hit
    s = text[a:b]
    m = re.search(r"(?<=\w )\bto (?=(?:get|make|see|find|keep|use|help|build|avoid|check|have|take|run|do|give|move|pay|save|start|stop|reduce|add)\b)", s)
    return text[:a] + s[:m.start()] + "in order to " + s[m.end():] + text[b:]


def inj_contraction_expand(text, rng):
    pairs = [("don't", "do not"), ("doesn't", "does not"), ("didn't", "did not"), ("isn't", "is not"),
             ("can't", "cannot"), ("won't", "will not"), ("I'm", "I am"), ("we're", "we are"),
             ("you're", "you are"), ("they're", "they are"), ("wasn't", "was not"), ("it's", "it is"),
             ("that's", "that is"), ("there's", "there is"), ("we'll", "we will"), ("I'll", "I will")]
    opts = []
    for short, long in pairs:
        for m in re.finditer(r"\b" + re.escape(short) + r"\b", text, re.IGNORECASE):
            opts.append((m.start(), m.end(), long if m.group()[0].islower() or short[0] == "I" else upper_first(long)))
    if not opts:
        return None
    a, b, new = rng.choice(opts)
    return text[:a] + new + text[b:]


def inj_smart_quotes(text, rng):
    if "'" not in text and '"' not in text:
        return None
    t = re.sub(r"(?<=\w)'(?=\w)", "’", text)
    t = re.sub(r'"([^"\n]{1,200})"', r"“\1”", t)
    return t if t != text else None


def inj_bold(text, rng):
    hit = _pick_sentence(text, rng, lambda s: len(s.split()) >= 8)
    if not hit:
        return None
    a, b, _, _ = hit
    w = text[a:b].split(" ")
    k = rng.choice([3, 4, 5])
    return text[:a] + "**" + " ".join(w[:k]) + "**" + " " + " ".join(w[k:]) + text[b:]


def inj_gerund(text, rng):
    return inj_prefix_sentence(["Looking back, ", "Thinking about it now, ", "Reading through it again, "],
                               cond=lambda s: declarative(s) and re.match(r"(I|We|The|This|That|It|You|They) ", s) is not None,
                               lower=True)(text, rng)


def inj_past_fragment(text, rng):
    hit = _pick_sentence(text, rng, lambda s: re.match(r"(?:I|We) [a-z]{3,}ed\b", s) is not None)
    if not hit:
        return None
    a, b, _, _ = hit
    s = text[a:b]
    s2 = upper_first(s.split(" ", 1)[1])
    return text[:a] + s2 + text[b:]


def inj_merge_paragraphs(text, rng):
    ps = paragraphs(text)
    cands = [(p, q) for p, q in zip(ps, ps[1:])
             if len(sentences(text, p)) + len(sentences(text, q)) > 5 and len(sentences(text, p)) <= 5]
    if not cands:
        return None
    (a1, b1), (a2, b2) = rng.choice(cands)
    return text[:b1] + " " + text[a2:]


def inj_split_commas(text, rng):
    hit = _pick_sentence(text, rng, lambda s: s.count(", ") >= 2 and len(s.split()) <= 30
                         and '"' not in s and "“" not in s and s.endswith("."))
    if not hit:
        return None
    a, b, _, _ = hit
    parts = [x.strip() for x in text[a:b].rstrip(".").split(", ")]
    parts = [re.sub(r"^(and|but|or|so) ", "", x) for x in parts]
    return text[:a] + " ".join(upper_first(x) + "." for x in parts if x) + text[b:]


def inj_the_result(text, rng):
    return inj_prefix_sentence(["The result? ", "The catch? ", "The answer? "], lower=True)(text, rng)


INJECT = {
    # name: (target tag, fn)
    "em-dash (single)": ("em-dash", _replace_in_sentence(", ", " — ")),
    "em-dash (aside pair)": ("em-dash", inj_dash_pair("—")),
    "en-dash": ("en-dash", _replace_in_sentence(", ", " – ")),
    "dash-parenthetical": ("dash-parenthetical", inj_dash_pair("-")),
    "double-hyphen": ("double-hyphen", _replace_in_sentence(", ", " -- ")),
    "semicolon": ("semicolon", inj_join("; ")),
    "banned-word (swap)": ("banned-word", inj_word_swap),
    "banned-word (really/very)": ("banned-word", inj_intensifier),
    "banned-word (Honestly,)": ("banned-word", inj_prefix_sentence(["Honestly, ", "Basically, "])),
    "banned-phrase (cliche lead)": ("banned-phrase", inj_prefix_sentence(
        ["At the end of the day, ", "Under the hood, ", "Zooming out, ", "At this point, "])),
    "banned-phrase (in order to)": ("banned-phrase", inj_in_order_to),
    "banned-phrase (it's not X, it's Y)": ("banned-phrase", inj_append_sentence(
        ["It's not about speed, it's about control.", "It's not a tooling problem. It's a process problem.",
         "That's not a bug, it's a design choice.", "It's not magic, it's just practice."])),
    "banned-opener": ("banned-opener", inj_prefix_sentence(
        ["Additionally, ", "Moreover, ", "Furthermore, ", "Notably, "], para_start=True)),
    "cleft": ("cleft", inj_prefix_sentence(["What matters is that ", "This is where "],
                                           cond=lambda s: declarative(s) and re.match(r"(I|We|You|They|The|It) ", s) is not None)),
    "meta-framing": ("meta-framing", inj_prefix_sentence(
        ["The key insight is that ", "The main advantage is that ", "The problem is that ",
         "The interesting thing is that "])),
    "evaluative-framing": ("evaluative-framing", inj_append_sentence(
        ["That's the main lesson.", "That's the real takeaway.", "This is the important point."])),
    "question-opener": ("question-opener", inj_prefix_sentence(
        ["Why does this matter? ", "So what happened? ", "What does this mean in practice? "],
        para_start=True, lower=False)),
    "prose-question (The result?)": ("prose-question", inj_the_result),
    "label-colon": ("label-colon", inj_prefix_sentence(
        ["The problem: ", "Bottom line: ", "The result: ", "Short version: "], para_start=True)),
    "colon-inline": ("colon-inline", inj_append_sentence(
        ["It came down to three things: time, money, and patience.",
         "We looked at the usual suspects: cost, speed, and reliability."])),
    "anaphoric-no": ("anaphoric-no", inj_append_sentence(
        ["No setup, no config, no surprises.", "No meetings, no slides, just the work."])),
    "flat-definition": ("flat-definition", inj_append_sentence(
        ["This is a common problem.", "This is a simple fix.", "That is a good sign."])),
    "announcement-register": ("announcement-register", inj_append_sentence(
        ["We'll cover what worked, what didn't, and what we'd change.",
         "Join us live on Thursday to talk it through."], new_para=True)),
    "contraction (expanded)": ("contraction", inj_contraction_expand),
    "smart-quotes": ("smart-quotes", inj_smart_quotes),
    "bold": ("bold", inj_bold),
    "gerund-opener": ("gerund-opener", inj_gerund),
    "past-tense-fragment": ("past-tense-fragment", inj_past_fragment),
    "count-list": ("count-list", inj_prefix_sentence(
        ["There are two reasons for this. ", "Three things changed. "], para_start=True, lower=False)),
    "now-lets-combo": ("now-lets-combo", inj_prefix_sentence(
        ["Now let's look at what happened next. "], para_start=True, lower=False)),
    "paragraph-too-long (merge)": ("paragraph-too-long", inj_merge_paragraphs),
    "long-sentence (join)": ("long-*", inj_join(", and ")),
    "choppy-rhythm (split commas)": ("choppy-rhythm", inj_split_commas),
    "control: neutral sentence": (None, inj_append_sentence(
        ["I looked at it again on Monday.", "We talked about this last week.", "Mark sent me the numbers later."])),
}

# ---------------------------------------------------------------------------
# mechanical fixes: fn(text, spans_of_tag) -> new text or None
# ---------------------------------------------------------------------------


def _apply(text, edits):
    """edits: list of (start, end, replacement); applied right to left."""
    for a, b, r in sorted(edits, key=lambda e: -e[0]):
        text = text[:a] + r + text[b:]
    return text


def _cap_after(text, i):
    j = i
    while j < len(text) and text[j] == " ":
        j += 1
    return j


def fix_dash(rep):
    def f(text, spans):
        edits = []
        for s in spans:
            a, b = s["start"], s["end"]
            while a > 0 and text[a - 1] == " ":
                a -= 1
            while b < len(text) and text[b] == " ":
                b += 1
            if a == 0 or text[a - 1] == "\n":
                continue
            edits.append((a, b, rep))
        return _apply(text, edits) if edits else None
    return f


def fix_chars(mapping):
    def f(text, spans):
        return _apply(text, [(s["start"], s["end"], mapping.get(s["text"], s["text"])) for s in spans])
    return f


def fix_semicolon(text, spans):
    edits = []
    for s in spans:
        a = s["start"]
        j = _cap_after(text, a + 1)
        if j < len(text) and text[j].isalpha():
            edits.append((a, j + 1, ". " + text[j].upper()))
    return _apply(text, edits) if edits else None


def fix_strip_markers(text, spans):
    edits = []
    for s in spans:
        t = s["text"]
        m = re.fullmatch(r"(\*\*|__|\*|_)(.+?)\1", t, re.S)
        if m:
            edits.append((s["start"], s["end"], m.group(2)))
    return _apply(text, edits) if edits else None


def fix_contraction(text, spans):
    edits = []
    for s in spans:
        rep = s["sub"]
        orig = s["text"]
        edits.append((s["start"], s["end"], rep[0].upper() + rep[1:] if orig[0].isupper() else rep))
    return _apply(text, edits)


def fix_delete_lead(text, spans, cond=lambda s: True):
    """Delete the span (+ trailing comma/space) and capitalize what follows;
    only when the span starts a sentence."""
    edits = []
    for s in spans:
        a, b = s["start"], s["end"]
        if not cond(s):
            continue
        before = text[:a].rstrip(" ")
        if before and before[-1] not in ".!?\n" and not before.endswith("**"):
            continue
        while b < len(text) and text[b] in ", :":
            b += 1
        if b < len(text):
            edits.append((a, b + 1, text[b].upper()))
    return _apply(text, edits) if edits else None


DROP_WORDS = {"very", "really", "basically", "suddenly", "surprisingly", "remarkably",
              "deliberately", "honestly"}
WORD_SWAP = {"leverage": "use", "delve": "dig into", "crucial": "important", "showcase": "show",
             "enhance": "improve", "garner": "get", "bolster": "strengthen", "foster": "build",
             "elevate": "improve"}


def fix_banned_word(text, spans):
    edits = []
    for s in spans:
        w = s["text"].lower()
        a, b = s["start"], s["end"]
        if w in DROP_WORDS:
            if b < len(text) and text[b] == ",":
                b += 1
            while b < len(text) and text[b] == " ":
                b += 1
            before = text[:a].rstrip(" ")
            if not before or before[-1] in ".!?\n":
                if b < len(text):
                    edits.append((a, b + 1, text[b].upper()))
            else:
                edits.append((a, b, ""))
        elif w in WORD_SWAP:
            r = WORD_SWAP[w]
            edits.append((a, b, r.capitalize() if s["text"][0].isupper() else r))
    return _apply(text, edits) if edits else None


PHRASE_SWAP = {"in order to": "to", "at this point": "now", "serves as": "is", "stands as": "is",
               "lean on": "rely on", "leaned on": "relied on", "works well": "works",
               "under the hood": "inside"}


def fix_banned_phrase(text, spans):
    edits = []
    for s in spans:
        k = s["text"].lower()
        if k in PHRASE_SWAP:
            r = PHRASE_SWAP[k]
            edits.append((s["start"], s["end"], r.capitalize() if s["text"][0].isupper() else r))
    return _apply(text, edits) if edits else None


def fix_cleft(text, spans):
    edits = []
    for s in spans:
        t = s["text"]
        m = re.match(r"(?i)(is|are|was|were)\s+(?:exactly\s+|really\s+)?what\s+", t)
        if m:
            edits.append((s["start"], s["start"] + m.end(), ""))
    out = _apply(text, edits) if edits else text
    # "What matters is (that) X" at sentence start -> X
    lead = [s for s in rule_spans(out) if s["tag"] == "cleft" and re.match(r"What\s", s["text"])]
    out2 = fix_delete_lead(out, lead) if lead else None
    out = out2 or out
    return out if out != text else None


def fix_meta(text, spans):
    return fix_delete_lead(text, spans)


def fix_label_colon(text, spans):
    return fix_delete_lead(text, [s for s in spans if s["level"] == "span"])


def fix_evaluative(text, spans):
    edits = []
    for s in spans:
        a = s["start"]
        e = re.compile(r"[.!?](?=\s|$)").search(text, s["end"])
        if not e:
            continue
        sent = text[a:e.end()]
        if len(sent.split()) <= 8:
            b = e.end()
            while b < len(text) and text[b] == " ":
                b += 1
            edits.append((a, b, ""))
    return _apply(text, edits) if edits else None


def fix_dash_paren(text, spans):
    edits = []
    for s in spans:
        m = re.fullmatch(r"\s*-\s+(.*?)\s+-\s*", s["text"])
        if m:
            edits.append((s["start"], s["end"], ", " + m.group(1) + ", "))
    return _apply(text, edits) if edits else None


def fix_now_lets(text, spans):
    return _apply(text, [(s["start"], s["end"], "Let's") for s in spans])


def fix_paragraph(text, spans):
    edits = []
    for s in spans:
        ss = sentence_spans(text[s["start"]:s["end"]])
        if len(ss) < 4:
            continue
        cut = s["start"] + ss[len(ss) // 2][0]
        edits.append((cut, cut, "\n\n"))
    out = _apply(text, edits) if edits else None
    if out:
        out = re.sub(r" +\n\n", "\n\n", out)
    return out


def fix_emoji(text, spans):
    edits = []
    for s in spans:
        b = s["end"]
        while b < len(text) and text[b] in "️ ":
            b += 1
        edits.append((s["start"], b, ""))
    return _apply(text, edits)


FIX = {
    # name: (tag, fn)
    "em-dash -> hyphen": ("em-dash", fix_dash(" - ")),
    "em-dash -> comma": ("em-dash", fix_dash(", ")),
    "en-dash -> hyphen": ("en-dash", fix_chars({"–": "-"})),
    "smart-quotes -> straight": ("smart-quotes", fix_chars({"‘": "'", "’": "'", "“": '"', "”": '"'})),
    "double-hyphen -> hyphen": ("double-hyphen", fix_chars({"--": "-"})),
    "semicolon -> period": ("semicolon", fix_semicolon),
    "bold -> plain": ("bold", fix_strip_markers),
    "italic -> plain": ("italic", fix_strip_markers),
    "contraction (stylint autofix)": ("contraction", fix_contraction),
    "banned-opener -> drop": ("banned-opener", lambda t, sp: fix_delete_lead(t, sp)),
    "banned-word -> drop/swap": ("banned-word", fix_banned_word),
    "banned-phrase -> swap": ("banned-phrase", fix_banned_phrase),
    "cleft -> drop 'is what'/'What X is'": ("cleft", fix_cleft),
    "meta-framing -> drop lead": ("meta-framing", fix_meta),
    "label-colon -> drop label": ("label-colon", fix_label_colon),
    "evaluative-framing -> drop recap": ("evaluative-framing", fix_evaluative),
    "dash-parenthetical -> commas": ("dash-parenthetical", fix_dash_paren),
    "now-lets-combo -> Let's": ("now-lets-combo", fix_now_lets),
    "paragraph-too-long -> split": ("paragraph-too-long", fix_paragraph),
    "emoji-bullet -> drop": ("emoji-bullet", fix_emoji),
}

# ---------------------------------------------------------------------------


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def stats(xs):
    if not xs:
        return {"n": 0}
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    return {"n": n, "mean": round(m, 4), "se": round(sd / math.sqrt(n), 4),
            "median": round(sorted(xs)[n // 2], 4),
            "frac_gt_0.03": round(sum(1 for x in xs if x > 0.03) / n, 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-human", type=int, default=300)
    ap.add_argument("--max-fix-docs", type=int, default=800)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--token-budget", type=int, default=8192)
    ap.add_argument("--mem-gb", type=float, default=3.5)
    ap.add_argument("--dry", action="store_true", help="no GPU: fake scores, for testing injections")
    a = ap.parse_args()
    rng = random.Random(a.seed)

    if a.dry:
        class _Fake:
            def score(self, texts):
                return [0.0 for _ in texts]
        sc, torch = _Fake(), None
    else:
        import torch
        from gpu_score import GpuScorer
        total = torch.cuda.get_device_properties(0).total_memory
        torch.cuda.set_per_process_memory_fraction(min(1.0, a.mem_gb * 2**30 / total))
        sc = GpuScorer(token_budget=a.token_budget, max_batch=32, compile=False)
    t0 = time.time()

    # --- low-slop human pool -------------------------------------------------
    pool = []
    for r in load(DATA / "human_targets_all.jsonl"):
        t = r["text"]
        w = len(t.split())
        if float(r.get("slop") or 1) < 0.05 and 150 <= w <= 600 and len(paragraphs(t)) >= 2:
            pool.append(r)
    rng.shuffle(pool)
    cand = pool[:900]
    base = sc.score([r["text"] for r in cand])
    human = [(r, s) for r, s in zip(cand, base) if s < 0.05][: a.n_human]
    print(f"human pool {len(pool)}, low-slop picked {len(human)} "
          f"(src {Counter(r['source'] for r, _ in human)})", file=sys.stderr, flush=True)

    inj_rows, jobs = [], []
    for name, (tag, fn) in INJECT.items():
        for r, s0 in human:
            text = r["text"]
            new = fn(text, random.Random(zlib.crc32(f"{name}|{r['id']}".encode())))
            if not new or new == text:
                continue
            if tag:
                if tag == "long-*":
                    c0 = sum(count_tag(text, t) for t in ("long-sentence", "long-clause-likely", "long-list-likely"))
                    c1 = sum(count_tag(new, t) for t in ("long-sentence", "long-clause-likely", "long-list-likely"))
                else:
                    c0, c1 = count_tag(text, tag), count_tag(new, tag)
                if c1 <= c0:
                    continue
            jobs.append((name, tag, r["id"], s0, new))
    scores = sc.score([j[4] for j in jobs])
    with open(DATA / "rule_sensitivity_inject.jsonl", "w", encoding="utf-8") as fo:
        for (name, tag, rid, s0, new), s1 in zip(jobs, scores):
            row = {"exp": name, "tag": tag, "id": rid, "score0": round(s0, 4), "score1": round(s1, 4),
                   "delta": round(s1 - s0, 4), "text": new}
            inj_rows.append(row)
            fo.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"inject: {len(jobs)} scored, {time.time() - t0:.0f}s", file=sys.stderr, flush=True)

    # --- AI drafts: fixes ----------------------------------------------------
    ai = []
    for f in ("eval/inputs.jsonl", "eval/inputs_frontier.jsonl", "draft_pool.jsonl", "pipeline_posts.jsonl"):
        for r in load(DATA / f):
            ai.append({"id": f"{f}:{r.get('id')}", "text": r["text"]})
    spans = [rule_spans(r["text"]) for r in ai]
    fix_jobs = []
    for name, (tag, fn) in FIX.items():
        docs = [(r, [s for s in sp if s["tag"] == tag]) for r, sp in zip(ai, spans)]
        docs = [(r, sp) for r, sp in docs if sp]
        rng.shuffle(docs)
        for r, sp in docs[: a.max_fix_docs]:
            new = fn(r["text"], sp)
            if not new or new == r["text"]:
                continue
            if count_tag(new, tag) >= len(sp):
                continue
            fix_jobs.append((name, tag, r, len(sp) - count_tag(new, tag), new))
    need = sorted({id(j[2]) for j in fix_jobs})
    by_id = {id(r): r for r in ai}
    orig_texts = [by_id[i]["text"] for i in need]
    orig_scores = dict(zip(need, sc.score(orig_texts)))
    fixed_scores = sc.score([j[4] for j in fix_jobs])
    fix_rows = []
    with open(DATA / "rule_sensitivity_fix.jsonl", "w", encoding="utf-8") as fo:
        for (name, tag, r, nfixed, new), s1 in zip(fix_jobs, fixed_scores):
            s0 = orig_scores[id(r)]
            row = {"exp": name, "tag": tag, "id": r["id"], "n_fixed": nfixed, "score0": round(s0, 4),
                   "score1": round(s1, 4), "drop": round(s0 - s1, 4)}
            fix_rows.append(row)
            fo.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"fix: {len(fix_jobs)} scored, {time.time() - t0:.0f}s", file=sys.stderr, flush=True)

    # --- fire rates from step 2 ---------------------------------------------
    fire = {}
    for key, files in {"ai": ["rule_spans_eval_inputs.jsonl", "rule_spans_eval_frontier.jsonl",
                              "rule_spans_draft_pool.jsonl", "rule_spans_pipeline_posts.jsonl"],
                       "human": ["rule_spans_human2000.jsonl"]}.items():
        docs, words, c_docs, c_spans = 0, 0, Counter(), Counter()
        for f in files:
            p = DATA / f
            if not p.exists():
                continue
            for r in load(p):
                docs += 1
                words += len(r["text"].split())
                for t in {s["tag"] for s in r["rule_spans"]}:
                    c_docs[t] += 1
                for s in r["rule_spans"]:
                    c_spans[s["tag"]] += 1
        fire[key] = {"docs": docs, "words": words,
                     "doc_rate": {t: round(v / docs, 4) for t, v in c_docs.items()},
                     "per_1k_words": {t: round(1000 * v / words, 3) for t, v in c_spans.items()}}

    summ = {
        "human_n": len(human),
        "inject": {k: stats([r["delta"] for r in inj_rows if r["exp"] == k]) for k in INJECT},
        "fix": {k: {**stats([r["drop"] for r in fix_rows if r["exp"] == k]),
                    "mean_n_fixed": round(sum(r["n_fixed"] for r in fix_rows if r["exp"] == k)
                                          / max(1, sum(1 for r in fix_rows if r["exp"] == k)), 2),
                    "mean_score0": round(sum(r["score0"] for r in fix_rows if r["exp"] == k)
                                         / max(1, sum(1 for r in fix_rows if r["exp"] == k)), 3)}
                for k in FIX},
        "fire": fire,
        "gpu_max_mem_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2) if torch else None,
        "seconds": round(time.time() - t0),
    }
    out_name = "rule_sensitivity_summary_dry.json" if a.dry else "rule_sensitivity_summary.json"
    (DATA / out_name).write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: summ[k] for k in ("human_n", "gpu_max_mem_gb", "seconds")}), file=sys.stderr)


if __name__ == "__main__":
    main()
