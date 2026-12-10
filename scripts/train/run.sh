#!/bin/bash
# Usage: run.sh <container-name> <script.py> [args...]
# Starts a detached training container; samples host memory used (MB) every 2 s to ~/deslop/logs/<name>.mem.
name=$1; shift
docker run -d --name "$name" --device=nvidia.com/gpu=all --ipc=host --ulimit memlock=-1 --ulimit stack=67108864 \
  -e PYTHONUNBUFFERED=1 -e TRITON_CACHE_DIR=/runs/.triton-cache -e TRITON_DEFAULT_FP_FUSION=1 \
  -v ~/deslop/models:/models:ro -v ~/deslop/runs:/runs -v ~/deslop/data:/data:ro -v ~/deslop/scripts/train:/work \
  deslop-train python "$@"
nohup bash -c "while [ \"\$(docker inspect -f '{{.State.Running}}' $name 2>/dev/null)\" = true ]; do free -m | awk '/Mem:/{print \$3}'; sleep 2; done > ~/deslop/logs/$name.mem" >/dev/null 2>&1 </dev/null &
echo "started $name; logs: docker logs -f $name"
