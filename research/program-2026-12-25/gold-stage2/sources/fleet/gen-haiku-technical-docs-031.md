Model: claude-haiku-5-5
Genre: technical-docs
Topic: archiving CSV exports from a household budget workbook
Prompt: Write a technical documentation section about archiving CSV exports from a household budget workbook (120-350 words)

## Archiving CSV Exports from the Household Budget Workbook

This section describes how to store CSV exports from the household budget workbook so that past periods can be audited, restored, or compared.

**Scope.** Each export is a snapshot of one sheet (for example, `Transactions` or `Monthly Summary`) for one closed period. Exports are archived after the period is reconciled, not while entries are still being added.

**Naming.** Use the pattern `<sheet>_<YYYY-MM>_<YYYYMMDD-HHMM>.csv`, such as `Transactions_2026-11_20261203-0915.csv`. The period in the name is the budget month; the timestamp is the export time. Do not rename files after export.

**Procedure.**
1. Confirm the period is reconciled against bank statements.
2. Export each required sheet with UTF-8 encoding and comma delimiters.
3. Save the files to the archive folder for that year, under `archive/<YYYY>/`.
4. Record the SHA-256 checksum of each file in `archive/<YYYY>/checksums.txt`.

**Verification.** Open each file in a plain-text editor to confirm the header row and row count match the workbook. Recompute checksums periodically and compare them with the recorded values. Any mismatch means the file has changed and should be restored from backup.

**Retention.** Keep archived exports for at least seven years. Do not overwrite or delete an archived file; corrections go in a new export with a later timestamp.
