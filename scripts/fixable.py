"""Fixable spans (highlighter v2): mark units whose plain rewrite verifiably lowers the slop score.

1. Candidate units, never across a sentence boundary: sentences, clauses (split at , ; : dashes and
   coordinating/subordinating conjunctions, plus spaCy clause subtrees: advcl, relcl, ccomp, conj, ...),
   noun phrases and verb phrases (spaCy en_core_web_sm). Units are trimmed of leading/trailing function
   words, punctuation and whitespace. Code blocks, URLs and template lines (dates, times, prices,
   "Time: 17:00 CET (11:00 AM ET)") are skipped.
2. Prefilter: delete each sentence and rescore the document (GPU scorer); units are taken from the
   sentences with the biggest drop.
3. Gain by replacement: for each unit sample K rewrites IN CONTEXT (the model sees the passage with the
   unit marked and returns only its replacement) plus deletion where it is grammatical; rescore the full
   document with each variant; gain = base - best variant that keeps the facts
   (common.fact_keep(unit, fix) >= 0.8; a unit with facts is never deleted).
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

SYSTEM = """You fix AI-sounding phrasing in one marked span of a text by Alexey Grigorev, a software engineer who runs DataTalks.Club and writes casually for practitioners.
The user gives a passage with one span marked as [[...]]. Rewrite only that span the way Alexey would say it to a colleague: short common words, contractions, concrete verbs, a little informal. Never make it more formal or more abstract. Avoid hype, marketing words, em dashes, dramatic setups and polished storytelling.
Keep every fact, name and number from the span. Do not add facts.
The replacement must fit grammatically back into the sentence in place of the span.
Return only the replacement text for the span, without brackets, quotes or explanations."""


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
                 "del": None}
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

def call_llm(url, model, user, n, temperature=1.0):
    body = {"model": model, "n": n, "temperature": temperature, "min_p": 0.05, "max_tokens": 160,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return [c["message"]["content"] or "" for c in json.load(r)["choices"]]
        except Exception as ex:  # noqa: BLE001
            err = ex
            time.sleep(2 * (attempt + 1))
    print(f"llm failed: {err}", file=sys.stderr)
    return []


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


def prompt_for(text, sents, u):
    ctx_s, ctx_e = context(text, sents, u)
    passage = text[ctx_s:u["start"]] + "[[" + u["text"] + "]]" + text[u["end"]:ctx_e]
    return f"Passage:\n{passage}\n\nSpan to rewrite: {u['text']}"


def clean_fix(u, raw, text, sents):
    """The replacement for the unit, or None when the output is not a drop-in replacement
    (echoes the passage, copies the surrounding context, or changes the length too much)."""
    r = raw.strip()
    if "[[" in r or "\n" in r or r.lower().startswith(("passage", "span to", "here is", "here's")):
        return None
    for q in ('"', "'", "“", "”", "*"):
        if len(r) > 1 and r.startswith(q) and r.endswith(q if q != "“" else "”"):
            r = r[1:-1].strip()
    r = r.replace(" — ", ", ").replace("—", ", ").replace(" – ", ", ")
    orig = u["text"]
    if not r or words_of(r) == words_of(orig):
        return None
    if orig[-1] not in ".!?" and r[-1] in ".!?" and not r.endswith("..."):
        r = r[:-1].rstrip()
    if not r:
        return None
    if orig[0].islower() and r[0].isupper() and len(r) > 1 and r[1].islower() and r.split()[0] not in ("I", "I'm", "I've", "I'll"):
        r = r[0].lower() + r[1:]
    if orig[0].isupper() and r[0].islower():
        r = r[0].upper() + r[1:]
    ctx_s, ctx_e = context(text, sents, u)
    outside = ngrams(words_of(text[ctx_s:u["start"]])) | ngrams(words_of(text[u["end"]:ctx_e]))
    if (ngrams(words_of(r)) & outside) - ngrams(words_of(orig)):
        return None
    nw, no = len(words_of(r)), len(words_of(orig))
    if nw < max(1, 0.4 * no) or nw > 2 * no + 3:
        return None
    return r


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
    """edits: [(start, end, replacement)] non-overlapping, original coordinates."""
    out, pos = [], 0
    for s, e, r in sorted(edits):
        out.append(text[pos:s])
        out.append(r)
        pos = e
    out.append(text[pos:])
    t = "".join(out)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r" +([,.;:!?])", r"\1", t)
    t = re.sub(r"([,;:])\1+", r"\1", t)
    t = re.sub(r",([.!?])", r"\1", t)
    t = re.sub(r"(^|\n)[ \t]+(?=\S)", r"\1", t)
    return t


def edit_of(u, fix):
    """(start, end, replacement) for a fix; '' means deletion over the unit's deletion range."""
    if fix == "":
        s, e = u["del"]
        return (s, e, "")
    return (u["start"], u["end"], fix)


# ---------------------------------------------------------------- core

def overlaps(a, b):
    return a["start"] < b["end"] and b["start"] < a["end"]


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


def process_group(rows, args, unitizer, scorer, pool):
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
    vjobs, vown = [], []
    for (d, u), raws in zip(work, outs):
        fixes = []
        for raw in raws:
            f = clean_fix(u, raw, texts[d], parsed[d][0])
            if f and f not in fixes and fact_keep(u["text"], f) >= 0.8 and not cosmetic(u["text"], f):
                fixes.append(f)
        if u["del"] and fact_keep(u["text"], "") >= 0.8:
            fixes.append("")
        u["n_fix"] = len(fixes)
        for f in fixes:
            vjobs.append(apply(texts[d], [edit_of(u, f)]))
            vown.append((d, u, f))
    vs = scorer.score(vjobs) if vjobs else []
    best_rw, best_del = {}, {}
    for (d, u, f), s in zip(vown, vs):
        g = bases[d] - s
        box = best_del if f == "" else best_rw
        if id(u) not in box or g > box[id(u)][0]:
            box[id(u)] = (g, f)
    for d, u in work:
        rw, dl = best_rw.get(id(u)), best_del.get(id(u))
        # prefer a rewrite (keeps the content) unless deletion is clearly better
        pick = rw if rw and (not dl or rw[0] >= 0.8 * dl[0]) else dl
        if pick:
            u["gain"], u["fix"] = pick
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
            i = min(range(len(ss)), key=lambda k: ss[k])
            if cur - ss[i] < 0.005:
                break
            applied.append(remaining.pop(i))
            cur = ss[i]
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
    print(f"group of {len(rows)}: prefilter {t_pre:.1f}s, llm {t_llm:.1f}s ({len(work)} units), "
          f"score {t_score:.1f}s ({len(vjobs)} variants)", file=sys.stderr, flush=True)
    return results


def pub(u):
    return {"start": u["start"], "end": u["end"], "text": u["text"], "granularity": u["granularity"],
            "gain": round(u.get("gain", 0.0), 4), "fix": u.get("fix"), "deletable": u["del"] is not None,
            "sent_drop": u.get("sent_drop"), "selected": u.get("selected", False),
            "applied": u.get("applied", False), "del": u["del"], "sent": u["sent"],
            "gain_rewrite": u.get("gain_rewrite"), "gain_delete": u.get("gain_delete")}


def recheck(results, args, scorer, pool):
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
    rw = [(res, h) for res, h in own if h["fix"] != ""]
    outs = list(pool.map(lambda it: call_llm(args.url, args.model, prompt_for(it[0]["text"], it[0]["_sents"], it[1]), args.k), rw))
    jobs, own2 = [], []
    for (res, h), raws in zip(rw, outs):
        h["gain_resample"] = None
        for raw in raws:
            f = clean_fix(h, raw, res["text"], res["_sents"])
            if f and fact_keep(h["text"], f) >= 0.8:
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
    ap.add_argument("--group", type=int, default=8, help="docs processed together")
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default="", help="comma-separated id prefixes")
    ap.add_argument("--grep", default="", help="keep docs whose text contains this")
    ap.add_argument("--gold", default="")
    ap.add_argument("--no-recheck", action="store_true")
    ap.add_argument("--no-compile", action="store_true")
    args = ap.parse_args()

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
    t0 = time.time()
    results = []
    for i in range(0, len(rows), args.group):
        grp = rows[i: i + args.group]
        res = process_group(grp, args, unitizer, scorer, pool)
        for r in res:
            r["_sents"] = unitizer(r["text"])[0]
        results += res
        for r in res:
            print(f"{str(r['id'])[:12]} {r['score_before']:.3f} -> {r['score_after']:.3f} "
                  f"{len(r['highlights'])} highlights, {sum(h['selected'] for h in r['highlights'])} selected, "
                  f"{sum(h['applied'] for h in r['highlights'])} applied", file=sys.stderr, flush=True)
    t_main = time.time() - t0
    if not args.no_recheck:
        recheck(results, args, scorer, pool)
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
        "deletions_selected": sum(h["fix"] == "" for h in sel),
    }
    for r in results:
        r.pop("_sents", None)
    write_jsonl(args.out, results)
    print(json.dumps(summary, indent=1))
    if args.gold:
        for line in gold_report(results, args.gold):
            print(line)


if __name__ == "__main__":
    main()
