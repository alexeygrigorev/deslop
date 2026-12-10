"""Merge a LoRA adapter into the base checkpoint at the safetensors level.

Keeps the original Qwen3.5 layout (vision tower, MTP head, configs, tokenizer), so the
output loads in vLLM exactly like the base model. W' = W + (alpha/r) * B @ A, in fp32, saved bf16.
"""
import argparse
import json
import os
import shutil

import torch
from safetensors import safe_open
from safetensors.torch import load_file, save_file

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="/models/Qwen3.5-9B")
ap.add_argument("--adapter", required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

acfg = json.load(open(os.path.join(args.adapter, "adapter_config.json")))
scale = acfg["lora_alpha"] / (acfg["r"] ** 0.5 if acfg.get("use_rslora") else acfg["r"])
lora = load_file(os.path.join(args.adapter, "adapter_model.safetensors"))
index = json.load(open(os.path.join(args.base, "model.safetensors.index.json")))
wmap = index["weight_map"]


def ckpt_key(module):
    """PEFT module path -> checkpoint weight key."""
    for cand in (module, module.replace("model.", "model.language_model.", 1)):
        if cand + ".weight" in wmap:
            return cand + ".weight"
    raise KeyError(module)


pairs = {}
for k in lora:
    if ".lora_A." in k:
        module = k.removeprefix("base_model.model.").split(".lora_A.")[0]
        pairs[ckpt_key(module)] = (k, k.replace(".lora_A.", ".lora_B."))
print(f"lora modules: {len(pairs)}, scale {scale}")

os.makedirs(args.out, exist_ok=True)
for f in os.listdir(args.base):
    if not f.endswith(".safetensors") and os.path.isfile(os.path.join(args.base, f)):
        shutil.copy2(os.path.join(args.base, f), args.out)

dev = "cuda" if torch.cuda.is_available() else "cpu"
done = 0
for shard in sorted(set(wmap.values())):
    path = os.path.join(args.base, shard)
    with safe_open(path, "pt") as f:
        meta = f.metadata()
    tensors = load_file(path)
    for key in tensors:
        if key in pairs:
            ka, kb = pairs[key]
            w = tensors[key].to(dev, torch.float32)
            w += scale * (lora[kb].to(dev, torch.float32) @ lora[ka].to(dev, torch.float32))
            tensors[key] = w.to(torch.bfloat16).cpu()
            done += 1
    save_file(tensors, os.path.join(args.out, shard), metadata=meta)
    os.chmod(os.path.join(args.out, shard), 0o644)
    print(f"wrote {shard}", flush=True)
assert done == len(pairs), f"merged {done} of {len(pairs)}"
print(f"merged {done} weights into {args.out}")
