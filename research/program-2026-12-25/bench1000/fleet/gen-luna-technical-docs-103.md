Model: gpt-6-luna
Genre: technical-docs
Topic: uploading large files with resumable requests
Prompt: Write a technical documentation section about uploading large files with resumable requests

For large files or unreliable networks, allow clients to upload data in chunks and resume after an interruption. Create an upload session with an expiration time and return an opaque session identifier. The identifier should be difficult to guess and should not expose file contents or account details.

Accept each chunk with its offset, length and a checksum. Validate that the chunk begins at the expected offset and does not exceed the configured maximum size. If a client retries a chunk that was already received, return the recorded result instead of appending the bytes a second time.

When the final chunk arrives, verify total size and checksum before making the file available. Delete abandoned temporary chunks after the session expires, and enforce storage and concurrency limits.
