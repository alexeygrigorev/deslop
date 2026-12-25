#!/usr/bin/env python3
"""Purely mechanical surface normalization for AI-written texts.

Operations (grounded in deslop catalog/tells.yaml ids):
- bold:            strip ** and __ markers (incl. bold lead-ins like "**Term:** x")
- italic:          strip single * and _ emphasis markers in prose
- em-dash:         " -- " / " — " -> ", " ; unspaced "—" -> "-" ; a paired dash aside
                   is NOT sentence-split here (not purely mechanical), comma rule applies
- en-dash:         " – " -> ", " ; unspaced "–" between words -> "-"
- double-hyphen:   "--" -> ", " when spaced, "-" when unspaced
- semicolon:       "; " -> ". " + capitalize next word (catalog fix: commas or two sentences)
- smart-quotes:    curly quotes -> straight quotes; curly apostrophe -> '
- comma hygiene:   " ," -> "," ; ",," -> "," ; exactly one space after a comma
                   (not before sentence-final punctuation)

Lists are NOT touched: Alexey's constraint (25 Dec 22:57 Bangkok) is that
lists stay lists, in structure and in the output. No list flattening anywhere
in this programme.

Code blocks (``` fenced) and inline code (`...`) are left untouched.
Usage: surface_normalize.py IN OUT [--report]
"""
import re, sys
from collections import Counter

counts = Counter()

def protect_code(text):
    blocks = []
    def stash(m):
        blocks.append(m.group(0))
        return f"\x00{len(blocks)-1}\x00"
    text = re.sub(r"```.*?```", stash, text, flags=re.S)
    text = re.sub(r"`[^`\n]+`", stash, text)
    return text, blocks

def restore_code(text, blocks):
    for i, b in enumerate(blocks):
        text = text.replace(f"\x00{i}\x00", b)
    return text

def cap_first(s):
    return s[:1].upper() + s[1:] if s and s[0].islower() else s

def normalize(text):
    text, blocks = protect_code(text)

    # smart quotes
    n = len(re.findall(r"[“”„«»]", text)); counts["smart-quotes"] += n
    text = text.replace("“", '"').replace("”", '"').replace("„", '"')
    text = text.replace("«", '"').replace("»", '"')
    n = text.count("’"); counts["curly-apostrophe"] += n
    text = text.replace("’", "'").replace("‘", "'")

    # bold then italic markers (before list flattening so lead-ins flatten too)
    n = len(re.findall(r"\*\*[^*]+\*\*|__[^_]+__", text)); counts["bold"] += n
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"__([^_]+)__", r"\1", text)
    n = len(re.findall(r"(?<!\w)\*[^*\n]+\*(?!\w)", text)); counts["italic"] += n
    text = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", text)

    # dashes
    for pat, rep, key in [
        (r"\s+--\s+", ", ", "double-hyphen-spaced"),
        (r"--", "-", "double-hyphen"),
        (r"\s+—\s+", ", ", "em-dash-spaced"),
        (r"—", "-", "em-dash"),
        (r"\s+–\s+", ", ", "en-dash-spaced"),
        (r"(\w)–(\w)", r"\1-\2", "en-dash"),
    ]:
        text, n = re.subn(pat, rep, text); counts[key] += n

    # semicolons -> sentence split
    def semi(m):
        counts["semicolon"] += 1
        return ". " + m.group(1).upper()
    text = re.sub(r";\s+([a-z])", semi, text)
    text, n = re.subn(r";", ",", text); counts["semicolon-comma"] += n

    # comma hygiene
    text, n = re.subn(r"\s+,", ",", text); counts["comma-space-before"] += n
    text, n = re.subn(r",{2,}", ",", text); counts["comma-double"] += n
    text, n = re.subn(r",(?=[^\s\d])", ", ", text); counts["comma-nospace"] += n
    # no space before other terminal punctuation introduced by splits
    text = re.sub(r"\s+([.!?])", r"\1", text)

    # lists stay lists (Alexey, 25 Dec 22:57): no flattening step.

    text = restore_code(text, blocks)
    return text

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    res = normalize(open(src, encoding="utf-8").read())
    open(dst, "w", encoding="utf-8").write(res)
    if "--report" in sys.argv:
        for k, v in sorted(counts.items()):
            print(f"{k}: {v}")
