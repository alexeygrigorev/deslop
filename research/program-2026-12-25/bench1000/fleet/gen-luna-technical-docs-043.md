Model: gpt-6-luna
Genre: technical-docs
Topic: pagination for an API list endpoint
Prompt: Write a technical documentation section about pagination for an API list endpoint

List endpoints should return a bounded number of records and provide a way to request additional results. Accept a `limit` parameter with a documented default and maximum. Reject or clamp values outside the supported range consistently, and include the effective limit in the response metadata.

For datasets that change while a client is paging, cursor pagination is usually more stable than a numeric offset. Return an opaque cursor based on the last record in the current page and accept it as `cursor` on the next request. Clients should treat the cursor as a token and should not inspect or construct it.

Include a `next_cursor` field when another page is available. The ordering must be deterministic; add a unique tie-breaker when the primary sort field can repeat. Test the first page, intermediate pages, the final page and an invalid cursor.
