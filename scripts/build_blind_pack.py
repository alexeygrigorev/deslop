"""Blind A/B pack: fixer output vs Claude + humanizer on the shared pipeline posts (like data_local/compare_v3).

Writes OUT_DIR/judge_pack.md (Item N: Original, Version A, Version B; nothing says which side is which) and
OUT_DIR/judge_key.tsv (N, id, A=deslop|A=humanizer), with a fresh random side per item.

Usage: python scripts/build_blind_pack.py FIXABLE.jsonl data_local/compare/humanizer_outputs.jsonl OUT_DIR \
           [--ids-from data_local/compare_v3/judge_key.tsv] [--seed N]
"""
import argparse
import json
import random
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fixable")
    ap.add_argument("humanizer")
    ap.add_argument("out_dir")
    ap.add_argument("--ids-from", default="data_local/compare_v3/judge_key.tsv")
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()
    ids = [l.split("\t")[1] for l in open(a.ids_from, encoding="utf-8") if l.strip()]
    fx = {r["id"]: r for r in map(json.loads, open(a.fixable, encoding="utf-8"))}
    hz = {r["id"]: r for r in map(json.loads, open(a.humanizer, encoding="utf-8"))}
    missing = [i for i in ids if i not in fx or i not in hz]
    if missing:
        raise SystemExit(f"missing ids: {missing}")
    rng = random.Random(a.seed)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pack, key = [], []
    for n, i in enumerate(ids, 1):
        orig, ours, theirs = fx[i]["text"], fx[i]["final_text"], hz[i]["output"]
        a_is_ours = rng.random() < 0.5
        va, vb = (ours, theirs) if a_is_ours else (theirs, ours)
        pack.append(f"## Item {n}\n\n### Original\n\n{orig.strip()}\n\n### Version A\n\n{va.strip()}\n\n### Version B\n\n{vb.strip()}\n")
        key.append(f"{n}\t{i}\tA={'deslop' if a_is_ours else 'humanizer'}\n")
    (out / "judge_pack.md").write_text("\n".join(pack), encoding="utf-8")
    (out / "judge_key.tsv").write_text("".join(key), encoding="utf-8")
    changed = sum(fx[i]["final_text"] != fx[i]["text"] for i in ids)
    print(f"{len(ids)} items -> {out}/judge_pack.md (key separate: judge_key.tsv); deslop changed {changed}/{len(ids)}")


if __name__ == "__main__":
    main()
