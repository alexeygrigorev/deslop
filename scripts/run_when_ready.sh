#!/usr/bin/env bash
# usage: run_when_ready.sh HOST:PORT CMD...  (waits for the vLLM endpoint, then runs CMD)
hp=$1; shift
until curl -sf http://$hp/v1/models >/dev/null; do sleep 15; done
exec "$@"
