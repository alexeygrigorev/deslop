#!/usr/bin/env bash
# Run SFT r6 as a voice pass over a JSONL of texts (best of 4), score on GPU. Usage: r6_voice_pass.sh IN_NAME OUT_NAME (under data/sft_voice)
set -euo pipefail
cd ~/deslop
docker start deslop-vllm-r6 >/dev/null
until curl -sf localhost:8007/v1/models >/dev/null; do
  sleep 10
  if [ "$(docker inspect -f '{{.State.Running}}' deslop-vllm-r6)" != true ]; then  # startup races fail fast; retry once
    sleep 20; docker start deslop-vllm-r6 >/dev/null
  fi
done
docker run --rm --network=host -v ~/deslop:/deslop -w /deslop/scripts deslop-slopgpu python rewrite.py --url http://localhost:8007/v1 \
  --model sft-r6 --inputs ../data/sft_voice/$1.jsonl --out ../data/sft_voice/$2.jsonl --n 4 --no-score --workers 40
docker stop deslop-vllm-r6 >/dev/null
sleep 10  # let GPU memory settle before the next container
docker run --rm --device=nvidia.com/gpu=all --ipc=host -v ~/.cache/huggingface:/root/.cache/huggingface -v ~/deslop:/deslop \
  deslop-slopgpu python /deslop/scripts/gpu_score.py /deslop/data/sft_voice/$2.jsonl /deslop/data/sft_voice/${2}_scored.jsonl \
  --field output --out-field slop
echo DONE
