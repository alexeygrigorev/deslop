Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: implementing optimistic concurrency control with version columns in PostgreSQL
Prompt: Write a technical documentation section about implementing optimistic concurrency control with version columns in PostgreSQL

## Optimistic Concurrency Control in PostgreSQL

When two users or background workers read and edit the same database record concurrently, the second write can silently overwrite the first ("lost update" anomaly). Instead of holding long-lived pessimistic row locks (`SELECT ... FOR UPDATE`) across HTTP requests, use **optimistic concurrency control (OCC)** with an integer `version` column.

### Schema Setup
Add a non-nullable `version` column defaulting to `1` on mutable entities:

```sql
ALTER TABLE invoices
ADD COLUMN version INTEGER NOT NULL DEFAULT 1;
```

### Update Pattern
Include the current `version` in your `GET` response so the client passes it back on `PATCH` or `PUT`. Perform an atomic conditional update that checks the expected version and increments it in the same statement:

```sql
UPDATE invoices
SET
  status = $1,
  amount_cents = $2,
  version = version + 1,
  updated_at = NOW()
WHERE id = $3
  AND version = $4
RETURNING id, status, amount_cents, version;
```

### Handling Conflicts in Application Code
Check the number of rows returned by the `UPDATE` statement:
- **1 row returned:** The update succeeded; return `200 OK` with the new `version`.
- **0 rows returned:** Either the record does not exist, or another writer incremented `version` first. Run a quick existence check—if the row exists, return **`409 Conflict`** so the client can reload the latest state and retry or prompt the user.

Optimistic locking keeps database transactions sub-millisecond and prevents lock contention under high read/write concurrency.
