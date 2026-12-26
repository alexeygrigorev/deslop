Model: claude-haiku-5-5
Genre: technical-docs
Topic: rotating database credentials without downtime
Prompt: Write a technical documentation section about rotating database credentials without downtime

## Rotating Database Credentials

Hardcoded or static database passwords eventually need rotation — on a regular schedule or immediately after suspected exposure. Because multiple application instances, connection pools, and background workers use the same credentials, changing a password in place breaks every running connection's next reconnect attempt.

Use the **dual-credential overlap method** whenever your database supports multiple users or roles per application.

### Why direct password updates cause outages

If you run `ALTER USER app_user WITH PASSWORD 'new_secret'` while 12 application instances are connected:

- Existing idle connections in the pool survive until closed or recycled.
- New connections (scaling up, pool recycling, redeploys, or failed-connection retries) immediately fail authentication.
- You cannot know from application logs alone when every instance has picked up the new secret.

### Safe rotation procedure

Create a temporary second database user rather than mutating the primary user mid-flight. For PostgreSQL-compatible setups:

**1. Create the new role with identical grants**

```sql
CREATE ROLE app_user_v2 WITH LOGIN PASSWORD 'replace-with-new-secret' VALID UNTIL 'infinity';
GRANT app_role TO app_user_v2;
```

Granting a shared application role (rather than individual table grants to each user) guarantees permissions stay in sync when you create future users.

**2. Deploy new credentials to a small canary first**

Update your secrets manager (e.g., AWS Secrets Manager or Vault) with the new username and password, then roll one application instance or one availability zone. Watch connection error rates for 5–10 minutes. Because active connection pools hold open sockets, also force a rolling restart or pool drain so you verify *fresh* connections succeed, not just old pooled ones.

**3. Roll out to all instances and wait one connection lifetime**

Deploy to all remaining instances and restart background workers and cron jobs (a frequently forgotten credential consumer). Then wait at least **twice your connection pool recycle interval** plus one hour — or the maximum connection lifetime set in your database and load balancer — to ensure no open socket still authenticated as the old user exists.

Check active sessions by user to verify:

```sql
SELECT usename, count(*) FROM pg_stat_activity WHERE usename = 'app_user' GROUP BY usename;
```

Only proceed when this query returns zero rows (or matches sessions that are not app servers, which you should identify manually).

**4. Lock the old role, then drop it after a grace period**

Lock — do not drop — the old role first (`ALTER ROLE app_user NOLOGIN;`). Locking immediately rejects new logins while leaving open sessions alive and keeping the role name available for rollback. Monitor authentication failure logs for 24 hours. If a forgotten service breaks, you can restore access by running `ALTER ROLE app_user LOGIN;` and fixing that service rather than redeploying under pressure.

Once 24 hours pass cleanly, `DROP ROLE app_user;`.

### Automated rotation guidance

Secrets managers with built-in rotation lambdas automate steps 1–3, but verify that your lambda uses the dual-user strategy rather than `ALTER USER` on a single shared account. Set secret cache TTLs on application servers below 5 minutes so applications pick up new credentials without needing redeploys during emergency rotations.
