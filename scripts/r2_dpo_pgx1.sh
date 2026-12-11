#!/usr/bin/env bash
# Runs on pgx1: score DPO samples, build relative pairs, DPO on SFT r1, merge, serve on port 8004.
set -euo pipefail
cd ~/deslop/scripts
docker stop deslop-vllm-dpo-r1 || true
docker run --rm --device=nvidia.com/gpu=all --ipc=host -v ~/.cache/huggingface:/root/.cache/huggingface \
  -v ~/deslop:/deslop deslop-slopgpu python /deslop/scripts/gpu_score.py \
  /deslop/data/pairs/dpo_samples_r2.jsonl /deslop/data/pairs/dpo_samples_r2_scored.jsonl --field output --out-field slop
python3 build_dpo.py ../data/dpo_r2.jsonl --real ../data/pairs/dpo_samples_r2_scored.jsonl --margin 0.15
cd train
./run.sh deslop-dpo-r2 dpo.py --data /data/dpo_r2.jsonl --base /runs/dpo-r1/merged --out /runs/dpo-r2 --lr 2e-5 --epochs 2
docker wait deslop-dpo-r2
./run.sh deslop-merge-dpo-r2 merge.py --base /runs/dpo-r1/merged --adapter /runs/dpo-r2/adapter --out /runs/dpo-r2/merged
docker wait deslop-merge-dpo-r2
docker rm -f deslop-vllm-dpo-r2 >/dev/null 2>&1 || true
docker run -d --name deslop-vllm-dpo-r2 --device=nvidia.com/gpu=all --ipc=host --network=host -v ~/deslop/runs:/runs \
  eugr/spark-vllm-b12x:nightly-20261015 vllm serve /runs/dpo-r2/merged --served-model-name deslop-dpo-r2 \
  --host 0.0.0.0 --port 8005 --gpu-memory-utilization 0.5 --max-model-len 16384 --max-num-seqs 128
