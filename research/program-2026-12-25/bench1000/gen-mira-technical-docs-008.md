Model: mira (Muse Wonder)
Genre: technical-docs
Topic: HTTP status codes reference
Prompt: Write technical documentation about HTTP status codes

# HTTP Status Codes

HTTP status codes are three-digit responses issued by a server to indicate the result of a client's request. They are grouped into five classes by their first digit. Understanding these codes is essential for building, debugging, and consuming web APIs correctly.

## 1xx — Informational

These codes indicate that the request was received and processing is continuing. They are rarely seen in everyday API work. `100 Continue` tells the client that the server has received the request headers and the client should proceed to send the body.

## 2xx — Success

- `200 OK` — the request succeeded; the standard response for successful GET, PUT, and PATCH requests.
- `201 Created` — a new resource was created, typically in response to POST.
- `204 No Content` — the request succeeded but there is no content to return, common after DELETE.

## 3xx — Redirection

- `301 Moved Permanently` — the resource has a new permanent URL, provided in the `Location` header.
- `302 Found` — the resource is temporarily at a different URL.
- `304 Not Modified` — the cached version of the resource is still valid, so no body is sent.

## 4xx — Client errors

- `400 Bad Request` — the request was malformed or failed validation.
- `401 Unauthorized` — authentication is required or has failed.
- `403 Forbidden` — the client is authenticated but does not have permission.
- `404 Not Found` — the requested resource does not exist.
- `429 Too Many Requests` — the client has exceeded the rate limit.

## 5xx — Server errors

- `500 Internal Server Error` — a generic failure on the server side.
- `502 Bad Gateway` — a proxy or gateway received an invalid response from an upstream server.
- `503 Service Unavailable` — the server is temporarily overloaded or down for maintenance.

When designing APIs, return the most specific code available and include a machine-readable error message in the response body.
