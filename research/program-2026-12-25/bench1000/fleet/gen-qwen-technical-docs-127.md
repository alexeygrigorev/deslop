Model: qwen3.8-max
Genre: technical-docs
Topic: documenting JSON Lines output from a grocery co-op's label printer
Prompt: Write a technical documentation section about documenting JSON Lines output from a grocery co-op's label printer (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

# Label Printer JSON Lines Output

## Overview
The label printer emits one JSON object per printed label as newline-delimited JSON Lines (JSONL) to `stdout`. Each line is a complete, self-contained record, so consumers can process the stream incrementally without waiting for a batch to finish. Lines are UTF-8 encoded and contain no embedded newlines.

## Record Structure
Every record includes these top-level fields:

| Field | Type | Description |
|-------|------|-------------|
| `label_id` | string | Unique identifier for the label (UUID v4) |
| `timestamp` | string | ISO 8601 UTC print time |
| `sku` | string | Stock-keeping unit for the item |
| `description` | string | Human-readable product name |
| `price` | number | Retail price in dollars |
| `unit` | string | Pricing unit, such as `"each"` or `"lb"` |
| `batch` | string | Print-batch identifier |

## Example
```jsonl
{"label_id":"a1b2c3","timestamp":"2026-07-09T14:03:22Z","sku":"12345","description":"Organic Kale","price":2.99,"unit":"lb","batch":"b-0042"}
{"label_id":"d4e5f6","timestamp":"2026-07-09T14:03:22Z","sku":"67890","description":"Bulk Oats","price":1.49,"unit":"lb","batch":"b-0042"}
```

## Error Handling
Failed labels are written to the same stream with an added `"status":"error"` field and a `reason` string. Because each line is independent, consumers should skip malformed or error records without aborting the whole stream.

## Consumer Guidance
Parse line by line and validate that `sku` and `price` are present before rendering a label. Records may arrive unordered across concurrent batches, so sort by `timestamp` when chronological output matters. Treat `price` as a decimal value, not a floating-point currency calculation, to avoid rounding drift; multiply by 100 to work in whole cents where precision is required.
