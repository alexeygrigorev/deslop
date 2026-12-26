Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: implementing circuit breakers for flaky third-party enrichment APIs
Prompt: Write a technical documentation section about implementing circuit breakers for flaky third-party enrichment APIs

## Circuit Breakers for Third-Party Enrichment APIs

When a non-critical external dependency (such as a company-enrichment or geo-IP API) starts timing out, waiting 10 seconds per request ties up worker threads and can degrade your entire application. Wrap external HTTP clients in a **circuit breaker** so your service fails fast and falls back gracefully during upstream outages.

### Circuit States
A standard circuit breaker transitions between three states:
1. **Closed (Normal):** Requests pass through normally. Track failure rate or consecutive timeouts over a rolling window (e.g., 20 requests).
2. **Open (Tripped):** Once failures exceed the threshold (e.g., `>= 50%` errors or 5 consecutive timeouts), the circuit opens for a `cooldown_seconds` window (e.g., `30s`). All calls immediately return a fallback (`None` or cached data) without making a network request.
3. **Half-Open (Probing):** After the cooldown expires, allow 1–3 probe requests through. If they succeed, reset to **Closed**; if any fail, reopen for another cooldown period.

### Python Example (`pybreaker`)

```python
import httpx
import pybreaker

enrichment_breaker = pybreaker.CircuitBreaker(
    fail_max=5,
    reset_timeout=30,
)

@enrichment_breaker
def fetch_company_profile(domain: str) -> dict | None:
    resp = httpx.get(
        f"https://api.enrichment.example/v1/companies/{domain}",
        timeout=2.0,
    )
    resp.raise_for_status()
    return resp.json()
```

Catch `pybreaker.CircuitBreakerError` at the call site and return a default empty profile so user signups proceed uninterrupted. Log state transitions (`closed -> open`) as metrics to alert on upstream degradation.
