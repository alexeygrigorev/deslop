Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: validating incoming webhook signatures with HMAC-SHA256 and constant-time comparison
Prompt: Write a technical documentation section about validating incoming webhook signatures with HMAC-SHA256 and constant-time comparison

## Verifying Webhook Signatures

Every outbound webhook request includes an `X-Signature-256` header and an `X-Timestamp` header so your server can verify that the payload originated from our platform and was not altered in transit.

### Verification Steps
1. **Read the raw request body:** Compute the signature over the exact raw UTF-8 bytes of the HTTP body—never re-serialize parsed JSON, as whitespace or key-order changes will invalidate the hash.
2. **Check the timestamp:** Reject requests where `X-Timestamp` is older than 5 minutes (`300` seconds) to prevent replay attacks.
3. **Compute the expected HMAC:** Concatenate the timestamp and raw body with a period (`"{timestamp}.{raw_body}"`), then compute an **HMAC-SHA256** digest using your endpoint's signing secret.
4. **Compare in constant time:** Always use a constant-time comparison function (such as `hmac.compare_digest` in Python or `crypto.timingSafeEqual` in Node.js) instead of `==` to prevent timing side-channel attacks.

### Python Example

```python
import hashlib
import hmac
import time

def verify_webhook(raw_body: bytes, timestamp: str, signature_header: str, secret: str) -> bool:
    if abs(time.time() - int(timestamp)) > 300:
        return False

    signed_payload = f"{timestamp}.".encode("utf-8") + raw_body
    expected_sig = "sha256=" + hmac.new(
        secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected_sig, signature_header)
```

Return `401 Unauthorized` immediately if verification fails, and respond with `200 OK` before running heavy asynchronous work.
