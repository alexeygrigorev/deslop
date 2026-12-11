#!/bin/bash
# Deploy or restart the unslop service on pgx2 (or $UNSLOP_HOST).
# Copies the highlighter scripts and the server into ~/deslop/unslop-srv and runs it in the deslop-fixable image
# (container unslop-srv, host network, port 8010 on 127.0.0.1). Base Qwen must be serving on :8006
# (container deslop-vllm-fixable).
# Usage, from the deslop repo root: bash unslop/remote/deploy.sh
set -euo pipefail
HOST=${UNSLOP_HOST:-pgx2}
cd "$(dirname "$0")/../.."
ssh "$HOST" 'mkdir -p ~/deslop/unslop-srv/scripts'
scp -q scripts/fixable.py scripts/common.py scripts/gpu_score.py "$HOST":deslop/unslop-srv/scripts/
scp -q unslop/remote/server.py "$HOST":deslop/unslop-srv/
ssh "$HOST" 'set -e
docker rm -f unslop-srv >/dev/null 2>&1 || true
curl -sf localhost:8006/v1/models >/dev/null || echo "WARNING: base Qwen is not serving on :8006 (docker start deslop-vllm-fixable)"
docker run -d --name unslop-srv --restart unless-stopped --device=nvidia.com/gpu=all --ipc=host --network=host \
  -v ~/.cache/huggingface:/root/.cache/huggingface -v ~/deslop/unslop-srv:/srv/unslop -w /srv/unslop \
  deslop-fixable python -u server.py --port 8010 >/dev/null
for i in $(seq 1 60); do curl -sf localhost:8010/health >/dev/null && { echo "unslop-srv up"; exit 0; }; sleep 2; done
echo "unslop-srv did not come up:"; docker logs --tail 30 unslop-srv; exit 1'
