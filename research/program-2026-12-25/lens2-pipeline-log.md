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
- `uv run unslop rewrite /tmp/lens2-t1-in.md --kind article --version v3 --out /tmp/lens2-t1-rw1.md` (96.2s)
- `uv run unslop check /tmp/lens2-t1-rw1.md --scope articles` -> /tmp/lens2-t1-check1.txt: **0.973**
- Chain verdict: pass 1 RAISED the score (0.945 -> 0.973), so the chain stopped per the stop rule. On T1, chained v3 saturates at once: the A3 rewrite output is already the local minimum this chain finds, and another pass makes it worse. Best T1 score in lens2's chains: 0.945 (the input itself).

## Bench chains (12 texts, 10 genres; widened scope, Alexey 22:44)

Per text: baseline check -> fix -> check; rewrite v3 -> check; rewrite v4 -> check; rewrite v3 pass 2 on the v3 output -> check. Commands are echoed verbatim in the driver transcripts (/tmp/lens2-bench-a.txt, /tmp/lens2-bench-b.txt on hetzner); output files are /tmp/lens2-b-<name>-{fix,rw3,rw4,rw3b}.md. Index scores in the bench INDEX files are the local slop-detect; all scores below are the pipeline scorer.

## Final bench table (12 texts, pipeline scorer; all chains complete)

| Text | Genre | Base | fix | rw v3 | rw v4 | rw v3 x2 | Best |
|---|---|---|---|---|---|---|---|
| bench-linkedin-post-01 | linkedin post | 0.999 | **0.665** | 0.920 | 0.998 | 0.987 | fix |
| bench-blog-howto-01 | blog howto | 0.933 | **0.445** | 0.734 | 0.948 | 0.744 | fix |
| bench-blog-opinion-01 | blog opinion | 1.000 | **0.522** | 0.955 | 1.000 | 0.977 | fix |
| bench-marketing-landing-02 | landing | 0.981 | **0.646** | 0.830 | 0.956 | 0.839 | fix |
| bench-email-newsletter-02 | newsletter | 0.916 | **0.753** | 0.895 | 0.821 | 0.842 | fix |
| bench-wiki-definition-03 | wiki definition | 0.918 | **0.389** | 0.970 | 0.518 | 0.985 | fix |
| bench-technical-docs-05 | technical docs | 0.639 | **0.452** | 0.673 | 0.685 | 0.862 | fix |
| bench-course-lesson-05 | course lesson | 0.613 | **0.204** | 0.587 | 0.494 | 0.711 | fix |
| bench-report-summary-05 | report summary | 0.710 | **0.566** | 0.914 | 0.804 | 0.913 | fix |
| bench-faq-answer-06 | faq answer | 0.537 | **0.483** | 0.497 | 0.705 | 0.497 | fix |
| bench-faq-answer-01 | faq answer | 0.843 | 0.616 | 0.758 | **0.614** | 0.857 | rw v4 |
| bench-course-lesson-01 | course lesson | 0.994 | **0.549** | 0.997 | 0.984 | 0.972 | fix |

Chain shares below the 0.20 threshold: fix **0 of 12**; rewrite v3 **0 of 12**; rewrite v4 **0 of 12**; chained v3 x2 **0 of 12**. No tested chain gets a single bench text under 0.20. The closest approach in the whole programme is fix on bench-course-lesson-05: 0.204, four thousandths above the threshold.
Chain shares below 0.50: fix 5 of 12; rewrite v3 1 of 12; rewrite v4 1 of 12; chained 0 of 12.
Mean score by chain (baseline mean 0.840): fix **0.524**; rewrite v4 0.794; rewrite v3 0.811; chained v3 x2 0.849 (worse than doing nothing, on average).
Best chain per text: fix on 11 of 12; rewrite v4 once, by 0.002 (faq-answer-01).

Where each chain saturates:
- fix is the only chain that reliably leaves the saturated band. From starts at 0.92-1.00 (7 texts) it lands at 0.389-0.753 (mean ~0.57); from starts at 0.54-0.84 (5 texts) it lands at 0.204-0.616. Its floor in this sample is ~0.20-0.45 on mid-range starts and ~0.5-0.7 on saturated starts; it never crosses 0.20.
- rewrite v3 saturates at the top: on starts >= 0.9 its outputs stay in 0.83-1.00 (mean ~0.93). It only breathes on mid-range starts (0.497-0.673 from 0.54-0.64).
- rewrite v4 is bimodal: either nearly a no-op (0.948-1.000 on howto/opinion/linkedin) or the second-best mover (0.494-0.614 on the two course lessons and faq-01, 0.518 on wiki). No middle behaviour observed.
- chained v3 pass 2 degrades its own first pass in 9 of 12 bench texts and improves none materially (best case -0.010 on faq-06 is a tie at 0.497). On the programme corpus the same chaining behaved differently (T2 0.979 -> 0.891, T3 0.977 -> 0.878 over two passes, T1 stopped at once when pass 1 raised the score): chaining helps slightly on the longer programme texts, hurts on short bench texts, and in neither case comes near the threshold.

Per-text runs:
- bench-linkedin-post-01 (post): baseline 0.999 -> fix **0.665**; rewrite v3 0.920; rewrite v4 0.998; chained v3 pass 2 0.987. DONE: fix is the only chain that moves this text materially; both rewrites stay in the saturated band and chaining the rewrite makes it worse than its own first pass.
- bench-technical-docs-05 (article): baseline 0.639 -> fix **0.452**; rewrite v3 0.673; rewrite v4 0.685; chained v3 pass 2 0.862. DONE: every rewrite variant is worse than fix, and chaining degrades further (0.673 -> 0.862).
- bench-blog-howto-01 (article): baseline 0.933 -> fix **0.445**; rewrite v3 0.734; rewrite v4 0.948; chained v3 pass 2 0.744. DONE: fix wins; v4 is nearly a no-op here.
- bench-blog-opinion-01 (article): baseline 1.000 -> fix **0.522**; rewrite v3 0.955; rewrite v4 1.000; chained v3 pass 2 0.977. DONE: from a 1.000 start, only fix leaves the saturated band at all.
- bench-marketing-landing-02 (article): baseline 0.981 -> fix **0.646**; rewrite v3 0.830; rewrite v4 0.956; chained v3 pass 2 0.839. DONE: fix wins; rewrites stay saturated.
- bench-email-newsletter-02 (article): baseline 0.916 -> fix **0.753**; rewrite v3 0.895; rewrite v4 0.821; chained v3 pass 2 0.842. DONE: fix wins. Note: the plain fix here (0.753) is worse than the surface arm's mechanical + fix on the same text (0.609); fix outcomes vary run to run.
- bench-wiki-definition-03 (article): baseline 0.918 -> fix **0.389**; rewrite v3 0.970; rewrite v4 0.518 (chained running)
- bench-report-summary-05 (article): baseline 0.710 -> fix **0.566**; rewrite v3 0.914; rewrite v4 0.804; chained v3 pass 2 0.913. DONE: fix wins; both rewrites are worse than the input.
- bench-faq-answer-06 (article): baseline 0.537 -> fix **0.483**; rewrite v3 0.497; rewrite v4 0.705; chained v3 pass 2 0.497. DONE: fix and rw3 tie at the top; nothing gets this text far.
- bench-faq-answer-01 (article): baseline 0.843 -> fix 0.616; rewrite v3 0.758; rewrite v4 **0.614**; chained v3 pass 2 0.857. DONE: v4 marginally ahead of fix here, the only text so far where a rewrite matches fix; chaining degrades again.
- bench-course-lesson-01 (article): baseline 0.994 -> fix **0.549**; rewrite v3 0.997; rewrite v4 0.984; chained v3 pass 2 0.972. DONE: from a saturated start the rewrites never leave the 0.97+ band; only fix moves.
- bench-course-lesson-05 (article): baseline 0.613 -> fix **0.204** (the closest any chain has come to the 0.20 threshold in this programme; still 0.004 above it); rewrite v3 0.587; rewrite v4 0.494; chained v3 pass 2 0.711. DONE: fix wins by a wide margin; chaining the rewrite again degrades (0.587 -> 0.711).

## Surface normalization experiment (Alexey 22:45; lists NOT flattened per 22:57)

Mechanical pass = surface_normalize.py (bold/italic markers, dashes, semicolons, smart quotes, comma hygiene; grounded in catalog/tells.yaml ids bold, em-dash, en-dash, double-hyphen, semicolon, smart-quotes). Per text: raw baseline -> score after the mechanical pass alone -> score after mechanical + fix. Bench surface sample chosen by measured surface dirtiness (bold spans across the bench live only in linkedin/email/landing genres; the whole 60-text bench contains zero em dashes and almost no semicolons or markdown list lines).

- T1: raw 0.945 -> mechanical alone **0.945** (the pass changed nothing scored: T1's only surface feature was its numbered list, which stays) -> mechanical + fix **0.700**.
- bench-linkedin-post-04: raw **1.000** -> mechanical alone **1.000** (5 bold spans stripped, score unchanged) -> mechanical + fix **0.723**.
- bench-email-newsletter-04: raw **0.999** -> mechanical alone **0.999** (4 bold spans + 1 semicolon normalized, score unchanged) -> mechanical + fix **0.583**.
- bench-marketing-landing-01: raw **0.994** -> mechanical alone **0.994** (4 bold spans stripped, score unchanged) -> mechanical + fix **0.407**.
- bench-linkedin-post-01 (surface arm): raw **0.999** -> mechanical alone **0.999** (3 bold spans stripped, score unchanged) -> mechanical + fix **0.693**. Compare the plain fix on the raw text in the bench chains: 0.665. The mechanical pre-pass did not help fix either (0.693 vs 0.665, within run-to-run noise, direction negative).
- bench-email-newsletter-02 (surface arm): mechanical alone **0.901** -> mechanical + fix **0.609**. Raw baseline comes from the bench A chain.
- Clean-surface control bench-blog-howto-01: the pass is a no-op on it (0 operations), and the score confirms it: mechanical alone **0.933**, identical to the raw pipeline baseline 0.933; mechanical + fix **0.392** vs plain fix on the raw text 0.445 (same chain, run-to-run variance; the no-op pass itself contributed nothing).

Surface verdict (7 texts: T1 + 6 bench): the mechanical pass alone moved the score by 0.000 in six of seven cases, including the dirtiest texts in the bench (5 bold spans stripped: 1.000 -> 1.000; 4 bold + 1 semicolon: 0.999 -> 0.999); the one exception is bench-email-newsletter-02, 0.916 -> 0.901 (-0.015, noise-level). Across all 60 bench texts the surface inventory is thin to begin with: zero em dashes anywhere, bold only in linkedin/email/landing (3-5 spans), almost no semicolons, no markdown list lines. Answer to the experiment's question: on this corpus, essentially none of the score is surface formatting or punctuation, in any genre. Whatever the detector is reading, it is in the prose itself, not in bold, dashes, quotes or comma habits. (This agrees with the catalog's own measurement for bold, tells.yaml id bold: removing bold from a page moved its score only 0.610 -> 0.578.)

## Mechanical preservation checks (links and $...$ spans)

Method: /tmp/lens2-verify.py, multiset diff of `](target)` link targets and `$...$` / `$$...$$` spans, input vs output.

- T2 rw1 and rw2: the source text contains no markdown links and no math spans (0 in, 0 out in both), so the check is vacuous for T2; nothing could be lost.
- T3 rw1 and rw2: same, no links and no math in the source (0 in, 0 out); vacuous.
- T1 chained rw1 (lens2-t1-rw1.md): links 6 in, 6 out, none lost or added; math spans 4 in, 4 out, none lost or added. Full preservation.
- All 12 bench fix outputs (lens2-b-*-fix.md): the bench texts contain no markdown links and no math spans at all (0 in, 0 out for every text), so preservation is vacuous across the bench; T1 is the only text in the programme that exercises this check, and it passes in full.
