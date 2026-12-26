Model: qwen3.8-max
Genre: technical-docs
Topic: exporting timestamped CSV observations from a bird count app without losing offsets
Prompt: Write a technical documentation section about exporting timestamped CSV observations from a bird count app without losing offsets (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Exporting Timestamped Observations as CSV

Every observation row carries a single timestamp field, `observed_at`. The exporter writes it in ISO 8601 format with an explicit UTC offset, for example `2026-05-14T06:32:00+02:00`.

### Why the offset matters

Bird counts are recorded in the field, across time zones and DST transitions. A naive local timestamp such as `2026-05-14T06:32:00` is ambiguous: it cannot be resolved to a single instant. Dropping the offset during export is irreversible — no downstream tool can recover the original moment.

### Exporter rules

1. Store timestamps internally as UTC instants. Convert to the observer's local zone only at display time.
2. Format with a pattern that preserves the offset: `yyyy-MM-dd'T'HH:mm:ssXXX` (Java), `datetime.isoformat()` on an aware object (Python), or `strftime('%Y-%m-%dT%H:%M:%S%z')`. Never format an aware datetime through a pattern that emits only wall-clock fields.
3. Never export naive datetimes. If a timestamp reaches the exporter without zone information, reject the row during validation with an error rather than silently assuming UTC or device-local time.
4. Keep `observed_at` as a single column. Do not split date and time into separate columns, which discards the offset, and do not add a second "local time" column whose meaning drifts with the device's settings.

### CSV quoting

ISO 8601 timestamps with offsets contain neither commas nor quotes, so they need no special escaping. Quote all fields anyway (`QUOTE_ALL`) so spreadsheet applications do not reinterpret the value as a locale-formatted date, a common cause of silent offset loss on re-import.

### Validation

Round-trip test every export: parse each `observed_at` back into an aware datetime and assert it equals the stored instant. Include a CI fixture spanning a DST boundary — for example, an observation recorded at 01:30 on a transition day — to catch formatters that drop or misapply the offset.
