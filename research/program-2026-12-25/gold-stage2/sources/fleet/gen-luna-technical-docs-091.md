Model: gpt-6-luna
Genre: technical-docs
Topic: caching responses from a public search endpoint
Prompt: Write a technical documentation section about caching responses from a public search endpoint

A public search endpoint can benefit from caching when the same query is requested repeatedly. Define a cache key from the normalized query and the filters that affect results. Do not include an access token or other secret in the key. If results depend on a locale, tenant or permission level, include that context or do not share the cached response.

Set a time-to-live that matches how quickly the underlying data changes. A short lifetime reduces stale results but may provide little benefit under heavy traffic. Support explicit invalidation when a record is added or removed if users expect current results immediately.

Cache only successful responses unless there is a specific reason to cache errors. Monitor hits and misses, and test that different filters produce different keys.
