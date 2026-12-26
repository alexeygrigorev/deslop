Model: qwen3.8-max
Genre: technical-docs
Topic: documenting pandas merge validation for an orchard's picking lists
Prompt: Write a technical documentation section about documenting pandas merge validation for an orchard's picking lists (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Merge Validation for Picking Lists

The picking-list pipeline joins two primary frames: `picks` (one row per harvested bin, keyed by `bin_id`) and `blocks` (one row per orchard block, keyed by `block_id`). Every join between them must pass an explicit `validate` argument; the default `validate=None` performs no integrity check and is prohibited in this codebase.

### Required validation levels

| Merge | Relationship | Call |
|---|---|---|
| `picks` → `blocks` | many picks to one block | `pd.merge(picks, blocks, on="block_id", validate="m:1")` |
| `picks` → `bin_weights` | one bin to one weight record | `pd.merge(picks, bin_weights, on="bin_id", validate="1:1")` |

A `validate="m:1"` merge raises `MergeError` if `block_id` is duplicated in `blocks`, which would silently multiply bin rows and inflate yield totals. A `validate="1:1"` merge raises if `bin_id` is duplicated on either side, the usual symptom of a double-scanned bin.

### Documented behavior on failure

Merge failures are fatal by design. Do not wrap these calls in `try/except MergeError` to coerce a partial result; a picking list with ambiguous block membership must reach the packing house unresolved rather than misattributed. The ETL job surfaces the exception, and the nightly reconciliation report records the offending keys.

### Interaction with `how`

Validation applies after the join type is resolved. With `how="left"`, unmatched picks are retained as NaN-bearing rows and do not trigger `MergeError`; with `validate="m:1"`, only right-frame key duplication is checked. If a merge must also guarantee coverage (every pick assigned to a known block), pair the validation with an explicit assertion:

```python
assert merged["block_name"].notna().all(), "picks reference unknown blocks"
```

### Adding new joins

Any new merge touching picking-list frames requires: an entry in this section naming both frames, the chosen validation level, and a one-line justification of why that cardinality holds in the orchard's operational model. Reviewers should reject join code that cannot state its expected cardinality.
