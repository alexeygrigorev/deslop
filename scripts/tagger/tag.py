"""Highlight AI-sounding phrases with the trained tagger (one forward pass).

Same outputs as highlight.py (ANSI in the terminal, --html page, --json):
word weight = predicted occlusion heat (logit-drop scale), phrases = top
non-overlapping 2..5-word spans from the tagger. The detector score and the
per-phrase deletion check (doc_delta) come from gpu_score (skip: --no-verify).

  python tag.py FILE.md [--html OUT.html] [--top 15] [--json [OUT.json]] [--run DIR]
  docker run --rm --device=nvidia.com/gpu=all -v ~/deslop:/deslop \
    -v ~/.cache/huggingface:/root/.cache/huggingface -w /deslop/scripts/tagger \
    deslop-slopgpu python tag.py /deslop/some.md --html /deslop/some.html
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tagger_lib as T  # noqa: E402
from highlight import delete_spans, render_ansi, render_html, sig  # noqa: E402

DEFAULT_RUN = os.environ.get("TAGGER_RUN", str(Path(__file__).resolve().parents[2] / "runs" / "tagger-v1"))


def doc_logits(sc, texts):
    chunks = sc.chunk_ids(texts)
    flat = [c for cs in chunks for c in cs]
    lg = sc.logits(flat) if flat else []
    out, k = [], 0
    for cs in chunks:
        out.append(lg[k:k + len(cs)] if cs else [-20.0])
        k += len(cs)
    return out


class TagHighlighter:
    def __init__(self, run: str = DEFAULT_RUN, verify: bool = True):
        self.dev = torch.device("cuda")
        self.model, self.tok, self.cfg = T.load_tagger(Path(run), self.dev)
        self.sc = None
        if verify:
            from gpu_score import GpuScorer
            self.sc = GpuScorer(compile=False, token_budget=16384)

    def highlight(self, texts: list[str], top: int = 15) -> list[dict]:
        docs = [T.Doc(t, self.tok) for t in texts]
        preds = T.predict_words(self.model, docs, self.dev)
        outs, vt, vm = [], [], []
        for di, (d, p) in enumerate(zip(docs, preds)):
            reg = T.word_scores(p, "reg")
            ph = T.pick_phrases(d, T.word_scores(p, self.cfg["channel"]), top, self.cfg["alpha"], self.cfg["center"])
            first_tok = {}
            for ti, w in enumerate(d.tok_word):
                if w >= 0 and w not in first_tok:
                    first_tok[w] = ti
            phrases = []
            cats = self.cfg.get("categories", [])
            for x in ph:
                s, e = d.span_of(x["w0"], x["w1"])
                extra = {}
                if cats:
                    extra["category"] = cats[int(p[x["w0"]:x["w1"] + 1, 2:].mean(0).argmax())]
                phrases.append({"start": s, "end": e, "text": d.text[s:e], "weight": round(x["attr"], 4),
                                "chunk": first_tok.get(x["w0"], 0) // T.gpu_score.CHUNK_TOKENS,
                                "words": x["w1"] - x["w0"] + 1, **extra})
                if self.sc:
                    vt.append(delete_spans(d.text, [(s, e)]))
                    vm.append((di, len(phrases) - 1))
            outs.append({"method": f"tagger:{self.cfg['channel']}",
                         "words": [{"start": s, "end": e, "text": d.text[s:e], "weight": round(w, 4)}
                                   for (s, e), w in zip(d.words, reg)],
                         "phrases": phrases})
        if self.sc:
            base = doc_logits(self.sc, texts)
            for o, cl in zip(outs, base):
                lg = max(cl)
                o.update(score=round(sig(lg), 4), logit=round(lg, 4), chunk_scores=[round(sig(x), 4) for x in cl])
            for (di, pi), cl in zip(vm, doc_logits(self.sc, vt) if vt else []):
                o, v = outs[di], max(cl)
                o["phrases"][pi]["doc_delta"] = round(o["score"] - sig(v), 4)
                o["phrases"][pi]["doc_logit_delta"] = round(o["logit"] - v, 4)
        else:
            for o in outs:
                o.update(score=float("nan"), logit=float("nan"), chunk_scores=[])
        return outs

    def band(self, score):
        return self.sc.band(score) if self.sc else "n/a"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file", help="text/markdown file ('-' = stdin)")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--html", help="write a self-contained HTML page")
    ap.add_argument("--title", default=None)
    ap.add_argument("--json", nargs="?", const="-", help="write JSON (default stdout)")
    ap.add_argument("--no-color", action="store_true")
    ap.add_argument("--no-verify", action="store_true", help="skip detector score and per-phrase deletion check")
    ap.add_argument("--run", default=DEFAULT_RUN, help="trained tagger dir (tagger.pt, config.json)")
    a = ap.parse_args()

    text = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8")
    th = TagHighlighter(a.run, verify=not a.no_verify)
    t0 = time.time()
    r = th.highlight([text], top=a.top)[0]
    el = time.time() - t0
    band = th.band(r["score"])
    if a.json:
        js = json.dumps(r, ensure_ascii=False, indent=1)
        if a.json == "-":
            print(js)
        else:
            Path(a.json).write_text(js, encoding="utf-8")
    if a.html:
        Path(a.html).write_text(render_html(text, r, a.title or Path(a.file).name, "all", band), encoding="utf-8")
    if a.json == "-":
        return
    print(f"slop score {r['score']:.3f} ({band}), chunks {r['chunk_scores']}, method {r['method']}, {el:.2f}s\n")
    print(text if a.no_color else render_ansi(text, r["words"]))
    print("\nTop phrases (attr = tagger span score, dlogit/dscore = doc logit/score drop when deleted):")
    for i, p in enumerate(r["phrases"]):
        print(f"{i + 1:3d}. attr {p['weight']:+7.3f}  dlogit {p.get('doc_logit_delta', 0):+6.2f}  "
              f"dscore {p.get('doc_delta', 0):+.3f}  {p['text']!r}"
              + (f"  [{p['category']}]" if p.get("category") else ""))


if __name__ == "__main__":
    main()
