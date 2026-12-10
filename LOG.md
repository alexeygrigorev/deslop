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
