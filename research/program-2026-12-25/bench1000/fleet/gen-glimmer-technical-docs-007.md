Model: muse-glimmer-1.5
Genre: technical-docs
Topic: importing paper receipt totals into a household ledger from a CSV
Prompt: Write a technical documentation section about importing paper receipt totals into a household ledger from a CSV (120-350 words)

### Importing Paper Receipt Totals

This procedure describes importing manually transcribed totals from paper receipts into the household ledger via CSV file.

#### CSV Format

Create a UTF-8 encoded `.csv` file with a header row. Required columns are:

* `date` (YYYY-MM-DD) — transaction date shown on receipt
* `merchant` (text) — payee name as printed
* `amount` (decimal, e.g., 42.10) — total paid, including tax and tip
* `category` (text) — e.g., Groceries, Utilities, Dining

Optional columns: `receipt_id`, `notes`, and `payment_method`.

#### Import Procedure

1. Transcribe totals from physical receipts and save the file locally.
2. In the ledger application, select **File > Import > CSV Ledger**.
3. Choose the file and confirm UTF-8 encoding and comma delimiter.
4. Map each CSV column to the corresponding ledger field and preview five sample rows.
5. Execute the import, then review the import log for skipped or duplicate entries.

#### Validation

The system rejects rows with invalid dates, non-numeric amounts, or empty merchant fields. Amounts must be positive; refunds should use `category` value `Refund` with a positive amount and a separate refund flag if available. Duplicates are detected by matching `date`, `merchant`, and `amount` within the last 90 days and require manual confirmation.

Retain original paper receipts for at least seven years for reconciliation and audit purposes.