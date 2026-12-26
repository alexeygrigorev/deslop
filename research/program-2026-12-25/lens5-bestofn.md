# Lens 5a: best-of-N unslop fix (26 Dec 2026)

Question: lens 2 measured large run-to-run variance in `unslop fix` on the same
text (bench-email-newsletter-02: plain fix 0.753 vs surface-arm fix 0.609,
pipeline scorer). Does running fix N times and keeping the best gated output
cross below 0.20?

Method: 6 independent `unslop fix` runs per text (default settings, fresh
output file per run), executed on hetzner (`cd ~/deslop/unslop && uv run
unslop fix IN --out OUT`), driver /tmp/lens5/driver.sh, full log
/tmp/lens5/driver.log on hetzner. Outputs copied back to
~/workspace/deslop-program/lens5-runs/. Every output scored with the local
scorer (~/.local/bin/slop-detect) — the headline score. Preservation gate per
the brief: all input links and math spans present verbatim in the output
(multiset check, lens2-verify.py), and word count within 0.85–1.20 of the
input (wc -w). Outputs failing the gate are discarded, whatever their score.
The pipeline's own final-round score is listed for reference only; the two
scorers diverge substantially on some runs (course run 6: pipeline 0.168 vs
local 0.408).

Baselines: bench-course-lesson-05 — 222 words, no links, no math spans;
brief/pipeline baseline 0.613, local scorer baseline measured this run 0.591.
T1 (corpus/t1-c5-reading-list.md) — 204 words, 6 links, 4 math spans;
brief/pipeline baseline 0.983, local scorer baseline measured this run 0.960.
Lens 2's single fix results (pipeline scorer): course 0.204, T1 0.442.

## bench-course-lesson-05 — 6 runs

| run | local score | pipeline final | words | ratio | links/math | verdict |
|-----|-------------|----------------|-------|-------|------------|---------|
| 1 | 0.401 | 0.203 | 270 | 1.216 | n/a (none in input) | DISCARD — word count above 1.20 |
| 2 | 0.391 | 0.258 | 269 | 1.212 | n/a | DISCARD — word count above 1.20 |
| 3 | 0.503 | 0.401 | 246 | 1.108 | n/a | pass |
| 4 | 0.381 | 0.375 | 261 | 1.176 | n/a | pass |
| 5 | 0.270 | 0.251 | 264 | 1.189 | n/a | pass |
| 6 | 0.408 | 0.168 | 246 | 1.108 | n/a | pass |

Lowest passing score: **0.270 (run 5)**. Passing spread: 0.270–0.503.
No run crossed below 0.20 on the local scorer. (Run 6's pipeline score of
0.168 is below 0.20, but the same output scores 0.408 locally; per the brief
the local scorer decides.)

## T1 (t1-c5-reading-list.md) — 6 runs

| run | local score | pipeline final | words | ratio | links | math spans | verdict |
|-----|-------------|----------------|-------|-------|-------|------------|---------|
| 1 | 0.512 | 0.532 | 263 | 1.289 | 6/6, none lost/added | 4/4, none lost/added | DISCARD — word count above 1.20 |
| 2 | 0.343 | 0.515 | 252 | 1.235 | 6/6, none lost/added | 4/4, none lost/added | DISCARD — word count above 1.20 |
| 3 | 0.533 | 0.549 | 271 | 1.328 | 6/6, none lost/added | 4/4 present, 5 added | DISCARD — word count above 1.20 |
| 4 | 0.587 | 0.619 | 252 | 1.235 | 6/6, none lost/added | 4/4 present, 5 added | DISCARD — word count above 1.20 |
| 5 | 0.511 | 0.518 | 249 | 1.221 | 6/6, none lost/added | 4/4 present, 3 added | DISCARD — word count above 1.20 |
| 6 | 0.717 | 0.743 | 251 | 1.230 | 6/6, none lost/added | 4/4 present, 2 added | DISCARD — word count above 1.20 |

Lowest passing score: **none — all 6 T1 outputs fail the preservation gate**
on word count alone (every run expands the text by 22–33%). No input link or
math span was lost in any run; runs 3–6 additionally split some formulas into
extra math spans (added spans listed by lens2-verify.py), but the word-count
failure already discards them. Lowest T1 score regardless of gate: 0.343
(run 2, discarded). No run crossed below 0.20 on either scorer.

## Conclusions

- Best-of-6 fix does not cross 0.20 on the local scorer for either text.
  Course-lesson-05: best passing 0.270 (vs lens 2 single fix 0.204 on the
  pipeline scorer; the scorers are not interchangeable — the same run 6
  output reads 0.168 pipeline / 0.408 local).
- The variance is real (course passing outputs range 0.270–0.503; T1 outputs
  0.343–0.717), so best-of-N buys a better draw, not a threshold crossing.
- The systematic blocker is expansion: fix lengthens text by splitting and
  rephrasing sentences. On T1 every one of the 6 runs broke the 1.20
  word-count ceiling (1.221–1.328); on the course text 2 of 6 did
  (1.212, 1.216). Under the brief's gate, T1 best-of-N yield is 0 of 6.
- Link/math preservation by fix itself was perfect on T1 in all 6 runs
  (nothing lost); the added-span splits in runs 3–6 are a separate
  observation, not a loss.

Runs executed 26 Dec 2026, 01:02–04:35 hetzner time (07:02–10:35 Bangkok),
sequentially, under heavy programme-wide contention on the shared hetzner
fix route (individual runs took 8–46 minutes).
