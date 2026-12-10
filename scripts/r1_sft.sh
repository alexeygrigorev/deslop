#!/usr/bin/env bash
# Round 1: score slopified drafts on the GPU, build the SFT set, free the GPU, start SFT.
set -euo pipefail
cd ~/deslop/scripts
for i in 0 1; do
  docker run --rm --device=nvidia.com/gpu=all --ipc=host -v ~/.cache/huggingface:/root/.cache/huggingface \
    -v ~/deslop:/deslop deslop-slopgpu python /deslop/scripts/gpu_score.py \
    /deslop/data/pairs/sft_human_r1_part$i.jsonl /deslop/data/pairs/sft_human_r1_part${i}_scored.jsonl \
    --field draft --out-field draft_slop
done
python3 build_sft.py ../data/sft_r1.jsonl ../data/pairs/sft_voice.jsonl \
  ../data/pairs/sft_human_r1_part0_scored.jsonl ../data/pairs/sft_human_r1_part1_scored.jsonl
docker stop deslop-vllm-base
cd train && ./run.sh deslop-sft-r1 sft.py --data /data/sft_r1.jsonl --out /runs/sft-r1
