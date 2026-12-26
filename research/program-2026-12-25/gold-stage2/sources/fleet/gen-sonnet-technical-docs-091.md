Model: claude-sonnet-5-6
Genre: technical-docs
Topic: logging best practices for a backend service
Prompt: Write a technical documentation section about logging best practices for a backend service

# Logging

All services emit **structured logs** in JSON to standard output. Collection and storage are handled by the platform.

## Format

```json
{
  "ts": "2026-12-25T09:14:03Z",
  "level": "warn",
  "service": "orders",
  "request_id": "7c1e9a",
  "msg": "payment provider slow",
  "duration_ms": 4120
}
```

## Levels

| Level | Use for |
|-------|---------|
| `debug` | Development detail, disabled in production |
| `info` | Normal significant events |
| `warn` | Unexpected but handled conditions |
| `error` | Failures that need attention |

## Guidelines

- Write a **constant message** and put variable data in fields. Prefer `msg="order failed", order_id=42` over `msg="order 42 failed"`.
- Include `request_id` on every line, and forward it to downstream services in the `X-Request-ID` header.
- Log an error **once**, at the point where it is handled, not at every layer it passes through.
- Include stack traces for unexpected exceptions.

## Never log

- Passwords, tokens or API keys
- Full card numbers
- Personal data beyond an internal user ID

A redaction filter is applied as a safety net, but do not rely on it.

## Changing the level at runtime

Set `LOG_LEVEL=debug` on a single instance and restart it. Revert afterwards, since debug output can multiply storage costs quickly.
