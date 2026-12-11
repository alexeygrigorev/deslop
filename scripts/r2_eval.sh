#!/usr/bin/env bash
# Round 2 eval: wait for SFT, merge, serve the merged model, rewrite both eval sets, score with the exact CPU scorer.
set -euo pipefail
cd ~/deslop/scripts
docker wait deslop-sft-r2
test -d ../runs/sft-r2/adapter
cd train && ./run.sh deslop-merge-r2 merge.py --adapter /runs/sft-r2/adapter --out /runs/sft-r2/merged && docker wait deslop-merge-r2 && cd ..
docker rm -f deslop-vllm-r2 >/dev/null 2>&1 || true
docker run -d --name deslop-vllm-r2 --device=nvidia.com/gpu=all --ipc=host --network=host -v ~/deslop/runs:/runs \
  eugr/spark-vllm-b12x:nightly-20261015 vllm serve /runs/sft-r2/merged --served-model-name deslop-r2 \
  --host 0.0.0.0 --port 8003 --gpu-memory-utilization 0.35 --max-model-len 16384 --max-num-seqs 128
until curl -sf localhost:8003/v1/models >/dev/null; do sleep 15; done
for set in inputs inputs_frontier; do
  ../stylint/.venv/bin/python rewrite.py --url http://localhost:8003/v1 --model deslop-r2 \
    --inputs ../data/eval/$set.jsonl --out ../runs/eval-r2-$set.jsonl --n 4 --temperature 0.8 --extra '{"min_p":0.05}' --workers 64
done
python3 eval_report.py ../data/eval/inputs.jsonl ../runs/eval-r1-inputs.jsonl ../runs/eval-r2-inputs.jsonl
python3 eval_report.py ../data/eval/inputs_frontier.jsonl ../runs/eval-r1-inputs_frontier.jsonl ../runs/eval-r2-inputs_frontier.jsonl
