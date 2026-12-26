Model: muse-glimmer-1.5
Genre: technical-docs
Topic: scheduling duplicate-check warnings in a shared photo accession queue
Prompt: Write a technical documentation section about scheduling duplicate-check warnings in a shared photo accession queue (120-350 words)

### Duplicate-Check Warning Scheduling in the Shared Photo Accession Queue

Duplicate-check warnings are evaluated asynchronously after a batch is submitted to the shared accession queue. To avoid interrupting accessioning staff and to prevent warning storms during peak ingest, checks are not executed synchronously at upload. Instead, the queue worker schedules a deferred duplicate scan using perceptual hash comparison and filename/metadata matching.

**Scheduling Rules**

1. **Initial scan:** 15 minutes after the last item in a batch is committed. This delay allows operators to finish correcting obvious metadata errors before a formal warning is generated.
2. **Re-scan:** Every 4 hours for batches that remain in `pending_review` status for more than 8 hours. Re-scans catch duplicates introduced by concurrent submissions from other workstations.
3. **Throttling:** Maximum of 20 warnings per queue per hour. Excess warnings are aggregated into a single digest notification sent to the queue supervisor.

**Warning Delivery**

Warnings are written to the accession log and surfaced as non-blocking banners in the review interface. Items flagged as probable duplicates are not auto-rejected; the reviewer must confirm merge, retain both, or reject. A warning expires after 72 hours if no action is taken, after which the item proceeds with a logged override flag.

**Configuration**

Administrators set `duplicate_check_delay_minutes`, `duplicate_check_interval_hours`, and `warning_rate_limit_per_hour` in `queue_settings.yaml`. Changes apply to new batches only and are recorded in the audit trail for provenance.