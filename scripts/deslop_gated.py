"""Gated deslop for Alexey's posts: pre-clean the source, then local sentence edits, every edit gated.

Objective (PLAN.md "Objective, revised"): the detector score alone rewards flat template text, so an
edit counts only if it keeps every idea, invents nothing, adds no stylint violation or markdown, does
not lose a pairwise quality judgment, and then lowers the slop score.

Steps per post
0. Skip units that are not copy (DataOps briefs: "Angle:", "Source idea:", "Do not approve ...").
1. Pre-clean: a judge model proposes exact-substring edits that remove content tells present in the
   source (catalog `detect: llm-prompt` content tells for posts + Alexey's marks: platform/format
   framing, learning lead-ins, filler restating logistics). Only the proposed spans change.
2. Local edits: rank sentences by how much deleting each lowers the document score (GpuScorer),
   rewrite only the worst sentence in context (n candidates from the deslop model, URLs masked),
   keep the rest verbatim; recompute the ranking after each accepted edit. If no local edit is
   accepted, try whole prose paragraphs (worst first).
3. Gates for every edit and for the final text: markdown, facts (restore.py diff), plain stylint
   (rule_spans.py tag counts must not grow), template lead-ins, content coverage (judge lists ideas
   of the pre-cleaned post and checks each with a quote from the candidate), pairwise quality
   (judge with 3 Substack references, both orders), then a lower slop score.

Usage (pgx1, inside deslop-slopgpu with --network=host, --gpus all):
  python deslop_gated.py run IN.jsonl OUT.jsonl
  python deslop_gated.py calibrate ../data/restore_test_out2.jsonl OUT.jsonl   # judge reliability
Defaults: rewriter deslop-dpo-r1 on :8004, judge qwen35-9b on :8006.
"""
import argparse
import json
import random
import re
import sys
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import read_jsonl, same_fact_present, write_jsonl
from restore import facts, mask_urls, unmask
from rewrite import SYSTEM

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MIN_GAIN = 0.02

# ---------------------------------------------------------------------------
# LLM calls (retries copied from rewrite.call)
# ---------------------------------------------------------------------------


def chat(url, model, messages, temperature=0.7, max_tokens=2048, extra=None):
    body = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False}, **(extra or {})}
    req = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    # a shared, overloaded server can time out; one slow request must not kill a long run
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.load(r)["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"request failed (attempt {attempt + 1}): {e}", flush=True)
            time.sleep(10 * (attempt + 1))
    return ""


def parse_json(s):
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s.strip())
    m = re.search(r"[\[{].*[\]}]", s, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


class Judge:
    def __init__(self, url, model):
        self.url, self.model = url, model

    def ask(self, prompt, temperature=0.0, max_tokens=1500):
        for _ in range(3):  # retry on unparsable output
            raw = chat(self.url, self.model, [{"role": "user", "content": prompt}], temperature, max_tokens)
            if not raw:  # a dead judge must stop the run, not reject every edit silently
                raise RuntimeError(f"judge {self.url} gave no answer after retries")
            out = parse_json(raw)
            if out is not None:
                return out
            temperature = 0.3
        return None


# ---------------------------------------------------------------------------
# 0. Skip units that are briefs or notes, not copy
# ---------------------------------------------------------------------------

NOTES_MARKERS = [r"^Angle:", r"^Source idea:", r"^Working title:", r"^Channel:", r"^Draft status:",
                 r"^Sources to use", r"Do not (?:approve|schedule|publish|send)", r"not written yet",
                 r"^Idea only", r"to be filled", r"^Publish(?: day teaser)?:"]

IS_COPY = """Below is a text from a content pipeline. Is it publishable copy (a post or article a reader would see),
or notes/instructions for a writer (a brief, an outline, a plan, placeholders, "do not publish")?
Answer JSON: {{"kind": "copy" | "notes", "reason": "one short sentence"}}

TEXT:
{text}"""


def skip_reason(text, judge):
    hits = [p for p in NOTES_MARKERS if re.search(p, text, re.M | re.I)]
    if len(hits) >= 2:
        return f"planning notes, not copy (markers: {', '.join(h.strip('^') for h in hits[:4])})"
    v = judge.ask(IS_COPY.format(text=text), max_tokens=200)
    if v and v.get("kind") == "notes":
        return "planning notes, not copy (judge: " + str(v.get("reason", ""))[:120] + ")"
    return None


# ---------------------------------------------------------------------------
# Deterministic gates: markdown, facts, stylint, template lead-ins
# ---------------------------------------------------------------------------

MD = {
    "heading": re.compile(r"^\s{0,3}#{1,6}\s", re.M),
    "bold": re.compile(r"\*\*\S|__\S"),
    "star-bullet": re.compile(r"^\s*[*+]\s", re.M),
    "md-link": re.compile(r"\[[^\]\n]+\]\([^)\s]+\)"),
    "backtick": re.compile(r"`"),
    "quote": re.compile(r"^\s*>", re.M),
    "dash-bullet": re.compile(r"^\s*-\s", re.M),
}


def md_counts(t):
    return {k: len(r.findall(t)) for k, r in MD.items()}


def md_gate(orig, cand):
    """Posts are plain text. No markdown the original did not have; '- ' lists only if the original had them."""
    o, c = md_counts(orig), md_counts(cand)
    bad = [k for k in MD if c[k] > o[k] and not (k == "dash-bullet" and o[k] > 0)]
    return bad


def md_normalize(orig, cand):
    """Strip markdown a candidate added: headings dropped (or kept as a plain line if their words are not
    elsewhere), bold markers removed, '* ' bullets to '- ' when the original had a list, md links to text + url."""
    o = md_counts(orig)
    out = []
    for line in cand.split("\n"):
        m = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line)
        if m and o["heading"] == 0:
            body = m.group(1).strip()
            rest = cand.replace(line, "")
            if body.lower().rstrip("?.!") in rest.lower() or body.lower().rstrip("?.!") in orig.lower():
                continue  # a title repeated from the text
            line = body
        if o["star-bullet"] == 0 and re.match(r"^\s*[*+]\s", line):
            line = re.sub(r"^(\s*)[*+]\s", r"\1- ", line) if o["dash-bullet"] else re.sub(r"^\s*[*+]\s+", "", line)
        if o["bold"] == 0:
            line = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda x: x.group(1) or x.group(2), line)
        if o["md-link"] == 0:
            line = re.sub(r"\[([^\]\n]+)\]\(([^)\s]+)\)", r"\1: \2", line)
        if o["backtick"] == 0:
            line = line.replace("`", "")
        out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def fact_diff(ref, cand):
    """restore.py logic: facts of ref missing in cand, facts in cand that ref does not have."""
    fr, fc = facts(ref), facts(cand)
    # same_fact_present: case and number words ("two" = "2") are the same fact, not a new one
    missing = sorted(f for f in fr if not same_fact_present(f, cand))
    invented = sorted(f for f in fc - fr if not any(f.lower() in x.lower() for x in fr) and not same_fact_present(f, ref))
    return missing, invented


_rule_spans = None


def lint_tags(text):
    global _rule_spans
    if _rule_spans is None:
        for p in ("/deslop/stylint", str(ROOT / "stylint")):
            if Path(p).is_dir() and p not in sys.path:
                sys.path.insert(0, p)
        from rule_spans import rule_spans
        _rule_spans = rule_spans
    return Counter(s["tag"] for s in _rule_spans(text))


def lint_gate(ref, cand):
    a, b = lint_tags(ref), lint_tags(cand)
    return sorted(f"{t}+{b[t] - a[t]}" for t in b if b[t] > a[t])


# Template moves Alexey marked (data_gold/alexey_marks.jsonl) that plain stylint misses
TEMPLATE_RE = re.compile(
    r"in this (?:lesson|workshop|session|talk|post|webinar)[^.\n]{0,20}(?:you(?:'|’)ll|you will|we(?:'|’)ll|we will) (?:learn|cover)"
    r"|(?:here(?:'|’)s )?what you(?:'|’)ll (?:learn|get)|key takeaways|the recording will be available"
    r"|(?:lightning lesson|live) on maven|(?:this|it) is a free \d+[- ]minutes?",
    re.I)
EMPTY_LABEL_RE = re.compile(r"^[^\n]{1,60}:\s*$(?!\n\s*\S)", re.M)  # "Label:" with nothing after it


def template_gate(ref, cand):
    bad = [m.group(0) for m in TEMPLATE_RE.finditer(cand) if m.group(0).lower() not in ref.lower()]
    n_ref, n_cand = len(EMPTY_LABEL_RE.findall(ref.strip())), len(EMPTY_LABEL_RE.findall(cand.strip()))
    if n_cand > n_ref:
        bad.append("empty label line")
    return bad


def cheap_gates(ref, cand, allow_missing=False):
    """Deterministic gates against the reference text. Returns {gate: problem} for failures."""
    fails = {}
    md = md_gate(ref, cand)
    if md:
        fails["markdown"] = md
    missing, invented = fact_diff(ref, cand)
    if invented or (missing and not allow_missing):
        fails["facts"] = {"missing": missing, "invented": invented}
    urls_ref = set(re.findall(r"https?://[^\s)>\]]+", ref))
    if urls_ref - set(re.findall(r"https?://[^\s)>\]]+", cand)):
        fails["links"] = sorted(urls_ref - set(re.findall(r"https?://[^\s)>\]]+", cand)))
    lt = lint_gate(ref, cand)
    if lt:
        fails["stylint"] = lt
    tp = template_gate(ref, cand)
    if tp:
        fails["template"] = tp
    return fails


# ---------------------------------------------------------------------------
# LLM gates: coverage and pairwise quality
# ---------------------------------------------------------------------------

IDEAS = """List every idea, claim, example and piece of reasoning in this post, one short item each, in order.
Include the argument (why something matters, what goes wrong, what the reader gets), stories and examples.
State each item the way the post says it, not as an interpretation ("The argument is that ...").
Leave out: event format or platform names, and repeated logistics. Date, time and links count as ONE item "logistics".

POST:
{text}

Answer JSON: {{"ideas": ["...", "..."]}}"""

COVER = """Check whether each idea from an original post is still present in a rewritten post.
An idea is present if the rewrite states it, even in other words. It is missing if it is dropped,
turned into something vaguer, or only hinted at. For "logistics", check the date, time and link are there.

IDEAS:
{ideas}

REWRITE:
{cand}

For each idea give a quote from the REWRITE that carries it, copied exactly, or "" if missing.
Answer JSON: {{"checks": [{{"idea": 1, "present": true, "quote": "..."}}, ...]}}"""


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def quoted(q, nc):
    """The quote is in the candidate, allowing small copy slips (80% of it as one exact run)."""
    if q in nc:
        return True
    import difflib
    m = difflib.SequenceMatcher(None, q, nc, autojunk=False).find_longest_match(0, len(q), 0, len(nc))
    return m.size >= 0.8 * len(q)


def ideas_of(judge, text):
    v = judge.ask(IDEAS.format(text=text))
    return [str(x) for x in (v or {}).get("ideas", []) if str(x).strip()]


def coverage(judge, ideas, cand):
    """Missing ideas. A 'present' answer counts only if its quote is really in the candidate."""
    if not ideas:
        return ["(judge returned no ideas)"]
    v = judge.ask(COVER.format(ideas="\n".join(f"{i}. {x}" for i, x in enumerate(ideas, 1)), cand=cand),
                  max_tokens=2500)
    if not v:
        return ["(judge returned no answer)"]
    by = {}
    for c in v.get("checks", []):
        try:
            by[int(c.get("idea"))] = c
        except (TypeError, ValueError):
            continue
    nc = norm(cand)
    missing = []
    for i, idea in enumerate(ideas, 1):
        c = by.get(i)
        q = norm(str((c or {}).get("quote", "")))
        if not c or not c.get("present") or not q or not quoted(q, nc):
            missing.append(idea)
    return missing


_REFS = None


def refs():
    global _REFS
    if _REFS is None:
        p = ROOT / "data" / "voice_refs.json"  # the 3 REFS of voice_judge_pack.py, from substack_chunks_all
        _REFS = [r["text"] for r in json.loads(p.read_text(encoding="utf-8"))]
    return _REFS


PAIR = """You judge social posts by Alexey Grigorev. Here are three texts he wrote:

{refs}

Two versions of the same post follow. Which one is better: more specific and concrete, more engaging
to read, and closer to the author's voice in the references? A version is worse if it drops the
argument or the story, reads like an event listing or a template ("In this lesson, you'll learn:",
label lines, filler that restates details), is vaguer, or adds markdown. If they are about equally
good, say "tie".

VERSION A:
{a}

VERSION B:
{b}

Answer JSON: {{"reason": "one or two sentences", "better": "A" | "B" | "tie"}}"""


def pairwise(judge, ref, cand, rng):
    """Both orders, first one random. Each order gives the candidate +1 (wins), 0 (tie) or -1 (loses).
    The candidate loses if its total is negative: it must not be judged worse more often than better."""
    rf = "\n\n".join(f"REFERENCE {i}:\n{t}" for i, t in enumerate(refs(), 1))
    orders = [(ref, cand, "B"), (cand, ref, "A")]
    rng.shuffle(orders)
    def one(o):
        a, b, cand_pos = o
        v = judge.ask(PAIR.format(refs=rf, a=a, b=b), max_tokens=300) or {}
        w = str(v.get("better", "tie")).strip().upper()
        return {"cand_as": cand_pos, "better": w, "reason": str(v.get("reason", ""))[:300],
                "vote": 0 if w not in ("A", "B") else (1 if w == cand_pos else -1)}
    with ThreadPoolExecutor(2) as ex:
        votes = list(ex.map(one, orders))
    return sum(x["vote"] for x in votes), votes


def full_gates(judge, ref, ideas, cand, rng, allow_missing_facts=False):
    """All gates, cheap first. Returns (ok, record)."""
    rec = {"cheap": cheap_gates(ref, cand, allow_missing_facts)}
    if rec["cheap"]:
        return False, rec
    rec["coverage_missing"] = coverage(judge, ideas, cand)
    if rec["coverage_missing"]:
        return False, rec
    rec["pairwise"], rec["votes"] = pairwise(judge, ref, cand, rng)
    return rec["pairwise"] >= 0, rec


# ---------------------------------------------------------------------------
# 1. Pre-clean
# ---------------------------------------------------------------------------

PRECLEAN_TELLS = ["platform-format-framing", "meta-about-the-text", "internal-process-leak",
                  "throat-clearing-announcement", "register-self-comment-line-narration",
                  "register-self-comment-what-you-have-at-the-end"]
EXTRA_TELLS = [  # Alexey's marks on the before/after page, 2026-12-11 (data_gold/alexey_marks.jsonl)
    ("learning-lead-in", "A lead-in that announces what the reader will learn instead of saying it "
     "(\"In this lesson, you'll learn:\"). Drop it or let the next sentence say the thing."),
    ("logistics-filler", "Filler that restates details given elsewhere (\"This is a free 60-minutes long "
     "lesson. I'll do a live demo.\" next to the date and time). Keep logistics once: date, time, link."),
]


_TELLS = None


def load_tells():
    """Pre-clean tells from catalog/tells.yaml (loaded once; a broken catalog falls back to Alexey's marks)."""
    global _TELLS
    if _TELLS is not None:
        return _TELLS
    import yaml
    try:
        cat = yaml.safe_load((ROOT / "catalog" / "tells.yaml").read_text(encoding="utf-8"))
    except Exception as e:
        print(f"catalog unreadable ({e.__class__.__name__}); pre-clean uses Alexey's marks only", flush=True)
        _TELLS = [("platform-format-framing", "Naming the event format or platform (\"a free 60 minute Lightning "
                   "Lesson on Maven\"). Readers care about what they get; the format belongs in one logistics line at most.")] + EXTRA_TELLS
        return _TELLS
    by = {t["id"]: t for t in cat["tells"]}
    out = []
    for i in PRECLEAN_TELLS:
        if i not in by:
            continue
        t = by[i]
        bad = t.get("bad") or []
        ex = "; ".join(f'"{b}"' for b in (bad if isinstance(bad, list) else [bad])[:2])
        out.append((i, f"{t['description']}" + (f" Examples: {ex}" if ex else "")))
    _TELLS = out + EXTRA_TELLS
    return _TELLS


PRECLEAN = """You prepare a LinkedIn post by Alexey Grigorev for editing. Find only these problems in it:

{tells}

Rules:
- Propose minimal edits. Everything else stays word for word.
- Never remove the argument, a story, an example or a claim about the topic.
- Keep the date, the time and the link exactly once, in plain words. If the date and time are given twice
  (in a sentence and again in "Date:"/"Time:" lines), keep the sentence version and drop the repeated lines.
- If removing a phrase breaks a sentence, give the minimally repaired sentence as "new".
- Do not add anything new: no new lines, links or labels. No markdown.
- Each edit covers one sentence or one line. Several small edits are better than one big one.

POST:
{text}

Answer JSON: {{"edits": [{{"old": "text copied exactly from the post", "new": "replacement, or empty to delete", "tell": "id"}}]}}
Return {{"edits": []}} if none of the problems is in the post."""


def tidy(t):
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    t = re.sub(r" +([.,!?])", r"\1", t)
    return t.strip()


def adds_facts(old, new):
    """A pre-clean edit may only remove or rephrase: no link, name or number the old span lacks."""
    return bool(fact_diff(old, new)[1]) or bool(set(re.findall(r"https?://\S+", new)) - set(re.findall(r"https?://\S+", old)))


NL = chr(10)


def split_edit(old, new):
    """A multi-line edit as line edits, so one bad line (an added link) does not sink the rest."""
    import difflib
    a, b = old.split(NL), new.split(NL)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op in ("delete", "replace"):
            olds, news = a[i1:i2], b[j1:j2]
            if op == "replace" and len(olds) == len(news):
                out += [(o, n) for o, n in zip(olds, news)]
            elif op == "replace":
                out.append((NL.join(olds), NL.join(news)))
            else:
                out += [(o, "") for o in olds]
        # pure insertions are dropped: pre-clean never adds lines
    return [(o, n) for o, n in out if o.strip()]


def dedupe_labels(text):
    """Drop 'Date:/Time:/When:' lines whose value is already stated elsewhere in the post (logistics once)."""
    applied = []
    for m in list(re.finditer(r"^(?:Format|Platform)\s*:.*$", text, re.M)):  # platform-format-framing
        text = text.replace(m.group(0), "", 1)
        applied.append({"old": m.group(0), "new": "", "tell": "platform-format-framing (format line)"})
    for m in list(re.finditer(r"^(?:Date|Time|When|Day)\s*:\s*(.+)$", text, re.M)):
        val = m.group(1).strip().rstrip(".")
        rest = text[:m.start()] + text[m.end():]
        if len(val) > 4 and val.lower() in rest.lower():
            text = text.replace(m.group(0), "", 1)
            applied.append({"old": m.group(0), "new": "", "tell": "logistics-filler (repeated)"})
    return text, applied


def apply_edits(text, edits):
    applied = []
    pairs = []
    for e in edits or []:
        old, new = str(e.get("old", "")), str(e.get("new", ""))
        if NL in old.strip():
            pairs += [(o, n, e.get("tell", "")) for o, n in split_edit(old, new)]
        else:
            pairs.append((old, new, e.get("tell", "")))
    for old, new, tell in pairs:
        if not old.strip() or old == new or text.count(old) != 1 or adds_facts(old, new):
            continue
        text = text.replace(old, new)
        applied.append({"old": old, "new": new, "tell": tell})
    text, more = dedupe_labels(text)
    return tidy(text), applied + more


FRAMING_IDEA_RE = re.compile(r"\b(?:maven|lightning lesson|format|platform|hosted on|"
                             r"free \d+[- ]?minutes?|\d+[- ]?minutes? (?:long|session|lesson)|live demo|demo live)\b", re.I)


def deletion_only(old, new):
    """Pre-clean only cuts: the new words are the old words in order with some removed, plus at most one
    short glue word ("I built X at DTC" -> "DTC built X" is a rewrite, not a cut)."""
    a = [w.strip(".,:;!?\"'()").lower() for w in old.split()]
    b = [w.strip(".,:;!?\"'()").lower() for w in new.split()]
    i, extra = 0, 0
    for w in b:
        j = i
        while j < len(a) and a[j] != w:
            j += 1
        if j == len(a):  # not found later in the old text: an inserted word
            extra += 1
            if extra > 1 or len(w) > 4:
                return False
            continue
        i = j + 1
    return True


def preclean(text, judge, scorer, rng, n=3):
    """Edits are pooled from n proposals and kept one at a time: each must only remove words, pass the
    deterministic gates (facts may go with the framing, links may not), and the result must pass the
    coverage gate (PLAN.md point 5). No pairwise judge here: the edits only delete source tells."""
    tells = NL.join(f"- {i}: {d}" for i, d in load_tells())
    prompt = PRECLEAN.format(tells=tells, text=text)
    with ThreadPoolExecutor(n) as ex:
        props = list(ex.map(lambda k: parse_json(chat(judge.url, judge.model,
                     [{"role": "user", "content": prompt}], 0.0 if k == 0 else 0.5, 1500)), range(n)))
    ideas = ideas_of(judge, text)
    pool, seen = [], set()
    for p in props:
        for e in (p or {}).get("edits", []) or []:
            key = (str(e.get("old", "")), str(e.get("new", "")))
            if key not in seen:
                seen.add(key)
                pool.append(e)
    tried, cur, kept = [], text, []
    for e in pool:
        old, new = str(e.get("old", "")), str(e.get("new", ""))
        if (len(new.split()) > len(old.split()) - 1 or not deletion_only(old, new)) and NL not in old.strip():
            tried.append({"edits": [{"old": old, "new": new, "tell": e.get("tell", "")}], "ok": False,
                          "gates": {"cheap": {"not a removal": True}}})
            continue
        if old.strip().endswith(":") and not new.strip():  # deleting a list lead-in leaves a bare list
            tried.append({"edits": [{"old": old, "new": new, "tell": e.get("tell", "")}], "ok": False,
                          "gates": {"cheap": {"removes a list lead-in": True}}})
            continue
        cand, applied = apply_edits(cur, [e])
        applied = [a for a in applied if not a["tell"].endswith("(repeated)") and "(format line)" not in a["tell"]] or applied
        if cand == cur:
            continue
        fails = cheap_gates(cur, cand, allow_missing=True)
        tried.append({"edits": applied, "ok": not fails, "gates": {"cheap": fails}})
        if not fails:
            cur, kept = cand, kept + applied
    cand, more = apply_edits(cur, [])  # deterministic: format lines, repeated date/time lines
    if cand != cur and not cheap_gates(cur, cand, allow_missing=True):
        cur, kept = cand, kept + more
    if cur == text:
        return text, ideas, tried, None
    if len(cur.split()) < 0.6 * len(text.split()):
        tried.append({"edits": kept, "ok": False, "gates": {"cheap": {"too much removed": True}}})
        return text, ideas, tried, None
    miss = coverage(judge, ideas, cur)
    # the pre-clean removes format/platform framing and logistics filler on purpose (PLAN.md point 5):
    # an idea that is only about those does not count as lost
    excused = [m for m in miss if FRAMING_IDEA_RE.search(m)]
    miss = [m for m in miss if m not in excused]
    tried.append({"edits": kept, "text": cur, "ok": not miss, "gates": {"coverage_missing": miss},
                  "excused": excused, "final": True})
    if miss:
        return text, ideas, tried, None
    return cur, ideas, tried, {"edits": kept, "text": cur}


# ---------------------------------------------------------------------------
# 2. Local edits
# ---------------------------------------------------------------------------

SENT_RE = re.compile(r"(?:[^.!?\n]|[.!?](?=[^\s.!?]))+(?:[.!?]+|$)")  # "AGENTS.md", "1.5" stay inside

# Sentence-level tells Alexey marked that the model must fix (FEEDBACK.md, data_gold/alexey_marks.jsonl).
# Sentences with them are tried first, and a candidate must remove the pattern.
KNOWN_TELLS = [
    ("what-x-and-what-y", re.compile(r"\bwhat \w+(?: \w+)? and what \w+", re.I)),
    ("turned-x-into-y", re.compile(r"\bhow I turned\b|\bI(?:'ll|’ll| will) show (?:you )?how I\b", re.I)),
    ("contrast-pair-one-that", re.compile(r"(?:^|[.!?]\s+)One that \w+")),
    ("planted-anecdote", re.compile(r"\b(?:My|His|Her|Our|Their) [\w ]{0,25}\bonce\b")),
    ("your-own-x-should", re.compile(r"\byour own \w+ should\b", re.I)),
    ("slow-and-expensive", re.compile(r"\bslow and expensive\b", re.I)),
]


def known_tells(sent):
    return [i for i, r in KNOWN_TELLS if r.search(sent)]


SENT_JUDGE = """An editor changed one sentence of a post. Check the new sentence in context.

POST (old sentence marked with [[ ]]):
{post}

OLD SENTENCE: {old}
NEW SENTENCE: {new}

Reject the new sentence if any of these is true: it is not correct, natural English (dangling "it",
clumsy or non-native phrasing); punctuation got worse (a missing comma that makes a run-on); it says
less or something different from the old one; it is vaguer or clumsier than the old one; it adds
a template phrase or filler.
Answer JSON: {{"problem": "short description or empty", "ok": true | false}}"""


def sentence_ok(judge, doc, s, e, new):
    v = judge.ask(SENT_JUDGE.format(post=doc[:s] + "[[" + doc[s:e] + "]]" + doc[e:], old=doc[s:e], new=new),
                  max_tokens=200) or {}
    return bool(v.get("ok")), str(v.get("problem", ""))[:200]

LOCAL = """Here is a post. Rewrite only the sentence marked with [[ ]] so it reads like a person wrote it, in the
author's voice. Keep its meaning, facts and links. Plain text, no markdown. Return only the new sentence.

POST:
{post}"""


QUOTE_RE = re.compile(r'"[^"\n]{12,}"|“[^”\n]{12,}”')


def sentences(text, min_words=5):
    """Sentence spans worth editing. Quoted text (a prompt the author shows, a title) stays verbatim."""
    quotes = [m.span() for m in QUOTE_RE.finditer(text)]
    spans, pos = [], 0
    for line in text.split("\n"):
        if re.match(r"^\s*[A-Z][\w ]{0,20}:\s", line):  # logistics label lines ("Time: ...") stay as they are
            pos += len(line) + 1
            continue
        for m in SENT_RE.finditer(line):
            s = m.group(0)
            a, b = pos + m.start(), pos + m.end()
            if any(qa < b and a < qb and (qb - qa) > 0.5 * (b - a) for qa, qb in quotes):
                continue
            if len(s.split()) >= min_words and "[LINK" not in s and not re.search(r"https?://", s):
                lead = len(s) - len(s.lstrip())
                spans.append((pos + m.start() + lead, pos + m.end()))
        pos += len(line) + 1
    return spans


def clean_sentence(c, sent):
    c = c.strip().strip("[]").strip()
    c = re.sub(r"^(?:#+\s*|[*-]\s+)", "", c) if not re.match(r"^\s*[-*]\s", sent) else c
    if "\n" in c:
        c = c.split("\n")[0].strip()
    return c


def best_aligned(out, sent, doc, s, e):
    """The DPO model often returns the whole post instead of one sentence; take the output sentence that
    best matches the target and is not just one of its neighbours copied back."""
    import difflib
    parts = [x.strip() for x in SENT_RE.findall(out.replace("\n", " ")) if x.strip()]
    others = {doc[a:b].strip() for a, b in sentences(doc, 1) if (a, b) != (s, e)}
    parts = [p for p in parts if p not in others]
    if not parts:
        return ""
    return max(parts, key=lambda p: difflib.SequenceMatcher(None, p.lower(), sent.lower()).ratio())


def sentence_candidates(doc, s, e, args):
    """n rewrites of the sentence alone (what the DPO model was trained for) plus n/2 rewrites in context
    (sentence marked in the post), aligned back to one sentence. Overlong outputs are dropped."""
    sent = doc[s:e]
    m_sent, u1 = mask_urls(sent)
    m_doc, u2 = mask_urls(doc[:s] + "[[" + sent + "]]" + doc[e:])
    jobs = [[{"role": "system", "content": SYSTEM}, {"role": "user", "content": m_sent}]] * args.n + \
           [[{"role": "system", "content": SYSTEM}, {"role": "user", "content": LOCAL.format(post=m_doc)}]] * max(1, args.n // 2)
    with ThreadPoolExecutor(len(jobs)) as ex:
        outs = list(ex.map(lambda m: chat(args.url, args.model, m, 0.9, 600, {"min_p": 0.05}), jobs))
    cands = []
    for k, o in enumerate(outs):
        if not o:
            continue
        o = unmask(o, u1 if k < args.n else u2)
        if not re.search("[’‘“”]", doc):  # the model writes curly quotes; the posts use straight ones
            o = o.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
        # headings the model adds ("## Memory Workshop") are dropped before picking the sentence
        o = NL.join(l for l in o.split(NL) if l.strip() and not re.match(r"^\s{0,3}#{1,6}\s", l)).strip()
        c = clean_sentence(o, sent) if k < args.n and NL not in o else best_aligned(o, sent, doc, s, e)
        if c and len(c.split()) <= 2 * len(sent.split()) + 5:
            cands.append(c)
    return list(dict.fromkeys(cands))


def try_edit(doc, s, e, cands, args, judge, scorer, ref, ideas, rng, base, kind):
    """Gate candidates for doc[s:e]; return (new_doc, new_score, record) or (None, None, record)."""
    tells = known_tells(doc[s:e])
    rec = {"kind": kind, "original": doc[s:e], "known_tells": tells, "candidates": []}
    min_gain = 0.0 if tells else MIN_GAIN  # a marked tell is worth fixing for any score drop
    docs = []
    for c in cands:
        if not c or c == doc[s:e]:
            continue
        d = doc[:s] + c + doc[e:]
        if md_gate(ref, d):  # normalize added markdown, then gate again
            d = md_normalize(ref, d)
        docs.append((c, d))
    if not docs:
        rec["result"] = "no candidates"
        return None, None, rec
    scores = scorer.score([d for _, d in docs])
    ranked = sorted(zip(docs, scores), key=lambda x: x[1])
    llm_used = 0
    for (c, d), sc in ranked:
        cr = {"text": c, "score": round(sc, 3)}
        rec["candidates"].append(cr)
        if base - sc < min_gain or sc >= base:
            cr["rejected"] = "score"
            continue
        left = [t for t in tells if dict(KNOWN_TELLS)[t].search(c)]
        if left:
            cr["rejected"] = {"tell kept": left}
            continue
        cheap = cheap_gates(ref, d)
        if cheap:
            cr["rejected"] = {"cheap": cheap}
            continue
        if llm_used >= args.llm_tries:  # judge calls are the slow part
            cr["rejected"] = "not judged (limit)"
            continue
        llm_used += 1
        if kind == "sentence":
            ok, problem = sentence_ok(judge, doc, s, e, c)
            if not ok:
                cr["rejected"] = {"sentence_judge": problem}
                continue
        miss = coverage(judge, ideas, d)
        if miss:
            cr["rejected"] = {"coverage_missing": miss}
            continue
        pw, votes = pairwise(judge, ref, d, rng)
        cr["pairwise"], cr["votes"] = pw, votes
        if pw < 0:
            cr["rejected"] = "pairwise"
            continue
        cr["accepted"] = True
        rec["result"] = "accepted"
        rec["before"], rec["after"] = round(base, 3), round(sc, 3)
        return d, sc, rec
    rec["result"] = "rejected"
    return None, None, rec


def local_edits(doc, args, judge, scorer, ideas, rng):
    ref = doc
    base = scorer.score([doc])[0]
    steps, tried = [], set()
    for _ in range(args.max_tries):
        spans = [sp for sp in sentences(doc) if doc[sp[0]:sp[1]] not in tried]
        if not spans or (base < 0.2 and not any(known_tells(doc[a:b]) for a, b in spans)):
            break
        drops = scorer.score([doc[:s] + doc[e:] for s, e in spans])
        # marked tells first, then the sentence whose deletion lowers the score most
        (s, e), drop = min(zip(spans, drops), key=lambda x: (not known_tells(doc[x[0][0]:x[0][1]]), x[1]))
        sent = doc[s:e]
        tried.add(sent)
        cands = sentence_candidates(doc, s, e, args)
        new, sc, rec = try_edit(doc, s, e, cands, args, judge, scorer, ref, ideas, rng, base, "sentence")
        rec["deletion_score"] = round(drop, 3)
        steps.append(rec)
        why = Counter(next(iter(c["rejected"])) if isinstance(c.get("rejected"), dict) else c.get("rejected", "ok")
                      for c in rec["candidates"])
        print(f"   sentence {rec['result']:9s} {sent[:70]!r} {dict(why)}", flush=True)
        if new:
            # do not edit the new sentence again in a later round
            tried.update(new[a:b] for a, b in sentences(new) if new[a:b] not in doc)
            doc, base = new, sc
    return doc, base, steps


def is_prose(par):
    lines = [l.strip() for l in par.splitlines() if l.strip()]
    if not lines or len(par.split()) < 20:
        return False
    if all(l.startswith(("-", "*", "#", ">", "|")) or l[:3].rstrip(".)").isdigit() for l in lines):
        return False
    return not re.match(r"^[A-Z][\w ]{0,20}:\s", lines[0])


def paragraph_edits(doc, args, judge, scorer, ideas, rng):
    ref = doc
    base = scorer.score([doc])[0]
    steps = []
    pars = doc.split("\n\n")
    idx = [i for i, p in enumerate(pars) if is_prose(p)
           and sum(len(q) for q in QUOTE_RE.findall(p)) < 0.5 * len(p)]  # a quoted prompt stays verbatim
    if not idx:
        return doc, base, steps
    drops = scorer.score(["\n\n".join(p for j, p in enumerate(pars) if j != i) for i in idx])
    for i, _ in sorted(zip(idx, drops), key=lambda x: x[1])[:3]:
        pars = doc.split("\n\n")
        if i >= len(pars):
            break
        s = sum(len(p) + 2 for p in pars[:i])
        e = s + len(pars[i])
        masked, urls = mask_urls(pars[i])
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": masked}]
        with ThreadPoolExecutor(args.n) as ex:
            outs = list(ex.map(lambda _: chat(args.url, args.model, msgs, 0.8, 1024, {"min_p": 0.05}), range(args.n)))
        cands = list(dict.fromkeys(unmask(o, urls).strip() for o in outs if o))
        new, sc, rec = try_edit(doc, s, e, cands, args, judge, scorer, ref, ideas, rng, base, "paragraph")
        steps.append(rec)
        print(f"   paragraph {rec['result']:9s} {pars[i][:60]!r}", flush=True)
        if new:
            doc, base = new, sc
    return doc, base, steps


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


class LockedScorer:
    """GpuScorer shared by post threads."""

    def __init__(self):
        import threading
        from gpu_score import GpuScorer
        self.s, self.lock = GpuScorer(), threading.Lock()

    def score(self, texts):
        with self.lock:
            return self.s.score(texts)


def run(args):
    import threading
    for u in (args.url, args.judge_url):  # fail fast if a server is down
        urllib.request.urlopen(u + "/models", timeout=30).read()
    scorer = LockedScorer()
    judge = Judge(args.judge_url, args.judge_model)
    rows = read_jsonl(args.inp)
    order = {r["id"]: i for i, r in enumerate(rows)}
    done = {r["id"]: r for r in read_jsonl(args.out)} if Path(args.out).exists() and args.resume else {}
    out, lock = list(done.values()), threading.Lock()

    def save(row):  # save after each post, in input order
        with lock:
            out.append(row)
            write_jsonl(args.out, sorted(out, key=lambda x: order.get(x["id"], 0)))

    todo = [r for r in rows if r["id"] not in done]
    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(lambda r: save(one_post(r, args, judge, scorer, random.Random(args.seed + order[r["id"]]))), todo))


def one_post(r, args, judge, scorer, rng):
    orig, title = r["text"], r.get("title", "")
    print(f"== {title[:70]}", flush=True)
    o = scorer.score([orig])[0]
    why = skip_reason(orig, judge)
    if why:
        print(f"   skipped: {why}", flush=True)
        return {"id": r["id"], "title": title, "skipped": why, "orig_score": round(o, 3), "original": orig}
    pre, ideas0, pre_tried, pre_best = preclean(orig, judge, scorer, rng)
    p = scorer.score([pre])[0]
    ideas = ideas_of(judge, pre) if pre != orig else ideas0
    print(f"   pre-clean {o:.2f} -> {p:.2f} ({len(pre_best['edits']) if pre_best else 0} edits)", flush=True)
    final, f, steps = local_edits(pre, args, judge, scorer, ideas, rng)
    mode = "sentence"
    if final == pre:
        final, f, steps2 = paragraph_edits(pre, args, judge, scorer, ideas, rng)
        steps += steps2
        mode = "paragraph" if final != pre else "none"
    final_check = None
    if final != pre:  # the whole final text against the pre-cleaned post
        ok, final_check = full_gates(judge, pre, ideas, final, rng)
        final_check["ok"] = ok
        if not ok:
            final, f, mode = pre, p, "reverted"
    row = {"id": r["id"], "title": title, "orig_score": round(o, 3), "preclean_score": round(p, 3),
           "final_score": round(f, 3), "mode": mode,
           "edits_accepted": 0 if mode == "reverted" else sum(s.get("result") == "accepted" for s in steps), "edits_tried": len(steps),
           "ideas": ideas, "preclean_edits": pre_best["edits"] if pre_best else [],
           "preclean_tried": pre_tried, "steps": steps, "final_check": final_check,
           "original": orig, "preclean": pre, "final": final}
    print(f"   {title[:40]}: {o:.2f} -> pre {p:.2f} -> final {f:.2f} "
          f"({row['edits_accepted']}/{row['edits_tried']} edits, {mode})", flush=True)
    return row


def calibrate(args):
    """Judge reliability on restore.py outputs: run coverage, cheap and pairwise gates on original vs final."""
    judge = Judge(args.judge_url, args.judge_model)
    rows = []
    for r in read_jsonl(args.inp):
        cand = r["final"] if r["final"] != r["original"] else r.get("rewrite", r["original"])
        if cand != r["original"]:
            rows.append((r, cand))

    def one(x):
        r, cand = x
        orig = r["original"]
        rng = random.Random(args.seed + len(orig))
        ideas = ideas_of(judge, orig)
        cheap = cheap_gates(orig, cand)
        miss = coverage(judge, ideas, cand)
        pw, votes = pairwise(judge, orig, cand, rng)
        self_miss = coverage(judge, ideas, orig)  # the original must cover its own ideas
        row = {"id": r["id"], "title": r["title"], "orig_score": r["orig_score"], "cand_score": r.get("final_score"),
               "ideas": ideas, "coverage_missing": miss, "self_coverage_missing": self_miss, "cheap": cheap,
               "pairwise": pw, "votes": votes,
               "verdict": "reject" if (cheap or miss or pw < 0) else "accept", "candidate": cand}
        print(f"{r['title'][:50]:50s} ideas {len(ideas)} missing {len(miss)} self-missing {len(self_miss)} "
              f"pairwise {pw:+d} cheap {sorted(cheap)} -> {row['verdict']}", flush=True)
        return row
    with ThreadPoolExecutor(args.workers) as ex:
        write_jsonl(args.out, list(ex.map(one, rows)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "calibrate"])
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--url", default="http://localhost:8004/v1")
    ap.add_argument("--model", default="deslop-dpo-r1")
    ap.add_argument("--judge-url", default="http://localhost:8006/v1")
    ap.add_argument("--judge-model", default="qwen35-9b")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--max-tries", type=int, default=6, help="sentences to try per post")
    ap.add_argument("--llm-tries", type=int, default=3)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--workers", type=int, default=10, help="posts in parallel")
    args = ap.parse_args()
    (run if args.cmd == "run" else calibrate)(args)


if __name__ == "__main__":
    main()
