#!/bin/bash
# Run the span fixer on one half of the distillation drafts (usage: distill_run.sh PART).
until curl -sf localhost:8006/v1/models >/dev/null; do sleep 15; done
docker run --rm --name deslop-distill --device=nvidia.com/gpu=all --ipc=host --network=host \
  -v ~/.cache/huggingface:/root/.cache/huggingface -v ~/deslop:/deslop -w /deslop/scripts deslop-fixable \
  python fixable.py /deslop/data/distill_part$1.jsonl /deslop/data/distill_fix_part$1.jsonl \
  --url http://localhost:8006/v1 --model qwen35-9b --k 2 --top-sents 5 --max-units 24 --max-apply 8 \
  --group 16 --workers 192 --no-compile
