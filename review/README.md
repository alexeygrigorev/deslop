# Review tool

Local web app for reading deslop outputs and leaving comments that become training data. Nothing leaves the laptop.

## Run

From the repo root:

```
uv run --project review review
```

or `uv run review/app.py`. It serves http://localhost:8765 and opens the browser. If 8765 is taken by another program, it uses the next free port and prints it. Options: `--port`, `--no-browser`, `--comments PATH`, `--sets DIR`.

## Review

- Pick a set, then a document (`j`/`k` for next/previous).
- Posts: before and after side by side with detector scores and highlights (top 20% of words, same as the compare page).
- Long texts: one row per paragraph (before | after), the document's score before and after each paragraph rewrite, a dot on rewritten rows, and "Changed only" (`u`) to hide unchanged rows.
- Toggles: highlights (`h`), word diff (`d`), comment marks (`c`).
- Comment:
  - on a span: select text in either version;
  - on a paragraph: "Comment on paragraph";
  - on a whole version: "Verdict on ...".
- Then pick a label (`1`-`0`, `-`), write a note, optionally a suggested fix, and save with `Ctrl+Enter`. Edit or delete comments from the list on the right.

Comments go to `data_gold/comments.jsonl`. It is an append-only log: edits and deletes are new events with the same id, and the latest event wins. The file is tracked in git.

## Build a set

```
# whole posts: restore.py output + highlight.py --batch on both sides
python review/build_set.py post data_local/restore_test_out2_posts.jsonl data_local/cmp_before_hl.jsonl data_local/cmp_after_hl.jsonl --name posts-strict-dpo-r1

# long texts: restore.py --unit paragraph output (highlights optional)
python review/build_set.py long data/long_twa_par.jsonl --name long-twa-r1 [--hl-before F --hl-after F]
```

Sets live in `review/sets/<name>.jsonl`. The app reloads them on each request, so it does not need a restart.

## Export for training

```
uv run --project review python review/export.py
```

- Gold rows go into `data_gold/alexey_marks.jsonl` with ids `review:<id>`. Rows from earlier exports are replaced, so reruns stay deduplicated.
- `data_gold/review_dpo.jsonl` holds preference pairs `{prompt, chosen, rejected, source_comment}`. A suggested fix gives chosen = the text with the fix applied. A verdict on the rewrite gives chosen = before (negative labels) or chosen = after (`good`). Long texts produce paragraph-level pairs.
- `data_gold/review_tell_candidates.yaml` lists `tell` and `missed slop` spans in the `catalog/tells.yaml` format, to review before merging.
