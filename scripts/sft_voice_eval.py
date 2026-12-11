"""Metrics for sft-voice-v1 rewrites.

Usage: python sft_voice_eval.py INPUTS.jsonl OUTPUTS_SCORED.jsonl [--set-out review/sets/sft-voice-v1.jsonl]
INPUTS rows: {id, kind (heldout|pipeline|write-src), text, input_slop, target?, target_slop?}
OUTPUTS rows (rewrite.py --no-score, then gpu_score.py --field output --out-field slop): {id, sample, output, slop}
Prints per kind: single (sample 0) and best-of-N (lowest score with fact_keep >= 0.9, else highest fact_keep):
score median/mean, share < 0.2, fact_keep, invented facts per text, words changed, length ratio,
and for heldout: word overlap with Alexey's original (target).
"""
import argparse
import difflib
import json
import re
import statistics
from collections import defaultdict

from common import TOKEN_FACT_RE, _is_fact, fact_keep, same_fact_present


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def facts(text):
    return {m.group(0).rstrip(".,") for m in TOKEN_FACT_RE.finditer(text) if _is_fact(text, m)} - {""}


def invented(src, out):
    return sorted(f for f in facts(out) if len(f) > 1 and not same_fact_present(f, src))


def words(t):
    return re.findall(r"\w+|[^\w\s]", t.lower())


def changed(a, b):
    wa, wb = words(a), words(b)
    m = sum(x.size for x in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_matching_blocks())
    return 1 - m / max(1, len(wa))


def overlap(a, b):
    """Word-level F1 of matched words (how close output is to the target)."""
    wa, wb = words(a), words(b)
    m = sum(x.size for x in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_matching_blocks())
    return 2 * m / max(1, len(wa) + len(wb))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("outputs")
    ap.add_argument("--set-out")
    ap.add_argument("--dump")
    args = ap.parse_args()
    inp = {r["id"]: r for r in load(args.inputs)}
    outs = defaultdict(list)
    for o in load(args.outputs):
        r = inp[o["id"]]
        o["fact_keep"] = round(fact_keep(r["text"], o["output"]), 3)
        o["invented"] = invented(r["text"], o["output"])
        o["changed"] = round(changed(r["text"], o["output"]), 3)
        o["len_ratio"] = round(len(o["output"].split()) / max(1, len(r["text"].split())), 2)
        if r.get("target"):
            o["target_overlap"] = round(overlap(o["output"], r["target"]), 3)
            o["input_target_overlap"] = round(overlap(r["text"], r["target"]), 3)
        outs[o["id"]].append(o)

    def pick(os_):
        ok = [o for o in os_ if o["fact_keep"] >= 0.9]
        return min(ok, key=lambda o: o["slop"]) if ok else max(os_, key=lambda o: o["fact_keep"])

    chosen = {}
    for kind in ("heldout", "pipeline", "write-src"):
        ids = [i for i in outs if inp[i]["kind"] == kind]
        if not ids:
            continue
        print(f"== {kind} n={len(ids)}  input median {statistics.median(inp[i]['input_slop'] for i in ids):.3f}"
              + (f"  target median {statistics.median(inp[i]['target_slop'] for i in ids):.3f}" if kind == "heldout" else ""))
        for name, sel in (("single", lambda os_: [o for o in os_ if o["sample"] == 0][0]), ("best", pick)):
            rs = [sel(outs[i]) for i in ids]
            if name == "best":
                chosen.update({i: r for i, r in zip(ids, rs)})
            s = [r["slop"] for r in rs]
            line = (f"  {name:6s} score med {statistics.median(s):.3f} mean {statistics.mean(s):.3f} "
                    f"<0.2 {sum(v < 0.2 for v in s)}/{len(s)}  facts {statistics.mean(r['fact_keep'] for r in rs):.2f}  "
                    f"invented/text {statistics.mean(len(r['invented']) for r in rs):.2f} "
                    f"(texts w/ any {sum(bool(r['invented']) for r in rs)})  changed {statistics.median(r['changed'] for r in rs):.2f}  "
                    f"len {statistics.median(r['len_ratio'] for r in rs):.2f}")
            if kind == "heldout":
                line += (f"  target-overlap {statistics.mean(r['target_overlap'] for r in rs):.3f} "
                         f"(draft {statistics.mean(r['input_target_overlap'] for r in rs):.3f})")
            print(line)
    if args.dump:
        with open(args.dump, "w", encoding="utf-8") as fh:
            for i, o in chosen.items():
                fh.write(json.dumps({**inp[i], "best": o, "all": outs[i]}, ensure_ascii=False) + "\n")
    if args.set_out:
        rows = []
        for i, o in chosen.items():
            r = inp[i]
            if r["kind"] == "heldout":
                continue
            rows.append({"id": f"sft-voice-v1/{i}", "title": r.get("title") or i, "kind": "post",
                         "source": "sft-voice-v1 (" + r["kind"] + ")",
                         "versions": [
                             {"name": "original", "text": r["text"], "score": r["input_slop"], "words": []},
                             {"name": "sft-voice-v1", "text": o["output"], "score": o["slop"], "words": []}],
                         "meta": {"changed": o["changed"], "fact_keep": o["fact_keep"], "invented": o["invented"],
                                  "len_ratio": o["len_ratio"], "sample": o["sample"],
                                  "all_scores": [x["slop"] for x in outs[i]]}})
        # a few held-out pairs too, with Alexey's original as the third version
        for i, o in list((i, o) for i, o in chosen.items() if inp[i]["kind"] == "heldout")[:20]:
            r = inp[i]
            rows.append({"id": f"sft-voice-v1/{i}", "title": i, "kind": "post", "source": "sft-voice-v1 (heldout)",
                         "versions": [
                             {"name": "ai-draft", "text": r["text"], "score": r["input_slop"], "words": []},
                             {"name": "sft-voice-v1", "text": o["output"], "score": o["slop"], "words": []},
                             {"name": "alexey-original", "text": r["target"], "score": r["target_slop"], "words": []}],
                         "meta": {"changed": o["changed"], "fact_keep": o["fact_keep"], "invented": o["invented"],
                                  "target_overlap": o["target_overlap"]}})
        with open(args.set_out, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print("set rows", len(rows))


if __name__ == "__main__":
    main()
