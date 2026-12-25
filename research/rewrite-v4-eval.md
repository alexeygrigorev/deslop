# Rewrite v4 (whole-text pass): evaluation, 2026-12-25

Decision: v4 ships as a mode (`unslop rewrite --version v4`). v3 stays the default.

## Setup

- Texts: the same 20 dev and 10 held-out texts, seeds and judge prompts as `rewrite-v3-eval.md`.
- Code: commit `f56431b`. v4 ran twice (v4a, v4b).
- Model: `claude-opus-5-6` for every writer and judge call. The recorded v3 and humanizer outputs were written and judged by `claude-fable-5-2`, which had reached its usage limit. So v3 and the humanizer (`SKILL.md` at `a32f244`) were run again on Opus.
- A text where v4 fell back to v3 counts as a v4 result, because that is what the user gets.

## Judge calibration

The Opus judge was given the recorded Fable pairs v3h vs humanizer (30 texts):

| Axis | Fable judge | Opus judge | Same verdict |
|---|---|---|---|
| Natural | 6-21-3 | 9-20-1 | 26/30 |
| Information | 19-1-10 | 18-3-9 | 28/30 |
| Overall | 15-13-2 | 12-17-1 | 20/30 |

Do not compare "overall" numbers across the two judges.

## Results

Cells are wins of the first system, wins of the second, ties. "Items lost" is the pairwise judge's list, first / second.

| Pair | Set | Overall | Natural | Information | Items lost | Items invented |
|---|---|---|---|---|---|---|
| v4a vs v3 | dev | 12-7-1 | 12-8-0 | 3-3-14 | 19 / 15 | 1 / 1 |
| v4b vs v3 | dev | 13-6-1 | 14-6-0 | 2-3-15 | 19 / 16 | 2 / 4 |
| v4a vs v3 | held-out | 6-4-0 | 7-3-0 | 1-2-7 | 10 / 10 | 1 / 3 |
| v4b vs v3 | held-out | 5-5-0 | 6-4-0 | 0-4-6 | 15 / 7 | 1 / 2 |
| v4a vs humanizer | dev | 9-9-2 | 4-16-0 | 13-4-3 | 22 / 52 | 4 / 10 |
| v4b vs humanizer | dev | 11-9-0 | 7-13-0 | 13-1-6 | 18 / 50 | 2 / 11 |
| v4a vs humanizer | held-out | 4-5-1 | 3-7-0 | 5-0-5 | 10 / 19 | 2 / 6 |
| v4b vs humanizer | held-out | 2-7-1 | 2-8-0 | 4-2-4 | 15 / 20 | 0 / 4 |
| v3 vs humanizer | dev | 8-12-0 | 5-15-0 | 12-1-7 | 12 / 52 | 2 / 9 |
| v3 vs humanizer | held-out | 4-6-0 | 4-6-0 | 5-0-5 | 9 / 19 | 2 / 4 |
| v4a vs v4b | dev | 5-12-3 | 6-14-0 | 4-4-12 | 21 / 18 | 4 / 4 |
| v4a vs v4b | held-out | 6-3-1 | 5-5-0 | 5-0-5 | 9 / 15 | 1 / 3 |

Pooled over 30 texts, with a two-sided sign test without ties:

| Pair | Overall | Natural | Information |
|---|---|---|---|
| v4a vs v3 | 18-11-1 (p 0.27) | 19-11-0 (p 0.20) | 4-5-21 |
| v4b vs v3 | 18-11-1 (p 0.27) | 20-10-0 (p 0.10) | 2-7-21 (p 0.18) |
| v4a vs humanizer | 13-14-3 | 7-23-0 (p 0.005) | 18-4-8 (p 0.004) |
| v4b vs humanizer | 13-16-1 | 9-21-0 (p 0.04) | 17-3-10 (p 0.003) |
| v3 vs humanizer | 12-18-0 | 9-21-0 (p 0.04) | 17-1-12 (p < 0.001) |

By kind of text, v4 vs v3:

| Texts | n | Run | Overall | Natural | Items lost |
|---|---|---|---|---|---|
| Raw AI drafts (`frontier`) | 15 | v4a | 13-2-0 | 14-1-0 | 18 / 19 |
| Raw AI drafts (`frontier`) | 15 | v4b | 13-2-0 | 14-1-0 | 21 / 18 |
| Pipeline posts and long articles | 15 | v4a | 5-9-1 | 5-10-0 | 11 / 6 |
| Pipeline posts and long articles | 15 | v4b | 5-9-1 | 6-9-0 | 13 / 5 |

Separate information audit (one blind call per text), 30 texts:

| System | Lost | Changed | Invented | Clean texts |
|---|---|---|---|---|
| v4a | 0 | 5 | 0 | 26 |
| v4b | 0 | 2 | 0 | 29 |
| v3 | 0 | 3 | 0 | 28 |
| humanizer | 26 | 20 | 4 | 15 |

| System | New stylint findings (texts) | Detector median, dev (originals 0.769) | Detector median, held-out (originals 0.928) | Claude cost, 30 texts | Fallbacks to v3 |
|---|---|---|---|---|---|
| v4a | 2 (2) | 0.693 | 0.910 | $25.19 | 4 |
| v4b | 3 (3) | 0.735 | 0.875 | $19.19 | 3 |
| v3 | 1 (1) | 0.661 | 0.935 | $29.25 | |
| humanizer | 68 (18) | 0.796 | 0.909 | $1.06 | |

No output of any system scores below 0.2.

## Why v3 stays the default

The rule set before the runs: v4 has to beat v3 in both runs and lose no more information than v3.

1. The lead over v3 is not established. It is 18-11-1 in both runs (p 0.27), and the second held-out run is 5-5.
2. v4 loses more items than v3 in both runs: 29 against 25 and 34 against 23. Some of these are things v4 may drop (sign-offs, heading words, order). The audit finds no lost item in either system.
3. The whole lead comes from raw AI drafts. On edited posts and long articles v3 wins 9-5-1 in both runs. Restructuring a post that already has a good order makes it worse.

v4 does not close the naturalness gap to the humanizer either.

## Example of each

Good, `frontier/20-email-homework-extension`: v4a folds "Why we're extending the deadline / There are two main reasons: 1. ... 2. ..." into two plain paragraphs. v3 keeps the label line and the numbered list. The facts are the same.

Bad, `pipeline-post-rag-lightning-lesson`: the original opens with "My FAQ bot once filed a real question under the wrong course module." v3 keeps that opening. v4b opens with the date, two time zones and the topic in one sentence, and moves the name of the lesson to the last line.

## Caveats

- The writers and the judge are the same model. No person has reviewed the v4 outputs.
- The two v4 runs share the texts and the one v3 run, so they are not independent confirmations.
- The split by kind of text was made after seeing the results. On held-out texts alone it is 4-1 for raw drafts, n = 5.
- The Qwen sampler was down for all runs, so `check` gave no gain flags. This is the same for v3 and v4.
- v2 was not run again on Opus.
- The outputs of v4 were not used to change v4 between the runs and this table.

## Next step

Use v4 for raw drafts and v3 for everything else. To make that automatic, test the routing on new texts first: about 30 raw drafts and 30 edited posts that are in neither set.

## Reproduce

```
python scripts/rewrite_eval/run_rewrite.py DIR --version v4 --name v4a --model claude-opus-5-6
python scripts/rewrite_eval/run_rewrite.py DIR --version v3 --name v3op --model claude-opus-5-6
python scripts/rewrite_eval/run_humanizer.py DIR /path/to/humanizer/SKILL.md --name humanizer_op --model claude-opus-5-6
uv run --project unslop python scripts/rewrite_eval/judge.py pairs DIR --systems v4a v4b v3op humanizer_op --seed SEED --model claude-opus-5-6 --judge-dir judge_op
uv run --project unslop python scripts/rewrite_eval/judge.py audit DIR --systems v4a v4b v3op humanizer_op --model claude-opus-5-6 --judge-dir judge_op
uv run --project unslop python scripts/rewrite_eval/metrics.py DIR --systems v4a v4b v3op humanizer_op --judge-dir judge_op
```

DIR is `data_local/rewrite_eval_v3` (seed 20261225) or `data_local/rewrite_eval_v3_heldout` (seed 20261226), untracked, on hetzner in `/home/alexey/git/burn-ws/deslop-wholetext/`.
