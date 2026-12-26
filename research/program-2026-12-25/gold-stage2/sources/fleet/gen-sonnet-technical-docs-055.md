Model: claude-sonnet-5-6
Genre: technical-docs
Topic: pagination in an API client library
Prompt: Write a technical documentation section about pagination in an API client library

# Pagination

List endpoints return results in pages. The client library handles this for you, but you can also control it directly.

## Cursor-based pagination

The API uses opaque cursors rather than page numbers, so results stay consistent when records are added or removed between requests.

```json
{
  "data": [ ... ],
  "has_more": true,
  "next_cursor": "eyJpZCI6IDQ4MjF9"
}
```

## Automatic iteration

Use `iter_all()` to loop over every item. The library fetches new pages lazily:

```python
for order in client.orders.iter_all(status="open"):
    process(order)
```

This is the recommended approach for most scripts, since it keeps memory use low.

## Manual paging

If you need to persist progress, request pages yourself:

```python
page = client.orders.list(limit=100)
save_checkpoint(page.next_cursor)

next_page = client.orders.list(limit=100, cursor=page.next_cursor)
```

## Parameters

| Name | Type | Default | Notes |
|------|------|---------|-------|
| `limit` | int | 20 | Maximum 100 |
| `cursor` | string | none | From `next_cursor` |

## Things to watch out for

- Don't parse or construct cursors. Their format may change without notice.
- Cursors expire after **24 hours**.
- Keep filters identical across pages; changing them invalidates the cursor.
- Avoid converting `iter_all()` to a list on large collections.
