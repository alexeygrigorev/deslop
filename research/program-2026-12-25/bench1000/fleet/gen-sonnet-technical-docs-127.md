Model: claude-sonnet-5-6
Genre: technical-docs
Topic: writing and running database migrations
Prompt: Write a technical documentation section about writing and running database migrations

# Database Migrations

Schema changes are managed through versioned migration files that are committed alongside application code. Never modify a production schema by hand.

## Creating a migration

```bash
make migration name=add_phone_to_customers
```

This creates a timestamped file with `up` and `down` sections:

```sql
-- up
ALTER TABLE customers ADD COLUMN phone text;

-- down
ALTER TABLE customers DROP COLUMN phone;
```

## Applying

```bash
make migrate          # apply pending migrations
make migrate-status   # show current version
```

Migrations run automatically during deployment, **before** the new application version starts.

## Writing safe migrations

The old and new application versions run side by side during a rollout, so every migration must be backward compatible. Use the **expand and contract** pattern:

1. **Expand:** add the new column or table.
2. Deploy code that writes to both.
3. Backfill existing rows in batches.
4. Switch reads to the new structure.
5. **Contract:** remove the old column in a later release.

## Avoid

- Renaming columns in a single step
- Long-running locks on large tables; create indexes with `CONCURRENTLY`
- Editing a migration that has already been applied anywhere

If a migration fails, fix forward with a new migration rather than altering history.
