"""GPU port of the stylint slop scorer (stylint.slop.score_text).

Same model (VoightKampffLabs/voi-slop-detect-380M @ pinned revision), same
tokenizer, same fenced-code emptying, same 510-token chunks + BOS (no EOS),
up to 40 chunks, sigmoid of the single logit, max over chunks. Only the
forward pass changes: the Ultrabert encoder is rebuilt in torch from the
ONNX graph and loads ``model.safetensors`` (bf16 weights).

Architecture (read off onnx/model.onnx):
  embed -> 24 x [RMSNorm -> MHA(8x128, RoPE, bidirectional) -> +res ->
  RMSNorm -> SiLU-gated MLP 3072 -> +res] -> RMSNorm -> masked mean pool ->
  Linear(1024, 1). Layers 2,5,8,... use full attention (rope theta 2.56e6),
  the rest a sliding window |i-j| <= 128 (rope theta 1e4).

Chunks from all documents are pooled, sorted by length and batched by a
token budget, so padding is minimal. Padded keys are masked and pooling is
masked, exactly as in the ONNX graph.

CLI:
  python gpu_score.py IN.jsonl OUT.jsonl --field text --out-field slop_gpu
Library:
  from gpu_score import GpuScorer; GpuScorer().score(texts) -> list[float]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

REPO_ID = "VoightKampffLabs/voi-slop-detect-380M"
REVISION = "a109d591b8b62541f362d873765900380b2bd0ea"
CHUNK_TOKENS = 510
MAX_CHUNKS = 40
FENCE_RE = re.compile(r"```.*?```", re.S)
NEEDED = ("model.safetensors", "tokenizer.json", "config.json", "bands.json")


def resolve_model_dir(model_dir: str | None = None) -> Path:
    if model_dir:
        return Path(model_dir)
    env = os.environ.get("SLOP_GPU_MODEL_DIR")
    if env:
        return Path(env)
    hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    snap = hub / ("models--" + REPO_ID.replace("/", "--")) / "snapshots" / REVISION
    if all((snap / f).is_file() for f in NEEDED):
        return snap
    from huggingface_hub import hf_hub_download

    for f in NEEDED:
        p = hf_hub_download(REPO_ID, f, revision=REVISION)
    return Path(p).parent


class Ultrabert(torch.nn.Module):
    def __init__(self, cfg: dict, sd: dict, device, dtype):
        super().__init__()
        self.cfg = cfg
        self.dtype = dtype
        self.H = cfg["num_attention_heads"]
        self.D = cfg["head_dim"]
        self.eps = cfg["rms_norm_eps"]
        self.window = cfg["sliding_window"]
        self.full = [t == "full_attention" for t in cfg["layer_types"]]
        def g(k):
            return torch.nn.Parameter(sd[k].to(device=device, dtype=dtype), requires_grad=False)
        def cat(keys):
            w = torch.cat([sd[k] for k in keys], 0).to(device=device, dtype=dtype)
            return torch.nn.Parameter(w, requires_grad=False)

        p = "ultrabert."
        self.emb = g(p + "embed_tokens.weight")
        self.layers = torch.nn.ModuleList()
        for i in range(cfg["num_hidden_layers"]):
            q = f"{p}layers.{i}."
            self.layers.append(torch.nn.ParameterDict({
                "ln1": g(q + "input_layernorm.weight"),
                "qkv": cat([q + f"self_attn.{n}_proj.weight" for n in "qkv"]),
                "o": g(q + "self_attn.o_proj.weight"),
                "ln2": g(q + "post_attention_layernorm.weight"),
                "gu": cat([q + "mlp.gate_proj.weight", q + "mlp.up_proj.weight"]),
                "down": g(q + "mlp.down_proj.weight"),
            }))
        self.norm = g(p + "norm.weight")
        self.register_buffer("cls_w", sd["classifier.weight"].to(device=device, dtype=torch.float32))
        self.register_buffer("cls_b", sd["classifier.bias"].to(device=device, dtype=torch.float32))
        rp = cfg["rope_parameters"]
        half = torch.arange(0, self.D, 2, dtype=torch.int64, device=device).float() / self.D
        self.register_buffer("if_full", 1.0 / (rp["full_attention"]["rope_theta"] ** half))
        self.register_buffer("if_sliding", 1.0 / (rp["sliding_attention"]["rope_theta"] ** half))

    def _rms(self, x, w):
        xf = x.float()
        xf = xf * torch.rsqrt(xf.pow(2).mean(-1, keepdim=True) + self.eps)
        return (xf * w.float()).to(self.dtype)

    def _rope(self, S, kind, device):
        pos = torch.arange(S, device=device, dtype=torch.float32)
        f = torch.outer(pos, self.if_full if kind == "full" else self.if_sliding)
        emb = torch.cat([f, f], -1)
        return emb.cos().to(self.dtype)[None, None], emb.sin().to(self.dtype)[None, None]

    @staticmethod
    def _apply_rope(x, cos, sin):
        h = x.shape[-1] // 2
        rot = torch.cat([-x[..., h:], x[..., :h]], -1)
        return x * cos + rot * sin

    @torch.no_grad()
    def forward(self, ids: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        B, S = ids.shape
        dev = ids.device
        keyv = mask.bool()[:, None, None, :]  # B,1,1,S
        idx = torch.arange(S, device=dev)
        band = (idx[:, None] - idx[None, :]).abs() <= self.window
        m_full = keyv.expand(B, 1, S, S)
        m_slide = keyv & band[None, None]
        ropes = {k: self._rope(S, k, dev) for k in ("full", "sliding")}
        x = F.embedding(ids, self.emb)
        H, D = self.H, self.D
        for i, L in enumerate(self.layers):
            kind = "full" if self.full[i] else "sliding"
            h = self._rms(x, L["ln1"])
            qkv = F.linear(h, L["qkv"]).view(B, S, 3, H, D).permute(2, 0, 3, 1, 4)
            q, k, v = qkv[0], qkv[1], qkv[2]
            cos, sin = ropes[kind]
            q = self._apply_rope(q, cos, sin)
            k = self._apply_rope(k, cos, sin)
            a = F.scaled_dot_product_attention(
                q, k, v, attn_mask=m_full if self.full[i] else m_slide, scale=1.0 / math.sqrt(D)
            )
            x = x + F.linear(a.transpose(1, 2).reshape(B, S, H * D), L["o"])
            h = self._rms(x, L["ln2"])
            gate, up = F.linear(h, L["gu"]).chunk(2, -1)
            x = x + F.linear(F.silu(gate) * up, L["down"])
        x = self._rms(x, self.norm).float()
        mf = mask.float()[..., None]
        pooled = (x * mf).sum(1) / mf.sum(1)
        return (pooled @ self.cls_w.T + self.cls_b).reshape(-1)


class GpuScorer:
    def __init__(self, model_dir: str | None = None, device: str = "cuda",
                 dtype: str = "bf16", token_budget: int = 32768, max_batch: int = 128,
                 compile: bool = True):
        from safetensors.torch import load_file
        from tokenizers import Tokenizer

        d = resolve_model_dir(model_dir)
        self.tok = Tokenizer.from_file(str(d / "tokenizer.json"))
        self.bos = self.tok.token_to_id("<|endoftext|>")
        self.bands = json.loads((d / "bands.json").read_text())
        cfg = json.loads((d / "config.json").read_text())
        dt = {"bf16": torch.bfloat16, "fp16": torch.float16, "fp32": torch.float32}[dtype]
        if dt == torch.float32:
            torch.backends.cuda.matmul.allow_tf32 = False
        self.device = torch.device(device)
        self.model = Ultrabert(cfg, load_file(str(d / "model.safetensors")), self.device, dt)
        # torch.compile fuses RoPE/RMSNorm/SiLU elementwise ops: ~2x faster,
        # ~60 s one-off compile. dynamic=True avoids recompiles per shape.
        self.fwd = torch.compile(self.model.forward, dynamic=True) if compile else self.model.forward
        self.token_budget = token_budget
        self.max_batch = max_batch
        self.stats = {"docs": 0, "chunks": 0}

    def chunk_ids(self, texts: list[str]) -> list[list[list[int]]]:
        """Per text: list of chunk token lists ([BOS]+chunk), as stylint does."""
        out: list[list[list[int]] | None] = [None] * len(texts)
        live = [i for i, t in enumerate(texts) if t.strip()]
        encs = self.tok.encode_batch(
            [FENCE_RE.sub("```\n```", texts[i]) for i in live], add_special_tokens=False
        )
        for i, e in zip(live, encs):
            ids = e.ids
            out[i] = [
                [self.bos] + ids[j : j + CHUNK_TOKENS]
                for j in range(0, max(len(ids), 1), CHUNK_TOKENS)
            ][:MAX_CHUNKS]
        return [c if c is not None else [] for c in out]

    def logits(self, seqs: list[list[int]]) -> list[float]:
        order = sorted(range(len(seqs)), key=lambda i: len(seqs[i]))
        res = [0.0] * len(seqs)
        pos = 0
        while pos < len(order):
            # grow the batch while (batch * longest) fits the token budget
            end = pos + 1
            while end < len(order) and end - pos < self.max_batch and \
                    (end - pos + 1) * len(seqs[order[end]]) <= self.token_budget:
                end += 1
            batch = [seqs[i] for i in order[pos:end]]
            S = len(batch[-1])
            ids = torch.zeros((len(batch), S), dtype=torch.long)
            mask = torch.zeros((len(batch), S), dtype=torch.long)
            for r, s in enumerate(batch):
                ids[r, : len(s)] = torch.tensor(s)
                mask[r, : len(s)] = 1
            out = self.fwd(ids.to(self.device, non_blocking=True),
                             mask.to(self.device, non_blocking=True)).cpu().tolist()
            for r, i in enumerate(order[pos:end]):
                res[i] = out[r]
            pos = end
        return res

    def score_details(self, texts: list[str]) -> list[dict]:
        chunks = self.chunk_ids(texts)
        flat = [c for cs in chunks for c in cs]
        lg = self.logits(flat)
        self.stats["docs"] += len(texts)
        self.stats["chunks"] += len(flat)
        out, k = [], 0
        for cs in chunks:
            if not cs:
                out.append({"score": 0.0, "mean": 0.0, "chunks": 0})
                continue
            ps = [1.0 / (1.0 + math.exp(-x)) for x in lg[k : k + len(cs)]]
            k += len(cs)
            out.append({"score": max(ps), "mean": sum(ps) / len(ps), "chunks": len(ps)})
        return out

    def score(self, texts: list[str]) -> list[float]:
        return [d["score"] for d in self.score_details(texts)]

    def band(self, score: float) -> str:
        if score < self.bands["human_max"]:
            return "human"
        return "ai-generated" if score >= self.bands["generated_min"] else "ai-edited"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--field", default="text")
    ap.add_argument("--out-field", default="slop_gpu")
    ap.add_argument("--dtype", default="bf16", choices=["bf16", "fp16", "fp32"])
    ap.add_argument("--token-budget", type=int, default=32768)
    ap.add_argument("--docs-per-pass", type=int, default=2000,
                    help="documents tokenized and scored together per pass")
    ap.add_argument("--model-dir", default=None)
    ap.add_argument("--no-compile", action="store_true")
    a = ap.parse_args()

    sc = GpuScorer(a.model_dir, dtype=a.dtype, token_budget=a.token_budget,
                   compile=not a.no_compile)
    t0 = time.time()
    n = 0
    with open(a.inp, encoding="utf-8") as fi, open(a.out, "w", encoding="utf-8") as fo:
        buf: list[dict] = []

        def flush():
            nonlocal n
            if not buf:
                return
            scores = sc.score([str(r.get(a.field) or "") for r in buf])
            for r, s in zip(buf, scores):
                r[a.out_field] = round(s, 4)
                fo.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += len(buf)
            buf.clear()
            el = time.time() - t0
            print(f"{n} docs, {sc.stats['chunks']} chunks, {el:.1f}s, "
                  f"{n / el:.1f} docs/s, {sc.stats['chunks'] / el:.1f} chunks/s",
                  file=sys.stderr, flush=True)

        for line in fi:
            if line.strip():
                buf.append(json.loads(line))
                if len(buf) >= a.docs_per_pass:
                    flush()
        flush()


if __name__ == "__main__":
    main()
