Model: claude-sonnet-5-6
Genre: technical-docs
Topic: configuring rate limiting for a public REST API
Prompt: Write a technical documentation section about configuring rate limiting for a public REST API

# Rate Limiting

The API enforces rate limits to protect service availability and ensure fair use across clients. Limits are applied per API key using a **token bucket** algorithm.

## Default limits

| Plan | Sustained rate | Burst capacity |
|------|----------------|----------------|
| Free | 60 requests/min | 10 |
| Pro | 600 requests/min | 100 |
| Enterprise | Custom | Custom |

## Response headers

Every response includes the following headers:

- `X-RateLimit-Limit`: the bucket capacity
- `X-RateLimit-Remaining`: tokens currently available
- `X-RateLimit-Reset`: Unix timestamp when the bucket is full again

## Exceeding the limit

When no tokens remain, the API returns `429 Too Many Requests` with a `Retry-After` header indicating the number of seconds to wait:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 12
Content-Type: application/json

{"error": "rate_limited", "message": "Retry after 12 seconds."}
```

## Recommended client behavior

1. Read `Retry-After` and wait at least that long.
2. If the header is missing, use exponential backoff with jitter.
3. Cap retries (we suggest five) and surface the error to the caller.
4. Batch requests where possible, using the `/bulk` endpoints.

> **Note:** Retrying immediately after a `429` does not consume tokens, but repeated violations may result in a temporary block of up to 15 minutes.

To request a higher limit, contact support with your expected peak throughput and use case.
