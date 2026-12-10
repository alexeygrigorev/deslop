#!/usr/bin/env bash
# Runs on pgx1: score DPO samples, build relative pairs, DPO on SFT r1, merge, serve on port 8004.
set -euo pipefail
cd ~/deslop/scripts
docker stop deslop-vllm-r1 || true
docker run --rm --device=nvidia.com/gpu=all --ipc=host -v ~/.cache/huggingface:/root/.cache/huggingface \
  -v ~/deslop:/deslop deslop-slopgpu python /deslop/scripts/gpu_score.py \
  /deslop/data/pairs/dpo_samples_r1.jsonl /deslop/data/pairs/dpo_samples_r1_scored.jsonl --field output --out-field slop
python3 build_dpo.py ../data/dpo_r1.jsonl --real ../data/pairs/dpo_samples_r1_scored.jsonl --margin 0.15
cd train
./run.sh deslop-dpo-r1 dpo.py --data /data/dpo_r1.jsonl --base /runs/sft-r1/merged --out /runs/dpo-r1
docker wait deslop-dpo-r1
./run.sh deslop-merge-dpo-r1 merge.py --base /runs/sft-r1/merged --adapter /runs/dpo-r1/adapter --out /runs/dpo-r1/merged
docker wait deslop-merge-dpo-r1
docker rm -f deslop-vllm-dpo-r1 >/dev/null 2>&1 || true
docker run -d --name deslop-vllm-dpo-r1 --device=nvidia.com/gpu=all --ipc=host --network=host -v ~/deslop/runs:/runs \
  eugr/spark-vllm-b12x:nightly-20261015 vllm serve /runs/dpo-r1/merged --served-model-name deslop-dpo-r1 \
  --host 0.0.0.0 --port 8004 --gpu-memory-utilization 0.5 --max-model-len 16384 --max-num-seqs 128
