Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: configuring zero-downtime blue-green database schema migrations with expand-and-contract
Prompt: Write a technical documentation section about configuring zero-downtime blue-green database schema migrations with expand-and-contract

## Zero-Downtime Schema Migrations (Expand-and-Contract)

During a rolling or blue-green deployment, old and new application containers run concurrently against the same database. Running a destructive migration (such as `ALTER TABLE ... RENAME COLUMN` or `DROP COLUMN`) in a single step will crash running old containers.

Use the **expand-and-contract** pattern across three separate deployments to keep every release backward-compatible.

### Phase 1: Expand (Additive Only)
Add the new column (`full_name`) as nullable while keeping the old column (`name`) intact. Deploy a database trigger or application dual-write logic so all inserts and updates populate both columns:

```sql
ALTER TABLE users ADD COLUMN full_name TEXT;
```

Backfill existing rows in small, throttled batches (e.g., `1,000` rows per transaction with `50ms` sleep) to avoid table locks and replication lag.

### Phase 2: Migrate Readers and Writers
Deploy the new application version that reads from `full_name` (falling back to `name` if null) and writes to `full_name`. Once 100% of old containers are drained, stop writing to `name`.

### Phase 3: Contract (Cleanup)
In a subsequent release—after verifying zero queries reference the old column—add `NOT NULL` constraints if needed and drop `name`:

```sql
ALTER TABLE users ALTER COLUMN full_name SET NOT NULL;
ALTER TABLE users DROP COLUMN name;
```

Never combine Phase 1 and Phase 3 in the same migration PR.
