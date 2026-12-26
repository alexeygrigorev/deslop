#!/usr/bin/env python3
"""Deterministic preservation gates for deslop training pairs (lens 3, section 1.5).

Usage: preserve_gate.py SOURCE TARGET [--max-score 0.18] [--skip-stylint] [--json]

A candidate target is accepted only if EVERY gate passes, no exceptions:
  1. links   - every link URL in the source (Markdown [text](url) targets and
               bare URLs) appears in the target at least as many times.
  2. math    - every math span ($$...$$, $...$, \\(...\\), \\[...\\]) in the
               source appears verbatim in the target, with multiplicity.
  3. code    - every fenced code block and inline `code` span in the source
               appears verbatim in the target, with multiplicity.
  4. coverage- at least 98% of the source's numbers and proper nouns
               (capitalized tokens) appear in the target.
  5. length  - word-count ratio target/source inside [0.90, 1.10].
  6. structure - heading count and list-item count are unchanged.
  7. stylint - stylint (with the draft ignore set bare-url, prose-question,
               question-opener) reports zero findings on the target.
  8. score   - only when --max-score is given: local slop-detect score of the
               target is strictly below the given threshold.

Bench header blocks (leading Model:/Genre:/Topic:/Prompt:/Score: lines) are
stripped from both sides before all checks, so pairs are gated on body text.

Exit 0 = PASS (all gates), 1 = FAIL, 2 = usage error.
"""
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HEADER_LINE = re.compile(r"^(Model|Genre|Topic|Prompt|Score)\s*:", re.I)
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
BARE_URL = re.compile(r"https?://[^\s)\]]+")
MATH = re.compile(r"\$\$.+?\$\$|\$[^$\n]+?\$|\\\(.+?\\\)|\\\[.+?\\\]", re.S)
FENCE = re.compile(r"```.*?```", re.S)
INLINE_CODE = re.compile(r"`[^`\n]+`")
NUMBER = re.compile(r"\d[\d.,:%/-]*")
PROPER = re.compile(r"\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)?\b")
HEADING = re.compile(r"^#{1,6}\s", re.M)
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+", re.M)
WORD = re.compile(r"\S+")
STYLINT_IGNORE = "bare-url,prose-question,question-opener"


def strip_header(text: str) -> str:
    lines = text.splitlines()
    i = 0
    while i < len(lines) and (HEADER_LINE.match(lines[i]) or lines[i].strip() == ""):
        if HEADER_LINE.match(lines[i]):
            i += 1
            # a header value may wrap; only single-line headers occur in bench files
            while i < len(lines) and lines[i].strip() == "":
                i += 1
            break
        i += 1
    # simpler robust pass: drop any leading block of header lines
    body = []
    started = False
    for ln in lines:
        if not started and (HEADER_LINE.match(ln) or ln.strip() == ""):
            continue
        started = True
        body.append(ln)
    return "\n".join(body).strip()


def multiset_missing(source_items, target_items):
    need = Counter(source_items)
    have = Counter(target_items)
    missing = []
    for item, n in need.items():
        if have[item] < n:
            missing.append((item, n - have[item]))
    return missing


def extract_links(text):
    urls = MD_LINK.findall(text)
    urls += [u.rstrip(".,;") for u in BARE_URL.findall(MD_LINK.sub("", text))]
    return urls


SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
WORD_TOKEN = re.compile(r"[A-Za-z][A-Za-z'-]*")


def proper_nouns(text):
    """Capitalized names that are capitalized mid-sentence too, so plain
    sentence-initial and heading words do not count as facts."""
    names = set()
    text = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
    for chunk in SENT_SPLIT.split(text):
        chunk = chunk.lstrip("#-*0123456789. )")
        tokens = WORD_TOKEN.findall(chunk)
        for i, tok in enumerate(tokens):
            if i > 0 and tok[:1].isupper():
                names.add(tok)
    return names


def coverage(source, target):
    facts = set(NUMBER.findall(source)) | proper_nouns(source)
    if not facts:
        return 1.0, []
    missing = sorted(f for f in facts if f not in target)
    return 1.0 - len(missing) / len(facts), missing


def stylint_findings(path):
    out = subprocess.run(
        ["stylint", "--no-next", "--ignore", STYLINT_IGNORE, str(path)],
        capture_output=True, text=True, timeout=300,
    )
    text = (out.stdout or "") + (out.stderr or "")
    # stylint prints one finding per line containing a rule tag in [brackets]
    findings = [ln for ln in text.splitlines() if re.search(r"\[[a-z0-9-]+\]", ln)]
    return out.returncode, findings, text.strip().splitlines()[-1] if text.strip() else ""


def slop_score(path):
    out = subprocess.run(["slop-detect", str(path)], capture_output=True, text=True, timeout=600)
    m = re.search(r"score\s+([0-9.]+)", out.stdout + out.stderr)
    return float(m.group(1)) if m else None


def gate(source_text, target_text, max_score=None, skip_stylint=False):
    src = strip_header(source_text)
    tgt = strip_header(target_text)
    results = {}

    missing_links = multiset_missing(extract_links(src), extract_links(tgt))
    results["links"] = {"pass": not missing_links, "missing": [u for u, _ in missing_links]}

    missing_math = multiset_missing(MATH.findall(src), MATH.findall(tgt))
    results["math"] = {"pass": not missing_math, "missing": [s for s, _ in missing_math]}

    src_code = FENCE.findall(src) + INLINE_CODE.findall(FENCE.sub("", src))
    tgt_code = FENCE.findall(tgt) + INLINE_CODE.findall(FENCE.sub("", tgt))
    missing_code = multiset_missing(src_code, tgt_code)
    results["code"] = {"pass": not missing_code, "missing": [s[:60] for s, _ in missing_code]}

    cov, missing_facts = coverage(src, tgt)
    results["coverage"] = {"pass": cov >= 0.98, "value": round(cov, 4), "missing": missing_facts[:20]}

    sw, tw = len(WORD.findall(src)), len(WORD.findall(tgt))
    ratio = (tw / sw) if sw else 0.0
    results["length"] = {"pass": 0.90 <= ratio <= 1.10, "ratio": round(ratio, 4),
                         "source_words": sw, "target_words": tw}

    sh, th = len(HEADING.findall(src)), len(HEADING.findall(tgt))
    sl, tl = len(LIST_ITEM.findall(src)), len(LIST_ITEM.findall(tgt))
    results["structure"] = {"pass": sh == th and sl == tl,
                            "headings": [sh, th], "list_items": [sl, tl]}

    if skip_stylint:
        results["stylint"] = {"pass": None, "skipped": True}
    else:
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(tgt + "\n")
            tmp = f.name
        rc, findings, last = stylint_findings(tmp)
        results["stylint"] = {"pass": len(findings) == 0, "findings": len(findings),
                              "detail": findings[:10]}

    if max_score is not None:
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(tgt + "\n")
            tmp = f.name
        score = slop_score(tmp)
        results["score"] = {"pass": score is not None and score < max_score,
                            "value": score, "threshold": max_score}

    passed = all(v.get("pass") for v in results.values() if v.get("pass") is not None)
    return passed, results


def main():
    argv = sys.argv[1:]
    max_score = None
    if "--max-score" in argv:
        i = argv.index("--max-score")
        max_score = float(argv[i + 1])
        del argv[i:i + 2]
    args = [a for a in argv if not a.startswith("--")]
    skip_stylint = "--skip-stylint" in argv
    as_json = "--json" in argv
    if len(args) != 2:
        print(__doc__)
        return 2
    src = Path(args[0]).read_text(encoding="utf-8")
    tgt = Path(args[1]).read_text(encoding="utf-8")
    passed, results = gate(src, tgt, max_score=max_score, skip_stylint=skip_stylint)
    if as_json:
        print(json.dumps({"pass": passed, "gates": results}, indent=1, ensure_ascii=False))
    else:
        for name, r in results.items():
            print(f"{name}: {'PASS' if r['pass'] else ('SKIP' if r['pass'] is None else 'FAIL')} {r}")
        print("OVERALL:", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
