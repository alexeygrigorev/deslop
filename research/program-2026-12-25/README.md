# Deslop programme, 25–26 Dec 2026 — the one place

Everything the programme produced, in one folder. Owner: Mira
(content manager), instruction from Alexey Grigorev. This README is
the single index: someone opening this folder cold finds everything
from here, including exact pointers to the big artefacts that cannot
live in git.

## What the programme set out to do

Build one capability, written down as one skill: take a text whose
slop score is near 1.0 and bring it below 0.20 without losing its
meaning, facts, links, math or list structure. The skill is
`deslop-pipeline` in the bots-management repo
(`.agents/skills/deslop-pipeline/`), with the wording reference in
the slop bank (`.agents/skills/slop-bank/references/slop-examples.md`)
and mechanical checks in stylint (three banned-phrase rules added
26 Dec 2026: structure announcements and "example checks",
stylint repo commit `7034fc3`).

Scorers: "local scorer" = `slop-detect`
(VoightKampffLabs/voi-slop-detect-380M, whole-document max over
chunks); "pipeline scorer" = the GPU scorer behind `unslop-srv` on
pgx2. The two diverge on individual texts; the local scorer decides
unless a report says otherwise.

## The method that works (measured)

Order: baseline score → `unslop fix` → sentence surgery on the
flagged sentences only → slop-bank pass on the exact output →
rescore, with preservation gates (links, math, code, list structure,
coverage, length, stylint) checked at every kept step
(`preserve_gate.py`, `lens2-verify.py`).

Measured results, local scorer:

| Text | Baseline | fix | + surgery | + slop-bank pass |
|---|---|---|---|---|
| bench-course-lesson-05 (bench/) | 0.591 | 0.270 (best of 6, gated) | 0.134 | **0.106** |
| T1 rewritten (lens5-work/t1-rewrite.md) | 0.935 | 0.610 | 0.232 | — |
| T1 rewritten, multimodel entry | 0.935 | 0.430 (terse candidate + fix) | 0.257 | — |
| T1 original (corpus/) | 0.960–0.983 | 0.430–0.442 | 0.381 (surgery alone) | — |
| bench-blog-opinion-01 (bench/) | 1.000 | 0.486 (best candidate + fix) | — | — |
| bench-linkedin-post-01 (bench/) | 0.999 | 0.633 (best candidate + fix) | — | — |

The course lesson is the programme's first honest gated result
below 0.20 on a bench text (lens 7). The chain works because each
method alone stalls: fix breaks the saturated surface, surgery then
compounds on flagged sentences, the bank pass removes what the
detector cannot see. Full per-round detail: `lens7-surgery-course.md`,
`lens6-surgery-on-fix.md`, `lens5-surgery.md`.

What does not work, measured: `unslop rewrite` v3/v4 and chaining
(a pass can raise the score; lens 2), best-of-N fix alone (better
draw, no crossing; fix systematically expands text 15–33%, which is
also the main gate failure — lens 5a), surface normalization as a
score lever (median shift 0.000; lens 2), formatting changes (small
lever at best; lens 4), the old r2 model on structured text (0 of 8
samples passed the gates; it strips links and math — lens 6c).

## Standing rule 16 (Alexey, 26 Dec 2026)

Garbage outranks the score. Slop-bank phrases and structure
announcements are removed even when the detector likes them and
even when removing them raises the score; garbage is never added
or kept for the sake of the number. We only rewrite: no text is
added to a piece being deslopped, in particular no padding to
dilute the score. Recorded in bots-management
`alexey-standing-corrections` (full text in
`references/writing-approaches.md`) and in the deslop-pipeline
skill core. Measured proof the rule is needed: the gated 0.232
version of the rewritten T1 contained "Six pages follow, in
reading order"; removing the garbage raised the local score to
0.308 — and the garbage still goes.

## Our own detector (26 Dec 2026)

The incumbent detector fails the monotonicity property Alexey
named: adding slop can lower its score, removing slop can raise
it. Two sessions built our own detectors on the full generated
corpus in this folder (1,034 texts), with the human side
stylint-cleaned before training (Alexey's rule, so the model learns
slop, not surface artifacts like em dashes):

- Frozen acceptance test: 66-pair monotonicity suite, frozen before
  training. Incumbent detector: **28/66**, and 0/4 on the measured
  real failure cases. Suite: bots-management
  `tools/own-slop-detector-test/monotonicity_suite.jsonl`
  (commit `2935216d`). Never train on the suite.
- Test-first model (fine-tuned UltraBERT, pairwise ranking):
  **66/66** on the suite, named T1 pair correct. Report:
  bots-management `context/research/own-slop-detector-own-detector-test.md`.
- Data-first model (monotone classifier): 1/1 strict pass on the
  named pair, 994/1,034 generated texts classified correctly
  out-of-fold; honest caveat: a length bias remains (neutral
  insertions also raise the score, less than garbage does).
  Report: bots-management
  `context/research/own-slop-detector-own-detector-data.md`.

## Folder map

- `STATE.md` — the attempts log (A1–A167) and current state; the
  programme's single source of truth.
- `lens1-detector.md` — detector science: the score is a max over
  chunks, comma density is its strongest measured driver, human
  baseline (Simple Wikipedia leads median 0.033).
- `lens2-pipeline-log.md` — pipeline iteration: every chain tried
  on the 12 bench texts; fix wins 11 of 12; rewrite closed.
- `lens3-training.md` — prior models inventory and the costed
  training plan (gates, 20 GPU-hour envelope as originally set;
  Alexey lifted the GPU cap on 26 Dec).
- `lens4-craft.md` — formatting hypothesis: small lever, leaning
  refuted as the main cause.
- `lens5-surgery.md` — sentence surgery method and results.
- `lens5-multimodel.md` — multi-model candidates + fix (lens 5b).
- `lens5-bestofn.md` — best-of-N fix: 12 runs, no crossing, the
  expansion blocker (lens 5a).
- `lens5-training-stage1.md` — training stage 1: bench tiers,
  `preserve_gate.py` verified against the r2 trap sample, gold
  pairs 0 of 7 completed at the <0.18 bar.
- `lens6-surgery.md` — surgery on the rewritten T1: 0.935 → 0.730.
- `lens6-multimodel.md` — multimodel on the rewritten T1: best
  chain entry 0.430.
- `lens6-surgery-on-multimodel.md` — 0.430 → 0.257.
- `lens6-surgery-on-fix.md` — fix → surgery on the rewritten T1:
  0.610 → 0.232.
- `lens6-r2.md` — r2 gated test: 0 of 8 samples pass; route closed
  for structured texts.
- `lens7-surgery-course.md` — the sub-0.20 crossing on the course
  lesson (0.591 → 0.106).
- `lens10-data-inventory.md` — the map of every dataset and prior
  artefact we own, with reuse verdicts. Read before generating
  anything.
- `GEN1000-SPEC.md` — the 1,000-text multi-model generation spec.
- `bench/` — the first 60 generated bench texts with indexes and
  scores (`INDEX-A.md`, `INDEX-B.md`).
- `bench-tiers.md` — the split: locked test tier 20 / working
  tier 40. The locked tier is reserved for final go/no-go only.
- `bench1000/` — Mira's own 143 generated texts (`gen-mira-*.md`,
  all scored in `INDEX-mira.md`: median 0.962, 0 below 0.20) plus
  `fleet/`: the 891 fleet texts pulled from hetzner with their
  per-model indexes (`INDEX-glimmer.md`, `INDEX-haiku.md`,
  `INDEX-hydrogen.md`, `INDEX-luna.md`, `INDEX-qwen.md`,
  `INDEX-sonnet.md`). Together: the full 1,034-text corpus.
- `corpus/` — the original three test texts (T1 MLWiki reading
  list, T2 benchmark post draft, T3 workshop article).
- `variants/` — the T1 formatting variants with scores (lens 4).
- `gold-stage1/` — stage-1 gold-pair build: `results.md` (per-text
  verdicts), `gold-pairs.jsonl` (empty: yield 0 of 40),
  `build_pairs.py`, inputs/outputs, and `t1-r2-out.jsonl` (the r2
  samples incl. the 0.068 trap — the gate test case).
- `gold-stage2/` — stage-2 source assembly: `build_sources.py`,
  `select_and_gate.py`, `repair_sample.py`, and `sources/`
  (`sources.jsonl`, 3,083 rows: fleet 891 + Mira 143 + working
  tier 40 + draft pool 2,009; `draft_pool.jsonl`; `fleet/` mirror).
  This is the current rewriter-training input; nobody assembles a
  second source set.
- `preserve_gate.py`, `lens2-verify.py`, `surface_normalize.py` —
  the programme scripts: preservation gates, link/math
  verification, the mechanical surface pass.
- `briefs/` — the written brief for every lens (lens 1–11).
- `lens5/`, `lens5-runs/`, `lens5-work/`, `lens6-work/`,
  `lens6-r2-work/`, `lens6d-work/`, `lens6e-work/` — working files
  behind the lens reports (candidates, per-round versions, best
  gated outputs such as `lens5-work/course270-surgery-best.md`).
- `bench60/`, `corpus3/` — the 25 Dec snapshot layout (same bench
  and corpus under the first day's names), kept as the record of
  the first commit (`104d665`).

Pending when this snapshot was taken: the lens 8 report (full chain
on a fresh 1.000 text, bench-blog-opinion-04) and the lens 9 report
(rewriter training stage 2) had not landed yet. They live in
`~/workspace/deslop-program/` first and fold into this folder when
they land.

## External pointers (too big for git — do not copy, go there)

Datasets and models from the old deslop project (full detail:
`lens10-data-inventory.md`):

| What | Where | Size / count |
|---|---|---|
| Scored human targets, all <0.20 | pgx1 `~/deslop/data/human/targets.jsonl` | 35,640 texts |
| Scored human pool | pgx1 `~/deslop/data/human/scored.jsonl` | 43,272 texts |
| Human targets mirror | pgx2 `~/deslop/data/human_targets_all.jsonl` | 35,640 rows (same pool — use one copy) |
| SFT datasets r1/r2/r3/r4/r6 | pgx2 `~/deslop/data/sft_r1.jsonl`, `sft_r2.jsonl`, `sft_r3.jsonl`, `sft_r4.jsonl`, `sft_r6.jsonl` | 5,848 / 9,849 / 3,713 / 7,779 / 6,138 rows |
| Simple Wikipedia pairs, scored | pgx2 `~/deslop/data/pairs/sft_wiki_all_scored.jsonl` | 16,677 pairs |
| Simple Wikipedia leads | pgx2 `~/deslop/data/simplewiki/leads.jsonl` | 2,000 leads |
| Voice pairs | pgx2 `~/deslop/data/pairs/sft_voice.jsonl` + `sft_voice_s2.jsonl`; pgx1 `~/deslop/data/sft_voice/` | ~1,170 pairs total |
| Real AI draft pool | pgx1 + pgx2 `~/deslop/data/draft_pool.jsonl` | 2,009 drafts (1,641 PodWiki + 368 TWA) |
| Span labels for the draft pool | pgx1 `~/deslop/data/hl/draft_pool_spans.jsonl` | 2,009 drafts, 62.9 MB |
| Trained rewriter models (r1, r2, r3, r4, DPO r1) | pgx2 `~/deslop/runs/` | ~19–23 GB each, merged |
| Base model | pgx2 `~/deslop/models/Qwen3.5-9B` | 19 GB |
| Whole old-project tree | pgx2 `~/deslop` | 106 GB (runs 87 GB, models 19 GB, data 785 MB); pgx1 `~/deslop` 954 MB |

Detector artefacts:

| What | Where | Size |
|---|---|---|
| Data-first detector build v1 | hetzner `~/slop-data-v1/` | 59 MB |
| Data-first detector build v2 (stylint-cleaned human side, `oof.json`) | hetzner `~/slop-data-v2/` | 76 MB |
| Data-first code + scorer | bots-management `tools/slop-data/` | in git there |
| Test-first model (ONNX fp32) | hetzner `~/.local/share/own-slop-detector-test/model/` | 1.44 GB |
| Test-first model backup + PyTorch safetensors | pgx1 `/mnt/pgx-models/own-slop-detector-test/out/` | — |
| Test-first code + frozen suite | bots-management `tools/own-slop-detector-test/` | in git there |

Other records: threshold proposals from the model thinking
sessions in bots-management `context/research/deslop-threshold-astra.md`,
`deslop-threshold-carbon.md`, `deslop-threshold-neon.md`
(decision input only; the measured lenses supersede them where
they overlap). Pre-LLM Alexey texts: `prellm_candidates.jsonl` in
the deslop repo root (132 candidates, the cleanest human negatives
we have). Alexey's own 9 gold span marks: `data_gold/alexey_marks.jsonl`
in the deslop repo (test set only).

## Closed routes (do not reopen)

- Chained `unslop rewrite` (v3/v4): can raise the score; ceiling
  ≈0.88 after two passes (lens 2).
- Cloud-fix gold-pair production: 0 of 40 pairs passed the gates
  (`gold-stage1/results.md`).
- The r2 model as a rewriter for structured text, and training it
  further: strips links/math, fact retention 0.31 (lens 3, 6c).
- The r6 wiki mix as-is: targets median 76 words vs drafts 174;
  teaches shortening (lens 10 #7).
- DPO relative-margin pairs as "good" examples: chosen side mean
  0.505, not below threshold (lens 10 #17).
- Cadence-9B distillation: CC BY-NC licence bars product use.
- Detector gaming of any kind: comma stripping, padding, breaking
  the text (lens 1; standing rule 16).
