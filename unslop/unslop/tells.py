"""The tells catalog (catalog/tells.yaml): regex hits on a text, and the entries that go into the fix prompt."""
from __future__ import annotations

import re
from functools import lru_cache

import yaml

from . import CATALOG

# pattern strings in the catalog that describe a check instead of being a regex
NOT_REGEX = ("logic:", "umbrella:", "substring", "stylint ", "see ")
# categories whose tells a sentence rewrite can fix (the prompt lists these for the text's scope)
PROMPT_CATEGORIES = ("rhetorical-pattern", "framing-meta", "hype-register", "vocabulary", "sentence-construction")


@lru_cache(maxsize=1)
def catalog() -> list[dict]:
    return yaml.safe_load(open(CATALOG, encoding="utf-8"))["tells"]


def _as_list(x):
    return x if isinstance(x, list) else ([x] if x else [])


def in_scope(t: dict, scope: str) -> bool:
    s = set(_as_list(t.get("scope")))
    return not s or "all" in s or scope in s


@lru_cache(maxsize=4)
def regex_tells(scope: str, skip_stylint: bool) -> list[tuple[dict, re.Pattern]]:
    """(tell, compiled pattern) for regex-detected tells in scope. skip_stylint: leave out tells stylint also checks."""
    out = []
    for t in catalog():
        det = _as_list(t.get("detect"))
        if "regex" not in det or not in_scope(t, scope):
            continue
        if skip_stylint and any(str(d).startswith("stylint:") for d in det):
            continue
        for p in _as_list(t.get("pattern")):
            if not isinstance(p, str) or p.lower().startswith(NOT_REGEX):
                continue
            try:
                out.append((t, re.compile(p, re.M)))
                break  # the first usable pattern per tell
            except re.error:
                continue
    return out


def regex_hits(text: str, scope: str, skip_stylint: bool = True) -> list[dict]:
    """[{start, end, match, id, name}] for every regex tell match outside code fences."""
    fences = [(m.start(), m.end()) for m in re.finditer(r"```.*?```", text, re.S)]
    hits = []
    for t, rx in regex_tells(scope, skip_stylint):
        for m in rx.finditer(text):
            if m.end() <= m.start() or any(a <= m.start() < b for a, b in fences):
                continue
            hits.append({"start": m.start(), "end": m.end(), "match": m.group(0).strip(), "id": t["id"], "name": t["name"]})
    return sorted(hits, key=lambda h: h["start"])


def by_stylint_tag(tag: str) -> list[dict]:
    return [t for t in catalog() if f"stylint:{tag}" in _as_list(t.get("detect"))]


def by_id(tid: str) -> dict | None:
    return next((t for t in catalog() if t["id"] == tid), None)


def brief(t: dict, max_desc: int = 220) -> str:
    """One prompt line for a tell: name, description, and one bad -> good example when the catalog has both."""
    desc = " ".join(str(t.get("description", "")).split())
    if len(desc) > max_desc:
        desc = desc[:max_desc].rsplit(" ", 1)[0] + "..."
    line = f"- {t['name']} ({t['id']}): {desc}"
    bad, good = _as_list(t.get("bad")), _as_list(t.get("good"))
    if bad and good:
        line += f' Example: "{str(bad[0])[:120]}" -> "{str(good[0])[:120]}"'
    return line


def alexey_tells(scope: str) -> list[dict]:
    """Tells Alexey marked himself in a review (merged_from "alexey-review:..."), for the scope. They always go into
    the rewrite prompt, whatever the detector and the rules found."""
    return [t for t in catalog() if any(str(m).startswith("alexey-review:") for m in _as_list(t.get("merged_from")))
            and set(_as_list(t.get("scope"))) & {scope, "all"}]


def alexey_hits(text: str, scope: str) -> list[dict]:
    """The alexey_tells whose pattern matches text (their detect is llm-prompt, so regex_hits skips them)."""
    out = []
    for t in alexey_tells(scope):
        for p in _as_list(t.get("pattern")):
            try:
                if isinstance(p, str) and re.search(p, text, re.I | re.M):
                    out.append(t)
                    break
            except re.error:
                continue
    return out


def prompt_tells(hit_ids: list[str], scope: str, n_general: int = 30) -> list[dict]:
    """Tells for the fix prompt: every tell that hit the text, then general sentence-level tells for the scope."""
    seen, out = set(), []
    for tid in hit_ids:
        t = by_id(tid)
        if t and tid not in seen:
            seen.add(tid)
            out.append(t)
    general = [t for t in catalog() if t.get("category") in PROMPT_CATEGORIES and t["id"] not in seen
               and set(_as_list(t.get("scope"))) & {scope, "all"}]
    general.sort(key=lambda t: PROMPT_CATEGORIES.index(t["category"]))
    return out + general[:n_general]


# ---------------------------------------------------------------- calibration against human prose
# Per tell id / stylint tag: hits per 1k words on human prose (Simple English Wikipedia 2022, 4,000 texts) vs our AI
# drafts (copied from data_local/simplewiki/tell_calibration.json; see docs/product/findings.md). Only rules that fire
# clearly more on AI text count as AI tells; the rest are house-style notes. Formatting differences (bold, italic,
# bare URLs, emoji bullets) separate genres more than authors, so they are house style too.
TELL_RATIO = 3.0
FORMAT_ONLY = {"bold", "italic", "bare-url", "emoji-bullet", "middle-dot-fact-line"}


@lru_cache(maxsize=1)
def calibration() -> dict:
    import json
    from pathlib import Path
    p = Path(__file__).with_name("tell_calibration.json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def is_tell(key: str) -> bool:
    """True when a tell id or stylint tag fires clearly more often on AI drafts than on human prose."""
    c = calibration().get(key)
    return bool(c) and key not in FORMAT_ONLY and c["ratio"] >= TELL_RATIO and c["ai_per_1k"] > 0
