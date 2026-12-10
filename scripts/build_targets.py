"""Merge low-slop targets into one file: Alexey's voice texts plus the human corpus.

Voice texts are repeated VOICE_REPEAT times so they carry weight next to the
much larger human corpus. Each repeat is slopified separately later, so the
model sees different drafts for the same target.
Usage: python build_targets.py OUT_JSONL [HUMAN_JSONL]
"""
import sys

from common import read_jsonl, write_jsonl

GATE = 0.2
VOICE_REPEAT = 4
DROP_IDS = {"substack/ai-native-development-specifications#0"}  # embedded tweet JSON


def voice_rows():
    rows = []
    for r in read_jsonl("../data/voice/substack_chunks.jsonl"):
        if r["id"] not in DROP_IDS and r["slop"] < GATE:
            rows.append({"id": r["id"], "source": "substack", "text": r["text"], "slop": r["slop"]})
    for r in read_jsonl("../data/voice/prellm.jsonl"):
        # zoomcamp homeworks are instructions, a different register from what we rewrite
        if r["slop"] < GATE and "homework" not in r["id"].lower():
            rows.append({"id": r["id"], "source": r["source"], "text": r["text"], "slop": r["slop"]})
    return rows


def main(out, human=None):
    voice = voice_rows()
    rows = []
    for k in range(VOICE_REPEAT):
        rows += [{**r, "kind": "voice", "id": f"{r['id']}~{k}"} for r in voice]
    if human:
        rows += [{**r, "kind": "human"} for r in read_jsonl(human) if r["slop"] < GATE]
    write_jsonl(out, rows)
    print(f"voice {len(voice)} unique x{VOICE_REPEAT}, total rows {len(rows)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
