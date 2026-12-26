Model: qwen3.8-max
Genre: technical-docs
Topic: using Git attributes to identify generated museum inventory snapshots
Prompt: Write a technical documentation section about using Git attributes to identify generated museum inventory snapshots (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Identifying Generated Inventory Snapshots with Git Attributes

The nightly export job writes museum inventory snapshots to `snapshots/inventory-YYYY-MM-DD.json`. These files are machine-generated, committed for audit purposes, and should never be edited by hand. Declare that intent in the repository root `.gitattributes`:

```
snapshots/inventory-*.json  text eol=lf
snapshots/inventory-*.json  linguist-generated=true
snapshots/inventory-*.json  -diff
snapshots/inventory-*.json  merge=ours
```

**`text eol=lf`** normalizes line endings so snapshots produced on different machines do not generate whole-file diffs caused solely by CRLF/LF differences.

**`linguist-generated=true`** tells the hosting platform that these paths are generated: pull-request diffs involving them collapse by default, and they are excluded from language statistics. Reviewers see hand-written changes instead of thousands of lines of catalog churn. This attribute affects only the platform UI; Git itself ignores it.

**`-diff`** treats the file as binary for Git's diff machinery, suppressing large textual diffs locally and preventing `git format-patch` from embedding an entire snapshot. Remove this line if you want readable diffs when auditing, for example, which accession numbers changed between two snapshots.

**`merge=ours`** resolves merge conflicts by keeping the current branch's snapshot, on the assumption that the next export run regenerates authoritative state. This driver must be registered once per clone:

```
git config merge.ours.driver true
```

Verify the configuration against a real export:

```
git check-attr -a snapshots/inventory-2026-03-01.json
```

Note that attributes are path-based. Because the pattern is anchored to the `snapshots/` directory and the `inventory-` prefix, the export job must keep that naming convention; if the generator's output paths change, update `.gitattributes` in the same commit so snapshots never silently lose their generated-file handling.
