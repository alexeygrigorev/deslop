"""Slop phrase highlighter: which words/phrases make a text read as AI.

Built on the GPU port of the stylint slop detector (gpu_score.GpuScorer,
VoightKampffLabs/voi-slop-detect-380M). Attribution is computed per 510-token
chunk on the classifier logit, mapped to words via tokenizer offsets, then
merged into phrases. Every reported phrase is verified by deleting it from the
document and rescoring (doc-level delta, the number a writer cares about).

Methods
  occlusion  (default, the faithful one) delete spans from the chunk in token
             space (no re-tokenization) and rescore all variants in big GPU
             batches; attribution = chunk logit drop. Stage 1: clauses + 4-word
             windows (stride 2) + 8-word windows (stride 4), never across a
             paragraph break; word heat = mean drop of the windows covering
             it. Stage 2: 2/3/5-word windows inside the top 10 stage-1 spans.
             Phrases = best non-overlapping spans, preferring a shorter span
             that keeps >=80% of the drop.
  ig         integrated gradients on input embeddings, fp32, 32 midpoint
             steps, baseline = embedding of "." (zero baseline diverges:
             RMSNorm makes the integrand ~1/alpha), BOS kept.
             Words = sum of their tokens; phrases = merged runs of top words.
  gxi        gradient x (input - baseline), one backward pass, same merging.
  With several chunks (--chunks all) weights are multiplied by the chunk's
  own score, so chunks that already read human are damped.

Usage
  python highlight.py FILE.md [--method occlusion|ig|gxi] [--top 15]
         [--chunks all|max] [--html OUT.html] [--json [OUT.json]]
  python highlight.py --batch IN.jsonl OUT.jsonl --field text [--method ...]
  python highlight.py --eval IN.jsonl [IN2.jsonl ...] --n 40   # faithfulness
"""

from __future__ import annotations

import argparse
import bisect
import html
import json
import math
import random
import re
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpu_score  # noqa: E402
from gpu_score import CHUNK_TOKENS, FENCE_RE, MAX_CHUNKS, GpuScorer, Ultrabert  # noqa: E402

COARSE = ((4, 2), (8, 4))  # (window words, stride)
FINE = (2, 3, 5)
REFINE_TOP = 10
CLAUSE_END = re.compile(r"[,.;:!?—–)\]\"”]$")
MAX_CLAUSE_WORDS = 30
MAX_PHRASE_WORDS = 10


def sig(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


# ---------------------------------------------------------------- document


class Doc:
    """Text -> tokens (exactly as gpu_score.chunk_ids) with word/char maps."""

    def __init__(self, text: str, sc: GpuScorer):
        self.text = text
        parts, pmap, last = [], [], 0
        self.fences = []
        for m in FENCE_RE.finditer(text):
            parts.append(text[last:m.start()])
            pmap.extend(range(last, m.start()))
            rep = "```\n```"
            parts.append(rep)
            pmap.extend([m.start()] * len(rep))
            self.fences.append((m.start(), m.end()))
            last = m.end()
        parts.append(text[last:])
        pmap.extend(range(last, len(text)))
        sub = "".join(parts)
        enc = sc.tok.encode(sub, add_special_tokens=False)
        self.ids = enc.ids
        self.words = []  # (start, end) char spans in original text
        for m in re.finditer(r"\S+", text):
            if not any(a <= m.start() < b for a, b in self.fences):
                self.words.append((m.start(), m.end()))
        starts = [w[0] for w in self.words]
        self.tok_word = []
        for s, e in enc.offsets:
            w = -1
            for p in range(s, min(e, len(sub))):
                if not sub[p].isspace():
                    o = pmap[p]
                    i = bisect.bisect_right(starts, o) - 1
                    if i >= 0 and o < self.words[i][1]:
                        w = i
                    break
            self.tok_word.append(w)
        n = len(self.ids)
        self.chunks = [(j, min(j + CHUNK_TOKENS, n)) for j in range(0, max(n, 1), CHUNK_TOKENS)][:MAX_CHUNKS]
        if not self.ids:
            self.chunks = []
        self.bos = sc.bos

    def seq(self, c: int, drop: set[int] | None = None) -> list[int]:
        a, b = self.chunks[c]
        if not drop:
            return [self.bos] + self.ids[a:b]
        return [self.bos] + [t for t, w in zip(self.ids[a:b], self.tok_word[a:b]) if w not in drop]

    def chunk_words(self, c: int) -> list[int]:
        a, b = self.chunks[c]
        out = []
        for w in self.tok_word[a:b]:
            if w >= 0 and (not out or out[-1] != w):
                out.append(w)
        return out

    def span_of(self, w0: int, w1: int) -> tuple[int, int]:
        """Char span of words w0..w1 inclusive."""
        return self.words[w0][0], self.words[w1][1]


def delete_spans(text: str, spans) -> str:
    for s, e in sorted(spans, reverse=True):
        left, right = text[:s], text[e:]
        if left.endswith(" ") and (right.startswith((" ", "\n")) or not right):
            left = left[:-1]
        elif (not left or left.endswith("\n")) and right.startswith(" "):
            right = right[1:]
        text = left + right
    return text


# ---------------------------------------------------------------- scoring


class Highlighter:
    def __init__(self, compile: bool = True, ig_steps: int = 32, ig_batch: int = 4,
                 token_budget: int = 32768, ig_fp32: bool = True,
                 ig_baseline: str = "token:."):
        self.ig_baseline = ig_baseline
        self.sc = GpuScorer(compile=compile, token_budget=token_budget)
        self.model: Ultrabert = self.sc.model
        if ig_fp32:  # separate fp32 copy for gradients (+1.5 GB)
            from safetensors.torch import load_file
            d = gpu_score.resolve_model_dir()
            cfg = json.loads((d / "config.json").read_text())
            self.model = Ultrabert(cfg, load_file(str(d / "model.safetensors")), self.sc.device, torch.float32)
        self.dev = self.sc.device
        self.ig_steps = ig_steps
        self.ig_batch = ig_batch

    def doc_logits(self, texts: list[str]) -> list[float]:
        """Max chunk logit per text (== logit of the stylint score)."""
        chunks = self.sc.chunk_ids(texts)
        flat = [c for cs in chunks for c in cs]
        lg = self.sc.logits(flat) if flat else []
        out, k = [], 0
        for cs in chunks:
            out.append(max(lg[k:k + len(cs)]) if cs else -20.0)
            k += len(cs)
        return out

    # ---- gradients

    @contextmanager
    def _inject(self, embeds):
        """Feed embeddings into gpu_score's Ultrabert.forward (reused as is)."""
        orig = gpu_score.F.embedding
        gpu_score.F.embedding = lambda ids, w: embeds
        try:
            yield
        finally:
            gpu_score.F.embedding = orig

    def _fwd_embeds(self, embeds, mask):
        fwd = Ultrabert.forward.__wrapped__  # bypass @torch.no_grad
        ids = torch.zeros(mask.shape, dtype=torch.long, device=self.dev)
        with torch.enable_grad(), self._inject(embeds):
            return fwd(self.model, ids, mask)

    def _baseline_vec(self, dtype):
        """IG baseline embedding. 'zero' breaks IG here: RMSNorm makes the
        integrand ~1/alpha near zero. 'mean' = mean vocab embedding rescaled to
        the mean token norm; 'token:<s>' = embedding of that single token."""
        if getattr(self, "_bvec", None) is None:
            W = self.model.emb.float()
            b = self.ig_baseline
            if b == "zero":
                v = torch.zeros(W.shape[1], device=W.device)
            elif b == "mean":
                v = W.mean(0)
                v = v / v.norm() * W.norm(dim=1).mean()
            elif b.startswith("token:"):
                ids = self.sc.tok.encode(b[6:], add_special_tokens=False).ids
                v = W[ids[0]]
            else:
                raise ValueError(b)
            self._bvec = v
        return self._bvec.to(dtype)

    def grad_attr(self, seq: list[int], method: str) -> tuple[list[float], float, float]:
        """Token attributions (without BOS); also f(x) and f(baseline) logits."""
        ids = torch.tensor(seq, device=self.dev)
        E = self.model.emb[ids].detach()  # S,D
        base = self._baseline_vec(E.dtype).expand_as(E).clone()
        base[0] = E[0]  # keep BOS
        diff = (E - base).float()
        S = len(seq)
        if method == "gxi":  # gradient at x times (x - baseline)
            alphas = torch.ones(1)
        else:
            alphas = (torch.arange(self.ig_steps, dtype=torch.float32) + 0.5) / self.ig_steps
        gsum = torch.zeros_like(diff)
        for i in range(0, len(alphas), self.ig_batch):
            a = alphas[i:i + self.ig_batch].to(self.dev)
            x = (base.float()[None] + a[:, None, None] * diff[None]).to(E.dtype)
            x.requires_grad_(True)
            mask = torch.ones((len(a), S), dtype=torch.long, device=self.dev)
            out = self._fwd_embeds(x, mask)
            g, = torch.autograd.grad(out.sum(), x)
            gsum += g.float().sum(0)
        attr = (diff * gsum / len(alphas)).sum(-1)
        with torch.no_grad():
            m1 = torch.ones((1, S), dtype=torch.long, device=self.dev)
            fx = self._fwd_embeds(E[None], m1).item()
            f0 = self._fwd_embeds(base[None], m1).item()
        return attr[1:].tolist(), fx, f0

    # ---- core: per-chunk word weights + candidate phrases

    def analyze_docs(self, docs: list[Doc], method: str, chunks: str) -> list[dict]:
        base = self.sc.logits([d.seq(c) for d in docs for c in range(len(d.chunks))])
        res, k = [], 0
        for d in docs:
            n = len(d.chunks)
            bl = base[k:k + n]
            k += n
            sel = list(range(n)) if chunks == "all" else ([max(range(n), key=lambda c: bl[c])] if n else [])
            res.append({"chunk_logits": bl, "sel": sel, "w": [0.0] * len(d.words), "cands": []})
        if method == "occlusion":
            self._occlusion(docs, res)
        else:
            for d, r in zip(docs, res):
                for c in r["sel"]:
                    attr, fx, f0 = self.grad_attr(d.seq(c), method)
                    r.setdefault("completeness", []).append(
                        {"chunk": c, "sum_attr": sum(attr), "f_x": fx, "f_base": f0})
                    a, _ = d.chunks[c]
                    for t, v in enumerate(attr):
                        w = d.tok_word[a + t]
                        if w >= 0:
                            r["w"][w] += v
                    r["cands"] += merge_phrases(d, r["w"], d.chunk_words(c), c)
        for d, r in zip(docs, res):
            # several chunks: damp chunks that already read human, so the ranking
            # (and the heat) favours chunks that drive the score
            if len(r["sel"]) > 1:
                cs = {c: sig(r["chunk_logits"][c]) for c in r["sel"]}
                for c in r["sel"]:
                    for w in d.chunk_words(c):
                        r["w"][w] *= cs[c]
                for x in r["cands"]:
                    x["attr"] *= cs[x["chunk"]]
        return res

    def _occlusion(self, docs, res):
        """Two stages: coarse windows (4/2, 8/4) + clauses, then fine windows
        (2, 3, 5 words, stride 1) inside the top coarse spans."""
        cover = [[[0.0, 0] for _ in d.words] for d in docs]
        stage1 = []
        for di, (d, r) in enumerate(zip(docs, res)):
            for c in r["sel"]:
                cw = d.chunk_words(c)
                spans = set(clause_spans(d, cw))
                for size, stride in COARSE:
                    for i in range(0, max(len(cw) - size, 0) + stride, stride):
                        j = min(i + size, len(cw))
                        if j - i >= 2 and not crosses_par(d, cw, i, j):
                            spans.add((i, j))
                stage1 += [(di, c, i, j) for i, j in spans]
        got = self._score_spans(docs, res, stage1)
        for (di, c, i, j), delta in zip(stage1, got):
            cw = docs[di].chunk_words(c)
            res[di]["cands"].append({"chunk": c, "w0": cw[i], "w1": cw[j - 1], "attr": delta})
            for w in cw[i:j]:
                cover[di][w][0] += delta
                cover[di][w][1] += 1
        stage2 = set()
        for di, (d, r) in enumerate(zip(docs, res)):
            for c in r["sel"]:
                cw = d.chunk_words(c)
                pos = {w: k for k, w in enumerate(cw)}
                top = sorted((x for x in r["cands"] if x["chunk"] == c), key=lambda x: -x["attr"])[:REFINE_TOP]
                for x in top:
                    i0, j0 = pos[x["w0"]], pos[x["w1"]] + 1
                    for size in FINE:
                        for i in range(i0, j0 - size + 1):
                            stage2.add((di, c, i, i + size))
        stage2 = sorted(stage2)
        got = self._score_spans(docs, res, stage2)
        for (di, c, i, j), delta in zip(stage2, got):
            cw = docs[di].chunk_words(c)
            res[di]["cands"].append({"chunk": c, "w0": cw[i], "w1": cw[j - 1], "attr": delta})
        for di, r in enumerate(res):
            r["w"] = [s / n if n else 0.0 for s, n in cover[di]]
            r["cands"] = pick_occlusion(r["cands"])

    def _score_spans(self, docs, res, spans):
        seqs = [docs[di].seq(c, set(docs[di].chunk_words(c)[i:j])) for di, c, i, j in spans]
        lg = self.sc.logits(seqs) if seqs else []
        return [res[di]["chunk_logits"][c] - v for (di, c, _, _), v in zip(spans, lg)]

    # ---- public

    def highlight(self, texts: list[str], method="occlusion", chunks="all", top=15,
                  verify=True) -> list[dict]:
        docs = [Doc(t, self.sc) for t in texts]
        res = self.analyze_docs(docs, method, chunks)
        outs = []
        verify_texts, vmeta = [], []
        for di, (d, r) in enumerate(zip(docs, res)):
            cands = sorted(r["cands"], key=lambda x: -x["attr"])
            cands = nonoverlap(cands)[:top]
            phrases = []
            for x in cands:
                s, e = d.span_of(x["w0"], x["w1"])
                phrases.append({"start": s, "end": e, "text": d.text[s:e], "weight": round(x["attr"], 4),
                                "chunk": x["chunk"], "words": x["w1"] - x["w0"] + 1})
                if verify:
                    verify_texts.append(delete_spans(d.text, [(s, e)]))
                    vmeta.append((di, len(phrases) - 1))
            doc_logit = max(r["chunk_logits"]) if r["chunk_logits"] else -20.0
            outs.append({
                "score": round(sig(doc_logit), 4), "logit": round(doc_logit, 4), "method": method,
                "chunk_scores": [round(sig(x), 4) for x in r["chunk_logits"]],
                "words": [{"start": s, "end": e, "text": d.text[s:e], "weight": round(w, 4)}
                          for (s, e), w in zip(d.words, r["w"])],
                "phrases": phrases,
                **({"completeness": r["completeness"]} if "completeness" in r else {}),
            })
        if verify_texts:
            vl = self.doc_logits(verify_texts)
            for (di, pi), v in zip(vmeta, vl):
                o = outs[di]
                p = o["phrases"][pi]
                p["doc_delta"] = round(o["score"] - sig(v), 4)
                p["doc_logit_delta"] = round(o["logit"] - v, 4)
        return outs


def crosses_par(d: Doc, cw, i, j) -> bool:
    return any("\n" in d.text[d.words[cw[k]][1]:d.words[cw[k + 1]][0]] for k in range(i, j - 1))


def clause_spans(d: Doc, cw: list[int]):
    """Clauses (word index ranges into cw) split on punctuation and newlines."""
    out, start = [], 0
    for i, w in enumerate(cw):
        s, e = d.words[w]
        nxt_nl = i + 1 < len(cw) and "\n" in d.text[e:d.words[cw[i + 1]][0]]
        if CLAUSE_END.search(d.text[s:e]) or nxt_nl or i == len(cw) - 1:
            if 1 <= i + 1 - start <= MAX_CLAUSE_WORDS:
                out.append((start, i + 1))
            start = i + 1
    return out


def pick_occlusion(cands):
    """Best span per region; prefer a shorter contained span that keeps >=80%."""
    cands.sort(key=lambda x: -x["attr"])
    out = []
    for x in cands[:300]:
        if x["attr"] <= 0:
            break
        inner = [y for y in cands if y["chunk"] == x["chunk"] and x["w0"] <= y["w0"] and y["w1"] <= x["w1"]
                 and y["attr"] >= 0.8 * x["attr"]]
        out.append(min(inner, key=lambda y: (y["w1"] - y["w0"], -y["attr"])))
    return out


def merge_phrases(d: Doc, w: list[float], cw: list[int], chunk: int):
    """Merge runs of high-weight words (gap of one positive word allowed)."""
    vals = sorted((w[i] for i in cw), reverse=True)
    if not vals or vals[0] <= 0:
        return []
    thr = max(vals[max(0, int(len(vals) * 0.15) - 1)], 0.15 * vals[0], 1e-9)
    runs, cur = [], []
    for k, i in enumerate(cw):
        brk = cur and "\n" in d.text[d.words[cur[-1]][1]:d.words[i][0]]
        if brk:
            runs.append(cur)
            cur = []
        if w[i] >= thr:
            cur.append(i)
        elif cur and w[i] > 0 and k + 1 < len(cw) and w[cw[k + 1]] >= thr:
            cur.append(i)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    out = []
    for run in runs:
        for j in range(0, len(run), MAX_PHRASE_WORDS):
            part = run[j:j + MAX_PHRASE_WORDS]
            out.append({"chunk": chunk, "w0": part[0], "w1": part[-1], "attr": sum(w[i] for i in part)})
    return out


def nonoverlap(cands):
    out, used = [], set()
    for x in cands:
        key = set(range(x["w0"], x["w1"] + 1))
        if key & used:
            continue
        used |= key
        out.append(x)
    return out


# ---------------------------------------------------------------- rendering

ANSI_LEVELS = [(0.08, 224), (0.2, 217), (0.4, 210), (0.65, 203), (1.01, 196)]


def render_ansi(text: str, words: list[dict]) -> str:
    mx = max([w["weight"] for w in words] + [1e-9])
    out, pos = [], 0
    for w in words:
        out.append(text[pos:w["start"]])
        v = w["weight"] / mx
        seg = text[w["start"]:w["end"]]
        if v >= ANSI_LEVELS[0][0]:
            code = next(c for t, c in ANSI_LEVELS if v < t)
            seg = f"\x1b[48;5;{code}m\x1b[38;5;16m{seg}\x1b[0m"
        out.append(seg)
        pos = w["end"]
    out.append(text[pos:])
    return "".join(out)


HTML_TMPL = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Slop highlights</title>
<style>
:root {{ --bg:#fbfaf8; --fg:#1d1d1f; --muted:#6b6b70; --card:#ffffff; --line:#e4e2de; --hot:255,72,40; --cool:40,120,255; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#16171a; --fg:#e8e6e3; --muted:#9a9aa0; --card:#1f2024; --line:#33343a; }} }}
:root[data-theme="dark"] {{ --bg:#16171a; --fg:#e8e6e3; --muted:#9a9aa0; --card:#1f2024; --line:#33343a; }}
body {{ background:var(--bg); color:var(--fg); font:16px/1.6 system-ui,-apple-system,Segoe UI,sans-serif; margin:0; }}
main {{ max-width:780px; margin:0 auto; padding:24px 16px 64px; }}
h1 {{ font-size:20px; margin:0 0 4px; }}
.meta {{ color:var(--muted); font-size:14px; margin-bottom:16px; }}
.score {{ font-size:32px; font-weight:700; }}
.text {{ white-space:pre-wrap; word-wrap:break-word; background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; }}
.w {{ border-radius:3px; }}
.w:hover {{ outline:1px solid var(--muted); }}
table {{ width:100%; border-collapse:collapse; font-size:14px; margin-top:8px; }}
td, th {{ text-align:left; padding:6px 8px; border-bottom:1px solid var(--line); vertical-align:top; }}
th {{ color:var(--muted); font-weight:500; }}
td.n {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
.legend span {{ display:inline-block; padding:0 6px; border-radius:3px; margin-right:4px; }}
</style></head><body><main>
<h1>{title}</h1>
<div class="meta">method: {method} &middot; chunks: {chunks} &middot; band: {band}</div>
<div><span class="score">{score:.3f}</span> <span class="meta">slop score (max over chunks; per chunk: {chunk_scores})</span></div>
<p class="legend meta">Red = pushes the text toward AI, blue = toward human. Hover a word for its weight.
<span style="background:rgba(var(--hot),.15)">weak</span><span style="background:rgba(var(--hot),.45)">medium</span><span style="background:rgba(var(--hot),.8)">strong</span></p>
<div class="text">{body}</div>
<h2 style="font-size:17px;margin-top:28px">Top phrases</h2>
<p class="meta">attr = chunk logit attribution; &Delta;score = real drop of the document score when the phrase alone is deleted.</p>
<table><tr><th>#</th><th>phrase</th><th class="n">attr</th><th class="n">&Delta;score</th></tr>
{rows}
</table></main></body></html>
"""


def render_html(text: str, r: dict, title: str, chunks: str, band: str) -> str:
    pos_mx = max([w["weight"] for w in r["words"]] + [1e-9])
    neg_mx = max([-w["weight"] for w in r["words"]] + [1e-9])
    parts, pos = [], 0
    for w in r["words"]:
        parts.append(html.escape(text[pos:w["start"]]))
        v = w["weight"]
        seg = html.escape(text[w["start"]:w["end"]])
        if v > 0:
            a = min(1.0, v / pos_mx) * 0.85
            style = f"background:rgba(var(--hot),{a:.2f})"
        else:
            a = min(1.0, -v / neg_mx) * 0.35
            style = f"background:rgba(var(--cool),{a:.2f})"
        parts.append(f'<span class="w" style="{style}" title="{v:+.4f}">{seg}</span>' if abs(v) > 0 else seg)
        pos = w["end"]
    parts.append(html.escape(text[pos:]))
    rows = "\n".join(
        f'<tr><td class="n">{i + 1}</td><td>{html.escape(p["text"])}</td>'
        f'<td class="n">{p["weight"]:+.3f}</td><td class="n">{p.get("doc_delta", float("nan")):+.3f}</td></tr>'
        for i, p in enumerate(r["phrases"]))
    return HTML_TMPL.format(title=html.escape(title), method=r["method"], chunks=chunks, band=band,
                            score=r["score"], chunk_scores=", ".join(f"{x:.2f}" for x in r["chunk_scores"]),
                            body="".join(parts), rows=rows)


# ---------------------------------------------------------------- eval


def run_eval(hl: Highlighter, files: list[str], n: int, methods: list[str], field: str, min_score: float,
             max_words: int, seeds: int = 5):
    rows = []
    for f in files:
        for line in open(f, encoding="utf-8"):
            if line.strip():
                rows.append(json.loads(line))
    texts = [r[field] for r in rows if len(r[field].split()) <= max_words]
    scores = hl.sc.score(texts)
    pool = [t for t, s in sorted(zip(texts, scores), key=lambda x: -x[1]) if s >= min_score][:n]
    words = [len(t.split()) for t in pool]
    print(f"eval texts: {len(pool)}, mean words {sum(words) / len(words):.0f}, "
          f"mean score {sum(sorted(scores, reverse=True)[:len(pool)]) / len(pool):.3f}", file=sys.stderr)
    base = hl.doc_logits(pool)
    rng = random.Random(0)
    report = {}
    for m in methods:
        torch.cuda.synchronize()
        t0 = time.time()
        res = hl.highlight(pool, method=m, chunks="max", top=5, verify=False)
        torch.cuda.synchronize()
        dt = time.time() - t0
        per500 = dt / sum(words) * 500
        report[m] = {"sec_per_500_words": round(per500, 3)}
        for k in (1, 3, 5):
            tgt_texts, rnd_texts = [], []
            for t, r in zip(pool, res):
                ph = r["phrases"][:k]
                tgt_texts.append(delete_spans(t, [(p["start"], p["end"]) for p in ph]))
                d = Doc(t, hl.sc)  # random spans only inside the max chunk, like the method
                mc = max(range(len(r["chunk_scores"])), key=lambda c: r["chunk_scores"][c])
                wspans = [d.words[i] for i in d.chunk_words(mc)]
                for _ in range(seeds):
                    rnd_texts.append(delete_spans(t, random_spans(wspans, [p["words"] for p in ph], rng)))
            tl = hl.doc_logits(tgt_texts)
            rl = hl.doc_logits(rnd_texts)
            dp = [sig(b) - sig(x) for b, x in zip(base, tl)]
            dl = [b - x for b, x in zip(base, tl)]
            rp = [sig(base[i // seeds]) - sig(x) for i, x in enumerate(rl)]
            rlg = [base[i // seeds] - x for i, x in enumerate(rl)]
            nw = sum(sum(p["words"] for p in r["phrases"][:k]) for r in res) / len(res)
            report[m][f"k{k}"] = {"drop": round(mean(dp), 4), "rand_drop": round(mean(rp), 4),
                                 "logit_drop": round(mean(dl), 3), "rand_logit_drop": round(mean(rlg), 3),
                                 "words_deleted": round(nw, 1),
                                 "below_0.5": sum(sig(x) < 0.5 for x in tl)}
        print(m, json.dumps(report[m]), file=sys.stderr, flush=True)
    print(json.dumps(report, indent=1))


def random_spans(wspans, lengths, rng, tries=200):
    n = len(wspans)
    used, out = set(), []
    for L in lengths:
        for _ in range(tries):
            i = rng.randrange(0, max(1, n - L + 1))
            idx = set(range(i, min(n, i + L)))
            if not idx & used:
                used |= idx
                out.append((wspans[i][0], wspans[min(n, i + L) - 1][1]))
                break
    return out


def mean(x):
    return sum(x) / len(x) if x else 0.0


# ---------------------------------------------------------------- CLI


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file", nargs="?", help="text/markdown file ('-' = stdin)")
    ap.add_argument("--method", default="occlusion", choices=["occlusion", "ig", "gxi"])
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--chunks", default="all", choices=["all", "max"])
    ap.add_argument("--html", help="write a self-contained HTML page")
    ap.add_argument("--title", default=None)
    ap.add_argument("--json", nargs="?", const="-", help="write JSON (default stdout)")
    ap.add_argument("--no-color", action="store_true")
    ap.add_argument("--ig-steps", type=int, default=32)
    ap.add_argument("--ig-baseline", default="token:.", help="zero | mean | token:<text>")
    ap.add_argument("--ig-bf16", action="store_true", help="gradients in bf16 (faster, IG completeness worse)")
    ap.add_argument("--no-compile", action="store_true",
                    help="skip torch.compile (saves ~60 s warm-up, occlusion ~4x slower)")
    ap.add_argument("--batch", nargs=2, metavar=("IN", "OUT"), help="JSONL in -> JSONL out")
    ap.add_argument("--field", default="text")
    ap.add_argument("--docs-per-pass", type=int, default=64)
    ap.add_argument("--no-verify", action="store_true", help="skip per-phrase doc rescoring")
    ap.add_argument("--eval", nargs="+", metavar="JSONL")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--min-score", type=float, default=0.75)
    ap.add_argument("--max-words", type=int, default=700)
    ap.add_argument("--methods", default="occlusion,ig,gxi")
    a = ap.parse_args()

    hl = Highlighter(compile=not a.no_compile, ig_steps=a.ig_steps, ig_fp32=not a.ig_bf16, ig_baseline=a.ig_baseline)

    if a.eval:
        run_eval(hl, a.eval, a.n, a.methods.split(","), a.field, a.min_score, a.max_words)
        return

    if a.batch:
        t0, n = time.time(), 0
        with open(a.batch[0], encoding="utf-8") as fi, open(a.batch[1], "w", encoding="utf-8") as fo:
            buf = []

            def flush():
                nonlocal n
                if not buf:
                    return
                res = hl.highlight([str(r.get(a.field) or "") for r in buf], method=a.method,
                                   chunks=a.chunks, top=a.top, verify=not a.no_verify)
                for r, h in zip(buf, res):
                    r["highlight"] = h
                    fo.write(json.dumps(r, ensure_ascii=False) + "\n")
                n += len(buf)
                buf.clear()
                el = time.time() - t0
                print(f"{n} docs {el:.0f}s {n / el * 3600:.0f} docs/h", file=sys.stderr, flush=True)

            for line in fi:
                if line.strip():
                    buf.append(json.loads(line))
                    if len(buf) >= a.docs_per_pass:
                        flush()
            flush()
        return

    if not a.file:
        ap.error("FILE, --batch or --eval is required")
    text = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8")
    t0 = time.time()
    r = hl.highlight([text], method=a.method, chunks=a.chunks, top=a.top)[0]
    el = time.time() - t0
    band = hl.sc.band(r["score"])
    if a.json:
        js = json.dumps(r, ensure_ascii=False, indent=1)
        if a.json == "-":
            print(js)
        else:
            Path(a.json).write_text(js, encoding="utf-8")
    if a.html:
        Path(a.html).write_text(render_html(text, r, a.title or Path(a.file).name, a.chunks, band),
                                encoding="utf-8")
    if a.json == "-":
        return
    print(f"slop score {r['score']:.3f} ({band}), chunks {r['chunk_scores']}, method {a.method}, {el:.1f}s\n")
    print(text if a.no_color else render_ansi(text, r["words"]))
    print("\nTop phrases (attr = chunk logit attribution, dlogit/dscore = doc logit/score drop when deleted):")
    for i, p in enumerate(r["phrases"]):
        print(f"{i + 1:3d}. attr {p['weight']:+7.3f}  dlogit {p.get('doc_logit_delta', 0):+6.2f}  "
              f"dscore {p.get('doc_delta', 0):+.3f}  {p['text']!r}")


if __name__ == "__main__":
    main()
