Model: mira (Muse Wonder)
Genre: technical-docs
Topic: Redis caching patterns
Prompt: Write technical documentation about Redis caching patterns

# Redis Caching Patterns

Redis is an in-memory data store frequently used as a cache to reduce database load and improve response times. This document covers the most common caching patterns, their advantages, and their trade-offs, so you can choose the right approach for your application.

## Cache-aside (lazy loading)

In the cache-aside pattern, the application manages the cache directly. When data is requested, the application first checks Redis. On a **cache hit**, the data is returned immediately. On a **cache miss**, the application loads the data from the database, writes it to the cache with an expiration time, and returns it.

Cache-aside is the most popular pattern because only requested data gets cached, and a cache failure does not break the application; it simply falls back to the database. Its main weakness is the possibility of stale data, which you manage with sensible TTL values and explicit invalidation on updates.

## Write-through and write-behind

With **write-through** caching, every write goes to the cache and the database together, keeping the cache consistently up to date at the cost of higher write latency. With **write-behind** (also called write-back), the application writes only to the cache, and the data is persisted to the database asynchronously. Write-behind offers excellent write performance but risks data loss if the cache fails before the write is flushed.

## Eviction policies

Because memory is finite, Redis must evict keys when it reaches its memory limit. Configure `maxmemory-policy` according to your workload:

- `allkeys-lru` — evicts the least recently used keys (a good general-purpose choice)
- `allkeys-lfu` — evicts the least frequently used keys
- `volatile-ttl` — evicts keys with the shortest remaining time to live

## Practical guidance

Always set a TTL on cached data, monitor your hit ratio, and never treat the cache as your source of truth. A hit ratio below 80 percent usually indicates that TTLs are too short or that the cached dataset does not match actual access patterns.
