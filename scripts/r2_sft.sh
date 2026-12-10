#!/usr/bin/env bash
# Round 2 SFT: all round 1+2 pairs, cleaned targets, 2 epochs, lr 2e-4. Runs after the r1 eval on pgx2.
set -euo pipefail
cd ~/deslop/scripts
while pgrep -f "bash ./r1_eval.sh" >/dev/null; do sleep 30; done
docker stop deslop-vllm-r1 || true
for f in sft_voice_s2 sft_human_r2; do
  docker run --rm --device=nvidia.com/gpu=all --ipc=host -v ~/.cache/huggingface:/root/.cache/huggingface \
    -v ~/deslop:/deslop deslop-slopgpu python /deslop/scripts/gpu_score.py \
    /deslop/data/pairs/$f.jsonl /deslop/data/pairs/${f}_scored.jsonl --field draft --out-field draft_slop
done
python3 build_sft.py ../data/sft_r2.jsonl ../data/pairs/sft_voice.jsonl ../data/pairs/sft_voice_s2_scored.jsonl \
  ../data/pairs/sft_human_r1_part0_scored.jsonl ../data/pairs/sft_human_r1_part1_scored.jsonl \
  ../data/pairs/sft_human_r2_scored.jsonl
cd train && ./run.sh deslop-sft-r2 sft.py --data /data/sft_r2.jsonl --out /runs/sft-r2 --epochs 2 --lr 2e-4 --save-steps 300
