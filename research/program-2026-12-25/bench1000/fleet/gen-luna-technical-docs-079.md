Model: gpt-6-luna
Genre: technical-docs
Topic: graceful shutdown for a background worker
Prompt: Write a technical documentation section about graceful shutdown for a background worker

When a worker receives a termination signal, it should stop claiming new jobs and allow the current job to finish within a configured grace period. If the job cannot finish before the deadline, use the queue’s visibility or lease mechanism to make it available for another worker. Do not mark the job complete unless its work was committed successfully.

The shutdown handler should be idempotent. Repeated signals must not start multiple cleanup routines or acknowledge the same job twice. Close database connections and release resources after the current job exits.

Choose the grace period with deployment timeouts in mind. Long-running jobs may need checkpoints so they can resume without repeating completed side effects. Test termination while idle, during a short job and during a job that exceeds the grace period.
