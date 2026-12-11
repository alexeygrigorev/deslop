#!/usr/bin/env bash
# Runs on pgx2: wait for DPO sampling, hand off to pgx1, then evaluate the DPO model from here.
set -euo pipefail
cd ~/deslop/scripts
PGX1="ssh -o BatchMode=yes -i $HOME/.ssh/id_ed25519_pgx1 10.77.53.1"
while pgrep -f "dpo_samples_r1.jsonl" >/dev/null; do sleep 30; done
$PGX1 "mkdir -p ~/deslop/data/pairs ~/deslop/logs"
scp -q -i ~/.ssh/id_ed25519_pgx1 ../data/pairs/dpo_samples_r1.jsonl 10.77.53.1:deslop/data/pairs/
scp -q -i ~/.ssh/id_ed25519_pgx1 common.py rewrite.py build_dpo.py gpu_score.py r1_dpo_pgx1.sh 10.77.53.1:deslop/scripts/
$PGX1 "bash ~/deslop/scripts/r1_dpo_pgx1.sh" > ../logs/r1_dpo_pgx1.log 2>&1
until curl -sf 10.77.53.1:8004/v1/models >/dev/null; do sleep 15; done
for set in inputs inputs_frontier; do
  ../stylint/.venv/bin/python rewrite.py --url http://10.77.53.1:8004/v1 --model deslop-dpo-r1 \
    --inputs ../data/eval/$set.jsonl --out ../runs/eval-dpo-r1-$set.jsonl --n 4 --temperature 0.8 \
    --extra '{"min_p":0.05}' --workers 64
done
python3 eval_report.py ../data/eval/inputs.jsonl ../runs/eval-r1-inputs.jsonl ../runs/eval-dpo-r1-inputs.jsonl
python3 eval_report.py ../data/eval/inputs_frontier.jsonl ../runs/eval-r1-inputs_frontier.jsonl ../runs/eval-dpo-r1-inputs_frontier.jsonl
