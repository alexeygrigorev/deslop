#!/usr/bin/env bash
# Round 6: de-AI SFT on Simple Wikipedia pairs (human 2022 paragraphs < 0.1 <- faithful AI-style drafts) plus
# Alexey's pre-2023 voice pairs (x4). Orchestrated from pgx2; trains on pgx1 (stops our idle vLLM there).
set -euo pipefail
cd ~/deslop/scripts
# 1. wait for both slopify batches (they append as they go)
while [ "$(docker ps -q --filter ancestor=deslop-slopgpu --filter status=running | xargs -r docker inspect -f '{{.Config.Cmd}}' | grep -c slopify.py)" -gt 0 ]; do sleep 60; done
wc -l ../data/pairs/sft_wiki_r1*.jsonl
cat ../data/pairs/sft_wiki_r1.jsonl ../data/pairs/sft_wiki_r1b.jsonl ../data/pairs/sft_wiki_r1c.jsonl ../data/pairs/sft_wiki_r1d.jsonl > ../data/pairs/sft_wiki_all.jsonl
# 2. score drafts; build_sft keeps drafts >= 0.5 and applies the facts/length filters
docker run --rm --device=nvidia.com/gpu=all --ipc=host -v ~/.cache/huggingface:/root/.cache/huggingface -v ~/deslop:/deslop \
  deslop-slopgpu python /deslop/scripts/gpu_score.py /deslop/data/pairs/sft_wiki_all.jsonl \
  /deslop/data/pairs/sft_wiki_all_scored.jsonl --field draft --out-field draft_slop
V=../data/pairs/sft_voice_v1_pairs_scored.jsonl
docker run --rm -v ~/deslop:/deslop -w /deslop/scripts deslop-slopgpu python build_sft.py ../data/sft_r6.jsonl \
  ../data/pairs/sft_wiki_all_scored.jsonl $V $V $V $V
# 3. train on pgx1
P1="ssh -i $HOME/.ssh/id_ed25519_pgx1 -o BatchMode=yes 10.77.53.1"
scp -q -i ~/.ssh/id_ed25519_pgx1 ../data/sft_r6.jsonl 10.77.53.1:deslop/data/sft_r6.jsonl
$P1 'docker stop deslop-vllm-fixable >/dev/null; cd ~/deslop/scripts/train && ./run.sh deslop-sft-r6 sft.py --data /data/sft_r6.jsonl --out /runs/sft-r6 --epochs 1 --lr 2e-4 --save-steps 500'
