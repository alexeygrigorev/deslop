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
