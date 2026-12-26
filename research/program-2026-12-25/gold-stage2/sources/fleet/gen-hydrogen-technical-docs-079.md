Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: configuring dead-letter queues and redrive policies in an event-driven pipeline
Prompt: Write a technical documentation section about configuring dead-letter queues and redrive policies in an event-driven pipeline

## Dead-Letter Queues and Redrive Policies

In an event-driven pipeline, a single malformed message or downstream schema mismatch can block a queue consumer indefinitely if it retries forever. Configure a **Dead-Letter Queue (DLQ)** on every primary worker queue to isolate unprocessable messages after a bounded number of attempts.

### Redrive Policy Configuration

Attach a redrive policy to your source queue (`orders-events-prod`) specifying the target DLQ ARN and `maxReceiveCount`. A value between `3` and `5` balances transient fault tolerance against fast failure isolation:

```json
{
  "deadLetterTargetArn": "arn:aws:sqs:eu-central-1:123456789012:orders-events-dlq",
  "maxReceiveCount": 5
}
```

### Visibility Timeout and Retention
- **Visibility Timeout:** Set the source queue's visibility timeout to at least **6× your consumer's average processing time** so healthy slow messages aren't prematurely retried and counted toward `maxReceiveCount`.
- **DLQ Retention:** Configure the DLQ message retention period to the maximum allowed (**14 days** on SQS) so engineers have ample time to investigate incidents over weekends or holidays.

### Replaying Messages Safely
Never pipe a DLQ straight back into the live queue without fixing the root cause first. Follow this redrive checklist:
1. Inspect a sample of 5–10 DLQ messages and compare their `ErrorCode` or stack trace logs.
2. Deploy the consumer fix or data patch.
3. Trigger a **batch redrive** back to `orders-events-prod` at a throttled rate (e.g., 50 messages/second) to avoid overwhelming downstream databases.
4. Set an alarm on `ApproximateNumberOfMessagesVisible > 0` for the DLQ so silent failures page the owning team immediately.
