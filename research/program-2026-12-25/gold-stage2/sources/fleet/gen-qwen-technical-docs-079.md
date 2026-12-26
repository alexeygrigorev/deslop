Model: qwen3.8-max
Genre: technical-docs
Topic: using named ranges in a spreadsheet of community radio time slots
Prompt: Write a technical documentation section about using named ranges in a spreadsheet of community radio time slots (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Using Named Ranges for the Broadcast Schedule

### Overview

A community radio scheduling spreadsheet accumulates formulas that reference the same blocks of cells: show titles, broadcast times, host names, and slot durations. Named ranges replace raw cell references such as `Sheet1!$B$4:$B$120` with descriptive identifiers like `ShowTitles` or `SlotDurations`, making formulas readable and resilient to structural changes.

### Creating Named Ranges

1. Select the cells that form the range (for example, the duration column, `C4:C120`).
2. Open **Formulas → Define Name** (Excel) or **Data → Named ranges** (LibreOffice Calc / Google Sheets).
3. Enter a name that begins with a letter or underscore, contains no spaces, and does not collide with a cell reference (`A1`, `R2C5`). Use underscores for multi-word names: `Slot_Durations`.
4. Confirm the scope. Workbook-level names work from any sheet; sheet-level names apply only to their own sheet.

Suggested names for a time-slot sheet:

| Name | Refers to | Purpose |
|---|---|---|
| `ShowTitles` | `B4:B120` | Program names |
| `SlotStarts` | `D4:D120` | Start times |
| `SlotDurations` | `C4:C120` | Minutes per slot |
| `HostNames` | `E4:E120` | Volunteer presenters |
| `WeeklyGrid` | `A3:H120` | Full schedule table |

### Benefits in Scheduling Formulas

With names defined, a lookup for a show's host becomes:

```
=INDEX(HostNames, MATCH("Evening Folk", ShowTitles, 0))
```

and a total-broadcast-hours calculation becomes:

```
=SUM(SlotDurations)/60
```

Both formulas remain valid if columns are reordered, because names track the underlying references automatically. Conditional formatting for double-booked slots can also use `SlotStarts` instead of a hardcoded range.

### Maintaining Names

Open the Name Manager (Excel) or the named-ranges dialog (Calc/Sheets) to audit names after structural edits. Check for `#REF!` errors, which appear when the source rows or columns are deleted, and delete names that no longer serve any formula. Prefer table-based structured references where available, since tables expand automatically as new slots are added each season.
