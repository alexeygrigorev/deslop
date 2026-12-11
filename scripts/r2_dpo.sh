#!/usr/bin/env bash
# Iterative DPO round 2 (on pgx2, driving pgx1): sample from DPO r1, build pairs, DPO r2 on DPO r1, eval.
set -euo pipefail
cd ~/deslop/scripts
PGX1="ssh -o BatchMode=yes -i $HOME/.ssh/id_ed25519_pgx1 10.77.53.1"
../stylint/.venv/bin/python rewrite.py --url http://10.77.53.1:8004/v1 --model deslop-dpo-r1 \
  --inputs ../data/dpo_prompts_r1.jsonl --out ../data/pairs/dpo_samples_r2.jsonl --n 6 --temperature 1.0 \
  --extra '{"min_p":0.05}' --no-score --workers 48
$PGX1 "mkdir -p ~/deslop/data/pairs ~/deslop/logs"
scp -q -i ~/.ssh/id_ed25519_pgx1 ../data/pairs/dpo_samples_r2.jsonl 10.77.53.1:deslop/data/pairs/
scp -q -i ~/.ssh/id_ed25519_pgx1 common.py rewrite.py build_dpo.py gpu_score.py r2_dpo_pgx1.sh 10.77.53.1:deslop/scripts/
$PGX1 "bash ~/deslop/scripts/r2_dpo_pgx1.sh" > ../logs/r2_dpo_pgx1.log 2>&1
until curl -sf 10.77.53.1:8005/v1/models >/dev/null; do sleep 15; done
for set in inputs inputs_frontier; do
  ../stylint/.venv/bin/python rewrite.py --url http://10.77.53.1:8005/v1 --model deslop-dpo-r2 \
    --inputs ../data/eval/$set.jsonl --out ../runs/eval-dpo-r2-$set.jsonl --n 4 --temperature 0.8 \
    --extra '{"min_p":0.05}' --workers 64
done
python3 eval_report.py ../data/eval/inputs.jsonl ../runs/eval-dpo-r1-inputs.jsonl ../runs/eval-dpo-r2-inputs.jsonl
python3 eval_report.py ../data/eval/inputs_frontier.jsonl ../runs/eval-dpo-r1-inputs_frontier.jsonl ../runs/eval-dpo-r2-inputs_frontier.jsonl
