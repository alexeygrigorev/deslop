Model: claude-sonnet-5-6
Genre: technical-docs
Topic: health check endpoints for a web service
Prompt: Write a technical documentation section about health check endpoints for a web service

# Health Checks

Each service exposes two endpoints that the orchestrator uses to manage instances.

## Liveness: `GET /healthz`

Answers the question: *is the process functioning?*

```json
{ "status": "ok" }
```

This endpoint **must not** check external dependencies. If it did, a database outage would cause every instance to be restarted, making recovery harder.

## Readiness: `GET /readyz`

Answers the question: *can this instance serve traffic right now?*

```json
{
  "status": "degraded",
  "checks": {
    "database": "ok",
    "queue": "timeout"
  }
}
```

Return `200` when ready and `503` otherwise. An instance that is not ready is removed from the load balancer but not restarted.

## Configuration

```yaml
livenessProbe:
  httpGet: { path: /healthz, port: 8080 }
  periodSeconds: 10
  failureThreshold: 3
readinessProbe:
  httpGet: { path: /readyz, port: 8080 }
  periodSeconds: 5
```

## Guidelines

- Keep checks fast, with a timeout of **1 second** per dependency.
- Cache dependency results briefly to avoid adding load.
- Do not expose version strings or internal hostnames to unauthenticated callers.
- Mark an instance unready during graceful shutdown so in-flight requests can finish.
