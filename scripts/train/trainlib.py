"""Shared helpers for deslop SFT/DPO: model loading, chat formatting, timing."""
import json
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, TrainerCallback
import trl.kernels.chunked_logprob as _clp

# TRL's chunked log-prob backward calls torch.addmm(..., out_dtype=float32) on mixed fp32/bf16 tiles, which the
# NGC torch 2.10a build rejects ("self and mat2 must have the same dtype"). Use its plain fp32 addmm path instead.
_clp._MM_OUT_DTYPE = False

DEFAULT_SYSTEM = (
    "Rewrite the user's draft so it reads like a person wrote it. Keep every fact, "
    "name, number and link. Keep the author's point of view. Use plain words and "
    "short paragraphs. Return only the rewritten text."
)

# Linear layers in the Qwen3.5 text model: full attention, gated-delta linear attention, MLP.
# in_proj_a / in_proj_b (32 outputs each) are left frozen.
LORA_TARGETS = [
    "q_proj", "k_proj", "v_proj", "o_proj",
    "in_proj_qkv", "in_proj_z", "out_proj",
    "gate_proj", "up_proj", "down_proj",
]


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_tokenizer(path):
    tok = AutoTokenizer.from_pretrained(path)
    if tok.pad_token is None:
        tok.pad_token = "<|endoftext|>"
    return tok


def load_text_model(path, attn="sdpa"):
    """Load only the language model (no vision tower) in bf16 on the GPU."""
    model = AutoModelForCausalLM.from_pretrained(
        path, dtype=torch.bfloat16, attn_implementation=attn, device_map={"": 0},
        use_kernels=False,  # use the locally installed fla / causal-conv1d, not Hub kernels (no aarch64 builds, offline)
    )
    model.config.use_cache = False
    return model


def prompt_messages(row):
    """Return [system, user] messages from a row with `messages`, or `prompt`/`input`/`draft` text."""
    if "messages" in row:
        return [m for m in row["messages"] if m["role"] != "assistant"]
    p = row.get("prompt", row.get("input", row.get("draft")))
    if isinstance(p, list):
        return p
    return [{"role": "system", "content": row.get("system", DEFAULT_SYSTEM)},
            {"role": "user", "content": p}]


def render_prompt(tok, messages):
    """Chat template with thinking disabled: ends with '<|im_start|>assistant\\n<think>\\n\\n</think>\\n\\n'."""
    return tok.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )


def render_answer(text):
    if isinstance(text, list):  # [{"role": "assistant", "content": ...}]
        text = text[-1]["content"]
    return text.strip() + "<|im_end|>\n"


class SpeedCallback(TrainerCallback):
    """Logs s/step, peak GPU memory and (approx) trained tokens/s."""

    def __init__(self):
        self.t = None
        self.times = []

    def on_step_begin(self, args, state, control, **kw):
        torch.cuda.synchronize()
        self.t = time.time()

    def on_step_end(self, args, state, control, **kw):
        torch.cuda.synchronize()
        self.times.append(time.time() - self.t)

    def on_train_end(self, args, state, control, **kw):
        warm = self.times[2:] or self.times
        s = sum(warm) / len(warm)
        print(json.dumps({
            "steps": len(self.times),
            "s_per_step_after_warmup": round(s, 2),
            "peak_gpu_alloc_gb": round(torch.cuda.max_memory_allocated() / 1e9, 1),
            "peak_gpu_reserved_gb": round(torch.cuda.max_memory_reserved() / 1e9, 1),
        }), flush=True)
