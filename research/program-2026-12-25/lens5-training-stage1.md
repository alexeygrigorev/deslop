# Lens 5d: bounded training attempt, stage 1 - tiers, gates, gold pairs

Status: stage 1 complete except the working-tier fix batch, which is still
running detached on hetzner (blocker documented in section 3 with evidence).
No SFT was started. GPU-hours used by stage 1: **0 reserved GPU-hours**
(the fix chain runs on hetzner via the Claude API; its scorer calls go to
pgx2's already-running unslop-srv / base Qwen, shared and unmetered; no GPU
was reserved, stopped or trained on).

## 1. Bench tier split - done

`bench-tiers.md` holds the full split. Rule (deterministic): lens 2 already
ran pipeline chains on 14 of the 60 bench texts, so the locked tier is, per
genre, the two lowest-numbered texts lens 2 never touched; the working tier
is the remaining 40 (4 per genre).

- Locked test tier: 20 texts (2 per genre), never trained on, never used for
  tuning. Baselines 0.698-1.000.
- Working / dev tier: 40 texts, listed in `gold-stage1/working-tier.txt`.

## 2. Deterministic preservation gates - done, tested

Script: `preserve_gate.py` (in this folder). A pair is accepted only if
every gate passes, no exceptions:

1. links - every source link URL (Markdown targets and bare URLs) present in
   the target with at least the same multiplicity;
2. math - every math span ($...$, $$...$$, \(...\), \[...\]) verbatim;
3. code - every fenced block and inline code span verbatim;
4. coverage - at least 98% of the source's numbers and proper nouns
   (capitalized mid-sentence tokens; sentence-initial and heading words are
   excluded - the first calibration of this gate counted them as facts and
   was corrected during testing, see below);
5. length - word ratio target/source inside [0.90, 1.10];
6. structure - heading count and list-item count unchanged;
7. stylint - zero findings (ignore set bare-url, prose-question,
   question-opener, the draft set used in this programme);
8. score (when invoked with --max-score) - local slop-detect below the bar.

Bench header blocks (Genre/Topic/Prompt lines) are stripped from both sides
before all checks.

### Gate test on the known bad case - PASS (the gate fails the sample)

The r2 T1 samples were recovered from pgx2 (`/tmp/t1-r2-out.jsonl`, the
lens 3 run). The best-of-4 sample (pgx2 scorer 0.0597, local scorer 0.068)
was gated against T1 (`corpus/t1-c5-reading-list.md`):

- links: FAIL - all 6 link targets missing (Matrix_Multiplication,
  Matrix-Matrix_Multiplication, Singular_Value_Decomposition,
  Outer_Product, Gram_Matrices, Linear_Independence);
- math: FAIL - all 4 math spans missing;
- coverage: FAIL - 0.70 (list numbers, Sigma, U and more lost);
- stylint: FAIL - 3 findings;
- score: passes (0.068 < 0.18) - on its own it would have waved the sample
  through, which is exactly the r2 trap lens 3 described;
- OVERALL: FAIL, as required.

Positive control: T1 against itself passes every gate. Sample files kept in
`gold-stage1/r2-t1-best-sample.md` and `gold-stage1/r2-t1-sample0.md`.

## 3. Gold pairs from the working tier - batch running, yield so far 0 of 7

Method: single-pass `unslop fix` (hetzner, default settings, the settled
pipeline) on each of the 40 working-tier texts, then the full gate with
--max-score 0.18 via `gold-stage1/build_pairs.py`.

### Throughput blocker (evidence)

- First launch (5 parallel workers, 1800 s per-text timeout): 5 of 5 texts
  timed out (rc=124), zero outputs. At the same hours other programme
  workers had single fix runs at 28-45+ minutes without finishing (a reddit
  batch fix and the lens 5a T1 best-of-N runs were on the same hetzner
  Claude account and pgx2 scorer).
- Relaunched detached (setsid, survives ssh drops) at 2 parallel workers,
  7200 s timeout: `hetzner:~/deslop-stage1-w.sh`, inputs
  `hetzner:~/deslop-stage1-in/`, outputs `hetzner:~/deslop-stage1-out/`,
  progress `hetzner:~/deslop-stage1-progress.log`.
- Completions: 3 outputs by 03:15 hetzner time, 7 by 03:44. Rate under
  contention is roughly 2 texts per 25 minutes at P2, so the remaining 33
  texts need roughly 7-9 more hours of wall time. The batch is still
  running; to finish the measurement later, sync `deslop-stage1-out/` into
  `gold-stage1/outputs/` and re-run `gold-stage1/build_pairs.py` - it is
  idempotent and rewrites `gold-stage1/results.md` and
  `gold-stage1/gold-pairs.jsonl`.

### Results on the 7 completed texts (full table: `gold-stage1/results.md`)

| text | baseline | fix score | failed gates |
|---|---|---|---|
| bench-blog-howto-01 | 0.899 | 0.348 | length, stylint, score |
| bench-blog-howto-04 | 0.991 | 0.622 | length, stylint, score |
| bench-blog-howto-05 | 0.938 | 0.734 | length, stylint, score |
| bench-blog-howto-06 | 0.998 | 0.537 | length, stylint, score |
| bench-blog-opinion-01 | 1.000 | 0.689 | length, stylint, score |
| bench-blog-opinion-04 | 1.000 | 0.854 | length, stylint, score |
| bench-wiki-definition-03 | 0.857 | 0.358 | length, stylint, score |

**Gold SFT pairs built: 0. Yield: 0 of 7 completed (0%), against the
lens 3 expectation of 10-30%.** The failure pattern is uniform:

- score: single-pass fix lands at 0.348-0.854 on these genres - it never
  crosses the 0.18 target bar (consistent with lens 2's fix floor);
- length: fix expands every text by about 15% (ratios about 1.15), outside
  the 0.90-1.10 band on all 7;
- stylint: 2-6 findings per output (many-commas, paragraph-too-long,
  choppy-rhythm, abstract-subject);
- preservation itself is fine: links, math, code, coverage and structure
  pass on all 7. The outputs are kept in `gold-stage1/outputs/` - under
  lens 3 section 1.5 they are candidates for DPO relative pairs (chosen =
  best pipeline output), not for SFT gold.

## 4. Exact next step: bench-train corpus build

Per lens 3 section 1.5 and Phase 1, with stage-1 measurements applied:

1. Finish the running working-tier batch (about 7-9 hours of wall time on
   the shared hetzner route, 0 GPU-hours) to complete the 40-text yield
   measurement. Finisher: sync outputs, run `gold-stage1/build_pairs.py`.
2. Generate the bench-train corpus: 2,000-5,000 fresh AI texts on the bench
   genre/topic/prompt recipe, new topics only (never locked-tier topics).
   Generation is cheap - the fleet produced 1,143 texts in one evening on
   25 Dec; budget one evening of driver sessions.
3. Target production must not use single-pass hetzner fix at the 0.18 bar:
   measured yield is 0 of 7 and throughput is about 2 texts per 25 minutes
   under contention. Use the lens 3 local route instead - best-of-N
   sampling plus the gates on the PGX boxes (lens 3 estimate: 2-4
   GPU-hours per ~3,000 texts) - and add a length-repair step, since fix
   systematically expands by about 15% and the ratio gate rejects that.
4. Go/no-go checkpoint inside the step: gate the first 500 bench-train
   texts. If the gated yield is still near 0%, stop and fix the
   target-production method before scaling; do not spend the Phase 1
   envelope (6-12 GPU-hours) on a production route that produces no pairs.
   Total stage-2 spend stays inside the 20 GPU-hour hard stop; stage 1
   used 0.

No SFT until the dataset gates in lens 3 section 1.4 are met.
