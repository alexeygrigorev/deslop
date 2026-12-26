Model: claude-sonnet-5-6
Genre: technical-docs
Topic: handling webhooks idempotently
Prompt: Write a technical documentation section about handling webhooks idempotently

# Handling Webhooks Idempotently

Our platform delivers webhooks with **at-least-once** semantics. Your endpoint may receive the same event more than once, and events may arrive out of order. Design your handler accordingly.

## Event structure

```json
{
  "id": "evt_8f3a21",
  "type": "invoice.paid",
  "created": 1766620800,
  "data": { "invoice_id": "inv_1042" }
}
```

The `id` field is stable across retries of the same event.

## Deduplication

Record processed IDs in a table with a unique constraint:

```sql
CREATE TABLE processed_events (
  event_id text PRIMARY KEY,
  processed_at timestamptz NOT NULL DEFAULT now()
);
```

Insert the ID and apply the business change **in the same transaction**. If the insert violates the constraint, the event has already been handled; return `200` and do nothing.

## Response requirements

- Respond with a `2xx` status within **10 seconds**.
- Perform slow work asynchronously: persist the event, enqueue a job, then respond.
- Any other status, or a timeout, triggers retries with exponential backoff for up to 72 hours.

## Ordering

Do not assume `invoice.created` arrives before `invoice.paid`. Where state matters, fetch the current resource from the API instead of relying on the payload.

## Security

Verify the `X-Signature` header (HMAC-SHA256 of the raw request body) before parsing. Compare signatures using a constant-time function.
