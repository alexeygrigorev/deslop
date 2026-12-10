"""LoRA SFT of Qwen3.5-9B for deslop rewriting.

Input jsonl rows: {"messages": [system, user, assistant]} or {"input": draft, "target": text, "system"?: ...}.
Loss is on the assistant answer only (prompt-completion format). Thinking is off in the template.
"""
import argparse
import json
import os
import time

from datasets import Dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

from trainlib import (LORA_TARGETS, SpeedCallback, load_text_model, load_tokenizer,
                      prompt_messages, read_jsonl, render_answer, render_prompt)

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--base", default="/models/Qwen3.5-9B")
ap.add_argument("--out", required=True, help="run dir, e.g. /runs/sft-v1")
ap.add_argument("--epochs", type=float, default=1.0)
ap.add_argument("--max-steps", type=int, default=-1)
ap.add_argument("--lr", type=float, default=1e-4)
ap.add_argument("--batch", type=int, default=1)
ap.add_argument("--accum", type=int, default=16)
ap.add_argument("--max-len", type=int, default=4096)
ap.add_argument("--rank", type=int, default=64)
ap.add_argument("--alpha", type=int, default=128)
ap.add_argument("--save-steps", type=int, default=200)
args = ap.parse_args()

tok = load_tokenizer(args.base)
rows = []
for r in read_jsonl(args.data):
    if "messages" in r:
        answer = [m for m in r["messages"] if m["role"] == "assistant"][-1]["content"]
    else:
        answer = r.get("target", r.get("output", r.get("completion")))
    rows.append({"prompt": render_prompt(tok, prompt_messages(r)), "completion": render_answer(answer)})
ds = Dataset.from_list(rows)
n_tok = sum(len(tok(r["prompt"] + r["completion"]).input_ids) for r in rows)
print(f"examples={len(rows)} tokens={n_tok} mean={n_tok / len(rows):.0f}", flush=True)

model = load_text_model(args.base)
cfg = SFTConfig(
    output_dir=args.out,
    num_train_epochs=args.epochs,
    max_steps=args.max_steps,
    learning_rate=args.lr,
    lr_scheduler_type="cosine",
    warmup_steps=0.03,  # <1 means a fraction of total steps (transformers 5)
    per_device_train_batch_size=args.batch,
    gradient_accumulation_steps=args.accum,
    max_length=args.max_len,
    completion_only_loss=True,
    packing=False,
    bf16=True,
    gradient_checkpointing=True,
    gradient_checkpointing_kwargs={"use_reentrant": False},
    logging_steps=1,
    save_strategy="steps",
    save_steps=args.save_steps,
    save_total_limit=2,
    report_to="none",
    dataloader_num_workers=2,
)
lora = LoraConfig(r=args.rank, lora_alpha=args.alpha, lora_dropout=0.05,
                  target_modules=LORA_TARGETS, task_type="CAUSAL_LM")
trainer = SFTTrainer(model=model, args=cfg, train_dataset=ds, processing_class=tok,
                     peft_config=lora, callbacks=[SpeedCallback()])
trainer.model.print_trainable_parameters()
t0 = time.time()
trainer.train()
dt = time.time() - t0
trainer.save_model(os.path.join(args.out, "adapter"))
steps = trainer.state.global_step
seen = steps * args.batch * args.accum  # examples processed
print(json.dumps({"train_s": round(dt, 1), "steps": steps,
                  "approx_tokens_per_s": round(seen * n_tok / len(rows) / dt, 1)}), flush=True)
