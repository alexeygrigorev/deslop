Model: claude-sonnet-5-6
Genre: technical-docs
Topic: setting up automated database backups
Prompt: Write a technical documentation section about setting up automated database backups

# Automated Backups

This section describes how to configure nightly logical backups for a PostgreSQL database and verify that they can be restored.

## Prerequisites

- PostgreSQL client tools matching the server's major version
- A dedicated backup role with read access to all schemas
- An object storage bucket with versioning enabled

## Backup script

Save the following as `/opt/backup/pg_backup.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
FILE="/var/backups/app-${STAMP}.dump"

pg_dump --format=custom --file="$FILE" app_production
aws s3 cp "$FILE" "s3://example-backups/postgres/"
```

Credentials should be supplied through `~/.pgpass` (mode `0600`), never hardcoded in the script.

## Scheduling

Add a cron entry for the backup user:

```cron
15 2 * * * /opt/backup/pg_backup.sh >> /var/log/pg_backup.log 2>&1
```

## Retention

Configure a lifecycle rule on the bucket to expire objects after 30 days. Keep one monthly copy for 12 months if your compliance requirements call for it.

## Verifying restores

A backup that has never been restored is only a hypothesis. At least monthly:

1. Create a scratch database.
2. Run `pg_restore --dbname=restore_test <file>`.
3. Compare row counts for key tables.

Alert on both a failed job **and** a missing file, since a cron job that never runs produces no error.
