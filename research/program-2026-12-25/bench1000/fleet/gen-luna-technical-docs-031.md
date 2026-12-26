Model: gpt-6-luna
Genre: technical-docs
Topic: redacting personal data in application logs
Prompt: Write a technical documentation section about redacting personal data in application logs

Application logs should contain enough context to troubleshoot a request without copying sensitive values into persistent storage. Before logging a request or error object, remove or mask fields such as email addresses, phone numbers, access tokens, session cookies and payment details. Apply the same rule to nested objects and exception messages.

Use a small allowlist of fields that are known to be safe. Avoid relying on a growing list of field names to block, since new data can arrive under an unexpected key. For identifiers needed to connect events, generate a request ID or use a scoped pseudonymous identifier instead of a direct personal value.

Redaction should happen at the logging boundary before data is sent to a collector. Tests should use nested payloads and verify that secrets do not appear in structured fields or formatted messages.
