Model: muse-glimmer-1.5
Genre: technical-docs
Topic: exporting lane assignments from a community swim-meet roster
Prompt: Write a technical documentation section about exporting lane assignments from a community swim-meet roster (120-350 words)

### Exporting Lane Assignments

This section describes how to export finalized lane assignments from the swim-meet roster after seeding and conflict checks are complete. The export generates a portable file that can be posted for coaches, printed for the pool deck, or imported by timing and results software.

**Prerequisites**
- Meet status is set to *Seeded* or *Final*.
- All heats have been assigned lanes, and scratches have been processed.
- You have Coordinator or Admin permission.

**Procedure**
1. Open the meet and select **Roster > Lane Assignments**.
2. Confirm the session, event, and age group filters match the output you need.
3. Click **Export** and choose a format:
   - **CSV** (.csv) for spreadsheets and general printing
   - **PDF** (.pdf) for a formatted, print-ready sheet
   - **JSON** (.json) for import into Hy-Tek Meet Manager or similar systems
4. Select the sort order: by heat and lane (recommended), or by swimmer surname.
5. Choose whether to include alternates, relay legs, and empty lanes.
6. Click **Generate Export**. The file downloads immediately and is also saved under **Exports** for 30 days.

**Output Fields**
Each record includes meet date, session, event number, heat, lane, seed position, swimmer name, team, and entry time. CSV files use UTF-8 encoding with a header row. Empty lanes are exported as `DNS - Open` unless that option is disabled.

**Validation**
After export, verify that lane numbers are sequential, no swimmer appears twice in the same heat, and the total entry count matches the roster summary. If a conflict is found, return to Lane Assignments, resolve it, and regenerate the file.

**Troubleshooting**
If the export button is disabled, re-run seeding. If names display incorrectly in CSV, open the file in a UTF-8-aware editor. For large meets over 500 entries, export by session to reduce file size.