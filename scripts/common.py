"""Shared helpers: text cleanup, jsonl io and the stylint slop scorer."""
import json
import re
from pathlib import Path

FRONTMATTER_RE = re.compile(r"\A---\n.*?\n---\n", re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
FOOTNOTE_DEF_RE = re.compile(r"^\[\^[^\]]+\]:.*$", re.M)
FOOTNOTE_REF_RE = re.compile(r"\[\^[^\]]+\]")
INVISIBLE_RE = re.compile("[​‌‍⁠﻿­]")


def clean_markdown(text: str) -> str:
    text = FRONTMATTER_RE.sub("", text)
    text = COMMENT_RE.sub("", text)
    text = FOOTNOTE_DEF_RE.sub("", text)
    text = FOOTNOTE_REF_RE.sub("", text)
    text = INVISIBLE_RE.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def take_words(text: str, max_words: int) -> str:
    """Keep whole paragraphs until max_words is reached."""
    out, n = [], 0
    for para in text.split("\n\n"):
        w = len(para.split())
        if out and n + w > max_words:
            break
        out.append(para)
        n += w
    return "\n\n".join(out)


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


_engine = None


def slop_score(text: str) -> float:
    """Document score as stylint --slop computes it (max over 510-token chunks)."""
    global _engine
    from stylint import slop

    if _engine is None:
        _engine = slop._load_engine()
    return round(slop.score_text(text, engine=_engine).score, 4)


TOKEN_FACT_RE = re.compile(r"\b(?:\d[\d.,%]*|[A-Z][A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*)\b|https?://\S+")


SENTENCE_START_RE = re.compile(r"(?:^|[.!?:]\s+|\n\s*(?:[-*#>]+\s*|\d+[.)]\s*)?)$")


def _is_fact(text: str, m: re.Match) -> bool:
    tok = m.group(0)
    if tok.startswith("http") or any(c.isdigit() for c in tok):
        return True
    # a capitalized word at the start of a sentence or line ("The", "We") is not a name,
    # unless it has inner capitals or dots (DataTalks.Club, GitHub)
    if SENTENCE_START_RE.search(text[max(0, m.start() - 6):m.start()]) and not any(
            c.isupper() or c == "." for c in tok[1:]):
        return False
    return True


def fact_keep(source: str, output: str) -> float:
    """Share of numbers, names and links from source that appear in output.

    A cheap proxy for fact preservation. Capitalized words at the start of a sentence or
    line are skipped unless they look like names; used to filter training pairs and samples."""
    facts = {m.group(0).rstrip(".,") for m in TOKEN_FACT_RE.finditer(source) if _is_fact(source, m)}
    facts = {f for f in facts if len(f) > 1}
    if not facts:
        return 1.0
    return sum(f in output for f in facts) / len(facts)


NUMBER_WORDS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}


def same_fact_present(fact: str, text: str) -> bool:
    """True if `fact` is in `text` up to case and number words ("2" vs "two", "Memory" vs "memory")."""
    low = text.lower()
    if fact.lower() in low:
        return True
    words = re.findall(r"[a-z]+", low)
    if fact.isdigit():
        return any(NUMBER_WORDS.get(w) == fact for w in words)
    return NUMBER_WORDS.get(fact.lower()) in re.findall(r"\d+", text)
