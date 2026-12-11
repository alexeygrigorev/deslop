"""Span tagger: the slop detector's own encoder + a per-token head.

Distilled from occlusion highlights (highlight.py): one forward pass per
510-token chunk (same chunking, BOS, fence emptying as the detector) gives a
per-token prediction; word weight = mean over the word's tokens. Phrases are
picked from word weights by scoring 2..5-word windows inside a paragraph
(sum / len**ALPHA, ALPHA tuned on occlusion's own word heat).

Head outputs 2 + C channels: 0 = regression on the word weight (occlusion heat,
or for span labels the gain of the best span covering the word), 1 = logit of
"flag" (word inside a reference span), 2.. = category logits (span labels with
a rule/category tag; C = len(config["categories"]), 0 for occlusion labels).
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import gpu_score  # noqa: E402
from gpu_score import Ultrabert  # noqa: E402
from highlight import Doc, nonoverlap  # noqa: E402

SPAN_LENS = (2, 3, 4, 5)
ALPHA = 0.5  # default; train.py tunes and stores it in config.json


class Tok:
    """Minimal stand-in for GpuScorer (Doc only needs .tok and .bos)."""

    def __init__(self, model_dir: Path):
        from tokenizers import Tokenizer
        self.tok = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.bos = self.tok.token_to_id("<|endoftext|>")


class Tagger(torch.nn.Module):
    def __init__(self, model_dir: Path, train_layers: int, device, init_sd: dict | None = None, n_cat: int = 0):
        super().__init__()
        from safetensors.torch import load_file
        cfg = json.loads((model_dir / "config.json").read_text())
        sd = load_file(str(model_dir / "model.safetensors"))
        self.enc = Ultrabert(cfg, sd, device, torch.bfloat16)
        n = cfg["num_hidden_layers"]
        self.first_trained = n - train_layers
        for i in range(self.first_trained, n):  # trainable top layers in fp32
            for k, p in self.enc.layers[i].items():
                self.enc.layers[i][k] = torch.nn.Parameter(p.detach().float(), requires_grad=True)
        if train_layers:
            self.enc.norm = torch.nn.Parameter(self.enc.norm.detach().float(), requires_grad=True)
        hid = cfg["hidden_size"]
        self.n_out = 2 + n_cat
        self.head = torch.nn.Linear(hid, self.n_out).to(device)
        with torch.no_grad():  # channels 0/1 start as the detector's own classifier, per token
            self.head.weight[0] = self.enc.cls_w[0]
            self.head.weight[1] = self.enc.cls_w[0]
            self.head.weight[2:].normal_(0, 0.01)
            self.head.bias.zero_()
        if init_sd is not None:
            self.load_state_dict(init_sd, strict=False)

    def trainable_state(self) -> dict:
        return {k: v.detach().to(torch.bfloat16) if v.dtype == torch.float32 and "head" not in k else v.detach()
                for k, v in self.state_dict().items()
                if k.startswith("head.") or k == "enc.norm"
                or any(k.startswith(f"enc.layers.{i}.") for i in range(self.first_trained, len(self.enc.layers)))}

    def forward(self, ids: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        """ids/mask B,S (BOS included) -> B,S,n_out float."""
        e = self.enc
        B, S = ids.shape
        dev = ids.device
        keyv = mask.bool()[:, None, None, :]
        idx = torch.arange(S, device=dev)
        band = (idx[:, None] - idx[None, :]).abs() <= e.window
        m_full = keyv.expand(B, 1, S, S)
        m_slide = keyv & band[None, None]
        ropes = {k: e._rope(S, k, dev) for k in ("full", "sliding")}
        H, D = e.H, e.D
        with torch.autocast("cuda", dtype=torch.bfloat16):
            x = F.embedding(ids, e.emb)
            for i, L in enumerate(e.layers):
                ctx = torch.no_grad() if i < self.first_trained else torch.enable_grad()
                with ctx:
                    kind = "full" if e.full[i] else "sliding"
                    h = e._rms(x, L["ln1"])
                    qkv = F.linear(h, L["qkv"]).view(B, S, 3, H, D).permute(2, 0, 3, 1, 4)
                    q, k, v = qkv[0], qkv[1], qkv[2]
                    cos, sin = ropes[kind]
                    q = e._apply_rope(q, cos, sin)
                    k = e._apply_rope(k, cos, sin)
                    a = F.scaled_dot_product_attention(q, k, v, attn_mask=m_full if e.full[i] else m_slide,
                                                       scale=1.0 / math.sqrt(D))
                    x = x + F.linear(a.transpose(1, 2).reshape(B, S, H * D), L["o"])
                    h = e._rms(x, L["ln2"])
                    gate, up = F.linear(h, L["gu"]).chunk(2, -1)
                    x = x + F.linear(F.silu(gate) * up, L["down"])
        xf = x.float()
        xf = xf * torch.rsqrt(xf.pow(2).mean(-1, keepdim=True) + e.eps) * e.norm.float()
        return self.head(xf)


def doc_chunks(d: Doc):
    """Per chunk: (token ids with BOS, word index per position (-1 for BOS/none))."""
    out = []
    for c, (a, b) in enumerate(d.chunks):
        out.append((d.seq(c), [-1] + d.tok_word[a:b]))
    return out


def batches(items, bs):
    for i in range(0, len(items), bs):
        yield items[i:i + bs]


def pad(seqs, device):
    S = max(len(s) for s in seqs)
    ids = torch.zeros((len(seqs), S), dtype=torch.long)
    mask = torch.zeros((len(seqs), S), dtype=torch.long)
    for r, s in enumerate(seqs):
        ids[r, :len(s)] = torch.tensor(s)
        mask[r, :len(s)] = 1
    return ids.to(device), mask.to(device)


@torch.no_grad()
def predict_words(model: Tagger, docs: list[Doc], device, bs: int = 8) -> list[torch.Tensor]:
    """Per doc: tensor (n_words, n_out) = mean token output per word (unseen words get 0)."""
    flat = [(di, seq, tw) for di, d in enumerate(docs) for seq, tw in doc_chunks(d)]
    flat.sort(key=lambda x: len(x[1]))
    sums = [torch.zeros(len(d.words), model.n_out) for d in docs]
    cnts = [torch.zeros(len(d.words)) for d in docs]
    for b in batches(flat, bs):
        ids, mask = pad([x[1] for x in b], device)
        out = model(ids, mask).float().cpu()
        for r, (di, seq, tw) in enumerate(b):
            tw_t = torch.tensor(tw)
            ok = tw_t >= 0
            sums[di].index_add_(0, tw_t[ok], out[r, :len(tw)][ok])
            cnts[di].index_add_(0, tw_t[ok], torch.ones(int(ok.sum())))
    return [s / c.clamp(min=1)[:, None] for s, c in zip(sums, cnts)]


def word_scores(pred: torch.Tensor, channel: str) -> list[float]:
    return (pred[:, 0] if channel == "reg" else torch.sigmoid(pred[:, 1])).tolist()


def pick_phrases(d: Doc, w: list[float], top: int, alpha: float = ALPHA, center: bool = True) -> list[dict]:
    """Top non-overlapping 2..5-word spans inside one paragraph, by sum(w')/len**alpha.

    w' = w - median(w) when center (so long spans of average words do not win)."""
    n = len(w)
    if n == 0:
        return []
    med = sorted(w)[n // 2] if center else 0.0
    v = [x - med for x in w]
    brk = [("\n" in d.text[d.words[i][1]:d.words[i + 1][0]]) for i in range(n - 1)]
    pre = [0.0]
    for x in v:
        pre.append(pre[-1] + x)
    cands = []
    for L in SPAN_LENS:
        for i in range(0, n - L + 1):
            if any(brk[i:i + L - 1]):
                continue
            s = (pre[i + L] - pre[i]) / L ** alpha
            if s > 0:
                cands.append({"w0": i, "w1": i + L - 1, "attr": s})
    cands.sort(key=lambda x: -x["attr"])
    return nonoverlap(cands)[:top]


def load_tagger(run_dir: Path, device):
    cfg = json.loads((run_dir / "config.json").read_text())
    md = gpu_score.resolve_model_dir()
    sd = torch.load(run_dir / "tagger.pt", map_location="cpu")
    model = Tagger(md, cfg["train_layers"], device, n_cat=len(cfg.get("categories", [])))
    model.load_state_dict({k: v.to(model.state_dict()[k].dtype) for k, v in sd.items()}, strict=False)
    model.eval()
    return model, Tok(md), cfg


def pick_matched(d: Doc, w: list[float], lengths: list[int]) -> list[set]:
    """Length-matched picking (for fair comparisons): one best non-overlapping span per
    requested length (longest first), by mean word weight, inside one paragraph."""
    n = len(w)
    brk = [("\n" in d.text[d.words[i][1]:d.words[i + 1][0]]) for i in range(n - 1)]
    pre = [0.0]
    for x in w:
        pre.append(pre[-1] + x)
    used, out = set(), []
    for L in sorted(lengths, reverse=True):
        best = None
        for i in range(0, n - L + 1):
            if any(brk[i:i + L - 1]) or any(j in used for j in range(i, i + L)):
                continue
            s = pre[i + L] - pre[i]
            if best is None or s > best[0]:
                best = (s, i)
        if best:
            idx = set(range(best[1], best[1] + L))
            used |= idx
            out.append(idx)
    return out
