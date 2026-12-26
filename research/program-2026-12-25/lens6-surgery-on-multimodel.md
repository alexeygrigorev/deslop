# Lens 6e: sentence surgery on the multimodel+fix output of the rewritten T1 (26 Dec 2026)

Method: the lens 5c/6a loop - run `unslop check` (hetzner,
`--scope articles`), edit ONLY the detector-flagged sentences by hand,
rescore locally with `~/.local/bin/slop-detect`, keep the best version
each round, up to 8 rounds. Working files: `lens6e-work/mm-r0..r8.md`.
Best gated version saved as `lens5-work/t1r-mm-surgery-best.md`
(= mm-r8).

Input: `lens5-work/t1r-multimodel-best.md` (terse Claude rewrite of
t1-rewrite + one unslop fix pass), local baseline 0.430, pipeline check
0.446. Target: below 0.20.

Gate on every round, verified with `lens2-verify.py` against
`lens5-work/t1-rewrite.md`: links 6/6, lost [] added []; math spans
in=7 out=9, lost [] (the +2 added spans, `$\mathbf u$` and
`$\mathbf v$`, were wrapped by the earlier fix pass and are recorded
in lens6-multimodel.md; no span from the rewrite was lost in any
round); the numbered list stays a numbered list with the same 6
items; facts checked by reading each kept version (entry formula,
five ways, properties list, stepper, Python reconstruction check,
square-root eigenvalues line, rank condition).

## Headline

**0.430 -> 0.257 local after 8 rounds. Target below 0.20 NOT
reached.** Pipeline at the checks: 0.446 -> 0.372 -> 0.334 -> 0.310 ->
0.314 (round-8 check, on r7). The chain multimodel rewrite + fix +
surgery (0.935 -> 0.430 -> 0.257) is now the best honest result on the
rewritten T1: it beats fix alone on the rewrite (still running at
0.638 after round 1 when last measured), surgery alone on the
rewrite (0.730, lens 6a), and the old-T1 surgery best (0.381, on the
old text). Gains per round shrank steadily (0.071, 0.029, 0.023,
then two discarded rounds, 0.017, 0.033); the flag count did not
collapse - the round-8 check flags 5 sentences, more than the 2 at
round 0 - the score is a window max, not a sum of sentence scores.

## Round by round

Round 0 check (pipeline 0.446, local 0.430). 2 detector flags, 0
tells:
1. [+0.079] item 2: "We can do it row by column, a column at a time,
   a row at a time, as a sum of outer products or in blocks."
2. [+0.048] item 6: "...if the only combination of the vectors that
   gives zero is the trivial one, they're independent."

### Round 1 -> local 0.359 (KEPT)

- Item 2 -> the enumeration fragmented (the move that paid off in
  lens 6a round 6): "Row by column. A column at a time. A row at a
  time. As a sum of outer products. In blocks."
- Item 6 -> "the only combination of the vectors that comes to zero
  is the trivial one, so they're independent."
Round 1 check (pipeline 0.372): 3 flags - item 6 rank sentence
(+0.040), item 5 Gram sentence (+0.039), item 2 first sentence
(+0.035).

### Round 2 -> local 0.330 (KEPT)

- Item 6 -> "In matrix form: the rank equals the number of vectors,
  and this happens exactly when the columns are independent."
- Item 5 -> "Symmetric, and positive definite. Take square roots of
  its eigenvalues and you get the singular values of $A$."
- Item 2 -> "...and we compute the whole product five ways." (the
  fragments stay)
Round 2 check (pipeline 0.334): 1 flag - item 6 rank sentence again
(+0.046, on "the columns").

### Round 3 -> local 0.307 (KEPT)

- Item 6 -> "In matrix form: the rank equals the number of vectors
  exactly when they are independent."
Round 3 check (pipeline 0.310): 2 flags - item 3 SVD sentence
(+0.069), item 2 first sentence (+0.032); plus a house-style
contraction note on item 6 (left unchanged; the sentence already
carries the contraction the note asks for).

### Round 4 -> local 0.376 (RAISED, discarded)

- Item 3 -> "$A = U \Sigma V^T$ splits a matrix into factors, and
  its rank-1 terms approximate $A$."
- Item 2 -> split into two sentences ("...$c_{ij} = \sum_k a_{ik}
  b_{kj}$. We compute the whole product five ways.")
Both flagged sentences edited at once; score rose. Rounds 5 and 6
isolate the two edits.

### Round 5 -> local 0.313 (not kept; best stays r3)

- Item 3 only -> "we factorise a matrix, $A = U \Sigma V^T$, and
  approximate $A$ with rank-1 terms."

### Round 6 -> local 0.313 (not kept; best stays r3)

- Item 2 only -> the round-4 sentence split.
Isolated, each edit lands at 0.313 against r3's 0.307: neither edit
direction helped on its own; the plateau at ~0.31 is real for these
two sentences in their r3 neighbourhood.

### Round 7 -> local 0.290 (KEPT)

- Item 3, third shape (clause order swapped) -> "we approximate $A$
  with rank-1 terms, from the factorisation $A = U \Sigma V^T$."
Round 7 check (pipeline 0.314): 5 flags - item 2 first sentence
(+0.052), intro Python sentence (+0.049), item 5 first sentence
(+0.046), item 4 entry sentence (+0.034), item 3 sentence (+0.030);
same contraction style note on item 6.

### Round 8 -> local 0.257 (KEPT, final best)

- Item 2 -> "...and the whole product can be worked out five ways."
- Intro -> "All you need is school algebra, and a little Python for
  the SVD example."
- Item 5 -> "$G = A^T A$ holds the dot products between the vectors
  in a set."
- Item 4 -> "Its entries are products, $a_{ij} = u_i v_j$, one
  element of $\mathbf u$ times one element of $\mathbf v$."
- Item 3 -> "$A = U \Sigma V^T$ factorises a matrix, and rank-1
  terms then approximate $A$."

Trajectory (local): 0.430 -> 0.359 -> 0.330 -> 0.307 -> 0.376
(discarded) -> 0.313 (not kept) -> 0.313 (not kept) -> 0.290 ->
**0.257**. Gates re-verified on the final version: links 6/6 lost
[], math lost [], list intact, all named facts present.

## What this lens adds

1. Surgery stacks on top of multimodel+fix: starting the loop at
   0.430 instead of 0.935, it reached 0.257 - the lowest honest
   score on the rewritten T1 so far, and the closest any chain has
   come to 0.20 on this text family (programme-wide closest is
   still bench-course-lesson-05 via fix at 0.204).
2. The plateau behaviour from lens 5c repeats: below ~0.31 the
   flagged-sentence edits stop compounding. Two isolated edits of
   the round-3 flags both landed at 0.313; only a third, differently
   shaped edit of the SVD sentence (round 7) and a five-sentence
   round (round 8) moved the score again, by 0.017 and 0.033.
3. Flag count is not progress: it went 2 -> 3 -> 1 -> 2 -> 5 across
   the checks while the local score fell monotonically on kept
   rounds. The detector re-flags the neighbourhood of every edit.
4. Still no honest route below 0.20 on this text. What remains
   untested on the rewritten T1: best-of-N fix on the surgery best
   (0.257), and surgery on the plain fix outputs (t1r-fix2/fix3)
   when they finish.
