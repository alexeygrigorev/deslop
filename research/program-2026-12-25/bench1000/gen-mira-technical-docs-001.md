Model: mira (Muse Wonder)
Genre: technical-docs
Topic: REST API authentication with API keys
Prompt: Write technical documentation about REST API authentication with API keys

# Authenticating with API Keys

This guide explains how to authenticate requests to the REST API using API keys. API keys are a simple and widely used mechanism for identifying the application or user making a request, and they are recommended for server-to-server integrations and automated scripts.

## Obtaining an API key

To generate an API key, navigate to **Settings → Developer → API Keys** in your dashboard and click **Create new key**. Each key is associated with your account and inherits the permissions of the role you select during creation. The full key is displayed **only once**, so copy it immediately and store it in a secure location, such as a secrets manager or an environment variable.

## Making authenticated requests

Include your API key in the `Authorization` header of every request:

```
Authorization: Bearer YOUR_API_KEY
```

Alternatively, you can pass the key using the `X-API-Key` header. The `Authorization` header is the preferred method and takes precedence when both are present.

Example request:

```bash
curl -X GET https://api.example.com/v1/users \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## Best practices

- **Never** commit API keys to source control or embed them in client-side code.
- Rotate your keys regularly, at least every 90 days, and revoke any key you suspect has been compromised.
- Use separate keys for development, staging, and production environments, so that a leak in one environment does not affect the others.
- Restrict keys by IP address where possible.

## Error handling

Requests with a missing or invalid key return a `401 Unauthorized` status code. Requests made with a valid key that lacks the required permission return `403 Forbidden`. If you receive repeated authentication errors, verify that the key has not expired and that no extra whitespace was included when copying it.
