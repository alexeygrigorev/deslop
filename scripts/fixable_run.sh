#!/bin/bash
# Highlighter v2 test runs (pgx1). Rewriter: base Qwen3.5-9B on :8006 (container deslop-vllm-fixable).
until curl -sf localhost:8006/v1/models >/dev/null; do sleep 15; done
run() { docker run --rm --device=nvidia.com/gpu=all --ipc=host --network=host -v ~/.cache/huggingface:/root/.cache/huggingface \
  -v ~/deslop:/deslop -w /deslop/scripts deslop-fixable python fixable.py "$@" --url http://localhost:8006/v1 --model qwen35-9b \
  --workers 96 --no-compile; }
run /deslop/data/inputs_frontier.jsonl /deslop/data/fixable_frontier.jsonl --limit 10 > ~/deslop/data/fixable_frontier.log 2>&1
run /deslop/data/pipeline_posts.jsonl /deslop/data/fixable_pipeline.jsonl --gold /deslop/data_gold/alexey_marks.jsonl > ~/deslop/data/fixable_pipeline.log 2>&1
echo DONE >> ~/deslop/data/fixable_pipeline.log
