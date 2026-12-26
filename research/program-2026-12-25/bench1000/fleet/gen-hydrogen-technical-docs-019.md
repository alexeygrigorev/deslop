Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: setting up idempotency keys for payment creation endpoints
Prompt: Write a technical documentation section about setting up idempotency keys for payment creation endpoints

## Idempotency Keys for Payment Endpoints

Network timeouts and client retries can cause a `POST /v1/payments` request to arrive multiple times. Without idempotency protection, a retried request may charge a customer twice.

To prevent duplicate charges, all payment creation requests should include an `Idempotency-Key` HTTP header.

### Client Requirements
Generate a unique, high-entropy string (such as a UUIDv4) per logical checkout attempt and send it in the request header:

```http
POST /v1/payments HTTP/1.1
Host: api.example.com
Authorization: Bearer sk_live_...
Idempotency-Key: 9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d
Content-Type: application/json

{
  "amount": 4900,
  "currency": "eur",
  "customer_id": "cus_84920"
}
```

If a network error occurs, retry the **exact same request** with the **same** `Idempotency-Key`. Generate a new key only when the customer initiates a genuinely new payment (for example, after editing their cart).

### Server Behavior
1. **First request:** Compute a SHA-256 hash of the request payload, store the key alongside the hash in Redis or a relational table with a `PENDING` lock, execute the charge, and persist the final HTTP status and JSON body.
2. **Matching retry:** If the same key arrives with an identical payload hash, return the stored response immediately with `Idempotent-Replayed: true` without calling the payment processor again.
3. **Payload mismatch:** If the same key is reused with a different `amount` or `customer_id`, reject the request with `422 Unprocessable Entity`.
4. **Concurrent in-flight retry:** If the original request is still `PENDING`, return `409 Conflict` so the client backs off and retries shortly.

Expire stored idempotency records after **24 hours** to bound storage growth.
