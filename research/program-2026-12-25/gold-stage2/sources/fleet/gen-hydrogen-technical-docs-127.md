Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: configuring rate limiting with a Redis sliding-window counter in an API gateway
Prompt: Write a technical documentation section about configuring rate limiting with a Redis sliding-window counter in an API gateway

## Rate Limiting With a Redis Sliding-Window Counter

Fixed-window rate limiters (e.g., resetting a counter at `:00` every minute) allow bursty clients to send 2× the allowed quota right across the minute boundary. Use a **Redis sliding-window log** or **sliding-window counter** in your API gateway to enforce smooth per-key request limits.

### Atomic Lua Script (Sliding-Window Log)

Execute the check-and-increment step inside a single Redis Lua script so concurrent gateway replicas cannot race past the limit:

```lua
-- KEYS[1]: rate limit key (e.g., rl:user_123:/v1/search)
-- ARGV[1]: current timestamp in milliseconds
-- ARGV[2]: window size in milliseconds (e.g., 60000)
-- ARGV[3]: max allowed requests (e.g., 100)

local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local clear_before = now - window

redis.call("ZREMRANGEBYSCORE", KEYS[1], 0, clear_before)
local count = redis.call("ZCARD", KEYS[1])

if count >= limit then
  return {0, limit - count}
end

redis.call("ZADD", KEYS[1], now, now .. "-" .. math.random(100000))
redis.call("PEXPIRE", KEYS[1], window)
return {1, limit - count - 1}
```

### Standard Response Headers
Return rate-limit metadata on both allowed and throttled (`429 Too Many Requests`) responses:
- `X-RateLimit-Limit`: Maximum requests per window
- `X-RateLimit-Remaining`: Remaining quota in the current sliding window
- `Retry-After`: Seconds until the oldest timestamp expires (included on `429` responses)

For high-throughput endpoints (>10,000 req/s per key), swap `ZSET` logs for a two-bucket **sliding-window counter** to keep Redis memory constant per key.
