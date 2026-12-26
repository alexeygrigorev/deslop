Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: configuring PostgreSQL connection pooling with PgBouncer in transaction mode
Prompt: Write a technical documentation section about configuring PostgreSQL connection pooling with PgBouncer in transaction mode

## PostgreSQL Connection Pooling with PgBouncer (Transaction Mode)

Opening a new PostgreSQL connection for every short-lived web request or serverless function consumes excessive memory and CPU on the database server. Placing **PgBouncer** in front of PostgreSQL in `transaction` pooling mode allows thousands of application clients to share a small pool of backend database connections.

### Core Configuration (`pgbouncer.ini`)

Set `pool_mode = transaction` so a server connection is assigned to a client only for the duration of a single SQL transaction, then returned to the pool immediately upon `COMMIT` or `ROLLBACK`:

```ini
[databases]
app_prod = host=10.0.1.24 port=5432 dbname=app_prod

[pgbouncer]
listen_addr = 0.0.0.0
listen_port = 6432
auth_type = scram-sha-256
auth_file = /etc/pgbouncer/userlist.txt

pool_mode = transaction
max_client_conn = 2000
default_pool_size = 40
reserve_pool_size = 10
reserve_pool_timeout = 3
server_idle_timeout = 300
```

### Important Constraints in Transaction Mode
Because consecutive transactions from the same client may run on different backend PostgreSQL connections, session-level state is unsafe. Avoid or disable the following features:
- **Prepared statements:** Older client drivers using named prepared statements will fail unless disabled (e.g., set `prepare_threshold = 0` in `psycopg` or `prepared_statements = false` in JDBC/Prisma) or unless PgBouncer 1.21+ is configured with `max_prepared_statements > 0`.
- **Session variables and `LISTEN/NOTIFY`:** `SET` commands, temporary tables, and advisory session locks do not persist reliably across transactions. Use `SET LOCAL` inside explicit transactions instead.

Monitor pool saturation using `SHOW POOLS;` on the PgBouncer admin console and watch `cl_waiting` to verify clients are not queuing excessively.
