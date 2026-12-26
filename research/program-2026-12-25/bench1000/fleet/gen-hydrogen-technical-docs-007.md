Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: configuring retry backoff and jitter in a webhook consumer
Prompt: Write a technical documentation section about configuring retry backoff and jitter in a webhook consumer

## Retry Backoff and Jitter

When a webhook consumer receives a transient failure—such as an HTTP `429 Too Many Requests`, `502 Bad Gateway`, or `503 Service Unavailable`—it should not retry immediately in a tight loop. Immediate retries amplify load on an already degraded downstream service and can trigger cascading failures.

Instead, configure **exponential backoff with full jitter** on all retryable webhook deliveries.

### Exponential Backoff Formula

Calculate the base delay before adding randomness using:

```text
base_delay = min(max_delay, initial_delay * (multiplier ** attempt))
```

Recommended defaults for standard webhook consumers:
- `initial_delay`: `1000` ms (1 second)
- `multiplier`: `2`
- `max_delay`: `60000` ms (60 seconds)
- `max_attempts`: `5`

### Adding Full Jitter

If hundreds of workers fail at the exact same timestamp, pure exponential backoff causes them to wake up and retry in synchronized waves ("thundering herds"). Full jitter spreads retries uniformly across the window between `0` and `base_delay`:

```python
import random

def next_retry_delay_ms(attempt: int, initial_ms: int = 1000, max_ms: int = 60000) -> int:
    cap = min(max_ms, initial_ms * (2 ** attempt))
    return random.randint(0, cap)
```

### Non-Retryable Status Codes

Do not apply backoff to permanent client errors (`400`, `401`, `403`, `404`, `422`). Route those payloads directly to a dead-letter queue (DLQ) with the original request headers and response body for inspection. If the downstream server returns a `Retry-After` header on a `429` or `503` response, honor that value whenever it exceeds your computed jittered delay.
