Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: configuring health checks and graceful shutdown hooks for containerized Python workers
Prompt: Write a technical documentation section about configuring health checks and graceful shutdown hooks for containerized Python workers

## Health Checks and Graceful Shutdown for Python Workers

Long-running containerized queue workers must handle container orchestrator restarts (Kubernetes rolling deploys, ECS task replacement) without dropping in-flight jobs or failing liveness probes prematurely.

### 1. Graceful `SIGTERM` Handling
When Kubernetes terminates a pod, it sends `SIGTERM` and waits `terminationGracePeriodSeconds` (default `30s`) before sending `SIGKILL`. Register a signal handler so your worker finishes its current job and exits cleanly instead of aborting mid-transaction:

```python
import signal
import sys

shutdown_requested = False

def handle_sigterm(signum, frame):
    global shutdown_requested
    shutdown_requested = True

signal.signal(signal.SIGTERM, handle_sigterm)
signal.signal(signal.SIGINT, handle_sigterm)

while not shutdown_requested:
    job = queue.pop(timeout=5)
    if job:
        process(job)

cleanup_connections()
sys.exit(0)
```

### 2. Heartbeat-Based Liveness Checks
Queue workers typically do not serve HTTP traffic. Rather than spinning up a separate web server just for `/healthz`, write a lightweight timestamp file on each loop iteration and check its age via an `exec` probe:

```yaml
livenessProbe:
  exec:
    command:
      - python3
      - -c
      - "import os, time, sys; sys.exit(0 if time.time() - os.path.getmtime('/tmp/worker_heartbeat') < 60 else 1)"
  initialDelaySeconds: 15
  periodSeconds: 20
```

Set `terminationGracePeriodSeconds` higher than your longest expected job duration (for example, `120` seconds) so in-flight work completes cleanly during deploys.
