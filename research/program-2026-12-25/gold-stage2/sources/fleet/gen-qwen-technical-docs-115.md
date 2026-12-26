Model: qwen3.8-max
Genre: technical-docs
Topic: using PostgreSQL range types to represent opening hours for a public archive
Prompt: Write a technical documentation section about using PostgreSQL range types to represent opening hours for a public archive (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Opening Hours with PostgreSQL Range Types

The archive's schedule is stored as ranges rather than paired `open_time`/`close_time` columns, letting the database enforce non-overlapping coverage and answer "are we open?" queries with a single operator.

Two range types are used:

- **`int4range`** for the weekly template. Values are minutes since Monday 00:00 (0–10080), so no range wraps across the week boundary. Monday 09:00–17:00 is `[540,1020)`; Tuesday 09:00–17:00 is `[1980,2460)`.
- **`daterange`** for planned closures, stored half-open (`[)`) so a holiday never collides with the following day.

```sql
CREATE TABLE weekly_hours (
  id     int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  branch text      NOT NULL,
  hours  int4range NOT NULL CHECK (NOT isempty(hours)),
  EXCLUDE USING gist (branch WITH =, hours WITH &&)
);

CREATE TABLE closures (
  branch text      NOT NULL,
  dates  daterange NOT NULL CHECK (NOT isempty(dates)),
  EXCLUDE USING gist (branch WITH =, dates WITH &&)
);
```

The `EXCLUDE` constraints reject overlapping schedules at write time — a guarantee that plain time columns can only approximate with expensive checks. Because intervals are half-open, back-to-back openings such as `[540,1020)` and `[1020,1200)` are adjacent rather than overlapping and are accepted.

To check whether a branch is open right now:

```sql
SELECT NOT EXISTS (
  SELECT 1 FROM closures c
  WHERE c.branch = 'main' AND c.dates @> now()::date
) AND EXISTS (
  SELECT 1 FROM weekly_hours w
  WHERE w.branch = 'main'
    AND w.hours @> (
      (EXTRACT(ISODOW FROM now())::int - 1) * 1440
      + EXTRACT(HOUR FROM now())::int * 60
      + EXTRACT(MINUTE FROM now())::int
    )
) AS open_now;
```

Both lookups use the `@>` (contains) operator, which is index-supported by the GiST indexes the exclusion constraints create, so they remain fast as the schedule grows. For one-off events such as late reading-room evenings, add a `tstzrange` table following the same exclusion pattern.
