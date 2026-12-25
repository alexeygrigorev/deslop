# Lens 1: detector science and false positives

Sources read in full: `docs/product/findings.md`, `STATUS.md`,
`research/rewrite-v3-eval.md`, `research/ai-slop-demand.md` (market
research, no detector science), `research/humanizer-fit.md` (licence and
pattern mapping, no detector science), `research/raw/` (HN/Reddit demand
data, no detector science), `scripts/gpu_score.py`, `scripts/common.py`,
`scripts/fixable.py`, `scripts/windows.py`,
`unslop/unslop/check.py`, plus `docs/product/detectors.md` as a
supplement. Line numbers are from the files as read on 25 Dec 2026.

## 1. What actually drives the score up

The detector is a black-box classifier; the repo contains no feature
list inside the model. What the repo does have is (a) the exact scoring
mechanics in code and (b) controlled experiments on what moves the
output. Both are below.

### Mechanics (code)

- Model: `VoightKampffLabs/voi-slop-detect-380M`, pinned revision
  `a109d591b8b62541f362d873765900380b2bd0ea` (`scripts/gpu_score.py:44-45`;
  `docs/product/detectors.md:5`). A 24-layer UltraBERT encoder; the
  chunk representation is a masked mean pool over token states, then a
  single linear head to one logit, sigmoided (`gpu_score.py:66-169`,
  pool and head at `:166-169`). One number per chunk, no per-token or
  per-feature attribution.
- Chunking: fenced code blocks are emptied first
  (`gpu_score.py:199`), the rest is tokenized and cut into 510-token
  chunks with a BOS token and no EOS, at most 40 chunks
  (`gpu_score.py:46-47`, `:203-211`).
- Document score = the maximum over chunks, not a mean
  (`gpu_score.py:225-232`; `scripts/common.py:52`: "Document score as
  stylint --slop computes it (max over 510-token chunks)";
  `docs/product/findings.md`: "The document score is the worst
  510-token chunk"). In long texts several chunks sit near 1.0, so one
  fix never moves the document score; the tooling therefore measures
  per window instead (findings.md, same bullet).
- Windowing for gains: `unslop check` cuts text into windows of whole
  paragraphs of at most 350 words, one detector chunk each
  (`scripts/windows.py:11`; `unslop/unslop/check.py:3-6`), and the
  reported score is the max over windows (`check.py:214`).
- Gain machinery: a unit (sentence, clause or phrase, never across a
  sentence boundary) is a highlight only if a sampled in-context
  rewrite of its whole sentence verifiably lowers the document score
  on a full rescore, keeps `fact_keep >= 0.8`, is not cosmetic, and
  passes fluency gates (no doubled words, no truncation, LM
  log-likelihood within tolerance, meaning judge)
  (`scripts/fixable.py:1-24`); the minimum reported gain is
  `MIN_GAIN = 0.03` (`fixable.py:27`). The prefilter deletes each
  sentence and rescores, and units are taken from the sentences whose
  deletion drops the score most (`fixable.py:10-11`).
- Saturation: at a window score of `SATURATED = 0.9` the gain machinery
  is expected to return nothing, because "a fully AI-written draft
  scores ~1.0 everywhere, so no single rewrite moves the window score
  and the gain-based flags come out empty" (`check.py:18-22`). The
  fallback is local scores: each sentence scored together with its two
  neighbours, flagged at `LOCAL_FLAG = 0.75` (`check.py:22-24`). On
  frontier drafts these 3-sentence scores range 0.25-1.0 where the
  single sentence alone stays near 0.5 (`check.py:20-21`).

### Measured drivers (experiments, findings.md)

- Comma density is the single strongest measured driver. "The detector
  reacts mostly to commas (2026-12-12). Stripping commas takes
  unslop-write-v3 finals from median 0.30 to 0.03 and Alexey's own
  pre-2023 passages from 0.058 to 0.003. More commas -> higher score:
  v4 drafts (5-7 commas per 100 words) scored worse than v3 (3.5-5.6)"
  (findings.md, detector section). The rewrite evaluation confirms it
  from the other side: the "credited gain" (a gain that still holds
  with commas stripped) has a median of 0.000-0.004 across three
  rewriting systems, i.e. nearly all apparent rewrite gains were comma
  effects (`research/rewrite-v3-eval.md`, "Result in short" and the
  deterministic-metrics tables).
- Flatness is rewarded. A rewrite that dropped a post's score from
  0.99 to 0.23 did so "by removing its argument and turning into an
  event listing"; Alexey: "too transactional and boring". "A low score
  is not good writing" (findings.md, first bullet).
- Brokenness is rewarded. "The detector also rewards broken text:
  grammar errors and doubled words lower the score" (findings.md).
  This invalidated the span fixer's headline result (pipeline posts
  0.607 -> 0.122), because its splicing corrupted 89 of 154 posts and
  the corrupted text scored as human (`STATUS.md`, "Correction
  (2026-12-11 16:20)").
- Cosmetic surface changes move it: "dropping a final period lowered
  a score" (findings.md). Such edits are now rejected as a fix class.
- Stylint rules are a different signal. Injecting one rule violation
  into human text changes the score by no more than a neutral sentence
  (+0.010); fixing rules in AI text helps only for dash parentheticals
  (0.052), meta framing (0.031) and label colons (0.014) (findings.md;
  `scripts/rule_sensitivity.py`, `STATUS.md` workstream 3). Fixing
  every stylint finding does not desloppify a text for this detector.

## 2. When a high score is a false positive

Documented rates and the properties that produce them:

- Human baseline (findings.md): 2,000 Simple English Wikipedia article
  leads from the pre-ChatGPT 2022 dump, ~300 words each: median 0.033,
  78% below 0.2, 10% above 0.33, 2% above 0.5. Single paragraphs:
  median 0.080, 71% below 0.2. "So about 1 in 4 human-written
  encyclopedic texts lands above 0.2"; the `unslop check` banner
  restates this as "22-29% of human Simple Wikipedia texts score above
  0.2" (`check.py:253-254`). Above 0.2 alone does not prove AI writing.
- Genre: the highest human scorers in that baseline are "template-like
  biography and media leads ('(born ...) is a former American ... best
  known for ...')" (findings.md). Formulaic, parallel, definitional
  prose is the documented false-positive genre.
- Length: the detector "is noisy on short text. Posts under ~150 words
  barely move with real edits (a 120-word post: 0.986 original, 0.946
  with flagged spans edited, 0.957 rewritten), and single fixes can
  swing 0.5+" (findings.md). A short text's score is both high-variance
  and hard to move.
- Edited-AI register: Alexey's own published Substack posts (edited AI
  drafts) score a median 0.67 (findings.md), and in the rewrite
  evaluation the humanizer's output, which a blind judge preferred on
  naturalness in 21-23 of 30 texts, scored *higher* than the originals
  on the dev set (median 0.864 against 0.769)
  (`research/rewrite-v3-eval.md`, deterministic metrics). A high score
  does not track judged humanness in either direction.
- Rule tells are mostly not tells: on human wiki prose the 461 catalog
  regexes fire 35.8 times per 1k words (AI drafts: 83/1k), and
  `tables`, `contraction`, `smart-quotes`, `en-dash`, `very`,
  `semicolon`, `rule-of-three-rhythm` and `banned-word` fire as often
  or more often on human prose, so they are house style, not evidence
  (findings.md; calibration in `data_local/simplewiki/tell_calibration.json`,
  with the caveat that the AI side is only 25 drafts, so ratios are
  rough). Strong AI-vs-human ratios: `prose-question` 53x, `em-dash`
  8x, `exclamation-marks` 6x, `casual-filler-added` 5x (findings.md).

## 3. T1 judged against those criteria

T1 is the MLWiki "Reading List: Linear Algebra" page body
(`corpus/t1-c5-reading-list.md`): 204 words per `STATE.md` (199 words
in the body as measured here), a two-sentence intro and six numbered
items, each a markdown link plus one or two definitional sentences
compressing the linked article's lead. Measured properties: 13
sentences of 7-21 words, 9 commas (4.5 per 100 words), 4 contractions,
4 LaTeX spans. Scores: 0.981 pipeline / 0.983 local (`STATE.md`).

Against the false-positive criteria:

- It is *not* a distributional false positive. At 0.98 it sits above
  ~98% of the human encyclopedic-lead baseline, of which only 2% score
  above 0.5 (findings.md). "Human texts in this genre usually score
  this" is false for T1; human leads have a median of 0.033.
- The comma explanation does not carry it either. At 4.5 commas per
  100 words T1 is inside the v3 band (3.5-5.6 per 100) that scored
  *better* than v4's 5-7 (findings.md). Its comma density is ordinary.
- What T1 does have is the rest of the documented risk profile in
  concentrated form: it is short (one window, one chunk, so the whole
  text is a single pooled representation and there is no lower-scoring
  chunk to dilute the max); it is formulaic by design (six items with
  identical syntax: link, present-tense definitional verb, second
  sentence starting "It also / It's / There"); its sentence lengths
  are uniform (7-21 words, no short or long outlier); and it is
  definitional register throughout, the register of the baseline's
  template-like high scorers.
- Its content gives the detector nothing to acquit and nothing to
  convict: `unslop check` found 2 detector flags and 1 house-style
  note and no AI-tell rule hits (`STATE.md`, attempt A2). Every
  sentence is a factual compression of a human-written wiki lead; the
  text contains no hype, no staging, no invented claims.
- Provenance is mixed, and it cuts both ways: the page was drafted by
  an AI agent from Marketer's spec and then passed through
  `unslop rewrite` v3, so "human-written text flagged by mistake"
  cannot be claimed. The detector is plausibly detecting something
  real: machine-uniform surface prose.

Verdict: T1 is a false positive about *content* and a true positive
about *surface*. The score correctly reports that the prose is
uniform, parallel, definitional machine-drafted text; it falsely
implies, if read as a slop verdict, that the text is AI-generated
filler. Its information is human-sourced and tell-free. The deciding
evidence is the combination, not any single item: baseline percentile
(above ~98% of human leads, so the score is not genre-normal), comma
density (normal, so the usual lever does not explain it), zero catalog
AI tells, and the saturation behaviour in §4, which means a score this
high on a text this short carries almost no information about *which*
sentences are the problem.

## 4. What movement is even possible for a 200-word definitional text

Per the detector's own mechanics and the repo's measurements:

- No chunk escape: at ~200 words T1 is a single window and a single
  510-token chunk, so the document score is one pooled forward pass
  over the whole text (`gpu_score.py:203-232`, `check.py:214`). Every
  sentence contributes; there is no worst-chunk isolation and no
  dilution.
- Saturation removes the gradient: at >= 0.9 the gain machinery is
  documented to find nothing, because no single rewrite moves the
  window score (`check.py:18-22`). The only per-sentence signal left
  is the 3-sentence local score (`check.py:20-24`).
- The measured envelope for honest, information-preserving edits on
  comparable short texts is a few hundredths: the 120-word post in
  findings.md moved 0.986 -> 0.946 (span edits) and -> 0.957 (rewrite);
  T1 itself moved 0.981 -> 0.945 pipeline and 0.983 -> 0.958 local
  under `unslop rewrite` v3 (`STATE.md`, A3). On 30 longer real texts,
  three rewriting systems (v2, v3, Claude + humanizer) moved detector
  medians by at most ~0.06 and brought **no text below 0.2**
  (`research/rewrite-v3-eval.md`).
- The documented routes that do reach low scores all change what the
  text is, not how its sentences read: deleting the argument and
  flattening into a transactional listing (0.99 -> 0.23, findings.md);
  stripping commas (median 0.30 -> 0.03 on already-edited finals,
  findings.md), which the pipeline treats as gaming (the credited-gain
  metric in the rewrite evaluation exists precisely to refuse it);
  breaking the text (grammar errors and doubled words score as human,
  findings.md); or speech transcripts (Alexey's voice notes at
  0.006-0.024, which are speech, not written prose, findings.md).
- Noise floor: on short text "single fixes can swing 0.5+"
  (findings.md), so a large one-off drop on a 200-word text is as
  likely to be variance as method, and would need re-measurement
  before it means anything.

Conclusion for the programme: for a 200-word definitional text that
must keep all its information and stay a definitional list, the
detector's own mechanics put < 0.2 out of reach of sentence-level
rewriting. The realistic target band from honest rewriting is roughly
0.90-0.96 (where T1 already sits after v3). Reaching below 0.2 would
require changing the genre (de-parallelising the list, breaking the
uniform sentence rhythm, cutting comma-bearing subordinate clauses by
restructuring rather than deleting them) and accepting that part of
the remaining drop will be the detector rewarding flatness, not
evidence that the text got better.
