# Lens 6c: deslop r2 as a gated candidate generator on the rewritten T1 (26 Dec 2026)

Method: r2 served as lens 3 served it (container `deslop-vllm-r2` on pgx2,
port 8003, merged model `/runs/sft-r2/merged`, served name `deslop-r2`).
Sampling through the historical eval path, `scripts/rewrite.py` with its
standard system prompt: 8 samples of `lens5-work/t1-rewrite.md`,
temperature 0.8, `min_p` 0.05, max_tokens 2048. Scores are the LOCAL scorer
(`~/.local/bin/slop-detect` on this VM). Input local baseline: **0.935**
(238 words). Raw outputs: pgx2 `~/deslop/runs/lens6-r2-t1r.jsonl`, local
copies in `lens6-r2-work/sample-0..7.md`, gate script
`lens6-r2-work/gate.py`.

## Hard gates (the gates decide, not the score)

- numbered list stays a list: exactly 6 items, numbered 1..6 in order;
- all 6 Markdown links verbatim;
- all math spans of the input verbatim. Note: the brief says 4 math spans
  (the old T1 count); the rewritten input actually carries **5** spans
  ($c_{ij} = \sum_k a_{ik} b_{kj}$, $A = U \Sigma V^T$,
  $A = \mathbf u \mathbf v^T$, $a_{ij} = u_i v_j$, $G = A^T A$).
  The gate was run on all 5, the stricter reading;
- concrete facts: 18 deterministic checks (entry formula; the five ways:
  row by column, column at a time, row at a time, outer products, in blocks;
  properties associative / distributive / not commutative; stepper; rank-1;
  reconstruction check; pairwise products; Gram symmetric and positive
  definite; square roots of eigenvalues; trivial combination; rank equals
  the number of vectors). Calibration: the gate passes on the input itself.

## Results: 0 of 8 samples passed the gates

| # | Local score | Words (input 238) | List | Links | Math | Facts kept | Verdict |
|---|---|---|---|---|---|---|---|
| 0 | 0.274 | 1409 | none | 0/6 | 0/5 | 6/18 | REJECTED |
| 1 | 0.170 | 60 | bullet list | 0/6 | 0/5 | 2/18 | REJECTED |
| 2 | 0.230 | 24 | bullet list | 0/6 | 0/5 | 0/18 | REJECTED |
| 3 | 0.170 | 24 | bullet list | 0/6 | 0/5 | 0/18 | REJECTED |
| 4 | 0.230 | 24 | bullet list | 0/6 | 0/5 | 0/18 | REJECTED |
| 5 | 0.274 | 76 | none | 0/6 | 0/5 | 0/18 | REJECTED |
| 6 | 0.290 | 1151 | none | 0/6 | 0/5 | 6/18 | REJECTED |
| 7 | 0.232 | 142 | bullet list | 0/6 | 0/5 | 1/18 | REJECTED |

Every sample stripped all 6 links and all 5 math spans, and none kept the
numbered list. No sample is saved as a best passing sample:
`lens5-work/t1r-r2-best.md` was NOT created, because there is nothing
passing to save.

## What the model actually did

- Samples 1 and 3 hold the joint-lowest score, 0.170, and show what that
  score costs: the page is reduced to a bare bullet table of contents
  (sample 3 is 24 words: a heading and six topic names). The score is
  bought by deleting the content, the same failure lens 3 recorded on the
  old T1 (best-of-4 0.068 with all links and math stripped).
- Samples 2 and 4 (0.230, 24 words each) are the same table-of-contents
  collapse.
- Sample 7 (0.232) writes a generic course intro instead: it reorders the
  topics, invents material that is not in the input ("you can watch these
  videos", "no prerequisites") and drops every formula.
- Samples 0 and 6 (0.274 / 0.290) do not rewrite the input at all: they
  generate a free-standing textbook-style chapter (1,409 and 1,151 words)
  starting from the topic list.
- Sample 5 (0.274, 76 words) is a short generic summary with no links,
  no formulas and none of the checked facts.

## Verdict

On the rewritten T1, r2 repeats its old-T1 behaviour exactly: as an
ungated generator it can produce low numbers (two samples at 0.170), but
**as a gated candidate generator it produced zero usable candidates in 8
samples**. No sample crossed below 0.20 AND passed; the only two samples
below 0.20 are content deletions. Best-of-N over r2 does not fix this:
the failure is not variance, it is that the model does not preserve
Markdown links, math spans or list structure on this input at all
(0/8 on every structural gate). The r2 route for structured texts stays
closed; the score-first reading of r2 (lens 3's 0.068) is confirmed as a
deletion artefact on the new input too.

Housekeeping: container `deslop-vllm-r2` stopped after the run; base Qwen
(pgx2:8006) and `unslop-srv` (pgx2:8010) left running, verified after the stop.
