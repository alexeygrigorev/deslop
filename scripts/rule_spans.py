"""Character-span labels from stylint's rules (Highlighter v2, step 3).

stylint reports findings per line (or per paragraph start line). This module
re-runs the same rules - importing stylint's own regexes, word/phrase tables,
exception tables and helper functions - but keeps character offsets, so every
localizable finding becomes {start, end, text, tag, level, sub, line}.

  level   span    - the regex/word/phrase match itself (token or phrase)
          sentence, sentence-run, paragraph, paragraph-run, line, block, file
  sub     the pattern label / banned word / register name (for analysis)
  line    the line stylint attributes the finding to (for sync checks)

The markdown walk mirrors stylint.lint.check_page (code fences, headings,
lists, quotes, tables, HTML, label lines, paragraphs). `lint_compare()` runs
stylint's own check_page on the same text and reports which (line, tag)
findings we did or did not reproduce, so drift shows up immediately.

Not localized: slop-score (document-level detector output) and slop-trigger
(the detector's own occlusion, not a rule; circular as a label).

CLI:
  python rule_spans.py IN.jsonl OUT.jsonl [--field text] [--stylint ~/deslop/stylint]
      [--nlp] [--compare] [--sample N --seed S]
Library:
  from rule_spans import rule_spans; rule_spans(text) -> list[dict]
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path


def _import_stylint(path: str | None = None):
    for cand in (path, os.environ.get("STYLINT_SRC"), "~/deslop/stylint", "/deslop/stylint"):
        if cand:
            p = Path(cand).expanduser()
            if (p / "stylint" / "patterns.py").is_file() and str(p) not in sys.path:
                sys.path.insert(0, str(p))
                break


_import_stylint()
from stylint import patterns as P  # noqa: E402
from stylint.tags import Tag  # noqa: E402
from stylint import text as T  # noqa: E402

UNLOCALIZED = {
    "slop-score": "document-level detector score, no rule span",
    "slop-trigger": "the detector's own occlusion output, not a rule (circular as a label)",
}

# ---------------------------------------------------------------------------
# Offset-preserving string transforms
# ---------------------------------------------------------------------------


class Mapped:
    """A derived string plus, per char, its offset in the document."""

    __slots__ = ("s", "m")

    def __init__(self, s: str, m: list[int]):
        self.s = s
        self.m = m

    def doc_span(self, a: int, b: int) -> tuple[int, int]:
        a = max(0, min(a, len(self.s) - 1))
        b = max(a + 1, min(b, len(self.s)))
        return self.m[a], self.m[b - 1] + 1


def _strip_links(x: Mapped) -> Mapped:
    out, m, pos = [], [], 0
    for mt in P.LINK_RE.finditer(x.s):
        out.append(x.s[pos:mt.start()]); m.extend(x.m[pos:mt.start()])
        out.append(mt.group(1)); m.extend(x.m[mt.start(1):mt.end(1)])
        pos = mt.end()
    out.append(x.s[pos:]); m.extend(x.m[pos:])
    return Mapped("".join(out), m)


_CODE_RE = re.compile(r"`[^`]*`")


def _strip_code(x: Mapped) -> Mapped:
    out, m, pos = [], [], 0
    for mt in _CODE_RE.finditer(x.s):
        out.append(x.s[pos:mt.start()]); m.extend(x.m[pos:mt.start()])
        pos = mt.end()
    out.append(x.s[pos:]); m.extend(x.m[pos:])
    return Mapped("".join(out), m)


def plain_of(x: Mapped) -> Mapped:
    """== stylint strip_inline_code(strip_link_urls(s)), with offsets."""
    return _strip_code(_strip_links(x))


def _dq_regions(s: str) -> list[tuple[int, int]]:
    return [mt.span() for mt in re.finditer(r'"[^"]*"', s)] + \
           [mt.span() for mt in re.finditer(r"“[^”]*”", s)]


def _in_regions(a: int, b: int, regions) -> bool:
    return any(ra <= a and b <= rb for ra, rb in regions)


def _overlaps(a: int, b: int, regions) -> bool:
    return any(a < rb and ra < b for ra, rb in regions)


# ---------------------------------------------------------------------------
# Sentences with offsets (mirrors stylint.text.split_sentences)
# ---------------------------------------------------------------------------


def sentence_spans(s: str) -> list[tuple[int, int]]:
    """Sentence (start, end) in s, end includes the terminal punctuation.
    Abbreviations and inline code are masked (same length) so they never
    split, as in stylint's split_sentences."""
    masked = _CODE_RE.sub(lambda mt: " " * len(mt.group()), s)
    masked = P.ABBREVIATION_RE.sub(lambda mt: "a" * len(mt.group()), masked)
    spans, pos = [], 0
    for mt in P.SENTENCE_END_RE.finditer(masked):
        spans.append((pos, mt.end()))
        pos = mt.end()
    spans.append((pos, len(masked)))
    out = []
    for a, b in spans:
        seg = s[a:b]
        if not seg.strip() or not masked[a:b].strip(" .!?"):
            continue
        lead = len(seg) - len(seg.lstrip())
        trail = len(seg) - len(seg.rstrip())
        out.append((a + lead, b - trail))
    return out


def _aligned(stylint_sents: list[str], spans: list[tuple[int, int]], s: str):
    """Pair stylint's sentence strings (for decisions) with our spans."""
    if len(stylint_sents) == len(spans):
        return list(zip(stylint_sents, spans))
    return [(s[a:b].rstrip(".!?"), (a, b)) for a, b in spans]


# ---------------------------------------------------------------------------
# Span collector
# ---------------------------------------------------------------------------


class Collector:
    def __init__(self, text: str):
        self.text = text
        self.spans: list[dict] = []
        self._seen = set()

    def add(self, a: int, b: int, tag, level: str, line: int | None, sub: str | None = None):
        tag = tag.value if isinstance(tag, Tag) else tag
        while a < b and self.text[a] in " \t\n":
            a += 1
        while b > a and self.text[b - 1] in " \t\n":
            b -= 1
        if b <= a:
            return
        key = (a, b, tag, sub)
        if key in self._seen:
            return
        self._seen.add(key)
        self.spans.append({"start": a, "end": b, "text": self.text[a:b], "tag": tag,
                           "level": level, "sub": sub, "line": line})

    def addm(self, x: Mapped, a: int, b: int, tag, level, line, sub=None):
        if b <= a or not x.s:
            return
        da, db = x.doc_span(a, b)
        self.add(da, db, tag, level, line, sub)


_LEAD_PUNCT = re.compile(r"^(?:[.!?:]\s+)")


def _trim_lead(s: str, a: int, b: int) -> int:
    mt = _LEAD_PUNCT.match(s[a:b])
    return a + mt.end() if mt else a


# ---------------------------------------------------------------------------
# Line-level rules (check_markdown_line, check_prose_line, check_banned_line,
# check_register_line)
# ---------------------------------------------------------------------------

_BOLD_PAIR = re.compile(r"\*\*(?=\S)(.+?)\*\*|__(?=\S)(.+?)__")


def markdown_line(c: Collector, line: Mapped, plain: Mapped, ln: int):
    raw = line.s
    if "**" in plain.s or "__" in plain.s:
        hits = list(_BOLD_PAIR.finditer(plain.s))
        if hits:
            for mt in hits:
                c.addm(plain, mt.start(), mt.end(), Tag.BOLD, "span", ln)
        else:
            for mt in re.finditer(r"\*\*|__", plain.s):
                c.addm(plain, mt.start(), mt.end(), Tag.BOLD, "span", ln)
    for mt in P.ITALIC_RE.finditer(plain.s):
        c.addm(plain, mt.start(), mt.end(), Tag.ITALIC, "span", ln)
    if raw.strip() == "---":
        c.addm(line, 0, len(raw), Tag.HR, "line", ln)
    for i, ch in enumerate(raw):
        if ch == "—":
            c.addm(line, i, i + 1, Tag.EM_DASH, "span", ln)
        elif ch == "–":
            c.addm(line, i, i + 1, Tag.EN_DASH, "span", ln)
    mt = P.EMOJI_BULLET_RE.match(raw)
    if mt:
        c.addm(line, mt.end() - 1, mt.end(), Tag.EMOJI_BULLET, "span", ln)
    if not raw.lstrip().startswith("|"):
        for mt in P.DOUBLE_HYPHEN_RE.finditer(plain.s):
            c.addm(plain, mt.start(), mt.end(), Tag.DOUBLE_HYPHEN, "span", ln)
    if not P.LIST_ITEM_RE.match(raw):
        for mt in P.DASH_PARENTHETICAL_RE.finditer(plain.s):
            # drop the anchor letters: span is "- aside -"
            c.addm(plain, mt.start() + 1, mt.end() - 1, Tag.DASH_PARENTHETICAL, "span", ln)
    for i, ch in enumerate(raw):
        if ch in P.SMART_QUOTES:
            c.addm(line, i, i + 1, Tag.SMART_QUOTES, "span", ln)
    if not raw.lstrip().startswith("<"):
        for mt in P.QUOTE_PUNCTUATION_RE.finditer(plain.s):
            c.addm(plain, mt.start(), mt.end(), Tag.QUOTE_PUNCTUATION, "span", ln)
    for mt in P.LINK_RE.finditer(raw):
        if "`" in mt.group(1):
            c.addm(line, mt.start(), mt.end(), Tag.BACKTICKS_IN_LINK, "span", ln)
    is_html = raw.lstrip().startswith("<")
    is_table = raw.lstrip().startswith("|")
    if not is_html and not is_table:
        for mt in re.finditer(r"\bhttps?://\S*", plain.s):
            if P.BARE_URL_RE.match(plain.s, mt.start()):
                c.addm(plain, mt.start(), mt.end(), Tag.BARE_URL, "span", ln)
    if not is_html:
        for mt in re.finditer(r"<https?://[^>\s]*>?", raw):
            c.addm(line, mt.start(), mt.end(), Tag.ANGLE_URL, "span", ln)


def prose_line(c: Collector, plain: Mapped, ln: int, author: str, is_list_lead_in: bool):
    s = plain.s
    dq = _dq_regions(s)
    if author:
        for mt in re.finditer(re.escape(author), s):
            if not _in_regions(mt.start(), mt.end(), dq):
                c.addm(plain, mt.start(), mt.end(), Tag.THIRD_PERSON, "span", ln)
    for mt in P.ANAPHORIC_NO_RE.finditer(s):
        a = _trim_lead(s, mt.start(), mt.end())
        # extend to the end of the fragment (next sentence end)
        e = re.compile(r"[.!?](?=\s|$)").search(s, mt.end())
        c.addm(plain, a, e.end() if e else len(s), Tag.ANAPHORIC_NO, "span", ln)
    for i, ch in enumerate(s):
        if ch == ";":
            c.addm(plain, i, i + 1, Tag.SEMICOLON, "span", ln)
    for mt in P.THIS_IS_WHAT_ABOUT_RE.finditer(s):
        c.addm(plain, mt.start(), mt.end(), Tag.CLEFT, "span", ln, "this is what X is about")
    for rx, hint in P.EXTRA_CLEFT_RES:
        for mt in rx.finditer(s):
            if _overlaps(mt.start(), mt.end(), dq):
                continue
            c.addm(plain, _trim_lead(s, mt.start(), mt.end()), mt.end(), Tag.CLEFT, "span", ln,
                   hint.split(";")[0])
    for mt in P.PSEUDO_CLEFT_MADE_RE.finditer(s):
        c.addm(plain, mt.start(), mt.end(), Tag.CLEFT, "span", ln, "X is what made it Y")
    for mt in P.META_FRAMING_RE.finditer(s):
        c.addm(plain, mt.start(), mt.end(), Tag.META_FRAMING, "span", ln)
    for rx in (P.FLAT_DEFINITION_RE, P.FLAT_DEFINITION_DEMO_RE):
        for mt in rx.finditer(s):
            c.addm(plain, _trim_lead(s, mt.start(), mt.end()), mt.end(), Tag.FLAT_DEFINITION, "span", ln)
    for a, b in sentence_spans(s):
        for mt in P.REPEATED_AND_RE.finditer(s[a:b]):
            c.addm(plain, a + mt.start(), a + mt.end(), Tag.REPEATED_AND, "span", ln)
    for rx, repl in P.CONTRACTION_RES:
        for mt in rx.finditer(s):
            if T.contraction_is_stranded(s, mt.start(), mt.end()):
                continue
            if (is_list_lead_in and repl.lower().endswith("'ll")
                    and s[mt.end():].strip() == ":"):
                continue
            c.addm(plain, mt.start(), mt.end(), Tag.CONTRACTION, "span", ln, repl)
    for mt in P.NOW_LETS_COMBO_RE.finditer(s):
        c.addm(plain, mt.start(1), mt.end(1), Tag.NOW_LETS_COMBO, "span", ln)
    return [(plain, mt.start(1), mt.end(1), ln) for mt in P.NOW_LETS_OPENER_RE.finditer(s)]


def banned_line(c: Collector, line: Mapped, plain: Mapped, ln: int):
    s = plain.s
    low = s.lower()
    for word in P.BANNED_WORDS:
        hits = list(P.WORD_RES[word].finditer(s))
        if not hits:
            continue
        exc = P.WORD_EXCEPTION_RES.get(word)
        if exc is not None:
            allowed = [mt.span() for mt in exc.finditer(s)]
            hits = [mt for mt in hits if not _in_regions(mt.start(), mt.end(), allowed)]
        for mt in hits:
            c.addm(plain, mt.start(), mt.end(), Tag.BANNED_WORD, "span", ln, word)
    for phrase in P.BANNED_PHRASES:
        i = low.find(phrase)
        while i >= 0:
            c.addm(plain, i, i + len(phrase), Tag.BANNED_PHRASE, "span", ln, phrase)
            i = low.find(phrase, i + 1)
    for label, (rx, _hint) in P.BANNED_PHRASE_PATTERNS.items():
        hits = list(rx.finditer(s))
        if not hits:
            continue
        exc = P.PHRASE_EXCEPTION_RES.get(label)
        if exc is not None:
            allowed = [mt.span() for mt in exc.finditer(s)]
            hits = [mt for mt in hits if not _in_regions(mt.start(), mt.end(), allowed)]
        tag = Tag.ABSTRACT_SUBJECT if label in P.ABSTRACT_SUBJECT_LABELS else Tag.BANNED_PHRASE
        for mt in hits:
            c.addm(plain, _trim_lead(s, mt.start(), mt.end()), mt.end(), tag, "span", ln, label)
    mt = P.OPENER_RE.match(line.s)
    if mt:
        c.addm(line, mt.start(1), mt.end(1), Tag.BANNED_OPENER, "span", ln, mt.group(1))


def register_line(c: Collector, plain: Mapped, ln: int):
    for name, rx, _hint in P.REGISTER_PATTERNS:
        for mt in rx.finditer(plain.s):
            c.addm(plain, _trim_lead(plain.s, mt.start(), mt.end()), mt.end(),
                   Tag.ANNOUNCEMENT_REGISTER, "span", ln, name)


# ---------------------------------------------------------------------------
# Paragraph-level rules (check_paragraph, check_evaluative_framing,
# check_register_paragraph)
# ---------------------------------------------------------------------------


def paragraph_rules(c: Collector, para: list[tuple[int, Mapped]], allow_questions: bool):
    start_line = para[0][0]
    # joined_raw = " ".join(stripped lines); the joining space maps to the
    # previous line's last char + 1 (the newline).
    s_parts, m_parts = [], []
    for k, (_, lm) in enumerate(para):
        if k:
            s_parts.append(" ")
            m_parts.append(para[k - 1][1].m[-1] + 1 if para[k - 1][1].m else lm.m[0])
        s_parts.append(lm.s)
        m_parts.extend(lm.m)
    joined_raw = Mapped("".join(s_parts), m_parts)
    joined = plain_of(joined_raw)
    s = joined.s
    if not s.strip():
        return
    sents = _aligned(T.split_sentences(s), sentence_spans(s), s)
    para_span = (0, len(s))
    dq = _dq_regions(s)

    # prose-question: localize to the sentence(s) carrying '?'
    sdq = [mt.span() for mt in re.finditer(r'"[^"]*"', s)]  # straight quotes only, as stylint
    if "?" in T.strip_double_quoted(s) and not allow_questions:
        hit = False
        for a, b in sentence_spans(s):
            q = [i for i in range(a, min(b + 1, len(s))) if s[i] == "?" and not _in_regions(i, i + 1, sdq)]
            if q:
                hit = True
                c.addm(joined, a, max(b, q[-1] + 1), Tag.PROSE_QUESTION, "sentence", start_line)
        if not hit:  # stray '?' outside any sentence (e.g. mojibake bullets)
            for i, ch in enumerate(s):
                if ch == "?" and not _in_regions(i, i + 1, sdq):
                    c.addm(joined, i, i + 1, Tag.PROSE_QUESTION, "span", start_line, "stray-?")

    n_sent = T.count_sentences(s)
    if n_sent > P.PARAGRAPH_MAX_SENTENCES:
        c.addm(joined, *para_span, Tag.PARAGRAPH_TOO_LONG, "paragraph", start_line, str(n_sent))

    for sent, (a, b) in sents:
        wc = T.count_words(sent)
        commas = sent.count(",")
        too_long = wc > P.SENTENCE_MAX_WORDS
        if too_long and commas > 0:
            shape = T.classify_long_with_commas(sent)
            if shape == "list":
                c.addm(joined, a, b, Tag.LONG_LIST_LIKELY, "sentence", start_line, str(wc))
            elif shape != "inline-ok":
                c.addm(joined, a, b, Tag.LONG_CLAUSE_LIKELY, "sentence", start_line, str(wc))
        elif too_long:
            c.addm(joined, a, b, Tag.LONG_SENTENCE, "sentence", start_line, str(wc))
        elif commas > P.SENTENCE_MAX_COMMAS:
            c.addm(joined, a, b, Tag.MANY_COMMAS, "sentence", start_line, str(commas))
        if P.COLON_INLINE_LIST_RE.search(sent):
            seg = s[a:b]
            mt = P.COLON_INLINE_LIST_RE.search(seg) or P.COLON_INLINE_LIST_RE.search(seg.rstrip(".!?"))
            if mt:
                c.addm(joined, a + mt.start(), a + mt.end(), Tag.COLON_INLINE, "span", start_line)
            else:
                c.addm(joined, a, b, Tag.COLON_INLINE, "sentence", start_line)

    # parallel sentences
    pref = [" ".join(x.split()[:2]).lower() if len(x.split()) >= 2 else "" for x, _ in sents]
    rs = 0
    for i in range(1, len(pref) + 1):
        same = i < len(pref) and pref[i] and pref[i] == pref[rs]
        if not same:
            if i - rs >= P.PARALLEL_SENTENCE_MIN_RUN and pref[rs]:
                c.addm(joined, sents[rs][1][0], sents[i - 1][1][1], Tag.PARALLEL_SENTENCES,
                       "sentence-run", start_line, pref[rs])
            rs = i

    # choppy rhythm (stylint counts inline code as one word)
    rh_src = _strip_links(joined_raw)
    rh_masked = _CODE_RE.sub(lambda mt: "X" * len(mt.group()), rh_src.s)
    rh_spans = sentence_spans(rh_masked)
    rh_sents = [x for x in T.split_sentences(re.sub(r"`[^`]*`", " INLINECODE ", rh_src.s))
                if x.replace("INLINECODE", "").strip(" .,;:!?")]
    rh_spans = [(a, b) for a, b in rh_spans if re.sub(r"X{2,}", "", rh_masked[a:b]).strip(" .,;:!?")]
    if len(rh_spans) == len(rh_sents):
        wcs = [T.count_words(x) for x in rh_sents]
    else:
        wcs = [T.count_words(rh_masked[a:b]) for a, b in rh_spans]
        rh_sents = [rh_masked[a:b] for a, b in rh_spans]
    flagged = set()
    i = 0
    while i < len(wcs):
        if wcs[i] > P.CHOPPY_SENTENCE_MAX_WORDS:
            i += 1
            continue
        j = i
        while j < len(wcs) and wcs[j] <= P.CHOPPY_SENTENCE_MAX_WORDS:
            j += 1
        run = wcs[i:j]
        pair = any(x <= P.CHOPPY_PAIR_MAX_WORDS and y <= P.CHOPPY_PAIR_MAX_WORDS for x, y in zip(run, run[1:]))
        if len(run) >= P.CHOPPY_SENTENCE_MIN_RUN or pair:
            flagged.update(range(i, j))
            c.addm(rh_src, rh_spans[i][0], rh_spans[j - 1][1], Tag.CHOPPY_RHYTHM, "sentence-run",
                   start_line, "short-run")
        i = j
    for i in range(len(wcs) - 1):
        if wcs[i] <= P.MERGE_SHORT_MAX_WORDS and wcs[i + 1] > P.CHOPPY_SENTENCE_MAX_WORDS and i not in flagged:
            c.addm(rh_src, rh_spans[i][0], rh_spans[i][1], Tag.CHOPPY_RHYTHM, "sentence",
                   start_line, "merge-short")

    # label fragment
    if len(sents) >= 2:
        for sent, (a, b) in sents:
            words = sent.split()
            if not 1 <= len(words) <= P.FRAGMENT_MAX_WORDS:
                continue
            first = words[0].lower().strip(T._FRAGMENT_STRIP)
            is_abs = first in P.FRAGMENT_DETERMINERS and any(
                w.lower().strip(T._FRAGMENT_STRIP) in P.FRAGMENT_ABSTRACT_NOUNS for w in words[1:])
            if (is_abs or first in P.FRAGMENT_WH) and T.is_verbless_fragment(sent):
                c.addm(joined, a, b, Tag.LABEL_FRAGMENT, "sentence", start_line)

    if len(sents) >= 3:
        a, b = sents[0][1]
        mt = P.COUNT_LIST_LEAD_RE.search(s[a:b])
        if mt:
            c.addm(joined, a + mt.start(), a + mt.end(), Tag.COUNT_LIST, "span", start_line)

    if P.LABEL_COLON_OPENER_RE.match(s):
        label = s.split(":", 1)[0].strip().lower()
        if label not in P.CALLOUT_LABELS:
            c.addm(joined, 0, s.index(":") + 1, Tag.LABEL_COLON, "span", start_line)
    mt = P.PARAGRAPH_QUESTION_OPENER_RE.match(s)
    if mt:
        c.addm(joined, mt.start(), mt.end(), Tag.QUESTION_OPENER, "span", start_line)

    # across-line banned phrases / patterns / clefts / register: only when no
    # single line matched (stylint dedupes the same way)
    line_plains = [plain_of(lm).s for _, lm in para]
    low = s.lower()
    for phrase in P.BANNED_PHRASES:
        if phrase in low and not any(phrase in lp.lower() for lp in line_plains):
            i = low.find(phrase)
            c.addm(joined, i, i + len(phrase), Tag.BANNED_PHRASE, "span", start_line, phrase)
    for label, (rx, _h) in P.BANNED_PHRASE_PATTERNS.items():
        mt = rx.search(s)
        if mt and not any(rx.search(lp) for lp in line_plains):
            c.addm(joined, _trim_lead(s, mt.start(), mt.end()), mt.end(), Tag.BANNED_PHRASE, "span",
                   start_line, label)
    for rx, hint in ((P.THIS_IS_WHAT_ABOUT_RE, "this is what X is about"),
                     (P.PSEUDO_CLEFT_MADE_RE, "X is what made it Y"),
                     *((r, h.split(";")[0]) for r, h in P.EXTRA_CLEFT_RES)):
        if rx.search(T.strip_double_quoted(s)) and not any(rx.search(lp) for lp in line_plains):
            for mt in rx.finditer(s):
                if not _overlaps(mt.start(), mt.end(), dq):
                    c.addm(joined, _trim_lead(s, mt.start(), mt.end()), mt.end(), Tag.CLEFT, "span",
                           start_line, hint)
                    break
    for name, rx, _h in P.REGISTER_PATTERNS:
        mt = rx.search(s)
        if mt and not any(rx.search(lp) for lp in line_plains):
            c.addm(joined, _trim_lead(s, mt.start(), mt.end()), mt.end(), Tag.ANNOUNCEMENT_REGISTER,
                   "span", start_line, name)

    # gerund opener: the participial phrase up to its comma
    lstripped = len(s) - len(s.lstrip())
    hits = []
    mt = P.GERUND_LINE_START_RE.match(s[lstripped:])  # ^-anchored
    if mt and mt.group(1).lower() not in P.GERUND_NOUN_EXCEPTIONS:
        hits.append((lstripped, mt))
    hits += [(0, mt) for mt in P.GERUND_MIDLINE_RE.finditer(s) if mt.group(1).lower() not in P.GERUND_NOUN_EXCEPTIONS]
    for off, mt in hits:
        comma = s.rfind(",", off + mt.start(1), off + mt.end())
        c.addm(joined, off + mt.start(1), comma + 1 if comma > 0 else off + mt.end(1), Tag.GERUND_OPENER,
               "span", start_line, mt.group(1))

    for mt in P.PAST_TENSE_FRAGMENT_RE.finditer(s):
        c.addm(joined, mt.start(1), mt.end(), Tag.PAST_TENSE_FRAGMENT, "sentence", start_line, mt.group(1))

    # evaluative framing (sentence-initial label, quotes excluded)
    for a, b in sentence_spans(s):
        if _overlaps(a, a + 1, dq):
            continue
        mt = P.EVALUATIVE_FRAMING_RE.match(s[a:b])  # pattern is ^-anchored: match the sentence
        if mt:
            c.addm(joined, a, a + mt.end(), Tag.EVALUATIVE_FRAMING, "span", start_line)
    return joined, len(sents)


# ---------------------------------------------------------------------------
# Markdown walk (mirrors stylint.lint.check_page)
# ---------------------------------------------------------------------------


_LINEBREAK_RE = re.compile("\r\n|[\n\r\v\f\x1c\x1d\x1e\x85  ]")


def rule_spans(text: str, author_name: str = "Alexey", nlp: bool = False) -> list[dict]:
    c = Collector(text)
    # same line breaks as str.splitlines() (what check_page uses)
    raw_lines, starts, pos = [], [], 0
    for mt in _LINEBREAK_RE.finditer(text):
        raw_lines.append(text[pos:mt.start()]); starts.append(pos)
        pos = mt.end()
    if pos < len(text):
        raw_lines.append(text[pos:]); starts.append(pos)

    def LM(i: int) -> Mapped:
        return Mapped(raw_lines[i], list(range(starts[i], starts[i] + len(raw_lines[i]))))

    def LMs(i: int) -> Mapped:  # stripped line
        L = raw_lines[i]
        a = len(L) - len(L.lstrip())
        b = len(L.rstrip())
        return Mapped(L[a:b], list(range(starts[i] + a, starts[i] + b)))

    first = 0
    if text.startswith("---\n"):
        parts = text.split("---\n", 2)
        if len(parts) == 3:
            first = parts[0].count("\n") + parts[1].count("\n") + 2
            if parts[2] and not parts[2].startswith("\n"):
                c.addm(LM(first - 1), 0, 3, Tag.FRONTMATTER_BLANK, "line", first + 1)

    in_code = False
    code_lang = ""
    prev_code_end = None
    code_start = None
    code_count = 0
    last_heading = None
    seen_prose = False
    prev_blank = False
    bq_start = None
    bq_count = 0
    pending_label = None
    allow_q = False
    skip_lead = False
    prev_kind = "start"
    para: list[tuple[int, Mapped, int]] = []
    paragraphs: list[tuple[list[int], int]] = []  # (line idx list, n_sent) for dense runs
    list_block: list[tuple[int, int]] = []
    now_lets = []
    flush = {"multi": None, "thisis": None}

    def is_list_lead_in(i):
        if not raw_lines[i].rstrip().endswith(":"):
            return False
        j = i + 1
        while j < len(raw_lines) and not raw_lines[j].strip():
            j += 1
        return j < len(raw_lines) and P.LIST_RE.match(raw_lines[j]) is not None

    def flush_list():
        if len(list_block) >= 3:
            short = []
            for i, ln in list_block:
                lm = LMs(i)
                item = Mapped(P.LIST_ITEM_RE.sub("", raw_lines[i]).strip(), [])
                pl = plain_of(LMs(i))
                body = P.LIST_ITEM_RE.sub("", pl.s).strip() if pl.s else ""
                txt = T.strip_inline_code(T.strip_link_urls(item.s)).strip()
                if T.count_words(txt.rstrip(".")) <= 2:
                    short.append((i, ln, txt, lm))
            if len(short) / len(list_block) >= 0.75:
                for i, ln, txt, lm in short:
                    if txt.endswith("."):
                        c.addm(lm, 0, len(lm.s), Tag.SHORT_LIST_PERIOD, "line", ln)
        list_block.clear()

    def flush_para():
        if not para:
            return
        pl = [(ln, lm) for _, ln, lm in para]
        res = paragraph_rules(c, pl, allow_q)
        joined_s = " ".join(lm.s for _, lm in pl)
        n_sent = res[1] if res else 0
        paragraphs.append(([i for i, _, _ in para], n_sent))
        flush["multi"] = (para[0][1], res[0]) if (n_sent >= 2 and joined_s.rstrip().endswith(":") and res) else None
        if P.THIS_IS_CODE_LEAD_IN_RE.match(joined_s) and res:
            flush["thisis"] = (para[0][1], res[0])
        else:
            flush["thisis"] = None
        para.clear()

    def emit_label():
        nonlocal pending_label
        if pending_label is not None:
            i, ln = pending_label
            lm = LMs(i)
            c.addm(lm, 0, len(lm.s), Tag.LABEL_COLON, "line", ln, "short-label-line")
        pending_label = None

    def emit_multi():
        v = flush["multi"]
        if v:
            ln, joined = v
            sp = sentence_spans(joined.s)
            a, b = sp[-1] if sp else (0, len(joined.s))
            c.addm(joined, a, len(joined.s), Tag.LEAD_IN_MULTI, "sentence", ln)
        flush["multi"] = None

    def emit_thisis():
        v = flush["thisis"]
        if v:
            ln, joined = v
            c.addm(joined, 0, len(joined.s), Tag.LEAD_IN, "paragraph", ln, "this-is-code-lead-in")
        flush["thisis"] = None

    def bq_flush():
        nonlocal bq_start, bq_count
        if bq_start is not None and bq_count > P.BLOCKQUOTE_MAX_LINES:
            i0, ln0 = bq_start
            a = starts[i0]
            b = starts[i0 + bq_count - 1] + len(raw_lines[i0 + bq_count - 1])
            c.add(a, b, Tag.BLOCKQUOTE_LONG, "block", ln0)
        bq_start, bq_count = None, 0

    for i in range(first, len(raw_lines)):
        line = raw_lines[i]
        ln = i + 1
        stripped = line.strip()
        fence = line.lstrip().startswith("```")
        if not P.BLOCKQUOTE_RE.match(line):
            bq_flush()
        if not in_code and prev_code_end is not None and stripped:
            if fence:
                c.addm(LMs(i), 0, len(stripped), Tag.CONSECUTIVE_CODE, "line", ln)
            prev_code_end = None
        if fence:
            flush_list()
            flush_para()
            if not in_code:
                pending_label = None
                emit_multi()
                emit_thisis()
                tail = line.lstrip()[3:].strip()
                if not tail:
                    c.addm(LMs(i), 0, len(stripped), Tag.CODE_NO_LANG, "line", ln)
                if last_heading is not None and not seen_prose:
                    c.addm(LMs(i), 0, len(stripped), Tag.LEAD_IN, "block", ln, "code-after-heading")
                elif prev_kind in {"list", "table", "quote", "html", "footnote"} and not skip_lead:
                    c.addm(LMs(i), 0, len(stripped), Tag.LEAD_IN, "block", ln, f"code-after-{prev_kind}")
                code_lang = tail.lower()
                code_start = (i, ln)
                code_count = 0
                prev_blank = False
            else:
                if code_start is not None and code_count > P.CODE_BLOCK_MAX_LINES:
                    i0, ln0 = code_start
                    c.add(starts[i0], starts[i] + len(line), Tag.CODE_TOO_LONG, "block", ln0)
                code_start = None
                code_lang = ""
            in_code = not in_code
            if not in_code:
                prev_code_end = ln
                prev_kind = "code"
            continue
        if in_code:
            code_count += 1
            if code_lang in {"bash", "sh", "shell", "zsh", "console"} and line.lstrip().startswith("$ "):
                k = line.index("$ ")
                c.addm(LM(i), k, k + 2, Tag.CODE_PROMPT, "span", ln)
            if code_lang == "python":
                for mt in P.PYTHON_CHAINED_GET_RE.finditer(line):
                    c.addm(LM(i), mt.start(), mt.end(), Tag.CHAINED_GET, "span", ln)
                if not stripped and prev_blank:
                    c.add(starts[i] - 1, starts[i] + 1, Tag.DOUBLE_BLANK, "line", ln)
                prev_blank = stripped == ""
            continue
        if P.FOOTNOTE_DEF_RE.match(line):
            flush_list(); flush_para(); emit_label()
            prev_kind = "footnote"
            continue
        if P.HEADING_RE.match(line):
            flush_list(); flush_para(); emit_label()
            lm = LM(i)
            hs = LMs(i)
            if P.QUESTION_HEADING_RE.match(line):
                ht = line.lstrip("#").strip().rstrip("?").strip().lower()
                if ht not in P.QUESTION_HEADING_ALLOWLIST:
                    c.addm(hs, 0, len(hs.s), Tag.HEADING_QUESTION_WORD, "line", ln)
            if P.QUESTION_MARK_HEADING_RE.match(line):
                c.addm(hs, 0, len(hs.s), Tag.HEADING_QUESTION_MARK, "line", ln)
            if P.DEEP_HEADING_RE.match(line):
                c.addm(hs, 0, len(hs.s), Tag.HEADING_TOO_DEEP, "line", ln)
            if P.LAZY_HEADING_RE.match(line):
                c.addm(hs, 0, len(hs.s), Tag.LAZY_HEADING, "line", ln)
            if P.ABOUT_HEADING_RE.match(line):
                c.addm(hs, 0, len(hs.s), Tag.HEADING_ABOUT, "line", ln)
            pl = plain_of(lm)
            banned_line(c, lm, pl, ln)
            register_line(c, pl, ln)
            last_heading = ln
            seen_prose = False
            t = T.strip_inline_code(T.strip_link_urls(line)).lstrip("#").strip().lower()
            allow_q = ("q&a" in t or "q/a" in t or "q and a" in t or "questions and answers" in t
                       or t in {"questions", "faq"} or t.startswith("questions ") or t.startswith("faq "))
            skip_lead = t in {"notes", "todo", "todos", "changelog", "to do"}
            prev_kind = "heading"
            continue
        if not stripped:
            flush_list(); flush_para()
        elif P.LIST_RE.match(line):
            flush_para()
            list_block.append((i, ln))
            pending_label = None
            emit_multi()
            if prev_kind != "list" and not skip_lead:
                if last_heading is not None and not seen_prose:
                    c.addm(LMs(i), 0, len(stripped), Tag.LEAD_IN, "block", ln, "list-after-heading")
                    last_heading = None
                elif prev_kind in {"code", "table", "quote", "html", "footnote"}:
                    c.addm(LMs(i), 0, len(stripped), Tag.LEAD_IN, "block", ln, f"list-after-{prev_kind}")
            seen_prose = True
            prev_kind = "list"
        elif P.BLOCKQUOTE_RE.match(line) or line.startswith("|"):
            flush_list(); flush_para(); emit_label()
            seen_prose = True
            if P.BLOCKQUOTE_RE.match(line):
                prev_kind = "quote"
                if bq_start is None:
                    bq_start = (i, ln)
                bq_count += 1
                continue
            prev_kind = "table"
            c.addm(LMs(i), 0, len(stripped), Tag.TABLES, "line", ln)
            continue
        elif line.lstrip().startswith("<"):
            flush_list(); emit_label()
            seen_prose = True
            if not line.lstrip().startswith("<!--"):
                prev_kind = "html"
        elif (P.SHORT_LABEL_COLON_RE.match(stripped)
              and stripped[:-1].lower() not in P.CALLOUT_LABELS):
            flush_list(); flush_para(); emit_label()
            pending_label = (i, ln)
            seen_prose = True
            prev_kind = "label"
        else:
            flush_list(); emit_label()
            seen_prose = True
            if not (prev_kind == "list" and line[:1].isspace()):
                prev_kind = "prose"
            para.append((i, ln, LMs(i)))

        lm = LM(i)
        pl = plain_of(lm)
        markdown_line(c, lm, pl, ln)
        now_lets += prose_line(c, pl, ln, author_name, is_list_lead_in(i))
        banned_line(c, lm, pl, ln)
        register_line(c, pl, ln)
        if nlp and not line.lstrip().startswith("<"):
            passive_line(c, pl, ln)

    flush_para(); flush_list(); emit_label(); bq_flush()

    if len(now_lets) > P.NOW_LETS_MAX_PER_FILE:
        for pl, a, b, ln in now_lets:
            c.addm(pl, a, b, Tag.NOW_LETS_OVERUSE, "file", None)

    # dense paragraph runs (structural boundaries end a run)
    run: list[list[int]] = []
    prev_end = None

    def run_flush():
        if len(run) >= P.DENSE_PARAGRAPH_MIN_RUN:
            a = starts[run[0][0]]
            b = starts[run[-1][-1]] + len(raw_lines[run[-1][-1]])
            c.add(a, b, Tag.DENSE_PARAGRAPH_RUN, "paragraph-run", run[0][0] + 1, str(len(run)))
        run.clear()

    for idxs, _ in paragraphs:
        s0, e0 = idxs[0], idxs[-1]
        if prev_end is not None and any(raw_lines[k].strip() for k in range(prev_end + 1, s0)):
            run_flush()
        has_struct = any(raw_lines[k].strip() for k in range(s0, e0 + 1) if k not in idxs)
        ptxt = T.strip_inline_code(T.strip_link_urls(" ".join(raw_lines[k].strip() for k in idxs)))
        dense = (not has_struct and len(T.split_sentences(ptxt)) >= P.DENSE_PARAGRAPH_MIN_SENTENCES
                 and T.count_words(ptxt) >= P.DENSE_PARAGRAPH_MIN_WORDS)
        if dense:
            run.append(idxs)
        else:
            run_flush()
        prev_end = e0
    run_flush()

    c.spans.sort(key=lambda d: (d["start"], d["end"], d["tag"]))
    return c.spans


def passive_line(c: Collector, plain: Mapped, ln: int):
    try:
        from stylint.nlp import check_line
        from nltk.tokenize import TreebankWordTokenizer
    except Exception:
        return
    s = plain.s
    found = check_line(s)
    if not found:
        return
    tok = TreebankWordTokenizer()
    toks = tok.tokenize(s)
    tspans = list(tok.span_tokenize(s))
    used = set()
    for f in found:
        w = f.span.split(" ... ") if " ... " in f.span else f.span.split(" ", 1)
        hit = None
        if len(toks) == len(tspans) and len(w) == 2:
            for i, t in enumerate(toks):
                if t != w[0]:
                    continue
                for j in range(i + 1, min(i + 5, len(toks))):
                    if toks[j] == w[1] and j not in used:
                        hit = (tspans[i][0], tspans[j][1]); used.add(j)
                        break
                if hit:
                    break
        if hit is None:
            rx = re.compile(r"\b" + re.escape(w[0]) + r"\b.{0,80}?\b" + re.escape(w[-1]) + r"\b")
            mt = rx.search(s)
            hit = mt.span() if mt else None
        if hit:
            c.addm(plain, hit[0], hit[1], Tag.PASSIVE_VOICE, "span", ln)


# ---------------------------------------------------------------------------
# Sync check against stylint itself
# ---------------------------------------------------------------------------


def lint_compare(text: str, author_name: str = "Alexey", nlp: bool = False, spans=None) -> dict:
    """{tag: [n_lint, n_matched]} over stylint's (line, tag) findings."""
    from stylint.lint import check_page

    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "doc.md"
        p.write_text(text)
        found = check_page(Path(d), p, nlp=nlp, author_name=author_name)
    spans = rule_spans(text, author_name, nlp) if spans is None else spans
    ours = {(s["line"], s["tag"]) for s in spans}
    ours_tags = {s["tag"] for s in spans}
    out: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for f in {(f.line, f.tag.value) for f in found}:
        out[f[1]][0] += 1
        if f in ours or (f[0] is None and f[1] in ours_tags):
            out[f[1]][1] += 1
    return out


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--field", default="text")
    ap.add_argument("--nlp", action="store_true")
    ap.add_argument("--compare", action="store_true", help="also run stylint check_page and report sync")
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--author", default="Alexey")
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(a.inp, encoding="utf-8") if l.strip()]
    if a.sample and a.sample < len(rows):
        rows = random.Random(a.seed).sample(rows, a.sample)
    tag_docs, tag_spans = Counter(), Counter()
    sync: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    with open(a.out, "w", encoding="utf-8") as fo:
        for r in rows:
            text = str(r.get(a.field) or "")
            spans = rule_spans(text, a.author, a.nlp)
            for t in {s["tag"] for s in spans}:
                tag_docs[t] += 1
            for s in spans:
                tag_spans[s["tag"]] += 1
            if a.compare:
                for t, (n, m) in lint_compare(text, a.author, a.nlp, spans).items():
                    sync[t][0] += n
                    sync[t][1] += m
            out = {k: r[k] for k in r if k != a.field}
            out[a.field] = text
            out["rule_spans"] = spans
            fo.write(json.dumps(out, ensure_ascii=False) + "\n")
    print(json.dumps({"docs": len(rows), "tag_docs": dict(tag_docs.most_common()),
                      "tag_spans": dict(tag_spans.most_common()),
                      "sync": {t: v for t, v in sorted(sync.items())}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
