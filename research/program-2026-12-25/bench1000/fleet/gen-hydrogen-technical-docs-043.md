Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: implementing cursor-based pagination in a REST API
Prompt: Write a technical documentation section about implementing cursor-based pagination in a REST API

## Cursor-Based Pagination

For large or frequently updated collections (such as activity feeds or order histories), **cursor-based pagination** (also known as keyset pagination) is preferred over `OFFSET`/`LIMIT` pagination. Offset queries degrade linearly as page depth grows and can skip or duplicate items when new rows are inserted between requests.

### Request Format

Pass `limit` and an opaque `cursor` query parameter on `GET` collection endpoints:

```http
GET /v1/orders?limit=25&cursor=eyJpZCI6Im9yZF8xMDk0IiwiY3JlYXRlZF9hdCI6IjIwMjYtMTAtMTJUMDg6MzA6MDBaIn0=
```

- `limit`: Optional integer between `1` and `100` (default: `25`).
- `cursor`: Base64url-encoded JSON token representing the sort key(s) of the last item on the previous page. Clients must treat this string as opaque and never construct or parse it manually.

### Response Envelope

Return items alongside a `pagination` object containing `next_cursor` and `has_more`:

```json
{
  "data": [
    { "id": "ord_1095", "created_at": "2026-10-12T08:31:12Z", "total": 4200 }
  ],
  "pagination": {
    "next_cursor": "eyJpZCI6Im9yZF8xMDk1IiwiY3JlYXRlZF9hdCI6IjIwMjYtMTAtMTJUMDg6MzE6MTJaIn0=",
    "has_more": true
  }
}
```

### SQL Implementation Note
Always include a unique tie-breaker column (such as `id`) in both your `ORDER BY` clause and your cursor tuple. Query `limit + 1` rows to determine `has_more` without running a separate `COUNT(*)` query:

```sql
SELECT id, created_at, total
FROM orders
WHERE (created_at, id) < ($1, $2)
ORDER BY created_at DESC, id DESC
LIMIT $3; -- limit + 1
```

If `has_more` is `false`, set `next_cursor` to `null`.
