Model: muse-glimmer-1.5
Genre: technical-docs
Topic: validating published holiday hours in a train station wayfinding feed
Prompt: Write a technical documentation section about validating published holiday hours in a train station wayfinding feed (120-350 words)

### Validating Published Holiday Hours

Holiday hours represent a high-risk exception to regular schedules in a train station wayfinding feed. Because static content may be cached by signage, mobile apps, and third-party aggregators, validation must occur before publication and after downstream ingestion.

**Validation Rules**

1. **Calendar authority:** Holiday dates must be sourced from the official transit authority calendar feed, not manually entered local spreadsheets. Each record requires a `holiday_id`, `effective_date`, and `timezone` (e.g., `America/New_York`).

2. **Completeness check:** For each station and retail or service entity (e.g., ticket desk, security, retail), confirm that either modified hours or explicit `closed` status is defined. Missing entries default to regular hours, which is treated as a validation failure during holiday windows.

3. **Conflict detection:** Modified hours must not overlap with scheduled closures, special event operations, or emergency alerts. If a holiday falls on a weekend, the rule engine must prioritize the holiday schedule over the weekend template, with priority logged for audit.

4. **Temporal bounds:** Holiday exceptions apply only on the specified date(s). Validate that start and end times are in 24-hour format, end > start, and within 00:00–23:59 local time, unless spanning midnight, in which case split into two dated records.

**Publication Workflow**

- Run schema validation against the wayfinding feed contract (GTFS-Realtime / static JSON schema).
- Execute a pre-publication diff against the previous version; flag any entity whose status changes from open to closed.
- Publish to staging and verify rendering on a representative signage device and API consumer.
- On approval, promote to production with a versioned release note and retain the holiday record for at least 30 days post-event for audit and incident review.