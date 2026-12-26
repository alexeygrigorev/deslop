Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: structuring JSONL batch inference requests for offline LLM evaluation jobs
Prompt: Write a technical documentation section about structuring JSONL batch inference requests for offline LLM evaluation jobs

## Batch Inference JSONL Format

For offline evaluation runs or bulk document classification, submit requests as a UTF-8 **JSON Lines (`.jsonl`)** file rather than issuing sequential synchronous API calls. Each line must be a valid, self-contained JSON object representing one inference request.

### Required Schema

Every line in your input `.jsonl` file must contain three top-level fields:

| Field | Type | Description |
| :--- | :--- | :--- |
| `custom_id` | `string` | Unique identifier for the item (max 64 chars). Used to match outputs back to your source dataset, as batch results may complete out of order. |
| `method` | `string` | HTTP method, typically `"POST"`. |
| `url` | `string` | Target inference endpoint path (e.g., `"/v1/chat/completions"`). |
| `body` | `object` | Standard request payload containing `model`, `messages`, `temperature`, and `max_tokens`. |

### Example Input File (`eval_batch.jsonl`)

```json
{"custom_id": "eval-001", "method": "POST", "url": "/v1/chat/completions", "body": {"model": "eval-model-v2", "temperature": 0.0, "max_tokens": 256, "messages": [{"role": "system", "content": "Classify ticket urgency: low, medium, or high."}, {"role": "user", "content": "Invoice PDF fails to download on Safari."}]}}
{"custom_id": "eval-002", "method": "POST", "url": "/v1/chat/completions", "body": {"model": "eval-model-v2", "temperature": 0.0, "max_tokens": 256, "messages": [{"role": "system", "content": "Classify ticket urgency: low, medium, or high."}, {"role": "user", "content": "Production checkout is returning 500 for all EU cards."}]}}
```

### Best Practices
- **Pin `temperature: 0.0`** (and `seed` if supported) for reproducible evaluation comparisons.
- **Avoid duplicate `custom_id` values:** Duplicate IDs are rejected during pre-flight validation.
- **Split oversized jobs:** Keep individual `.jsonl` files under `100 MB` or `50,000` lines so partial failures are easy to retry.
