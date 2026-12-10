#!/usr/bin/env bash
# Round 1 eval: wait for SFT, merge, serve the merged model, rewrite both eval sets, score with the exact CPU scorer.
set -euo pipefail
cd ~/deslop/scripts
docker wait deslop-sft-r1
test -d ../runs/sft-r1/adapter
cd train && ./run.sh deslop-merge-r1 merge.py --adapter /runs/sft-r1/adapter --out /runs/sft-r1/merged && docker wait deslop-merge-r1 && cd ..
docker rm -f deslop-vllm-r1 >/dev/null 2>&1 || true
docker run -d --name deslop-vllm-r1 --device=nvidia.com/gpu=all --ipc=host --network=host -v ~/deslop/runs:/runs \
  eugr/spark-vllm-b12x:nightly-20261015 vllm serve /runs/sft-r1/merged --served-model-name deslop-r1 \
  --host 0.0.0.0 --port 8003 --gpu-memory-utilization 0.35 --max-model-len 16384 --max-num-seqs 128
until curl -sf localhost:8003/v1/models >/dev/null; do sleep 15; done
for set in inputs inputs_frontier; do
  ../stylint/.venv/bin/python rewrite.py --url http://localhost:8003/v1 --model deslop-r1 \
    --inputs ../data/eval/$set.jsonl --out ../runs/eval-r1-$set.jsonl --n 4 --temperature 0.8 --extra '{"min_p":0.05}'
done
