Model: gpt-6-luna
Genre: technical-docs
Topic: adding a retry limit to a queue worker
Prompt: Write a technical documentation section about adding a retry limit to a queue worker

A queue worker should not retry a failing job indefinitely. Configure a maximum attempt count and move jobs that exceed it to the failed-job store for inspection. The limit applies to attempts, not elapsed time, so use a separate job timeout when a single attempt can run for too long.

Set the value through worker configuration rather than hard-coding it in a handler. A worker may accept `max_attempts: 5` and apply that setting to every job it claims. A job that has already reached the limit should be marked failed without being dispatched again.

Use backoff between attempts to avoid repeatedly hitting a service that is unavailable. Record the attempt number, failure category and final disposition so operators can inspect and requeue a job deliberately after fixing the cause.
