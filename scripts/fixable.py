"""Fixable spans (highlighter v2): mark units whose plain rewrite verifiably lowers the slop score.

1. Candidate units, never across a sentence boundary: sentences, clauses (split at , ; : dashes and
   coordinating/subordinating conjunctions, plus spaCy clause subtrees: advcl, relcl, ccomp, conj, ...),
   noun phrases and verb phrases (spaCy en_core_web_sm). Units are trimmed of leading/trailing function
   words, punctuation and whitespace. Code blocks, URLs and template lines (dates, times, prices,
   "Time: 17:00 CET (11:00 AM ET)") are skipped.
2. Prefilter: delete each sentence and rescore the document (GPU scorer); units are taken from the
   sentences with the biggest drop.
3. Gain by replacement: for each unit sample K rewrites IN CONTEXT (the model sees the passage and the
   unit's sentence with the unit marked, and returns the WHOLE sentence with the unit rewritten) plus
   deletion where it is grammatical; every edit replaces the whole sentence, never a mid-sentence span (the
   highlight still shows the unit). Each candidate must keep the facts (common.fact_keep >= 0.8), not be
   cosmetic, and pass the fluency gate: no new doubled word, no truncated sentence, mean per-token
   log-likelihood under the LM (completions echo+logprobs) of the sentence and of the text after it not
   lower than the original's by more than --lm-tol, and an LLM judge says it keeps the meaning. Every
   rejection is logged with its gate in OUT.rejects.jsonl. Rescore the full document with each surviving
   variant; gain = base - best variant.
4. Units with gain >= MIN_GAIN are highlights {start, end, text, granularity, gain, fix}. The reported set
   is the best non-overlapping one (by gain; a contained unit replaces a longer one when it keeps >= 80%
   of the gain). Then the top fixes are applied greedily (each step picks the fix that lowers the current
   score most) and the final score is reported.
5. Checks: every selected fix is rescored alone in a fresh batch, and rewrite fixes are re-sampled
   (fresh K rewrites) to see whether the span is fixable again, not a lucky sample.

Usage (pgx1, image deslop-fixable = deslop-slopgpu + spaCy, with --network=host):
  python fixable.py IN.jsonl OUT.jsonl --url http://localhost:8004/v1 --model deslop-dpo-r1 \
      [--field text] [--limit N] [--ids a,b] [--gold ../data_gold/alexey_marks.jsonl]
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import fact_keep, read_jsonl, write_jsonl

MIN_GAIN = 0.03
GRAN = ("sentence", "clause", "phrase")

URL_RE = re.compile(r"https?://\S+|www\.\S+|\b[\w-]+\.(?:com|club|org|io|dev|ai|click)/\S*")
TIME_RE = re.compile(r"\b\d{1,2}[:.]\d{2}\b|\b\d{1,2}\s?(?:AM|PM|am|pm)\b|\b(?:CET|CEST|UTC|GMT|ET|PT|EST|PST)\b")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\b"
                     r"|\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\b"
                     r"|\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*day\b")
PRICE_RE = re.compile(r"[$€£]\s?\d|\b\d+(?:[.,]\d+)?\s?(?:USD|EUR|GBP)\b")
LABEL_RE = re.compile(r"^\W*[A-Z][\w ]{0,24}\**:\s")
CLAUSE_PUNCT = {",", ";", ":", "—", "–", "-", "(", ")"}
LEAD_DROP = {"PUNCT", "SPACE", "CCONJ", "SCONJ", "ADP", "SYM", "X"}
SENT_LEAD_DROP = {"PUNCT", "SPACE", "SYM", "X"}
WH_TAGS = {"WRB", "WP", "WDT", "WP$"}
TRAIL_DROP = {"PUNCT", "SPACE", "CCONJ", "SCONJ", "DET", "ADP", "PART", "SYM", "X"}
CLAUSE_DEPS = {"advcl", "relcl", "ccomp", "acl", "xcomp", "conj", "csubj", "pcomp", "parataxis"}
DELETABLE_DEPS = {"advcl", "relcl", "acl", "advmod", "npadvmod", "appos", "prep", "parataxis"}

SYSTEM = """You fix AI-sounding phrasing in one sentence of a text by Alexey Grigorev, a software engineer who runs DataTalks.Club and writes casually for practitioners.
The user gives a passage and one sentence from it with a span marked as [[...]]. Rewrite the marked span the way Alexey would say it to a colleague: short common words, contractions, concrete verbs, a little informal. Never make it more formal or more abstract. Avoid hype, marketing words, em dashes, dramatic setups and polished storytelling.
The marked span must read differently. Keep the rest of the sentence as it is; change a word outside the span only when the sentence needs it to stay grammatical. Keep every fact, name and number and who does what. Do not add facts.
The meaning must stay exactly the same: keep technical terms and named things whole (a "vector store" stays a "vector store", not a "store"), keep the same verb for a specific action (do not turn "measured" into "looked at"), keep the same person doing each action, and keep every hedge and amount (can, often, some, only, no guarantee). Write dates and times exactly as in the original.
Plain, not chatty: do not add filler or slang such as just, actually, really, right here, kick off, chat, jot down, half-baked, has got, gonna, super, pretty, stuff, folks, wrap up, or dropped-g words like "kickin'".
Return the whole rewritten sentence: one complete, grammatical sentence with the same meaning, ending with the same punctuation as the original. No brackets, quotes or explanations."""


# ---------------------------------------------------------------- units

def skip_line(line: str) -> bool:
    s = URL_RE.sub("", line).strip()
    if len(re.findall(r"[A-Za-z]{2,}", s)) < 3:
        return True
    dtp = TIME_RE.search(s) or DATE_RE.search(s) or PRICE_RE.search(s)
    return bool(dtp) and (LABEL_RE.match(line) is not None or len(s.split()) <= 8)


def eligible_lines(text: str):
    """(start, line) for prose lines outside code fences."""
    pos, in_code = 0, False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
        elif not in_code and not skip_line(line):
            yield pos, line
        pos += len(line) + 1


def trim(toks, keep_terminal=False):
    i, j = 0, len(toks)
    lead = SENT_LEAD_DROP if keep_terminal else LEAD_DROP
    while i < j and ((toks[i].pos_ in lead and toks[i].tag_ not in WH_TAGS) or toks[i].is_space
                     or toks[i].text in "*#>-_`" or (not keep_terminal and toks[i].text.startswith("'"))):
        i += 1
    if keep_terminal:
        k = j
        while k > i and (toks[k - 1].is_space or toks[k - 1].text in "*_`\"')"):
            k -= 1
        if k > i and toks[k - 1].text in {".", "!", "?", "...", "?!"}:
            k -= 1
            while k > i and toks[k - 1].pos_ in TRAIL_DROP | {"PUNCT"}:
                k -= 1
            if k > i:
                term = [t for t in toks[k:j] if t.text in {".", "!", "?", "...", "?!"}]
                return toks[i:k], (term[-1] if term else None)
        j = k if k > i else j
    while j > i and (toks[j - 1].pos_ in TRAIL_DROP or toks[j - 1].is_space or toks[j - 1].text in "*#>-_`"):
        j -= 1
    return toks[i:j], None


def nwords(toks) -> int:
    return sum(1 for t in toks if t.is_alpha or t.like_num)


def no_trailing_prep(head, sub):
    """The span without the head's last right-side prepositional/adverbial complement, if it ends the span."""
    rights = [c for c in head.rights if c.dep_ in ("prep", "advmod", "npadvmod", "dative")]
    if not rights or rights[-1].right_edge.i != sub[-1].i:
        return None
    cut = rights[-1].left_edge.i
    tt, _ = trim([x for x in sub if x.i < cut])
    return tt or None


class Units:
    def __init__(self):
        import spacy
        self.nlp = spacy.load("en_core_web_sm", disable=["ner", "lemmatizer"])

    def __call__(self, text: str):
        """Returns sentences [(start, end)] and units [dict]."""
        lines = list(eligible_lines(text))
        urls = [(m.start(), m.end()) for m in URL_RE.finditer(text)]
        sents, units = [], {}

        def add(toks, gran, off, sid, dels=None, term=None, min_words=2):
            if nwords(toks) < min_words:
                return
            # no dangling modifier: the last token must not modify a word after the unit ("a free" of "a free, 4-month course")
            last = toks[-1]
            if last.dep_ in ("amod", "compound", "det", "nummod", "poss", "nmod") and last.head.i > last.i                     and last.head.i > toks[-1].i:
                return
            s = off + toks[0].idx
            e = off + toks[-1].idx + len(toks[-1].text)
            if term is not None:
                e = off + term.idx + len(term.text)
            if any(a < e and s < b for a, b in urls) or "\n" in text[s:e]:
                return
            if gran != "sentence" and re.search(r"[:;]\s|\s[—–-]\s|[.!?]\s", text[s:e]):
                return
            # whole words only: no unit starts or ends inside a word, a hyphenated word or a name like DataTalks.Club
            if (s > 0 and (text[s - 1].isalnum() or text[s - 1] in "-_./'")) or                     (e < len(text) and (text[e].isalnum() or text[e] in "-_/'" or
                                        (text[e] == "." and e + 1 < len(text) and text[e + 1].isalnum()))):
                return
            key = (s, e)
            if key in units and GRAN.index(units[key]["granularity"]) <= GRAN.index(gran):
                return
            u = {"start": s, "end": e, "text": text[s:e], "granularity": gran, "sent": sid,
                 "sent_span": sents[sid], "del": None}
            if dels:
                ds, de = dels
                u["del"] = (off + ds, off + de)
            units[key] = u

        for (off, line), doc in zip(lines, self.nlp.pipe([l for _, l in lines], batch_size=64)):
            for sent in doc.sents:
                toks = list(sent)
                body, term = trim(toks, keep_terminal=True)
                if nwords(body) < 3:
                    continue
                s0 = off + body[0].idx
                e0 = off + (term.idx + len(term.text) if term is not None else body[-1].idx + len(body[-1].text))
                sid = len(sents)
                sents.append((s0, e0))
                # whole sentence; deletion removes it with its trailing whitespace
                de = e0 - off
                while de < len(line) and line[de] == " ":
                    de += 1
                add(body, "sentence", off, sid, dels=(s0 - off, de), term=term, min_words=3)
                bt = body
                # clauses split at punctuation and conjunctions
                segs, cur, seps = [], [], []
                for t in bt:
                    hyphen = t.text in "-–" and not (t.whitespace_ and t.i > 0 and doc[t.i - 1].whitespace_)
                    if (t.text in CLAUSE_PUNCT and not hyphen) or t.pos_ in ("CCONJ", "SCONJ"):
                        if cur:
                            segs.append((cur, seps))
                        cur, seps = [], [t]
                    else:
                        cur.append(t)
                if cur:
                    segs.append((cur, seps))
                if len(segs) > 1:
                    for k, (seg, sep) in enumerate(segs):
                        tt, _ = trim(seg)
                        if not tt:
                            continue
                        root = any(t.dep_ == "ROOT" for t in tt)
                        dels = None
                        # only subordinate segments (after "because", "which", "so that", ...) can go;
                        # a coordinated clause carries content of its own
                        if not root and sep and sep[0].pos_ == "SCONJ":
                            # delete from the separator before the segment to the segment end
                            first = sep[0]
                            prev = first.i - 1
                            ds = first.idx
                            if prev >= sent.start and doc[prev].text == ",":
                                ds = doc[prev].idx
                            dels = (ds, tt[-1].idx + len(tt[-1].text))
                        add(tt, "clause", off, sid, dels=dels, min_words=3)
                # clause subtrees
                for t in bt:
                    if t.dep_ in CLAUSE_DEPS and t.pos_ in ("VERB", "AUX"):
                        sub = [x for x in doc[t.left_edge.i: t.right_edge.i + 1] if sent.start <= x.i < sent.end]
                        tt, _ = trim(sub)
                        if tt and len(tt) < len(body):
                            dels = None
                            if t.dep_ in DELETABLE_DEPS:
                                ds = sub[0].idx
                                if sub[0].i - 1 >= sent.start and doc[sub[0].i - 1].text == ",":
                                    ds = doc[sub[0].i - 1].idx
                                dels = (ds, sub[-1].idx + len(sub[-1].text))
                            add(tt, "clause", off, sid, dels=dels, min_words=3)
                            short = no_trailing_prep(t, sub)
                            if short:
                                add(short, "clause", off, sid, min_words=3)
                    # verb phrases: verb + right-side complements (with and without left modifiers)
                    if t.pos_ in ("VERB", "AUX") and t.dep_ not in ("aux", "auxpass"):
                        right = [c for c in t.rights if c.dep_ not in ("punct", "cc", "conj", "advcl", "parataxis", "mark")]
                        hi = max([c.right_edge.i for c in right], default=t.i)
                        left = [c for c in t.lefts if c.dep_ in ("aux", "auxpass", "neg", "advmod")]
                        for lo in {t.i, min([c.left_edge.i for c in left], default=t.i)}:
                            sub = [x for x in doc[lo: hi + 1] if sent.start <= x.i < sent.end]
                            tt, _ = trim(sub)
                            if tt and len(tt) < len(body) and nwords(tt) <= 16:
                                add(tt, "phrase", off, sid, min_words=2)
                                short = no_trailing_prep(t, sub)
                                if short:
                                    add(short, "phrase", off, sid, min_words=2)
                    # noun phrases with their modifiers (subtree), and modifier phrases that can be dropped
                    if t.pos_ in ("NOUN", "PROPN", "PRON") and t.dep_ in ("nsubj", "nsubjpass", "dobj", "pobj", "attr", "appos"):
                        sub = [x for x in doc[t.left_edge.i: t.right_edge.i + 1] if sent.start <= x.i < sent.end]
                        tt, _ = trim(sub)
                        if tt and len(tt) < len(body) and nwords(tt) <= 16:
                            add(tt, "phrase", off, sid, min_words=2)
                    if t.dep_ in ("advmod", "npadvmod", "prep") and t.head.pos_ in ("VERB", "AUX", "ADJ"):
                        sub = [x for x in doc[t.left_edge.i: t.right_edge.i + 1] if sent.start <= x.i < sent.end]
                        if nwords(sub) >= 2 and len(sub) < len(body) and nwords(sub) <= 12:
                            ds = sub[0].idx
                            if sub[0].i - 1 >= sent.start and doc[sub[0].i - 1].text == ",":
                                ds = doc[sub[0].i - 1].idx
                            tt, _ = trim(sub)
                            if tt:
                                add(tt, "phrase", off, sid, dels=(ds, sub[-1].idx + len(sub[-1].text)), min_words=2)
                for nc in sent.noun_chunks:
                    tt, _ = trim(list(nc))
                    if tt and len(tt) < len(body):
                        add(tt, "phrase", off, sid, min_words=2)
        return sents, sorted(units.values(), key=lambda u: (u["start"], -u["end"]))


# ---------------------------------------------------------------- rewriting
#
# Every applied edit replaces a whole sentence (a phrase-level highlight still shows its phrase). Splicing a
# rewritten span back mid-sentence corrupted 89/154 pipeline posts (2026-12-11 blind judge): the model echoes
# words next to the span ("creates [[an endpoint ...]]" -> "creates creates an endpoint") and the join breaks
# ("and [[can reuse it]]" -> "and to reuse it"). So the model returns the full sentence, and every candidate
# passes the fluency gate (doubled words, truncation, LM likelihood, meaning judge) before it is scored.

DOUBLED_RE = re.compile(r"\b(\w+)\s+\1\b", re.I)
TERMINAL = ".!?"
# words a complete sentence does not end on (prepositions can: "as new data comes in.")
DANGLING = {"and", "or", "but", "nor", "the", "a", "an", "of", "than", "because", "very", "your", "our", "my",
            "their", "its", "his", "her", "whose", "which", "under", "into", "onto", "during", "between", "among",
            "via", "toward", "towards"}
LM_TOL = 0.35      # max drop of mean per-token log-likelihood (nats) of the sentence and of the text after it
LM_PREFIX = 1500   # chars of preceding text given as context to the LM check
LM_SUFFIX = 300    # chars after the sentence (same paragraph) whose likelihood must not drop either

JUDGE = """You check an edit to a post. Answer YES only if the edited text keeps the original's meaning: the same facts, names, numbers, dates and claims, the same person doing the same thing (he/we/you), the same strength (can/must, some/all, will/might), nothing that matters dropped and nothing added. Wording and tone may change. Otherwise answer NO. Reply with YES or NO only."""

# ---------------------------------------------------------------- strict meaning gate (v4)
#
# v3's YES/NO judge passed meaning drift that lost the blind rematch 2-11-2 (2026-12-11): "build with other
# people" -> "ship with others", "estimated" -> "checked", "regression eval" -> "test", "memory library" ->
# "library", "your slow queries get a drafted fix" -> "you draft a fix", "aren't guaranteed" -> "won't happen
# by themselves", plus slang ("kick off", "jot down", "has got"). v4 checks both directions with a judge that
# must list what changed before its verdict, behind deterministic guards (filler, numbers and dates, hedges,
# nouns and compound terms, people, content words outside the span). The judge examples are invented, not
# taken from the measured set.

JUDGE_LOST = """You compare an edited sentence with the original. The edit is meant to change wording only, never meaning.
Check what a reader learns from the ORIGINAL: each action and who does it, each technical term or named thing (a compound term stays whole: "vector store" is not "store", "integration test" is not "test"), each number, date and amount, and each hedge or strength word (can, might, some, all, only, not, no guarantee).
Under "Differences:" list each difference, one per line, starting with "- [major]" or "- [minor]".
[major]: a reader would now get a fact wrong or miss it: a dropped detail, a verb naming a different action ("measured" vs "looked at"), a different person doing it, a broader or narrower term, a weaker or stronger claim.
[minor]: the same fact in other words: a synonym, a new sentence structure, an instruction instead of a description, tense, "the" vs "this", word order, contractions, punctuation.
If there is no difference, write "- none". The last line is VERDICT: CHANGED if any difference is [major], else VERDICT: SAME.

Examples:
ORIGINAL: We measured the latency of every endpoint.
EDITED: We looked at how fast the endpoints are.
Differences:
- [major] "measured" became "looked at", a vaguer action
- [major] "every" was dropped
VERDICT: CHANGED

ORIGINAL: Run the integration tests before you merge.
EDITED: Run the tests before you merge.
Differences:
- [major] "integration tests" became "tests", a broader term
VERDICT: CHANGED

ORIGINAL: We profiled the service and forecast how much memory a traffic peak would need.
EDITED: We tested the service and saw how much memory a traffic peak needs.
Differences:
- [major] "profiled" became "tested", a different action
- [major] "forecast ... would need" became "saw ... needs", an estimate became an observation
VERDICT: CHANGED

ORIGINAL: Our nightly job had crashed on a malformed row.
EDITED: Our nightly job crashed on a broken row.
Differences:
- [minor] "had crashed" became "crashed", tense only
- [minor] "malformed" became "broken", same meaning here
VERDICT: SAME

ORIGINAL: You show up with a dataset, and we clean it together.
EDITED: Bring a dataset, and we'll clean it together.
Differences:
- [minor] a description became an instruction with the same content
VERDICT: SAME

ORIGINAL: Shut down the cluster when you finish so you do not pay for idle nodes.
EDITED: Shut down the cluster once you're done so you don't pay for idle nodes.
Differences:
- [minor] "when you finish" became "once you're done", same meaning
VERDICT: SAME"""

JUDGE_ADDED = """You compare an edited sentence with the original. The edit is meant to change wording only, never meaning.
Read the EDITED sentence and find what it tells the reader that the ORIGINAL does not.
Under "Additions:" list each one, one per line, starting with "- [major]" or "- [minor]".
[major]: a new detail, claim or opinion; a new or different person doing an action; a stronger, weaker or different promise; emphasis the original lacks; casual filler or slang (just, actually, really, right here, kick off, chat, jot down, has got, gonna).
[minor]: the same content in other words: a synonym, a new sentence structure, tense, "the" vs "this", word order, contractions, punctuation, addressing the reader as "you" where the original already talks to the reader.
If nothing was added, write "- none". The last line is VERDICT: CHANGED if any addition is [major], else VERDICT: SAME.

Examples:
ORIGINAL: The reviewer leaves comments on your pull request.
EDITED: You leave comments on your pull request.
Additions:
- [major] the person leaving comments changed from the reviewer to you
VERDICT: CHANGED

ORIGINAL: The assistant prepares a draft reply, and you send it.
EDITED: You prepare a draft reply and send it.
Additions:
- [major] you now prepare the draft, not the assistant
VERDICT: CHANGED

ORIGINAL: There's no guarantee the cache will help.
EDITED: The cache won't help on its own.
Additions:
- [major] "no guarantee it helps" became a claim that it does not help
VERDICT: CHANGED

ORIGINAL: I start each week by planning the tasks.
EDITED: I just kick off each week by planning the tasks.
Additions:
- [major] the filler "just"
- [major] the slang "kick off"
VERDICT: CHANGED

ORIGINAL: The meetup lasts an hour, and attendees get the slides afterwards.
EDITED: It's an hour-long meetup, and attendees get the slides afterwards.
Additions:
- [minor] new sentence structure, same facts
VERDICT: SAME

ORIGINAL: Indexing large repositories takes a long time and a lot of memory.
EDITED: Indexing large repositories is slow and uses a lot of memory.
Additions:
- none
VERDICT: SAME"""

# Casual filler and slang that is not Alexey's voice (rematch 2026-12-11). A fix may not add any of them.
FILLER_RE = [re.compile(p, re.I) for p in (
    r"\bjust\b", r"\bactually\b", r"\breally\b", r"\bright here\b", r"\bright now\b", r"\bkick(?:s|ed|ing)?\s+(?:\w+\s+)?off\b",
    r"\b\w+in'(?=[\s,.!?]|$)", r"\bchat(?:s|ted|ting)?\b", r"\bjot(?:s|ted|ting)?\s+(?:\w+\s+)?down\b",
    r"\bhalf-baked\b", r"(?:\b(?:has|have)|'s|'ve)\s+got\b", r"\bgonna\b", r"\bwanna\b", r"\bgotta\b",
    r"\blink(?:s|ed|ing)?\s+up\b", r"\bgreen light\b", r"\bsuper\b", r"\bpretty\b", r"\bbasically\b",
    r"\bliterally\b", r"\bstuff\b", r"\bfolks\b", r"\bawesome\b", r"\bcool\b", r"\btotally\b", r"\bsimply\b",
    r"\bhonestly\b", r"\bjourney\b", r"\btackl(?:e|es|ed|ing)\b", r"\bdive\s+in(?:to)?\b", r"\bwalk away\b",
    r"\ba bunch of\b", r"\bwrap(?:s|ped|ping)?\s+(?:\w+\s+)?up\b", r"\bnail(?:s|ed|ing)?\b", r"\bdig\s+into\b",
    r"\bgame[- ]changer\b", r"(?<!\w)@(?!\w)",
)]
MONTH_DAY_RE = re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?|\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*\b")
NUM_RE = re.compile(r"\d[\d:.,/]*\d|\d")
# hedges, quantifiers and modals keep their class (often ~ usually; whole ~ all ~ full)
HEDGE_CLASS = {}
for cls, ws in {"often": "often usually typically generally frequently commonly mostly",
                "all": "all every each whole entire full", "some": "some", "any": "any", "many": "many lots",
                "most": "most", "few": "few several", "only": "only", "always": "always", "never": "never",
                "sometimes": "sometimes occasionally", "rarely": "rarely seldom", "maybe": "maybe perhaps possibly",
                "probably": "probably likely", "almost": "almost nearly", "roughly": "roughly approximately",
                "can": "can could able", "may": "may might", "must": "must", "should": "should", "need": "need needs",
                "not": "not no without none nothing nobody", "guarantee": "guarantee guaranteed guarantees"}.items():
    for w in ws.split():
        HEDGE_CLASS[w] = cls
PERSON = {"i": "i", "me": "i", "my": "i", "mine": "i", "myself": "i", "we": "we", "us": "we", "our": "we", "ours": "we",
          "you": "you", "your": "you", "yours": "you", "he": "he", "him": "he", "his": "he", "she": "she", "her": "she",
          "they": "they", "them": "they", "their": "they"}
# function words: an edit that changes only these (or swaps words of one hedge class, "full" -> "whole") is a
# micro-edit that games the detector ("The course" -> "This course", "live on Monday" -> "live Monday")
FUNCTION_WORDS = set("""a an the this that these those on in at of for with to by from into onto using via over during
and or but so then is are was were be been 's 're 'm will 'll would 'd have has 've had do does did it its""".split())
NAME_CONTRACTION_RE = re.compile(r"\b(?!(?:I|you|we|they|he|she|it|that|there|who|what|this)\b)[A-Za-z]+'(?:ll|d|ve)\b", re.I)
CONTRACTION_RE = re.compile(r"\w(?:'|’)(?:ll|re|ve|d|m|s|t)\b")


def _words(s):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", s.lower().replace("’", "'"))


def micro_edit(old, new):
    """True when the edit only changes function words or swaps words within one hedge class, and adds no
    contraction (Alexey writes "don't"; "do not" -> "don't" counts as a real edit)."""
    if len(CONTRACTION_RE.findall(new)) > len(CONTRACTION_RE.findall(old)):
        return False
    a, b = _words(old), _words(new)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        da = [w for w in a[i1:i2] if w not in FUNCTION_WORDS]
        db = [w for w in b[j1:j2] if w not in FUNCTION_WORDS]
        if not da and not db:
            continue
        if len(da) == len(db) and all(HEDGE_CLASS.get(x) and HEDGE_CLASS.get(x) == HEDGE_CLASS.get(y) for x, y in zip(da, db)):
            continue
        return False
    return True


def _stem(w):
    w = w.lower().replace("’", "'")
    if w.endswith("'s"):
        w = w[:-2]
    for suf in ("ies", "ing", "ed", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def _bag(counter_src):
    out = {}
    for x in counter_src:
        out[x] = out.get(x, 0) + 1
    return out


class StrictGuard:
    """Deterministic meaning and register guards for a candidate sentence edit (v4)."""

    def __init__(self, nlp=None):
        if nlp is None:
            import spacy
            nlp = spacy.load("en_core_web_sm", disable=["ner"])
        self.nlp = nlp
        self.cache = {}

    def doc(self, s):
        if s not in self.cache:
            self.cache[s] = self.nlp(s)
        return self.cache[s]

    @staticmethod
    def hedges(d):
        """Hedge/quantifier/modal classes in a parsed sentence: prepositions ("talk about") and superlative or
        comparative modifiers ("the most challenging") do not count; "won't" counts as will + not."""
        out = []
        for t in d:
            w = t.text.lower().replace("’", "'")
            w = {"n't": "not", "ca": "can", "wo": "will", "'ll": "will", "'d": "would"}.get(w, w)
            if w not in HEDGE_CLASS or t.pos_ == "ADP" or (w in ("most", "more") and t.dep_ == "advmod"):
                continue
            out.append(HEDGE_CLASS[w])
        return out

    def __call__(self, old, new, span=None, passage=None):
        """Reason string when new changes something old says, else None. span: (start, end) of the unit in old."""
        if micro_edit(old, new):
            return "micro_edit"
        m = NAME_CONTRACTION_RE.search(new)
        if m and not NAME_CONTRACTION_RE.search(old):
            return f"contraction:{m.group(0)}"
        if len(re.findall(r"\b(?:and|or)\b", new, re.I)) < len(re.findall(r"\b(?:and|or)\b", old, re.I)):
            return "conjunction_dropped"
        for rx in FILLER_RE:
            if len(rx.findall(new)) > len(rx.findall(old)):
                return f"filler:{rx.findall(new)[0].strip()}"
        if sorted(NUM_RE.findall(old)) != sorted(NUM_RE.findall(new)):
            return "number"
        if sorted(m.lower() for m in MONTH_DAY_RE.findall(old)) != sorted(m.lower() for m in MONTH_DAY_RE.findall(new)):
            return "date_format"
        do, dn = self.doc(old), self.doc(new)
        ho, hn = _bag(self.hedges(do)), _bag(self.hedges(dn))
        if ho != hn:
            diff = sorted(set(k for k in set(ho) | set(hn) if ho.get(k, 0) != hn.get(k, 0)))
            return f"hedge:{','.join(diff)}"
        have = {_stem(t.text) for t in dn} | {t.lemma_.lower() for t in dn} | {_stem(w) for w in re.findall(r"[A-Za-z]+", new)}

        def kept(t):
            return _stem(t.text) in have or t.lemma_.lower() in have

        # people: who does what (an imperative sentence carries an implied "you")
        def persons(d, text):
            ps = {PERSON[w] for w in re.findall(r"[a-z]+", text.lower()) if w in PERSON}
            for t in d:
                if t.dep_ == "ROOT" and t.tag_ == "VB" and not any(c.dep_ in ("nsubj", "nsubjpass") for c in t.children):
                    ps.add("you")
            return ps
        # first person counts must match ("get my reviews" -> "get reviews for it" drops who reviews)
        first = lambda text: sum(PERSON.get(w) in ("i", "we") for w in re.findall(r"[a-z]+", text.lower()))
        if first(new) < first(old):
            return "person:first_dropped"
        po, pn = persons(do, old), persons(dn, new)
        # a generic "you" may appear when the passage already talks to the reader ("If the command line is
        # difficult, practice..." -> "If you're struggling with the command line, practice...")
        if passage and re.search(r"\byou(?:r|'re|'ll)?\b", passage, re.I) and pn - po == {"you"}:
            pn = pn - {"you"}
        if po != pn:
            return f"person:{'/'.join(sorted(po ^ pn))}"
        for t in do:
            if t.pos_ in ("NOUN", "PROPN") and len(t.text) > 1 and not kept(t):
                return f"noun:{t.text}"
            # adverbs carry claims too ("what broke elsewhere"); hedges and filler are handled above
            if t.pos_ == "ADV" and t.text.lower() not in HEDGE_CLASS and len(t.text) > 2                     and not any(rx.search(t.text) for rx in FILLER_RE) and not kept(t):
                return f"adverb:{t.text}"
            # compound terms stay whole: modifiers of a noun ("regression eval", "untrusted input")
            if t.dep_ in ("compound", "amod") and t.head.pos_ in ("NOUN", "PROPN") and t.pos_ in ("NOUN", "PROPN", "ADJ", "VERB") \
                    and t.text.lower() not in HEDGE_CLASS and not kept(t):
                return f"term:{t.text} {t.head.text}"
        if span is not None:  # content words of the sentence outside the rewritten span survive
            s, e = span
            for t in do:
                if (t.idx + len(t.text) <= s or t.idx >= e) and t.pos_ in ("NOUN", "PROPN", "VERB", "ADJ", "NUM") \
                        and t.dep_ not in ("aux", "auxpass") and len(t.text) > 2 and not kept(t):
                    return f"outside:{t.text}"
        return None


def _verdict(raw):
    """(same, major differences) from a judge reply. Any [major] item or a CHANGED verdict rejects;
    an unparsable reply counts as CHANGED."""
    if not raw:
        return False, "no reply"
    m = re.findall(r"VERDICT:\s*(SAME|CHANGED)", raw, re.I)
    major = [l.strip()[len("- [major]"):].strip() for l in raw.splitlines() if l.strip().lower().startswith("- [major]")]
    same = bool(m) and m[-1].upper() == "SAME" and not major
    return same, ("; ".join(major) or (m[-1] if m else "unparsed"))[:300]


def judge_strict(url, model, passage, old, new, votes=3):
    """Both directions: what the edit loses, and what it adds. Each direction samples `votes` verdicts and
    any [major] difference rejects (one strict vote is enough). (ok, reason)."""
    ctx = f"Context (the passage around the sentence):\n{passage}\n\n" if passage else ""
    user = f"{ctx}ORIGINAL: {old}\nEDITED: {new}"
    temp = 0.7 if votes > 1 else 0.0
    for name, system in (("meaning_lost", JUDGE_LOST), ("meaning_added", JUDGE_ADDED)):
        outs = call_llm(url, model, user, votes, temperature=temp, system=system, max_tokens=300)
        if len(outs) < votes:
            return False, f"{name}: no reply"
        for raw in outs:
            ok, why = _verdict(raw)
            if not ok:
                return False, f"{name}: {why}"
    return True, None


def _post(url, path, body, timeout=300):
    req = urllib.request.Request(url + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as ex:  # noqa: BLE001
            err = ex
            time.sleep(2 * (attempt + 1))
    print(f"llm failed: {err}", file=sys.stderr)
    return None


def call_llm(url, model, user, n, temperature=1.0, system=None, max_tokens=256):
    body = {"model": model, "n": n, "temperature": temperature, "min_p": 0.05, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system or SYSTEM}, {"role": "user", "content": user}],
            "chat_template_kwargs": {"enable_thinking": False}}
    out = _post(url, "/chat/completions", body)
    return [c["message"]["content"] or "" for c in out["choices"]] if out else []


def context(text, sents, u):
    sid = u["sent"]
    s0, e0 = sents[sid]
    ctx_s = sents[sid - 1][0] if sid > 0 and "\n\n" not in text[sents[sid - 1][1]:s0] else s0
    ctx_e = sents[sid + 1][1] if sid + 1 < len(sents) and "\n\n" not in text[e0:sents[sid + 1][0]] else e0
    return ctx_s, ctx_e


def words_of(s):
    return re.findall(r"[a-z0-9']+", s.lower())


def ngrams(ws, n=3):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def sentence_of(text, u):
    s0, e0 = u["sent_span"]
    return text[s0:e0]


def prompt_for(text, sents, u):
    ctx_s, ctx_e = context(text, sents, u)
    s0, e0 = u["sent_span"]
    marked = text[s0:u["start"]] + "[[" + u["text"] + "]]" + text[u["end"]:e0]
    return (f"Passage:\n{text[ctx_s:ctx_e]}\n\nSentence: {marked}\n\n"
            "Return the whole sentence with the marked span rewritten.")


def tidy(t):
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r" +([,.;:!?])", r"\1", t)
    t = re.sub(r"([,;:])\1+", r"\1", t)
    t = re.sub(r"[,;:]([.!?])", r"\1", t)
    return t.strip()


def clean_fix(u, raw, text, sents):
    """(sentence, None) for a usable rewrite of u's sentence, else (None, reason)."""
    r = raw.strip()
    r = re.sub(r"^(rewritten sentence|rewrite|sentence)\s*:\s*", "", r, flags=re.I)
    r = r.replace("[[", "").replace("]]", "")  # the model often keeps the span markers
    if "\n" in r or r.lower().startswith(("passage", "span", "here is", "here's")):
        return None, "format"
    for q in ('"', "'", "“", "*"):
        if len(r) > 1 and r.startswith(q) and r.endswith(q if q != "“" else "”"):
            r = r[1:-1].strip()
    r = tidy(r.replace(" — ", ", ").replace("—", ", ").replace(" – ", ", "))
    sent = sentence_of(text, u)
    for b in "[]":  # single-bracket span markers
        if b not in sent:
            r = r.replace(b, "")
    r = r.strip()
    if not r or words_of(r) == words_of(sent):
        return None, "unchanged"
    # keep the original's shape: case of the first letter, and no added full stop (list items, subjects)
    if sent[0].isupper() and r[0].islower():
        r = r[0].upper() + r[1:]
    if sent[0].islower() and r[0].isupper() and len(r) > 1 and r[1].islower() and r.split()[0] not in ("I", "I'm", "I've", "I'll", "I'd"):
        r = r[0].lower() + r[1:]
    if sent.rstrip()[-1] not in TERMINAL and r[-1] in TERMINAL and not r.endswith("..."):
        r = r[:-1].rstrip()
    s0, e0 = u["sent_span"]
    ctx_s, ctx_e = context(text, sents, u)
    outside = ngrams(words_of(text[ctx_s:s0])) | ngrams(words_of(text[e0:ctx_e]))
    if (ngrams(words_of(r)) & outside) - ngrams(words_of(sent)):
        return None, "copied_context"
    # the words around the span stay: at most a couple change to keep the sentence grammatical
    if u["granularity"] != "sentence":
        pre, post = words_of(text[s0:u["start"]]), words_of(text[u["end"]:e0])
        rw = words_of(r)
        sm_pre = difflib.SequenceMatcher(None, pre, rw[:len(pre) + 3], autojunk=False)
        sm_post = difflib.SequenceMatcher(None, post, rw[-(len(post) + 3):] if post else [], autojunk=False)
        kept = sum(b.size for b in sm_pre.get_matching_blocks()) + sum(b.size for b in sm_post.get_matching_blocks())
        if kept < len(pre) + len(post) - 2:
            return None, "rewrote_outside"
    return r, None


def delete_fix(u, text):
    """The sentence without the unit's deletion range (sub-sentence deletions); '' for a whole sentence."""
    if u["granularity"] == "sentence":
        return ""
    s0, e0 = u["sent_span"]
    ds, de = u["del"]
    r = tidy(text[s0:ds] + text[de:e0])
    if r and text[s0].isupper() and r[0].islower():
        r = r[0].upper() + r[1:]
    return r


def gate_doubled(old, new):
    before = {m.lower() for m in DOUBLED_RE.findall(old)}
    added = [m for m in DOUBLED_RE.findall(new) if m.lower() not in before]
    return f"doubled:{added[0]}" if added else None


def gate_truncated(old, new, u):
    """A rewrite stays a complete sentence: same terminal punctuation, no dangling last word,
    and it loses at most the span's words (a whole-sentence rewrite keeps at least half)."""
    strip = lambda s: s.rstrip(" \"'*_)”’")
    o, n = strip(old), strip(new)
    if not n:
        return "empty"
    if o and o[-1] in TERMINAL and n[-1] not in TERMINAL:
        return "no_terminal"
    nw, ow = words_of(n), words_of(o)
    if nw and nw[-1] in DANGLING and (not ow or ow[-1] != nw[-1]):
        return f"dangling:{nw[-1]}"
    floor = 0.5 * len(ow) if u["granularity"] == "sentence" else len(ow) - len(words_of(u["text"])) - 2
    if len(nw) < floor:
        return f"truncated:{len(nw)}/{len(ow)}"
    return None


def lm_score(url, model, prefix, sent, suffix):
    """(mean log-likelihood per token of sent, of suffix) under the LM, given prefix."""
    out = _post(url, "/completions", {"model": model, "prompt": prefix + sent + suffix, "max_tokens": 1,
                                      "echo": True, "logprobs": 0, "temperature": 0})
    if not out:
        return None
    lp = out["choices"][0]["logprobs"]
    a, b = len(prefix), len(prefix) + len(sent)
    s_lp, x_lp = [], []
    for tok, off, v in zip(lp["tokens"], lp["text_offset"], lp["token_logprobs"]):
        if v is None:
            continue
        if off < b and off + len(tok) > a:
            s_lp.append(v)
        elif b <= off < b + len(suffix):
            x_lp.append(v)
    mean = lambda xs: sum(xs) / len(xs) if xs else 0.0
    return mean(s_lp), mean(x_lp)


def lm_context(text, u):
    s0, e0 = u["sent_span"]
    return text[max(0, s0 - LM_PREFIX):s0], text[e0:e0 + LM_SUFFIX].split("\n\n")[0]


def judge_meaning(url, model, passage, old, new):
    if passage is None:  # a deletion: old and new are the passage with and without the sentence
        user = f"Original text:\n{old}\n\nEdited text:\n{new}\n\nSame meaning and facts? YES or NO."
    else:
        user = f"Passage:\n{passage}\n\nOriginal sentence: {old}\nEdited sentence: {new}\n\nSame meaning and facts? YES or NO."
    out = call_llm(url, model, user, 1, temperature=0.0, system=JUDGE, max_tokens=3)
    return bool(out) and out[0].strip().upper().startswith("YES")


class Gate:
    """Fluency and meaning gate for candidate sentence edits; every rejection is logged with its reason."""

    def __init__(self, args, pool, guard=None):
        self.args, self.pool = args, pool
        self.counts, self.log, self.lm_cache = {}, [], {}
        # strict mode (v4): deterministic meaning/register guards, then a two-direction judge
        self.guard = guard if guard is not None else (StrictGuard() if getattr(args, "strict", False) else None)

    def reject(self, doc, u, new, reason, detail=None):
        key = reason.split(":")[0]
        self.counts[key] = self.counts.get(key, 0) + 1
        self.log.append({"id": doc.get("id"), "sentence": sentence_of(doc["_text"], u), "span": u["text"],
                         "granularity": u["granularity"], "candidate": new, "gate": reason, **(detail or {})})

    def count(self, key):
        self.counts[key] = self.counts.get(key, 0) + 1

    def strict_reason(self, doc, sents, u, new):
        """Deterministic v4 guards for one candidate; a whole-sentence deletion drops a claim, so it is rejected."""
        t = doc["_text"]
        if new == "":
            return "strict_delete"
        s0, e0 = u["sent_span"]
        span = None if u["granularity"] == "sentence" else (u["start"] - s0, u["end"] - s0)
        cs, ce = context(t, sents, u)
        r = self.guard(t[s0:e0], new, span, t[cs:ce])
        return f"guard_{r}" if r else None

    def judge_one(self, it):
        """(ok, reason) from the meaning judge: strict two-direction judge in strict mode, else v3's YES/NO."""
        a = self.args
        doc, sents, u, new = it
        t = doc["_text"]
        cs, ce = context(t, sents, u)
        if self.guard is not None:
            ok, why = judge_strict(a.url, a.model, t[cs:ce], sentence_of(t, u), new, votes=a.judge_votes)
            return ok, why
        if new == "":
            ds, de = u["del"]
            return judge_meaning(a.url, a.model, None, t[cs:ce], tidy(t[cs:ds] + t[de:ce]) or "(nothing)"), "meaning"
        return judge_meaning(a.url, a.model, t[cs:ce], sentence_of(t, u), new), "meaning"

    def check(self, items, meaning=True):
        """items: [(doc, sents, u, new)], doc carrying _text. Returns the items that pass every gate:
        rules (doubled words, truncation) -> strict guards (v4) -> LM likelihood -> meaning judge
        (meaning=False skips the judge; strict runs judge lazily after scoring, see judge_lazy)."""
        a = self.args
        stage = []
        for it in items:
            doc, sents, u, new = it
            if self.guard is not None:
                self.count("reached_guard")
                r = self.strict_reason(doc, sents, u, new)
                if r:
                    self.reject(doc, u, new, r)
                    continue
            if new == "":  # whole-sentence deletion: only the meaning judge applies
                stage.append(it)
                continue
            self.count("reached_rules")
            old = sentence_of(doc["_text"], u)
            r = gate_doubled(old, new) or gate_truncated(old, new, u)
            if r:
                self.reject(doc, u, new, r)
                continue
            stage.append(it)
        if a.no_lm_gate:
            lm_ok = stage
        else:
            need = []
            for doc, sents, u, new in stage:
                if new != "":
                    prefix, suffix = lm_context(doc["_text"], u)
                    for sent in (sentence_of(doc["_text"], u), new):
                        k = (prefix, sent, suffix)
                        if k not in self.lm_cache and k not in need:
                            need.append(k)
            for k, v in zip(need, self.pool.map(lambda k: lm_score(a.url, a.model, *k), need)):
                self.lm_cache[k] = v
            lm_ok = []
            for it in stage:
                doc, sents, u, new = it
                if new == "":
                    lm_ok.append(it)
                    continue
                self.count("reached_lm")
                prefix, suffix = lm_context(doc["_text"], u)
                so = self.lm_cache.get((prefix, sentence_of(doc["_text"], u), suffix))
                sn = self.lm_cache.get((prefix, new, suffix))
                if not so or not sn:
                    self.reject(doc, u, new, "lm_error")
                    continue
                d_sent, d_next = round(sn[0] - so[0], 3), round(sn[1] - so[1], 3)
                u.setdefault("_lm", {})[new] = (d_sent, d_next)
                if d_sent < -a.lm_tol or (suffix.strip() and d_next < -a.lm_tol):
                    self.reject(doc, u, new, "lm", {"d_sent": d_sent, "d_next": d_next})
                    continue
                lm_ok.append(it)
        if a.no_meaning_gate or not meaning:
            return lm_ok
        todo = lm_ok
        self.counts["reached_meaning"] = self.counts.get("reached_meaning", 0) + len(todo)
        verdict = {id(it): v for it, v in zip(todo, self.pool.map(self.judge_one, todo))}
        out = []
        for it in lm_ok:
            ok, why = verdict[id(it)]
            if not ok:
                lm = (it[2].get("_lm") or {}).get(it[3])
                self.reject(it[0], it[2], it[3], why if self.guard is not None else "meaning",
                            {"d_sent": lm[0], "d_next": lm[1]} if lm else None)
                continue
            out.append(it)
        self.counts["accepted"] = self.counts.get("accepted", 0) + len(out)
        return out

    def judge_lazy(self, ranked, tries):
        """Strict mode: judge only what could be applied. ranked: {key: [(gain, item, extra)]} sorted best first.
        Each round judges the best remaining candidate of every unit in parallel; a rejected one makes room for the
        next, up to `tries` per unit. Returns {key: (gain, item, extra)} for units with an accepted candidate."""
        out, pos = {}, {k: 0 for k in ranked}
        for _ in range(tries):
            batch = [(k, ranked[k][pos[k]]) for k in ranked if k not in out and pos[k] < len(ranked[k])]
            if not batch:
                break
            self.counts["reached_meaning"] = self.counts.get("reached_meaning", 0) + len(batch)
            res = list(self.pool.map(lambda kb: self.judge_one(kb[1][1]), batch))
            for (k, cand), (ok, why) in zip(batch, res):
                pos[k] += 1
                it = cand[1]
                if ok:
                    out[k] = cand
                    self.counts["accepted"] = self.counts.get("accepted", 0) + 1
                else:
                    self.reject(it[0], it[2], it[3], why)
        return out


MD_ADDED_RE = re.compile(r"^\s*#{1,6}\s|\*\*|__|^\s*\*\s|\[[^\]]+\]\(|`|^\s*>", re.M)


def cosmetic(old, new):
    """True when a fix only changes punctuation, case or whitespace, or adds markdown.

    Such edits lower the detector score without changing the writing (e.g. dropping a final
    period), so they must not count as fixes (Alexey's review, 2026-12-11)."""
    norm = lambda s: re.sub(r"[\W_]+", " ", s.lower()).split()
    if norm(old) == norm(new):
        return True
    return bool(MD_ADDED_RE.search(new)) and not MD_ADDED_RE.search(old)


def apply(text, edits):
    """edits: [(start, end, replacement)] non-overlapping whole sentences, original coordinates."""
    out, pos = [], 0
    for s, e, r in sorted(edits):
        out.append(text[pos:s])
        out.append(r)
        pos = e
    out.append(text[pos:])
    t = "".join(out)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r" +([,.;:!?])", r"\1", t)
    t = re.sub(r"(^|\n)[ \t]+(?=\S)", r"\1", t)
    return t


def edit_of(u, fix):
    """(start, end, replacement): a fix replaces the unit's whole sentence; '' deletes the sentence."""
    if fix == "":
        s, e = u["del"]
        return (s, e, "")
    s0, e0 = u["sent_span"]
    return (s0, e0, fix)


# ---------------------------------------------------------------- core

def overlaps(a, b):
    """Fixes replace whole sentences, so two highlights conflict when they share a sentence."""
    return a["sent"] == b["sent"] or (a["start"] < b["end"] and b["start"] < a["end"])


def select(highs):
    """Best non-overlapping set: by gain, a contained unit replaces a longer one when it keeps >= 80% of the gain."""
    chosen = []
    for u in sorted(highs, key=lambda h: -h["gain"]):
        best = u
        while True:
            inner = [v for v in highs if v is not best and best["start"] <= v["start"] and v["end"] <= best["end"]
                     and (v["end"] - v["start"]) < (best["end"] - best["start"]) and v["gain"] >= 0.8 * best["gain"]]
            if not inner:
                break
            best = min(inner, key=lambda v: (v["end"] - v["start"], -v["gain"]))
        if not any(overlaps(best, c) for c in chosen) and best not in chosen:
            chosen.append(best)
    return sorted(chosen, key=lambda h: -h["gain"])


def candidates(work, texts, parsed, outs, gate):
    """Clean, filter and gate the sampled rewrites (and deletions) of each unit.
    Returns [(d, u, new_sentence, kind)] that pass every check; new_sentence '' deletes the sentence."""
    items, kinds = [], {}
    for (d, u), raws in zip(work, outs):
        doc = {"id": u.get("_doc_id"), "_text": texts[d]}
        old = sentence_of(texts[d], u)
        seen = set()
        for raw in raws:
            gate.count("candidates")
            f, why = clean_fix(u, raw, texts[d], parsed[d][0])
            if f is None:
                gate.reject(doc, u, raw.strip(), why)
                continue
            if f in seen:
                gate.count("duplicate")
                continue
            seen.add(f)
            if fact_keep(old, f) < 0.8:
                gate.reject(doc, u, f, "facts")
            elif cosmetic(old, f):
                gate.reject(doc, u, f, "cosmetic")
            else:
                items.append((doc, parsed[d][0], u, f))
                kinds[(id(u), f)] = (d, "rewrite")
        if u["del"] and fact_keep(u["text"], "") >= 0.8:
            f = delete_fix(u, texts[d])
            gate.count("candidates")
            if f == "" or (f not in seen and not cosmetic(old, f)):
                items.append((doc, parsed[d][0], u, f))
                kinds[(id(u), f)] = (d, "delete")
    passed = gate.check(items, meaning=gate.guard is None)
    return [(kinds[(id(u), f)][0], u, f, kinds[(id(u), f)][1], (doc, sents, u, f)) for doc, sents, u, f in passed]


def doubled_count(t):
    return len(DOUBLED_RE.findall(t))


def process_group(rows, args, unitizer, scorer, pool, gate):
    t0 = time.time()
    texts = [r[args.field] for r in rows]
    parsed = [unitizer(t) for t in texts]
    bases = scorer.score(texts)
    # prefilter: sentence deletion
    jobs, owners = [], []
    for d, (t, (sents, units)) in enumerate(zip(texts, parsed)):
        for u in units:
            if u["granularity"] == "sentence":
                jobs.append(apply(t, [edit_of(u, "")]))
                owners.append((d, u))
    sc = scorer.score(jobs) if jobs else []
    sdrop = {}
    for (d, u), s in zip(owners, sc):
        sdrop[(d, u["sent"])] = max(sdrop.get((d, u["sent"]), -1), bases[d] - s)
    t_pre = time.time() - t0
    # pick units from the top sentences
    work = []
    for d, (t, (sents, units)) in enumerate(zip(texts, parsed)):
        ranked = sorted({u["sent"] for u in units}, key=lambda i: -sdrop.get((d, i), -1))
        top = set(ranked[: args.top_sents])
        cand = [u for u in units if u["sent"] in top]
        cand.sort(key=lambda u: (-sdrop.get((d, u["sent"]), -1), GRAN.index(u["granularity"])))
        cand = cand[: args.max_units]
        for u in cand:
            u["sent_drop"] = round(sdrop.get((d, u["sent"]), 0), 4)
            work.append((d, u))
    t1 = time.time()
    outs = list(pool.map(lambda w: call_llm(args.url, args.model, prompt_for(texts[w[0]], parsed[w[0]][0], w[1]), args.k), work))
    t_llm = time.time() - t1
    t2 = time.time()
    for d, u in work:
        u["_doc_id"] = rows[d].get("id")
        u["_sentence"] = sentence_of(texts[d], u)
    passed = candidates(work, texts, parsed, outs, gate)
    t_gate = time.time() - t2
    vjobs, vown = [], []
    for d, u, f, kind, it in passed:
        u["n_fix"] = u.get("n_fix", 0) + 1
        vjobs.append(apply(texts[d], [edit_of(u, f)]))
        vown.append((d, u, f, kind, it))
    vs = scorer.score(vjobs) if vjobs else []
    best_rw, best_del = {}, {}
    if gate.guard is not None:
        # strict: the judge runs only on candidates that clear the gain threshold, best first per unit
        ranked = {}
        for (d, u, f, kind, it), sc in zip(vown, vs):
            g = bases[d] - sc
            if g >= args.min_gain:
                # a deletion must beat a rewrite by 25% to rank above it (a rewrite keeps the content)
                ranked.setdefault(id(u), []).append((g * (0.8 if kind == "delete" else 1.0), it, (g, f, kind)))
        for k in ranked:
            ranked[k].sort(key=lambda x: -x[0])
        t3 = time.time()
        ok = gate.judge_lazy(ranked, args.judge_tries)
        print(f"  lazy judge: {len(ok)}/{len(ranked)} units accepted in {time.time() - t3:.1f}s", file=sys.stderr, flush=True)
        for (d, u, f, kind, it), sc in zip(vown, vs):
            if id(u) in ok and ok[id(u)][2][1] == f:
                g = bases[d] - sc
                (best_del if kind == "delete" else best_rw)[id(u)] = (g, f, kind)
    else:
        for (d, u, f, kind, it), sc in zip(vown, vs):
            g = bases[d] - sc
            box = best_del if kind == "delete" else best_rw
            if id(u) not in box or g > box[id(u)][0]:
                box[id(u)] = (g, f, kind)
    for d, u in work:
        rw, dl = best_rw.get(id(u)), best_del.get(id(u))
        # prefer a rewrite (keeps the content) unless deletion is clearly better
        pick = rw if rw and (not dl or rw[0] >= 0.8 * dl[0]) else dl
        if pick:
            u["gain"], u["fix"], u["kind"] = pick
            u["gain_rewrite"] = round(rw[0], 4) if rw else None
            u["gain_delete"] = round(dl[0], 4) if dl else None
    results = []
    for d, r in enumerate(rows):
        units = [u for (dd, u) in work if dd == d]
        highs = [u for u in units if u.get("gain", -9) >= args.min_gain]
        chosen = select(highs)
        # greedy apply: each step takes the fix that lowers the current score most
        applied, cur, remaining = [], bases[d], chosen[: args.max_apply]
        while remaining:
            cands = [apply(texts[d], [edit_of(a, a["fix"]) for a in applied] + [edit_of(u, u["fix"])]) for u in remaining]
            ss = scorer.score(cands)
            # safety net: an edit that adds a doubled word to the document is never applied
            ss = [9.0 if doubled_count(c) > doubled_count(texts[d]) else x for c, x in zip(cands, ss)]
            i = min(range(len(ss)), key=lambda k: ss[k])
            if cur - ss[i] < args.min_step:
                break
            applied.append(remaining.pop(i))
            cur = ss[i]
        # leave posts that already read fine alone: the edits together must buy a clear drop
        if applied and bases[d] - cur < args.min_total:
            applied, cur = [], bases[d]
        final = apply(texts[d], [edit_of(a, a["fix"]) for a in applied])
        for u in units:
            u["selected"] = any(u is c for c in chosen)
            u["applied"] = any(u is a for a in applied)
        results.append({
            "id": r.get("id"), "title": r.get("title", ""), "channel": r.get("channel", r.get("source", "")),
            "text": texts[d], "words": len(texts[d].split()), "score_before": round(bases[d], 4),
            "score_after": round(cur, 4), "final_text": final, "n_units": len(parsed[d][1]),
            "n_scored": len(units),
            "highlights": [pub(u) for u in sorted(highs, key=lambda u: -u["gain"])],
            "candidates": [pub(u) for u in units],
        })
    t_score = time.time() - t2
    dt = time.time() - t0
    for res in results:
        res["sec"] = round(dt * res["words"] / max(1, sum(x["words"] for x in results)), 2)
    print(f"group of {len(rows)}: prefilter {t_pre:.1f}s, llm {t_llm:.1f}s ({len(work)} units), gate {t_gate:.1f}s, "
          f"score {t_score:.1f}s ({len(vjobs)} variants)", file=sys.stderr, flush=True)
    return results


def pub(u):
    return {"start": u["start"], "end": u["end"], "text": u["text"], "granularity": u["granularity"],
            "gain": round(u.get("gain", 0.0), 4), "fix": u.get("fix"), "deletable": u["del"] is not None,
            "sent_drop": u.get("sent_drop"), "selected": u.get("selected", False),
            "applied": u.get("applied", False), "del": u["del"], "sent": u["sent"],
            "gain_rewrite": u.get("gain_rewrite"), "gain_delete": u.get("gain_delete"),
            "kind": u.get("kind"), "sent_span": u["sent_span"],
            "sentence": u.get("_sentence"), "lm": (u.get("_lm") or {}).get(u.get("fix"))}


def recheck(results, args, scorer, pool, gate):
    """Precision proxy: selected fixes rescored alone (fresh batch), and rewrite fixes re-sampled."""
    jobs, own = [], []
    for res in results:
        for h in res["highlights"]:
            if h["selected"]:
                jobs.append(apply(res["text"], [edit_of(h, h["fix"])]))
                own.append((res, h))
    sc = scorer.score(jobs) if jobs else []
    for (res, h), s in zip(own, sc):
        h["gain_alone"] = round(res["score_before"] - s, 4)
    # fresh samples for rewrite fixes
    rw = [(res, h) for res, h in own if h.get("kind") == "rewrite"]
    outs = list(pool.map(lambda it: call_llm(args.url, args.model, prompt_for(it[0]["text"], it[0]["_sents"], it[1]), args.k), rw))
    items = []
    for (res, h), raws in zip(rw, outs):
        h["gain_resample"] = None
        doc = {"id": res["id"], "_text": res["text"]}
        for raw in set(raws):
            f, _ = clean_fix(h, raw, res["text"], res["_sents"])
            old = sentence_of(res["text"], h)
            if f and fact_keep(old, f) >= 0.8 and not cosmetic(old, f):
                items.append((doc, res["_sents"], h, f, res))
    # resamples pass the same gate (their rejections are not counted with the main run)
    sub = Gate(args, pool)
    sub.lm_cache = gate.lm_cache
    ok = {(id(h), f) for _, _, h, f in sub.check([it[:4] for it in items])}
    jobs, own2 = [], []
    for doc, sents, h, f, res in items:
        if (id(h), f) in ok:
            jobs.append(apply(res["text"], [edit_of(h, f)]))
            own2.append((res, h))
    sc = scorer.score(jobs) if jobs else []
    for (res, h), s in zip(own2, sc):
        g = round(res["score_before"] - s, 4)
        if h["gain_resample"] is None or g > h["gain_resample"]:
            h["gain_resample"] = g


def gold_report(results, path):
    def toks(s):
        return re.findall(r"[a-z0-9']+", s.lower())
    def jacc(a, b):
        a, b = set(toks(a)), set(toks(b))
        return len(a & b) / max(1, len(a | b))
    lines = []
    for g in read_jsonl(path):
        if g["label"] == "bad-boundary":
            frags = [f.strip() for f in g["span"].split("|")]
            bad = [h["text"] for r in results for h in r["candidates"] if h["text"] in frags]
            lines.append(f"bad-boundary fragments {frags} among candidate units: {len(bad)}")
            continue
        posts = [r for r in results if g["span"].split(". ")[0] in r["text"]]
        for r in posts:
            parts = [p for p in re.split(r"(?<=\.)\s+", g["span"]) if p]
            best_c = max([jacc(c["text"], g["span"]) for c in r["candidates"]] or [0])
            best_h = max([(jacc(h["text"], g["span"]), h) for h in r["highlights"]] or [(0, None)], key=lambda x: x[0])
            best_s = max([(jacc(h["text"], g["span"]), h) for h in r["highlights"] if h["selected"]] or [(0, None)], key=lambda x: x[0])
            if len(parts) > 1:  # sentence pair: hit if each part is covered by some highlight
                cov = [max([jacc(h["text"], p) for h in r["highlights"]] or [0]) >= 0.5 for p in parts]
                hit = all(cov)
            else:
                hit = best_h[0] >= 0.5
            want = "should NOT be highlighted" if g["label"] == "not-useful" else "should be highlighted"
            h = best_h[1]
            lines.append(f"[{g['label']}] {g['span']!r} in {r['id'][:8]} ({r['channel']}): {want}; "
                         f"candidate J={best_c:.2f}, highlight J={best_h[0]:.2f} "
                         f"{'HIT' if hit else 'MISS'}"
                         + (f" -> {h['text']!r} gain {h['gain']:.3f} fix {h['fix']!r}" if h and best_h[0] > 0.2 else ""))
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--field", default="text")
    ap.add_argument("--url", default="http://localhost:8004/v1")
    ap.add_argument("--model", default="deslop-dpo-r1")
    ap.add_argument("--k", type=int, default=4, help="rewrites per unit")
    ap.add_argument("--top-sents", type=int, default=8, help="sentences (by deletion drop) to mine per doc")
    ap.add_argument("--max-units", type=int, default=48, help="units scored per doc")
    ap.add_argument("--max-apply", type=int, default=8)
    ap.add_argument("--min-gain", type=float, default=MIN_GAIN)
    ap.add_argument("--min-step", type=float, default=0.005, help="greedy apply stops when the next fix gains less")
    ap.add_argument("--min-total", type=float, default=0.0, help="keep the post unchanged unless the fixes together gain this much")
    ap.add_argument("--strict", action="store_true",
                    help="v4: deterministic meaning/register guards + two-direction judge + edit thresholds "
                         "(defaults: --min-gain 0.035 --min-step 0.03 --min-total 0.05 --max-apply 3 --lm-tol 0.15)")
    ap.add_argument("--judge-votes", type=int, default=3, help="strict judge samples per direction; any [major] rejects")
    ap.add_argument("--judge-tries", type=int, default=3, help="strict: candidates judged per unit, best gain first")
    ap.add_argument("--group", type=int, default=8, help="docs processed together")
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default="", help="comma-separated id prefixes")
    ap.add_argument("--grep", default="", help="keep docs whose text contains this")
    ap.add_argument("--gold", default="")
    ap.add_argument("--no-recheck", action="store_true")
    ap.add_argument("--no-compile", action="store_true")
    ap.add_argument("--lm-tol", type=float, default=LM_TOL,
                    help="max drop in mean per-token log-likelihood (nats) of an edited sentence vs the original")
    ap.add_argument("--no-lm-gate", action="store_true")
    ap.add_argument("--no-meaning-gate", action="store_true")
    args = ap.parse_args()
    if args.strict:  # edit threshold (v4): fewer, clearly useful fixes; explicit flags still win
        given = set(sys.argv)
        for flag, attr, val in (("--min-gain", "min_gain", 0.035), ("--min-step", "min_step", 0.03), ("--lm-tol", "lm_tol", 0.15),
                                ("--min-total", "min_total", 0.05), ("--max-apply", "max_apply", 3)):
            if flag not in given:
                setattr(args, attr, val)

    from gpu_score import GpuScorer
    rows = [r for r in read_jsonl(args.inp) if (r.get(args.field) or "").strip()]
    if args.ids:
        pre = args.ids.split(",")
        rows = [r for r in rows if any(str(r.get("id", "")).startswith(p) for p in pre)]
    if args.grep:
        rows = [r for r in rows if args.grep in r[args.field]]
    if args.limit:
        rows = rows[: args.limit]
    unitizer = Units()
    scorer = GpuScorer(compile=not args.no_compile)
    scorer.score(["warm up the scorer. " * 50])
    pool = ThreadPoolExecutor(args.workers)
    gate = Gate(args, pool)
    t0 = time.time()
    results = []
    for i in range(0, len(rows), args.group):
        grp = rows[i: i + args.group]
        res = process_group(grp, args, unitizer, scorer, pool, gate)
        for r in res:
            r["_sents"] = unitizer(r["text"])[0]
        results += res
        for r in res:
            print(f"{str(r['id'])[:12]} {r['score_before']:.3f} -> {r['score_after']:.3f} "
                  f"{len(r['highlights'])} highlights, {sum(h['selected'] for h in r['highlights'])} selected, "
                  f"{sum(h['applied'] for h in r['highlights'])} applied", file=sys.stderr, flush=True)
    t_main = time.time() - t0
    if not args.no_recheck:
        recheck(results, args, scorer, pool, gate)
    words = sum(r["words"] for r in results)
    sel = [h for r in results for h in r["highlights"] if h["selected"]]
    alone = [h for h in sel if h.get("gain_alone") is not None]
    rs = [h for h in sel if "gain_resample" in h]
    drops = [r["score_before"] - r["score_after"] for r in results]
    summary = {
        "docs": len(results), "words": words, "sec": round(t_main, 1),
        "sec_per_100_words": round(100 * t_main / max(1, words), 2),
        "highlights": sum(len(r["highlights"]) for r in results), "selected": len(sel),
        "precision_alone": round(sum(h["gain_alone"] >= args.min_gain for h in alone) / max(1, len(alone)), 3),
        "precision_resample": round(sum((h["gain_resample"] or -1) >= args.min_gain for h in rs) / max(1, len(rs)), 3),
        "n_resample": len(rs),
        "mean_drop": round(sum(drops) / max(1, len(drops)), 4),
        "mean_before": round(sum(r["score_before"] for r in results) / max(1, len(results)), 4),
        "mean_after": round(sum(r["score_after"] for r in results) / max(1, len(results)), 4),
        "gran_selected": {g: sum(h["granularity"] == g for h in sel) for g in GRAN},
        "deletions_selected": sum(h.get("kind") == "delete" for h in sel),
        "docs_gaining_doubled_words": sum(doubled_count(r["final_text"]) > doubled_count(r["text"]) for r in results),
        "docs_changed": sum(r["final_text"] != r["text"] for r in results),
        "fixes_applied": sum(h["applied"] for r in results for h in r["highlights"]),
        "thresholds": {"min_gain": args.min_gain, "min_step": args.min_step, "min_total": args.min_total,
                       "max_apply": args.max_apply, "strict": args.strict},
        "gate": gate.counts,
        # share of all sampled candidates rejected at each check, and share of those reaching a gate it rejects
        "gate_reject_share": {k: round(v / max(1, gate.counts.get("candidates", 0)), 3) for k, v in gate.counts.items()
                              if k != "candidates" and not k.startswith("reached_")},
        "gate_reject_share_of_reached": {
            "rules": round((gate.counts.get("doubled", 0) + gate.counts.get("no_terminal", 0) + gate.counts.get("dangling", 0)
                            + gate.counts.get("truncated", 0) + gate.counts.get("empty", 0)) / max(1, gate.counts.get("reached_rules", 0)), 3),
            "lm": round(gate.counts.get("lm", 0) / max(1, gate.counts.get("reached_lm", 0)), 3),
            "meaning": round(gate.counts.get("meaning", 0) / max(1, gate.counts.get("reached_meaning", 0)), 3)},
    }
    for r in results:
        r.pop("_sents", None)
    write_jsonl(args.out, results)
    rej = re.sub(r"\.jsonl$", "", args.out) + ".rejects.jsonl"
    write_jsonl(rej, gate.log)
    print(f"{len(gate.log)} rejections with reasons -> {rej}", file=sys.stderr)
    print(json.dumps(summary, indent=1))
    if args.gold:
        for line in gold_report(results, args.gold):
            print(line)


if __name__ == "__main__":
    main()
