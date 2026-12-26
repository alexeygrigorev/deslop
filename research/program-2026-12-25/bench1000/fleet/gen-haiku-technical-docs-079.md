Model: claude-haiku-5-5
Genre: technical-docs
Topic: printing a one-page financial ledger on a narrow thermal printer
Prompt: Write a technical documentation section about printing a one-page financial ledger on a narrow thermal printer (120-350 words)

## Printing a One-Page Financial Ledger on a Narrow Thermal Printer

This section describes how to render a one-page ledger on a 58 mm thermal printer. In the default font (Font A), these printers usually fit 32 characters per line, and Font B on many models fits 42. Check the printer's characters-per-line setting before you lay out columns.

### Column layout

Each ledger row is one fixed-width text line with three columns. For a 32-character line:

- **Date:** 6 characters, `DDMMYY`
- **Description:** 15 characters, left-aligned
- **Amount:** 9 characters, right-aligned, two decimal places, with sign

Separate the columns with single spaces (6 + 1 + 15 + 1 + 9 = 32). Truncate long descriptions with an ellipsis instead of wrapping them, because wrapped rows break line-based reconciliation.

### Page length

Thermal paper is continuous, so "one page" means one receipt-length print with a fixed header, a fixed footer, and one cut at the end. Set a maximum row count (for example, 60). If the ledger exceeds it, return an error. Do not split the ledger across prints.

### Command sequence

Send ESC/POS commands in this order:

1. `ESC @` (`1B 40`): initialize the printer.
2. `ESC t 0`: select code page CP437.
3. `ESC a 1`: center the header.
4. `ESC a 0`: left-align the body. Use `ESC a 2` for right-aligned totals.
5. `ESC d 3`: feed three lines.
6. `GS V 66 0`: feed and perform a partial cut.

Transliterate any characters outside the selected code page before sending. Raw UTF-8 bytes print as garbage.

### Verification

Print a test ledger with a known total, then compare the printed sum to the database total. Include the ledger ID and generation timestamp in the footer so a printed copy can be traced back to its source record.
