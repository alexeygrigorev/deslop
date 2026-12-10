"""Sanity check: the text-only load maps checkpoint weights (no random init) and skips the vision tower."""
import sys
import torch
from safetensors import safe_open
from trainlib import load_text_model

path = sys.argv[1] if len(sys.argv) > 1 else "/models/Qwen3.5-9B"
m = load_text_model(path)
print(type(m).__name__, sum(p.numel() for p in m.parameters()) / 1e9, "B params")
print("visual modules:", any("visual" in n for n, _ in m.named_modules()))
sd = m.state_dict()
key = "model.layers.3.self_attn.q_proj.weight"
with safe_open(f"{path}/model.safetensors-00001-of-00004.safetensors", "pt") as f:
    names = list(f.keys())
import json
wm = json.load(open(f"{path}/model.safetensors.index.json"))["weight_map"]
ck = "model.language_model.layers.3.self_attn.q_proj.weight"
with safe_open(f"{path}/{wm[ck]}", "pt") as f:
    ref = f.get_tensor(ck)
print("weights match checkpoint:", torch.equal(sd[key].cpu(), ref))
print("gpu alloc GB", torch.cuda.memory_allocated() / 1e9)
