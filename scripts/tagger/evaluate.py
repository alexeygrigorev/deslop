"""Held-out evaluation of the span tagger against occlusion.

python evaluate.py --run /deslop/runs/tagger-v1 [--speed-docs 10] [--seeds 5]
(a) Spearman of per-word weights, (b) overlap@5 of top-5 phrases,
(c) faithfulness: doc slop score / logit drop after deleting the top-5 phrases
    (tagger vs occlusion vs 5 random spans of the tagger's lengths),
(d) seconds per 500 words, tagger vs occlusion (both single doc, warm).
Writes RUN/eval.json.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import torch
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tagger_lib as T  # noqa: E402
from train import cap_memory, load_docs, overlap_at_k  # noqa: E402
from highlight import Highlighter, delete_spans, sig  # noqa: E402


def mean(x):
    x = [v for v in x if v == v]
    return sum(x) / len(x) if x else float("nan")


def random_word_spans(d, lengths, rng, tries=200):
    n, used, out = len(d.words), set(), []
    for L in lengths:
        for _ in range(tries):
            i = rng.randrange(0, max(1, n - L + 1))
            idx = set(range(i, min(n, i + L)))
            if not idx & used:
                used |= idx
                out.append(idx)
                break
    return out


def spans_chars(d, wsets):
    return [(d.words[min(s)][0], d.words[max(s)][1]) for s in wsets]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="/deslop/runs/tagger-v1")
    ap.add_argument("--data", default=None, help="labels JSONL (default: the one in config.json)")
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--speed-docs", type=int, default=10)
    ap.add_argument("--no-speed", action="store_true", help="keep the speed numbers of an earlier eval.json")
    ap.add_argument("--mem-gb", type=float, default=10.0)
    a = ap.parse_args()
    dev = torch.device("cuda")
    cap_memory(a.mem_gb)
    run = Path(a.run)
    model, tok, cfg = T.load_tagger(run, dev)
    a.data = a.data or cfg.get("labels", "/deslop/data/draft_pool_spans.jsonl")
    ho_ids = set(json.loads((run / "split.json").read_text())["heldout"])
    rows, docs = load_docs(a.data, tok, cfg.get("categories", []))
    pairs = [(r, d) for r, d in zip(rows, docs) if r["id"] in ho_ids]
    rows, docs = [p[0] for p in pairs], [p[1] for p in pairs]
    print(f"heldout docs {len(rows)}", file=sys.stderr)

    preds = T.predict_words(model, docs, dev)
    rep = {"heldout_docs": len(rows), "channel": cfg["channel"]}
    for ch in ("reg", "flag"):
        rep[f"spearman_{ch}"] = round(mean([spearmanr(T.word_scores(p, ch), r["_w"].tolist()).statistic
                                            for p, r in zip(preds, rows)]), 4)
    ch = cfg["channel"]
    rng = random.Random(0)
    tag_ph, occ_ph, ov_tag, ov_rnd, ov_heat = [], [], [], [], []
    mat_ph, ov_mat, ov_rnd_m = [], [], []
    for p, r, d in zip(preds, rows, docs):
        ph = T.pick_phrases(d, T.word_scores(p, ch), 5, cfg["alpha"], cfg["center"])
        tw = [set(range(x["w0"], x["w1"] + 1)) for x in ph]
        ow = r["_ref"][:5]
        tag_ph.append(tw)
        occ_ph.append(ow)
        ov_tag.append(overlap_at_k(ow, tw))
        ov_rnd.append(overlap_at_k(ow, random_word_spans(d, [len(s) for s in tw], rng)))
        mw = T.pick_matched(d, T.word_scores(p, ch), [len(s) for s in ow])
        mat_ph.append(mw)
        ov_mat.append(overlap_at_k(ow, mw))
        ov_rnd_m.append(overlap_at_k(ow, random_word_spans(d, [len(s) for s in ow], rng)))
        hc = cfg["heat_picker_dev"]
        hp = T.pick_phrases(d, r["_w"].tolist(), 5, hc["alpha"], hc["center"])
        ov_heat.append(overlap_at_k(ow, [set(range(x["w0"], x["w1"] + 1)) for x in hp]))
    rep["overlap@5"] = {"tagger": round(mean(ov_tag), 4), "random": round(mean(ov_rnd), 4),
                        "occlusion_heat_picker": round(mean(ov_heat), 4),
                        "tagger_len_matched": round(mean(ov_mat), 4), "random_len_matched": round(mean(ov_rnd_m), 4)}
    print(json.dumps(rep), file=sys.stderr, flush=True)

    # (c) faithfulness with the GPU scorer (doc score = max over chunks, as stylint)
    hl = Highlighter(compile=True, ig_fp32=False, token_budget=16384)
    texts = [r["text"] for r in rows]
    base = hl.doc_logits(texts)
    keys = ("tagger", "occlusion", "random", "tagger_len_matched", "random_len_matched")
    variants = {k: [] for k in keys}
    words_del = {k: [] for k in keys}
    for r, d, tw, ow, mw in zip(rows, docs, tag_ph, occ_ph, mat_ph):
        variants["tagger_len_matched"].append(delete_spans(r["text"], spans_chars(d, mw)))
        words_del["tagger_len_matched"].append(sum(map(len, mw)))
        variants["tagger"].append(delete_spans(r["text"], spans_chars(d, tw)))
        words_del["tagger"].append(sum(map(len, tw)))
        variants["occlusion"].append(delete_spans(r["text"], spans_chars(d, ow)))
        words_del["occlusion"].append(sum(map(len, ow)))
        for _ in range(a.seeds):
            rs = random_word_spans(d, [len(s) for s in tw], rng)
            variants["random"].append(delete_spans(r["text"], spans_chars(d, rs)))
            words_del["random"].append(sum(map(len, rs)))
            rs = random_word_spans(d, [len(s) for s in ow], rng)
            variants["random_len_matched"].append(delete_spans(r["text"], spans_chars(d, rs)))
            words_del["random_len_matched"].append(sum(map(len, rs)))
    faith = {}
    for k, vt in variants.items():
        lg = hl.doc_logits(vt)
        rep_n = len(vt) // len(texts)
        b = [base[i // rep_n] for i in range(len(vt))]
        faith[k] = {"score_drop": round(mean([sig(x) - sig(y) for x, y in zip(b, lg)]), 4),
                    "logit_drop": round(mean([x - y for x, y in zip(b, lg)]), 3),
                    "words_deleted": round(mean(words_del[k]), 1)}
    faith["base_score"] = round(mean([sig(x) for x in base]), 4)
    rep["faithfulness_top5"] = faith
    print(json.dumps(faith), file=sys.stderr, flush=True)

    # (d) speed, single doc, warm, both on the same docs
    if a.no_speed:
        rep["sec_per_500_words"] = json.loads((run / "eval.json").read_text())["sec_per_500_words"]
        (run / "eval.json").write_text(json.dumps(rep, indent=1))
        print(json.dumps(rep, indent=1))
        return
    sd = texts[:a.speed_docs]
    nw = sum(len(t.split()) for t in sd)
    T.predict_words(model, [T.Doc(sd[0], tok)], dev)
    torch.cuda.synchronize()
    t0 = time.time()
    for t in sd:
        d = T.Doc(t, tok)
        p = T.predict_words(model, [d], dev)[0]
        T.pick_phrases(d, T.word_scores(p, ch), 15, cfg["alpha"], cfg["center"])
    torch.cuda.synchronize()
    t_tag = (time.time() - t0) / nw * 500
    hl.highlight(sd[:1], top=15)  # warm-up / compile
    torch.cuda.synchronize()
    t0 = time.time()
    for t in sd:
        hl.highlight([t], top=15)
    torch.cuda.synchronize()
    t_occ = (time.time() - t0) / nw * 500
    rep["sec_per_500_words"] = {"tagger": round(t_tag, 4), "occlusion": round(t_occ, 3),
                                "speedup": round(t_occ / t_tag, 1), "docs": len(sd),
                                "note": "GPU shared with a running SFT job"}
    rep["max_mem_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 2)
    (run / "eval.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
