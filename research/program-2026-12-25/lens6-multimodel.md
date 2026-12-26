# Lens 6b: multi-model human-style rewrites of the rewritten T1, then fix (26 Dec 2026)

Input: `lens5-work/t1-rewrite.md`, local baseline **0.935** (verified this run). Target: below 0.20.
Gates: numbered list stays a list with the same 6 items; all 6 links verbatim; all math spans of the input verbatim; concrete facts preserved (entry formula, five computation ways, properties, stepper, Python reconstruction check, square-root eigenvalues, rank condition).

Method: 4 fresh candidates. (a) Glimmer (pgx1 endpoint, muse-glimmer-1.5) with a colleague-style brief (uneven sentence lengths, plain words). (b) claude CLI on hetzner, same brief. (c) claude CLI on hetzner, terse wiki-editor brief (shortest sentences that keep every fact). (d) Glimmer, brief (c). All scored locally with `~/.local/bin/slop-detect`. Candidates in `lens6-work/cand-*.md`, gate script `lens6-work/gate.py`.

## Candidate scores

| Candidate | Model / brief | Local score | Gates |
|---|---|---|---|
| a | Glimmer, colleague | 0.947 | PASS (links 6/6, math spans identical to input, list 6) |
| b | Claude, colleague | 0.959 | PASS (links 6/6, math spans identical, list 6) |
| c | Claude, terse wiki editor | **0.870** | PASS (links 6/6, math spans identical, list 6) |
| d | Glimmer, terse wiki editor | 0.920 | FAIL, discarded: math span set differs from input (8 spans vs 7; an extra standalone $G$ was wrapped in math). All input spans are present verbatim, but the span set changed, so it fails the strict gate. |

Neither human-style brief helped: the colleague rewrites scored at or above the input (0.947, 0.959 vs 0.935). The terse Claude rewrite was the only candidate that moved at all (0.870), and it is the best gated candidate.

## Fix on the best candidate

`unslop fix` run once on candidate c (hetzner, detached; 2,536 s under heavy hetzner contention with the parallel programme runs). Pipeline trajectory: round 0 0.849, round 1 0.734, round 2 0.454, round 3 nothing applied (2 rewrites rejected by the tool's own gates, one for inventing a definition of "trivial combination"), final house-style round 0.446 pipeline.

**Final local score: 0.430.** Saved as `lens5-work/t1r-multimodel-best.md` (copy of `lens6-work/cand-c-fix.md`).

Gate check on the fix output: links 6/6 verbatim, list still 6 numbered items, every fact present (entry formula, five ways, properties, stepper, Python reconstruction check, eigenvalues' square roots as singular values, rank equals the number of vectors). Math caveat, stated plainly: every input math span is present verbatim, but the span set grew by two: fix wrapped $\mathbf u$ and $\mathbf v$ in math where candidate c had them inside a larger span's explanation. By the strict span-set gate applied to candidate d above, that is the same class of change; by the brief's literal gate (input spans preserved verbatim) it passes. No span was lost or altered.

## Verdict

Multi-model human-style rewriting is not a route on this text: 0.947 / 0.959 / 0.870 / 0.920 against a 0.935 input. Fix on the best candidate reached **0.430 local**, above the 0.20 target. It beats the same text's direct-fix trajectory start but lands in the same band as the original T1's fix saturation (0.442).
