#!/usr/bin/env bash
# Round 3: faithful drafts (no summarizing), facts-filtered SFT set, SFT r3 from base. Runs on pgx2 after the r2 eval.
set -euo pipefail
cd ~/deslop/scripts
while pgrep -f "bash ./r2_eval.sh" >/dev/null; do sleep 30; done
scp -q -i ~/.ssh/id_ed25519_pgx1 10.77.53.1:deslop/data/human/targets.jsonl ../data/human_targets_all.jsonl
python3 - <<'PY'
import json, random
used = set()
for f in ["../data/targets_human_r1_part0.jsonl", "../data/targets_human_r1_part1.jsonl", "../data/targets_human_r2.jsonl"]:
    used |= {json.loads(l)["id"] for l in open(f)}
rows = [json.loads(l) for l in open("../data/human_targets_all.jsonl")]
rows = [r for r in rows if r["id"] not in used]
random.Random(13).shuffle(rows)
want = {"openwebtext": 2000, "shp": 1700, "enron": 1300}
c = {k: 0 for k in want}; out = []
for r in rows:
    if c[r["source"]] < want[r["source"]]:
        c[r["source"]] += 1
        out.append({"id": r["id"], "source": r["source"], "kind": "human", "text": r["text"], "slop": r["slop"]})
open("../data/targets_human_r3.jsonl", "w").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
print(c)
PY
docker stop deslop-vllm-r2 || true
docker rm -f deslop-vllm-base >/dev/null 2>&1 || true
docker run -d --name deslop-vllm-base --device=nvidia.com/gpu=all --ipc=host --network=host -v ~/deslop/models:/models \
  eugr/spark-vllm-b12x:nightly-20261015 vllm serve /models/Qwen3.5-9B --served-model-name qwen35-9b \
  --host 0.0.0.0 --port 8001 --gpu-memory-utilization 0.5 --max-model-len 16384 --max-num-seqs 128
until curl -sf localhost:8001/v1/models >/dev/null; do sleep 15; done
for spec in "targets_voice:sft_voice_f:41" "targets_human_r3:sft_human_r3f:42"; do
  IFS=: read -r inp out seed <<< "$spec"
  ../stylint/.venv/bin/python slopify.py --url http://localhost:8001/v1 --model qwen35-9b --inputs ../data/$inp.jsonl \
    --out ../data/pairs/$out.jsonl --no-score --workers 128 --seed $seed --faithful
done
docker stop deslop-vllm-base
for f in sft_voice_f sft_human_r3f; do
  docker run --rm --device=nvidia.com/gpu=all --ipc=host -v ~/.cache/huggingface:/root/.cache/huggingface \
    -v ~/deslop:/deslop deslop-slopgpu python /deslop/scripts/gpu_score.py \
    /deslop/data/pairs/$f.jsonl /deslop/data/pairs/${f}_scored.jsonl --field draft --out-field draft_slop
done
python3 build_sft.py ../data/sft_r3.jsonl ../data/pairs/sft_voice.jsonl ../data/pairs/sft_voice_s2_scored.jsonl \
  ../data/pairs/sft_voice_f_scored.jsonl ../data/pairs/sft_human_r1_part0_scored.jsonl \
  ../data/pairs/sft_human_r1_part1_scored.jsonl ../data/pairs/sft_human_r2_scored.jsonl ../data/pairs/sft_human_r3f_scored.jsonl
cd train && ./run.sh deslop-sft-r3 sft.py --data /data/sft_r3.jsonl --out /runs/sft-r3 --epochs 2 --lr 2e-4 --save-steps 300
