# Lens 2: pipeline iteration log (unslop chains)

Date: 25 Dec 2026. Runner: hetzner, `~/deslop/unslop`, `uv run unslop ...` (claude CLI logged in there, pgx2 service stack up).
Scores below are the pipeline scorer from `unslop check --scope articles` (first line of each check output).
A4's files (/tmp/c5-v4.md, /tmp/c5-fix.md) are not touched; all lens2 outputs are /tmp/lens2-* on hetzner.

Driver: /tmp/lens2-driver.sh on hetzner, transcript /tmp/lens2-transcript.txt.

CONSTRAINT (Alexey, 25 Dec 22:57 Bangkok): do NOT flatten lists. Lists stay lists, in structure and in the output, in every experiment and every route tested. The surface normalizer's list-flattening step was removed the same evening (surface_normalize.py now touches only bold/italic markers, dashes, semicolons, smart quotes and comma hygiene); all surface files were regenerated without flattening before the surface driver started, so no scored run used a flattened text. (An earlier flattened T1 variant was generated locally but never scored or chained.) Per the same note, the fix route complies by design: A4's fix on T1 kept the numbered list and scored 0.442 (A4's measurement, not lens2's).

## Planned chains

- T2 (corpus/t2-benchmark-post-v1.md, local baseline 0.982): check -> rewrite v3 -> check -> rewrite v3 -> check.
- T3 (corpus/t3-workshop-article.md, local baseline 0.957): check -> rewrite v3 -> check -> rewrite v3 -> check.
- T1 (corpus/t1-c5-reading-list.md = A3 output, pipeline 0.945): chained rewrite v3 passes, check after each, up to 3 passes or until the score stops falling.

## Results

### T2 (benchmark post v1; local baseline 0.982)
- `uv run unslop check /tmp/lens2-t2-in.md --scope articles` -> /tmp/lens2-t2-check0.txt: **0.979**
- `uv run unslop rewrite /tmp/lens2-t2-in.md --kind article --version v3 --out /tmp/lens2-t2-rw1.md` (179.5s)
- `uv run unslop check /tmp/lens2-t2-rw1.md --scope articles` -> /tmp/lens2-t2-check1.txt: **0.979** (pass 1 moved nothing)
- `uv run unslop rewrite /tmp/lens2-t2-rw1.md --kind article --version v3 --out /tmp/lens2-t2-rw2.md` (98.0s)
- `uv run unslop check /tmp/lens2-t2-rw2.md --scope articles` -> /tmp/lens2-t2-check2.txt: **0.891** (pass 2: -0.088)
- Chain verdict: chained v3 passes, 0.979 -> 0.891 after 2 passes. Nowhere near 0.20; the first pass saturated completely.

### T3 (workshop article; local baseline 0.957)
- `uv run unslop check /tmp/lens2-t3-in.md --scope articles` -> /tmp/lens2-t3-check0.txt: **0.977**
- `uv run unslop rewrite /tmp/lens2-t3-in.md --kind article --version v3 --out /tmp/lens2-t3-rw1.md` (260.5s)
- `uv run unslop check /tmp/lens2-t3-rw1.md --scope articles` -> /tmp/lens2-t3-check1.txt: **0.940**
- `uv run unslop rewrite /tmp/lens2-t3-rw1.md --kind article --version v3 --out /tmp/lens2-t3-rw2.md` (187.0s)
- `uv run unslop check /tmp/lens2-t3-rw2.md --scope articles` -> /tmp/lens2-t3-check2.txt: **0.878**
- Chain verdict: chained v3 passes, 0.977 -> 0.878 after 2 passes (-0.037, then -0.062). Steady but slow; far from 0.20.

### T1 (chained v3 passes on the A3 output; input = corpus file)
- `uv run unslop check /tmp/lens2-t1-in.md --scope articles` -> /tmp/lens2-t1-check0.txt: **0.945** (matches A3's measured output score)
- (passes running)

## Mechanical preservation checks (links and $...$ spans)

Method: /tmp/lens2-verify.py, multiset diff of `](target)` link targets and `$...$` / `$$...$$` spans, input vs output.

- T2 rw1 and rw2: the source text contains no markdown links and no math spans (0 in, 0 out in both), so the check is vacuous for T2; nothing could be lost.
