Model: qwen3.8-max
Genre: technical-docs
Topic: using SQLite generated columns to normalize inventory shelf coordinates
Prompt: Write a technical documentation section about using SQLite generated columns to normalize inventory shelf coordinates (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Normalizing Shelf Coordinates with Generated Columns

Warehouse staff record shelf locations in free-form text (`"a-012-3"`, `"A-12-03"`), but pick-path optimization needs consistent numeric aisle and level values. Rather than maintaining this transformation in application code or triggers, define it once in the schema using SQLite generated columns (available since SQLite 3.31.0).

```sql
CREATE TABLE inventory (
    sku        TEXT PRIMARY KEY,
    shelf_code TEXT NOT NULL CHECK (shelf_code GLOB '[a-zA-Z]-[0-9][0-9][0-9]-[0-9][0-9]'),
    aisle      INTEGER GENERATED ALWAYS AS (
                 CAST(substr(upper(shelf_code), 3, 3) AS INTEGER)
               ) STORED,
    level      INTEGER GENERATED ALWAYS AS (
                 CAST(substr(upper(shelf_code), 7, 2) AS INTEGER)
               ) VIRTUAL
);

CREATE INDEX idx_inventory_pick_path ON inventory (aisle, level);
```

Because the value is derived from `shelf_code` on every write, the normalized coordinates can never drift out of sync with the raw input — there is no update path that touches one without the other. The `CHECK` constraint rejects malformed codes at insert time, so the `substr`/`CAST` expressions always operate on well-formed input.

Choose `STORED` for columns that are indexed or read in bulk queries, since the value is materialized on disk and the index is built over real data. Use `VIRTUAL` (the default) for values computed only occasionally; they occupy no storage and are evaluated on read. SQLite permits indexes on virtual generated columns as well, so `aisle` could be virtual too if write amplification matters more than query latency.

Two constraints to keep in mind:

- The expression must be **deterministic**. Subqueries, `random()`, `datetime('now')`, and other non-deterministic functions are rejected at table-creation time.
- The expression is fixed in the schema. Changing the normalization logic (for example, switching from zero-padded to variable-width codes) requires rebuilding the table via the standard 12-step `ALTER TABLE ... RENAME` migration, since generated column expressions cannot be edited in place.

Finally, generated columns are read-only: an `INSERT` or `UPDATE` that assigns to `aisle` or `level` directly raises an error, which makes accidental writes from legacy code fail loudly instead of silently corrupting pick-path data.
