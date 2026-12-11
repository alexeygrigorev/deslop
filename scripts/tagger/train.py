"""Train the span tagger on span labels.

Label formats (per JSONL row, with "id" and "text"):
  occlusion  row["highlight"] from highlight.py: word targets = words[].weight,
             reference spans = phrases (top 15, by attribution).
  spans      row["spans"] = [{"start", "end", "gain", "category"?}, ...] char
             offsets into text (sentence/clause/phrase units, gain = score drop
             of the verified fix, category = rule tag). Word target = max gain
             of the spans covering it (0 elsewhere), flag = covered, category =
             that of the max-gain span. Used automatically when a row has it.

python train.py --data /deslop/data/draft_pool_spans.jsonl --out /deslop/runs/tagger-v1 \
    [--train-layers 12] [--epochs 3] [--bs 8] [--lr 3e-5]
Split: documents shuffled with --seed, last 10% held out (ids saved to split.json).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tagger_lib as T  # noqa: E402
from tagger_lib import Doc  # noqa: E402



def cap_memory(gb: float):
    tot = torch.cuda.get_device_properties(0).total_memory
    torch.cuda.set_per_process_memory_fraction(min(1.0, gb * 1e9 / tot))


def words_in(d: Doc, s: int, e: int) -> list[int]:
    return [i for i, (ws, we) in enumerate(d.words) if ws < e and we > s]


def load_span_row(r, d: Doc, categories: list[str]):
    n = len(d.words)
    w, fl, cat = torch.zeros(n), torch.zeros(n), torch.full((n,), -1, dtype=torch.long)
    ref = []
    for sp in sorted(r["spans"], key=lambda x: -x.get("gain", 1.0)):
        ws = words_in(d, sp["start"], sp["end"])
        if not ws:
            continue
        g = float(sp.get("gain", 1.0))
        ref.append(set(ws))
        for i in ws:
            fl[i] = 1.0
            if cat[i] < 0 and sp.get("category") in categories:  # max-gain span wins (sorted)
                cat[i] = categories.index(sp["category"])
            w[i] = max(w[i].item(), g)
    return w, fl, cat, ref


def load_docs(path, tok, categories: list[str] | None = None):
    """Rows (with _w, _flag, _cat, _ref = reference spans as word sets, best first) and Docs.
    categories: fixed list (from a trained config) or None = collect from the data."""
    raw = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    if categories is None:
        categories = sorted({sp["category"] for r in raw for sp in r.get("spans", []) if sp.get("category")})
    load_docs.categories = categories
    rows, docs = [], []
    skipped = 0
    for r in raw:
        d = Doc(r["text"], tok)
        if "spans" in r:
            r["_w"], r["_flag"], r["_cat"], r["_ref"] = load_span_row(r, d, categories)
            rows.append(r)
            docs.append(d)
            continue
        lw = r["highlight"]["words"]
        if len(lw) != len(d.words) or any(w["start"] != s for w, (s, _) in zip(lw, d.words)):
            skipped += 1
            continue
        w = torch.tensor([x["weight"] for x in lw], dtype=torch.float32)
        fl = torch.zeros(len(lw))
        for p in r["highlight"]["phrases"]:  # flag = word inside one of occlusion's reported phrases
            for i, (s, e) in enumerate(d.words):
                if s >= p["start"] and e <= p["end"]:
                    fl[i] = 1.0
        r["_w"] = w
        r["_flag"] = fl
        r["_cat"] = torch.full((len(lw),), -1, dtype=torch.long)
        r["_ref"] = occ_word_spans(d, r["highlight"]["phrases"], k=15)
        rows.append(r)
        docs.append(d)
    print(f"docs {len(rows)}, skipped (word mismatch) {skipped}", file=sys.stderr)
    return rows, docs


def split(rows, seed, n_dev=100):
    """By unique id (18 ids repeat across podwiki dirs; copies stay on one side).
    Returns train, dev (carved from the 90% train part, used only for picker tuning), heldout."""
    ids = sorted({r["id"] for r in rows})
    random.Random(seed).shuffle(ids)
    n_held = len(ids) // 10
    tr = ids[:-n_held]
    n_dev = min(n_dev, max(1, len(tr) // 10))
    return set(tr[:-n_dev]), set(tr[-n_dev:]), set(ids[-n_held:])


def occ_word_spans(d: Doc, phrases, k=5):
    out = []
    for p in phrases[:k]:
        ws = [i for i, (s, e) in enumerate(d.words) if s >= p["start"] and e <= p["end"]]
        if ws:
            out.append(set(ws))
    return out


def overlap_at_k(occ: list[set], tag: list[set]) -> float:
    if not occ:
        return float("nan")
    tagw = set().union(*tag) if tag else set()
    return sum(bool(o & tagw) for o in occ) / len(occ)


def tune_picker(rows, docs, weights, label):
    """Channel/exponent that best reproduce occlusion top-5 phrases (overlap@5) from given word weights.
    weights: per doc {channel: list[float]}."""
    best = None
    for ch in weights[0]:
        for alpha in (0.0, 0.25, 0.5, 0.75, 1.0):
            for center in (True, False):
                ov = []
                for r, d, w in zip(rows, docs, weights):
                    ph = T.pick_phrases(d, w[ch], 5, alpha, center)
                    ov.append(overlap_at_k(r["_ref"][:5],
                                           [set(range(p["w0"], p["w1"] + 1)) for p in ph]))
                m = sum(ov) / len(ov)
                print(f"[{label}] {ch} alpha {alpha} center {center}: overlap@5 {m:.3f}", file=sys.stderr)
                if best is None or m > best[0]:
                    best = (m, ch, alpha, center)
    return best


def evaluate(model, rows, docs, device):
    model.eval()
    preds = T.predict_words(model, docs, device)
    out = {}
    for ch in ("reg", "flag"):
        rho = [spearmanr(T.word_scores(p, ch), r["_w"].tolist()).statistic for p, r in zip(preds, rows)]
        rho = [x for x in rho if x == x]  # constant targets (doc without spans) give NaN
        out[f"spearman_{ch}"] = round(float(sum(rho) / max(1, len(rho))), 4)
    model.train()
    return out, preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="/deslop/data/draft_pool_spans.jsonl")
    ap.add_argument("--out", default="/deslop/runs/tagger-v1")
    ap.add_argument("--train-layers", type=int, default=12)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--bs", type=int, default=8)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--head-lr", type=float, default=1e-3)
    ap.add_argument("--flag-w", type=float, default=0.25, help="weight of the BCE flag loss")
    ap.add_argument("--cat-w", type=float, default=0.25, help="weight of the category CE loss (span labels)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--mem-gb", type=float, default=10.0)
    a = ap.parse_args()

    torch.manual_seed(a.seed)
    dev = torch.device("cuda")
    cap_memory(a.mem_gb)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    md = T.gpu_score.resolve_model_dir()
    tok = T.Tok(md)
    rows, docs = load_docs(a.data, tok)
    cats = load_docs.categories
    tr_ids, dev_ids, ho_ids = split(rows, a.seed)
    tr = [(r, d) for r, d in zip(rows, docs) if r["id"] in tr_ids]
    dv = [(r, d) for r, d in zip(rows, docs) if r["id"] in dev_ids]
    ho = [(r, d) for r, d in zip(rows, docs) if r["id"] in ho_ids]
    (out / "split.json").write_text(json.dumps({"seed": a.seed, "train": sorted(tr_ids), "dev": sorted(dev_ids),
                                                "heldout": sorted(ho_ids)}))
    print(f"train {len(tr)} docs, dev {len(dv)}, heldout {len(ho)} docs", file=sys.stderr)
    heat = tune_picker([r for r, _ in dv], [d for _, d in dv], [{"heat": r["_w"].tolist()} for r, _ in dv], "heat")
    print(f"occlusion-heat picker ceiling on dev: {heat}", file=sys.stderr)

    # training items: one per chunk
    items = []
    for r, d in tr:
        for seq, tw in T.doc_chunks(d):
            items.append((seq, tw, r["_w"], r["_flag"], r["_cat"]))
    print(f"train chunks {len(items)}", file=sys.stderr)

    model = T.Tagger(md, a.train_layers, dev, n_cat=len(cats))
    enc_params = [p for n, p in model.named_parameters() if p.requires_grad and not n.startswith("head.")]
    opt = torch.optim.AdamW([{"params": enc_params, "lr": a.lr},
                             {"params": model.head.parameters(), "lr": a.head_lr}], weight_decay=0.01)
    steps = a.epochs * ((len(items) + a.bs - 1) // a.bs)
    warm = max(1, steps // 20)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / warm) * max(0.0, (steps - s) / max(1, steps - warm)))
    ho_rows, ho_docs = [r for r, _ in ho], [d for _, d in ho]
    m0, _ = evaluate(model, ho_rows, ho_docs, dev)
    print(f"epoch 0 heldout {m0}", file=sys.stderr, flush=True)
    hist = [{"epoch": 0, **m0}]
    rng = random.Random(a.seed)
    t0 = time.time()
    step = 0
    model.train()
    for ep in range(1, a.epochs + 1):
        rng.shuffle(items)
        tot = 0.0
        for b in T.batches(items, a.bs):
            ids, mask = T.pad([x[0] for x in b], dev)
            o = model(ids, mask)  # B,S,n_out
            S = ids.shape[1]
            gidx, pos, tw_, tf_, tc_ = [], [], [], [], []
            base = 0
            for r_, (seq, tw, w, fl, ct) in enumerate(b):
                words = sorted({x for x in tw if x >= 0})
                loc = {x: base + i for i, x in enumerate(words)}
                for p, x in enumerate(tw):
                    if x >= 0:
                        gidx.append(loc[x])
                        pos.append(r_ * S + p)
                tw_.append(w[words])
                tf_.append(fl[words])
                tc_.append(ct[words])
                base += len(words)
            gidx = torch.tensor(gidx, device=dev)
            pos = torch.tensor(pos, device=dev)
            no = o.shape[-1]
            flat = o.reshape(-1, no)[pos]
            sums = torch.zeros(base, no, device=dev).index_add(0, gidx, flat)
            cnt = torch.zeros(base, device=dev).index_add(0, gidx, torch.ones_like(gidx, dtype=torch.float32))
            wp = sums / cnt[:, None]
            yw = torch.cat(tw_).to(dev)
            yf = torch.cat(tf_).to(dev)
            loss = F.mse_loss(wp[:, 0], yw) + a.flag_w * F.binary_cross_entropy_with_logits(wp[:, 1], yf)
            yc = torch.cat(tc_).to(dev)
            if no > 2 and (yc >= 0).any():
                loss = loss + a.cat_w * F.cross_entropy(wp[yc >= 0, 2:], yc[yc >= 0])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
            opt.step()
            sched.step()
            step += 1
            tot += loss.item()
            if step % 50 == 0:
                print(f"step {step}/{steps} loss {tot / 50:.4f} {time.time() - t0:.0f}s "
                      f"maxmem {torch.cuda.max_memory_allocated() / 1e9:.1f}GB", file=sys.stderr, flush=True)
                tot = 0.0
        m, _ = evaluate(model, ho_rows, ho_docs, dev)
        print(f"epoch {ep} heldout {m} {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
        hist.append({"epoch": ep, **m})
    dv_rows, dv_docs = [r for r, _ in dv], [d for _, d in dv]
    model.eval()
    dp = T.predict_words(model, dv_docs, dev)
    acc, channel, alpha, center = tune_picker(
        dv_rows, dv_docs, [{c: T.word_scores(p, c) for c in ("reg", "flag")} for p in dp], "tagger")
    print(f"picker: {channel} alpha {alpha} center {center} dev overlap@5 {acc:.3f}", file=sys.stderr)
    torch.save(model.trainable_state(), out / "tagger.pt")
    cfg = {"base": f"{T.gpu_score.REPO_ID}@{T.gpu_score.REVISION}", "train_layers": a.train_layers,
           "epochs": a.epochs, "bs": a.bs, "lr": a.lr, "head_lr": a.head_lr, "flag_w": a.flag_w,
           "flag": "word inside a reference span (occlusion: top 15 phrases)", "categories": cats,
           "cat_w": a.cat_w, "labels": a.data, "dev_overlap5": round(acc, 4),
           "heat_picker_dev": {"overlap5": round(heat[0], 4), "alpha": heat[2], "center": heat[3]}, "seed": a.seed, "channel": channel, "alpha": alpha, "center": center,
           "train_docs": len(tr), "dev_docs": len(dv), "heldout_docs": len(ho), "history": hist,
           "train_seconds": round(time.time() - t0), "max_mem_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2)}
    (out / "config.json").write_text(json.dumps(cfg, indent=1))
    print(json.dumps(cfg), file=sys.stderr)


if __name__ == "__main__":
    main()
