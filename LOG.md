# Log

## 2026-12-10

- 19:00 Calendar event "Try Cadence-9B: train a model with neon on the DGX". Goal set by Alexey: a model that consistently outputs low-slop text, scored by the stylint slop detector; usage: write text, run `deslop`, get clean text.
- Read the Cadence-9B write-up and model card. Recipe: Qwen3.5-9B; SFT LoRA r=64, one epoch; DPO LoRA r=32 on 7,940 pairs (preferred = pre-2022 human text, rejected = base model's own output); trained on 2× A6000; CC BY-NC. Learning rates, beta and framework are not published.
- PGX inventory: both boxes were at 112 GB used by `pgx-glm53-flash` (GLM 5.3 Flash FP4, tensor parallel across pgx1+pgx2, image `eugr/spark-vllm-b12x`). No torch on the host.
- Alexey: "glm 5.3 flash ... you can turn [it] off". Ran `docker update --restart=no pgx-glm53-flash; docker stop pgx-glm53-flash` on both boxes. Memory used went down to 3-4 GB on each.
- pgx2: created `~/deslop/{models,data,runs,logs}`, installed uv 0.13.14. Started `hf download Qwen/Qwen3.5-9B` into `~/deslop/models/Qwen3.5-9B` and `docker pull nvcr.io/nvidia/pytorch:25.11-py3` (logs in `~/deslop/logs`).
- pgx2: cloned stylint into `~/deslop/stylint`, installed it with `uv pip install -e ".[slop]"`. Smoke test: a marketing-slop paragraph scored 0.937; a short human paragraph scored 0.861 (short text is noisy, as documented).
- pgx1: started `hf download abhisheke203/cadence-9b` into `~/deslop/models/cadence-9b` for the baseline.
- Alexey: use the unedited writing-assistant texts and podwiki (AI-generated) as sources; his Substack posts are edited AI text and should score low; check existing models before fine-tuning.
- Cloned `alexeygrigorev/telegram-writing-assistant` (159 article md, 524 used inbox items), `DataTalksClub/podwiki` (~1727 md) and `alexeygrigorev.github.io` locally to look at them. The blog is aishippingblog.com (Substack, 54 rows in `substack.csv`).
- Alexey approved the plan. Created this repo at `~/tmp/deslop` with README, PLAN and LOG.
- Alexey set the target: the deslop model outputs below 0.2 slop score, in his voice. Updated README.
- Alexey asked for a check-in every 5 minutes (session cron, `*/5`).
- pgx2: started `deslop-vllm-base` (vLLM in `eugr/spark-vllm-b12x:nightly-20261015`, vLLM dev 2026-10-15, transformers 5.19; Qwen3.5-9B on port 8001, `--gpu-memory-utilization 0.35`). The first start spends several minutes on JIT kernel warmup.
- `scripts/build_eval.py`: 60 held-out eval inputs (30 writing-assistant drafts, 30 podwiki pages, seed 42, cut to ~450 words at paragraph boundaries) in `~/deslop/data/eval/inputs.jsonl`. Median input slop: twa 0.816, podwiki 0.906.
- `scripts/rewrite.py`: rewrites through an OpenAI-compatible endpoint with a voice system prompt, n samples per input, scores each with stylint, prints single-sample and best-of-n stats. `scripts/run_when_ready.sh` waits for the endpoint, then runs a command.
- Baseline base Qwen (n=4, t=0.8) running: `~/deslop/runs/baseline-qwen.jsonl`, log `~/deslop/logs/baseline-qwen.log` (~195 tok/s at 16 concurrent requests).
- pgx1: Cadence-9B downloaded (17 GB); `deslop-vllm-cadence` serving on port 8002. Baseline queued from pgx2 (n=4, t=0.9, min_p 0.05, repetition_penalty 1.02): `~/deslop/runs/baseline-cadence.jsonl`.
- `scripts/fetch_substack.py`: 66 public aishippingblog.com posts in `~/deslop/data/substack.jsonl` (the API pages by `cursor`; `offset` is rejected). Whole-post slop: median 0.671, range 0.365 to 0.994, none below 0.2. The detector scores the worst 510-token chunk, so long posts score high. Whole posts can't be targets; chunk-level scoring is next.
- Alexey asked to parallelize with subagents. Started three in the background: (1) voice corpus: Substack chunks, raw notes, pre-LLM writing by Alexey -> `~/deslop/data/voice/`; (2) human targets: OpenWebText, Enron, SHP filtered to slop < 0.2 on pgx1 -> `~/deslop/data/human/targets.jsonl`; (3) training stack: `deslop-train` image, `sft.py`/`dpo.py`/`merge.py` and a smoke test on pgx2 -> `scripts/train/`.
- Alexey: frontier models (Claude, GPT) also write bad text, and the model will be tested on deslopping Claude's texts. Writing-assistant drafts are already Claude output. Added a third eval source: 30 frontier drafts written by a Claude Opus subagent on Alexey's topics (`data_local/frontier_drafts.jsonl`, in progress). Added three frontier-style prompts to `slopify.py` (punchy hook, groups of three, "zoom out" essay).
- Alexey asked if generation runs on both boxes: the baselines do (Qwen on pgx2, Cadence on pgx1). Bulk draft generation will use both boxes with 64-128 concurrent requests.
- Baseline Qwen finished all 240 generations at ~19:30; CPU scoring is slow because the voice subagent's scoring runs share pgx2 (load average ~46).
- Alexey: move the scorer to the GPU. The detector revision ships `model.safetensors` (no modeling code), `onnx/model.onnx` fp32 and `onnx/model_fp16.onnx`. Started a subagent to build `scripts/gpu_score.py` and validate it against the exact CPU scorer (correlation, max diff, agreement at 0.2). Bulk filtering will use the GPU scorer; reported numbers come from the exact CPU scorer.
- Voice corpus done (subagent). Alexey's own English text below 0.2: ~21k words.
  - Substack at section level: 576 chunks, median 0.549; 23 chunks (4.6k words, 13 posts) below 0.2, 56 below 0.3 -> `data/voice/substack_chunks.jsonl` (drop `ai-native-development-specifications#0`, it has tweet JSON).
  - Pre-LLM (before Dec 2022, sole-author only): Stack Exchange answers 34/35 below 0.2 (6.8k words), ML Zoomcamp 2021 READMEs 20 (4.2k), mlbookcamp.com articles 13 (3.3k), DTC blog 7 (1.4k), DE/MLOps zoomcamp 2022 3 (0.9k) -> `data/voice/prellm.jsonl`.
  - Raw notes: Russian notes score high regardless (detector is English-only); English text notes are mostly pasted messages from others; 6 English voice transcripts score 0.006-0.024 (1.3k words, spoken register) -> `data/voice/notes.jsonl`.
  - Decision: Alexey's low-slop text is the voice target and gets oversampled (slopify it, train to restore it); the human corpus gives the volume. Zoomcamp homeworks and 0.2-0.3 Substack chunks are style references only.
- Baseline base Qwen3.5-9B (voice system prompt, t=0.8, n=4) on 60 eval drafts: single sample median 0.847, 1/60 below 0.2; best-of-4 median 0.818, 2/60 below 0.2. By source: twa best-of-4 median 0.757 (1/30), podwiki 0.851 (1/30). Length ratio 1.0. Prompting the base model does not get there.
- Baseline Cadence-9B (same prompt, t=0.9, min_p 0.05, rep 1.02, n=4): single sample mean 0.430, median 0.329, 20/60 below 0.2; best-of-4 median 0.107, 39/60 (65%) below 0.2. twa best-of-4 20/30, podwiki 19/30. Length ratio 0.9-0.96. Much better than base Qwen, but below the 80% bar, not Alexey's voice, and CC BY-NC. Decision: fine-tune our own model; Cadence shows the recipe works.
- Frontier eval set: 30 Claude Opus drafts in `~/deslop/data/eval/inputs_frontier.jsonl`, input median 0.934 (min 0.60, none below 0.2). Baselines on it running for base Qwen and Cadence.
- 19:43 Alexey removed the `nemotron-transcribe` container on pgx2 to free memory (pgx2 was at 100/121 GB used).
