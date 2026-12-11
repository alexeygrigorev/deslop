"""Build the SFT dataset from slopify pairs.

Voice pairs get Alexey's voice system prompt (the one deslop uses at inference);
human pairs get a neutral one, so "Alexey's voice" stays tied to his texts.
Drafts must score at least MIN_DRAFT (field draft_slop, from slopify or gpu_score.py).
Usage: python build_sft.py OUT_JSONL PAIRS_JSONL [PAIRS_JSONL ...]
"""
import random
import re
import sys

from common import fact_keep, read_jsonl, write_jsonl
from rewrite import SYSTEM as VOICE_SYSTEM

NEUTRAL_SYSTEM = ("Rewrite the user's draft so it reads like a person wrote it. Keep every fact, "
                  "name, number and link. Do not add facts. Return only the rewritten text.")
MIN_DRAFT = 0.5
# share of the target's names and numbers that must be in the draft; below this the pair
# teaches the model to invent details (SFT r2 did, 2026-12-11)
MIN_TARGET_FACTS = 0.8
# drafts much shorter than the target summarized it; the model then learns to expand by inventing
MIN_LEN_RATIO = 0.85
NOTES_SYSTEM = ("Write the text from these notes in Alexey Grigorev's voice: first person where it fits, short plain "
                "sentences mixed with longer ones, concrete details, no hype, no dashes. Use every note and add no new "
                "facts. Return only the text.")


TOC_RE = re.compile(r"^#+ *(?:In this article|Table of contents|Contents)\s*\n+(?:[ \t]*[-*] .*\n?)+", re.M | re.I)
ANCHOR_RE = re.compile(r"\[([^\]]+)\]\(#[^)]*\)")
DASH_RE = re.compile(r"\s*[—–]\s*")


def clean_target(text):
    # Substack HTML conversion leaves a blank line between list items
    text = re.sub(r"\n\n(?=- )", "\n", text)
    # a few DTC blog targets start with a table of contents; SFT r1 copied it into rewrites
    text = TOC_RE.sub("", text)
    text = ANCHOR_RE.sub(r"\1", text)
    # stylint bans em and en dashes
    text = DASH_RE.sub(", ", text)
    return text.strip()


def main(out, *paths):
    rows, dropped = [], 0
    for path in paths:
        for p in read_jsonl(path):
            if p.get("draft_slop") is None or p["draft_slop"] < MIN_DRAFT:
                dropped += 1
                continue
            if fact_keep(p["target"], p["draft"]) < MIN_TARGET_FACTS:
                dropped += 1
                continue
            is_notes = "notes_facts" in p
            if not is_notes and len(p["draft"].split()) < MIN_LEN_RATIO * len(p["target"].split()):
                dropped += 1
                continue
            voice = p.get("kind") == "voice" or p["id"].startswith("substack/") or "~" in p["id"]
            if is_notes:
                system = NOTES_SYSTEM
            else:
                system = VOICE_SYSTEM if voice else NEUTRAL_SYSTEM
            rows.append({"id": p["id"], "kind": ("notes-" if is_notes else "") + ("voice" if voice else "human"),
                         "system": system, "draft": p["draft"], "target": clean_target(p["target"])})
    random.Random(5).shuffle(rows)
    write_jsonl(out, rows)
    n_voice = sum(r["kind"].endswith("voice") for r in rows)
    print(f"{len(rows)} rows ({n_voice} voice), {dropped} dropped")


if __name__ == "__main__":
    main(*sys.argv[1:])
