Model: gemini-4-hydrogen-medium
Genre: blog-opinion
Topic: why SQLite in production is the right default for 80% of small internal tools and side projects
Prompt: Write an opinion blog post about why SQLite in production is the right default for 80% of small internal tools and side projects

# Why SQLite Is the Right Production Default for 80% of Small Apps

Somewhere along the way, developers got convinced that any "real" web application needs a managed Postgres cluster, a Redis cache, three Docker containers, and a cloud connection pooler before it serves its first ten users.

For 80% of internal dashboards, SaaS MVPs, and solo projects, that stack is pure operational drag. **SQLite in production** is faster, simpler, and far more resilient than most teams give it credit for.

Modern SQLite—especially with **WAL (Write-Ahead Logging) mode** enabled—handles tens of thousands of reads per second and thousands of writes per minute without breaking a sweat. Because the database lives in the same process as your application, queries don't pay a 1–3 millisecond network round-trip on every `SELECT`. A page that makes 20 queries renders in under 5 milliseconds.

Operations become almost boring:
- No database server to patch, no VPC peering to debug, no connection pool exhaustion at 2:00 AM.
- Backups are literally streaming a single file (`litestream` or scheduled snapshots) to object storage.
- Local development uses the exact same engine as production.

Yes, there are real boundaries. If you need multi-region active-active writes, heavy concurrent write throughput from dozens of independent app servers, or complex analytical window queries over terabytes, reach for PostgreSQL.

For everything else running on a single beefy VPS, start with SQLite. You can always migrate later if you actually hit the ceiling—and most projects never do.
