"""LoRA DPO on top of the merged SFT model. The reference policy is the merged model (adapter disabled).

Input jsonl rows: {"prompt": draft text or [system, user] messages, "chosen": text, "rejected": text, "system"?: ...}.
"""
import argparse
import json
import os
import time

from datasets import Dataset
from peft import LoraConfig
from trl import DPOConfig, DPOTrainer

from trainlib import (LORA_TARGETS, SpeedCallback, load_text_model, load_tokenizer,
                      prompt_messages, read_jsonl, render_answer, render_prompt)

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--base", required=True, help="merged SFT model dir")
ap.add_argument("--out", required=True)
ap.add_argument("--epochs", type=float, default=1.0)
ap.add_argument("--max-steps", type=int, default=-1)
ap.add_argument("--lr", type=float, default=5e-6)
ap.add_argument("--beta", type=float, default=0.1)
ap.add_argument("--batch", type=int, default=1)
ap.add_argument("--accum", type=int, default=16)
ap.add_argument("--max-len", type=int, default=4096)
ap.add_argument("--rank", type=int, default=32)
ap.add_argument("--alpha", type=int, default=64)
ap.add_argument("--save-steps", type=int, default=100)
args = ap.parse_args()

tok = load_tokenizer(args.base)
rows = [{"prompt": render_prompt(tok, prompt_messages(r)),
         "chosen": render_answer(r["chosen"]),
         "rejected": render_answer(r["rejected"])} for r in read_jsonl(args.data)]
ds = Dataset.from_list(rows)
n_tok = sum(len(tok(r["prompt"] + r["chosen"]).input_ids) + len(tok(r["rejected"]).input_ids) for r in rows)
print(f"pairs={len(rows)} tokens(prompt+chosen+rejected)={n_tok} mean={n_tok / len(rows):.0f}", flush=True)

model = load_text_model(args.base)
cfg = DPOConfig(
    output_dir=args.out,
    beta=args.beta,
    num_train_epochs=args.epochs,
    max_steps=args.max_steps,
    learning_rate=args.lr,
    lr_scheduler_type="cosine",
    warmup_steps=0.05,  # <1 means a fraction of total steps (transformers 5)
    per_device_train_batch_size=args.batch,
    gradient_accumulation_steps=args.accum,
    max_length=args.max_len,
    bf16=True,
    gradient_checkpointing=True,
    gradient_checkpointing_kwargs={"use_reentrant": False},
    logging_steps=1,
    save_strategy="steps",
    save_steps=args.save_steps,
    save_total_limit=2,
    report_to="none",
)
lora = LoraConfig(r=args.rank, lora_alpha=args.alpha, lora_dropout=0.05,
                  target_modules=LORA_TARGETS, task_type="CAUSAL_LM")
trainer = DPOTrainer(model=model, args=cfg, train_dataset=ds, processing_class=tok,
                     peft_config=lora, callbacks=[SpeedCallback()])
trainer.model.print_trainable_parameters()
t0 = time.time()
trainer.train()
dt = time.time() - t0
trainer.save_model(os.path.join(args.out, "adapter"))
steps = trainer.state.global_step
seen = steps * args.batch * args.accum
print(json.dumps({"train_s": round(dt, 1), "steps": steps,
                  "approx_tokens_per_s": round(seen * n_tok / len(rows) / dt, 1)}), flush=True)
