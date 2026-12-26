Model: claude-sonnet-5-6
Genre: technical-docs
Topic: caching responses with HTTP headers
Prompt: Write a technical documentation section about caching responses with HTTP headers

# HTTP Caching

Correct cache headers reduce latency and server load. This section describes the conventions used across our web services.

## Cache-Control

| Content | Header |
|---------|--------|
| Fingerprinted assets (`app.3f9c.js`) | `public, max-age=31536000, immutable` |
| HTML pages | `no-cache` |
| Authenticated API responses | `private, no-store` |
| Public catalogue data | `public, max-age=60, stale-while-revalidate=300` |

Note that `no-cache` does **not** mean "don't store." It means the cache must revalidate with the server before reuse.

## Validation with ETags

```http
GET /products/42
If-None-Match: "a81f3"

HTTP/1.1 304 Not Modified
ETag: "a81f3"
```

A `304` response has no body, which saves bandwidth.

## Vary

If a response depends on a request header, declare it:

```http
Vary: Accept-Encoding, Accept-Language
```

Omitting `Vary` can cause a shared cache to serve the wrong variant.

## Common mistakes

- Setting a long `max-age` on a URL whose content changes. Clients will keep the old version until it expires.
- Allowing a CDN to cache personalised pages. Always mark them `private`.

## Debugging

Use `curl -I <url>` and check the `Age` header. A non-zero value indicates that the response came from a shared cache.
