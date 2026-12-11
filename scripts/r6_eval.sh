#!/usr/bin/env bash
# Round 6 eval on pgx1: wait for SFT r6, merge, serve, rewrite the sft-voice eval inputs (best of 4), score on GPU.
set -euo pipefail
cd ~/deslop
log(){ echo "$(date '+%F %T') r6-eval: $*" | tee -a logs/r6_eval.log; }
while [ "$(docker inspect -f '{{.State.Running}}' deslop-sft-r6 2>/dev/null)" = true ]; do sleep 60; done
docker logs --tail 3 deslop-sft-r6 2>&1 | tee -a logs/r6_eval.log
ls runs/sft-r6/adapter >/dev/null
cd scripts/train && docker rm -f deslop-merge-r6 >/dev/null 2>&1 || true
./run.sh deslop-merge-r6 merge.py --adapter /runs/sft-r6/adapter --out /runs/sft-r6/merged
while [ "$(docker inspect -f '{{.State.Running}}' deslop-merge-r6)" = true ]; do sleep 20; done
cd ~/deslop; log "merged"
docker rm -f deslop-vllm-r6 >/dev/null 2>&1 || true
docker run -d --name deslop-vllm-r6 --device=nvidia.com/gpu=all --ipc=host --network=host -v ~/deslop/runs:/runs \
  eugr/spark-vllm-b12x:nightly-20261015 vllm serve /runs/sft-r6/merged --served-model-name sft-r6 \
  --host 0.0.0.0 --port 8007 --gpu-memory-utilization 0.4 --max-model-len 8192 --max-num-seqs 64
until curl -sf localhost:8007/v1/models >/dev/null; do sleep 15; done; log "serving"
docker run --rm --network=host -v ~/deslop:/deslop -w /deslop/scripts deslop-slopgpu python rewrite.py \
  --url http://localhost:8007/v1 --model sft-r6 --inputs ../data/sft_voice/eval_inputs.jsonl \
  --out ../data/sft_voice/out_r6.jsonl --n 4 --no-score --workers 32
docker stop deslop-vllm-r6 >/dev/null
docker run --rm --device=nvidia.com/gpu=all --ipc=host -v ~/.cache/huggingface:/root/.cache/huggingface -v ~/deslop:/deslop \
  deslop-slopgpu python /deslop/scripts/gpu_score.py /deslop/data/sft_voice/out_r6.jsonl /deslop/data/sft_voice/out_r6_scored.jsonl \
  --field output --out-field slop
docker start deslop-vllm-fixable >/dev/null || true
log "done: data/sft_voice/out_r6_scored.jsonl; restarted deslop-vllm-fixable"
