Model: claude-haiku-5-5
Genre: technical-docs
Topic: setting local time for a step counter used across midnight
Prompt: Write a technical documentation section about setting local time for a step counter used across midnight (120-350 words)

## Local Time Handling Across Midnight

The step counter resets its daily total at local midnight, so the device must know the user's local time zone at all times. Day boundaries are never derived from UTC. A UTC-based reset would split an evening walk across two days for most users.

### Time Source

On startup and after each sync, the device reads the local time zone from the host or phone OS and stores its IANA identifier, such as `Europe/Berlin`. Fixed offsets such as `+01:00` are not stored, because they change with daylight saving time.

### Recording Steps

Each step event is stamped with a UTC timestamp and assigned to a local calendar day using the stored time zone. The counter closes the open day when the first event arrives whose local date differs from it, or when the device wakes and detects the change.

### Time Changes

- **Time zone change (travel):** when the host reports a new zone, the device recalculates the current day's boundary. Steps recorded before the change keep their original day.
- **Manual clock change:** if the clock moves forward past midnight, the device closes the open day and starts a new one. If it moves backward, the device resumes the previous day instead of creating a duplicate.
- **DST transitions:** a 23-hour or 25-hour day is valid. Totals are not scaled.

### Validation

Reject timestamps more than 5 minutes ahead of the device's last known good time. Log every day rollover with both UTC and local times to simplify debugging.
