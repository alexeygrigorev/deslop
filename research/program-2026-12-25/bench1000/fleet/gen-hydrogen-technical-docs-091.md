Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: setting up structured JSON logging with correlation IDs in FastAPI services
Prompt: Write a technical documentation section about setting up structured JSON logging with correlation IDs in FastAPI services

## Structured JSON Logging With Correlation IDs in FastAPI

Plain-text logs are difficult to filter when multiple concurrent requests interleave in container stdout streams. Configure your FastAPI service to emit **single-line JSON logs** tagged with a per-request `correlation_id` so engineers can trace a failing call across microservices.

### 1. Propagate the Correlation ID via Middleware
Use `contextvars.ContextVar` so the current request ID is accessible anywhere in the async call stack without passing it through every function signature:

```python
import contextvars
import uuid
from fastapi import FastAPI, Request

correlation_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("correlation_id", default="-")
app = FastAPI()

@app.middleware("http")
async def attach_correlation_id(request: Request, call_next):
    cid = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    token = correlation_id_ctx.set(cid)
    try:
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = cid
        return response
    finally:
        correlation_id_ctx.reset(token)
```

### 2. Format Logs as JSON
Attach a custom `logging.Formatter` that injects `correlation_id_ctx.get()` alongside `timestamp`, `level`, `logger`, and `message`:

```python
import json, logging

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "correlation_id": correlation_id_ctx.get(),
            "msg": record.getMessage(),
        }
        return json.dumps(payload)
```

Always forward the `X-Correlation-ID` header on outbound `httpx` calls to downstream services.
