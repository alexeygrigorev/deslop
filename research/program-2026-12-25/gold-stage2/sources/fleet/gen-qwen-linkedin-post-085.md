Model: qwen3.8-max
Genre: linkedin-post
Topic: why an analyst should keep a count of rows dropped by manual spreadsheet filters
Prompt: Write a LinkedIn post about why an analyst should keep a count of rows dropped by manual spreadsheet filters (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

Last month I audited a churn report where the conclusion didn't match the data. The model was fine. The SQL was fine. The problem was three sheets upstream in Excel: someone had filtered out "incomplete" rows and never recorded how many.

I now keep a running count of every row a manual filter removes. Not in a lineage tool — in a plain log on the first tab: filter applied, rows before, rows after, reason, initials.

Three reasons it's worth the thirty seconds:

1. It makes silent attrition visible. "We removed some bad rows" is not a number. When 14% of your records vanish between the raw data and the summary, that's a finding, not housekeeping.

2. It turns judgment calls into reviewable decisions. Dropping nulls in the revenue column can be perfectly defensible — but only if the next person can see it happened and challenge it. An unrecorded filter is an opinion baked into a deliverable, invisible to everyone downstream.

3. It saves you when the number gets questioned. Someone will eventually ask why your report doesn't tie to the warehouse. With a count, the answer is one line: 8,412 rows in, 7,990 out, 422 dropped for missing region codes, logged here. Without it, you're reverse-engineering your own work under deadline, hoping you remember which checkboxes you clicked in March.

The deeper point: filters feel like cleanup, so we treat them as beneath documentation. But every manual filter is a modeling decision made without a model. It changes your denominator. It can flip the sign of your result. The most dangerous edits in an analysis are the ones nobody thinks to write down, because they felt trivial at the time.

Start small. One column, one habit, every file. The rows you remove shape your answer as much as the rows you keep — the least you can do is count them.
