Model: gpt-6-luna
Genre: technical-docs
Topic: validating CSV upload headers
Prompt: Write a technical documentation section about validating CSV upload headers

When accepting a CSV upload, validate the header row before reading data records. Compare normalized header names against the required set for the selected import type. Normalization may include trimming surrounding whitespace and applying case-insensitive comparison, but do not silently rewrite the file or accept ambiguous duplicates.

If an import requires `email`, `joined_at` and `plan`, a file containing `Email`, `joined_at ` and `plan` can pass after documented normalization. A file with both `email` and `Email` should fail because it contains two columns that map to the same field. Report the duplicate by name and position.

Return an actionable error listing missing and unexpected headers separately. Do not include an entire uploaded row in the response; it may contain personal information. Run this check on every upload.
