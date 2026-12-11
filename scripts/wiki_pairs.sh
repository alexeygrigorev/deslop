#!/bin/bash
# Build Simple Wikipedia SFT pairs: low-slop human paragraphs -> faithful AI-style drafts (base Qwen on :8006).
set -e
cd ~/deslop
while [ "$(docker ps -q --filter ancestor=deslop-slopgpu | wc -l)" -gt 0 ] && [ ! -s data/simplewiki/paras_big_scored.jsonl.done ]; do
  n=$(wc -l < data/simplewiki/paras_big_scored.jsonl); [ "$n" -ge 30000 ] && break; sleep 20; done
python3 - <<'PY'
import json
rows=[json.loads(l) for l in open('data/simplewiki/paras_big_scored.jsonl')]
keep=[r for r in rows if r['slop_gpu']<0.1 and 60<=r['words']<=200]
with open('data/simplewiki/targets.jsonl','w') as f:
    for r in keep[:12000]: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print(len(rows),'scored;',len(keep),'below 0.1; using',min(12000,len(keep)))
PY
docker run --rm --network=host -v ~/deslop:/deslop -w /deslop/scripts deslop-slopgpu python slopify.py \
  --url http://localhost:8006/v1 --model qwen35-9b --inputs ../data/simplewiki/targets.jsonl \
  --out ../data/pairs/sft_wiki_r1.jsonl --faithful --style-examples ../data/simplewiki/ai_style_examples.jsonl \
  --workers 96 --no-score
