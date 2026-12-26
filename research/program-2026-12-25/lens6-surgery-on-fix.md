# Lens 6d: sentence surgery on the fix output of the rewritten T1 (26 Dec 2026)

Method: the lens 5c/6a loop — `unslop check` (hetzner, `--scope articles`),
edit ONLY the flagged sentences by hand, rescore locally with
`~/.local/bin/slop-detect`, keep the best version each round; a round that
raises the score is discarded and the next round branches from the best
version with different edits. Up to 8 rounds.

Input: `lens5-work/t1r-fix2.md` (unslop fix output on the rewritten T1).
Baseline: local 0.610, pipeline (`unslop check`) 0.603, 326 words, 1 window.
Target: below 0.20.

Gate on every kept version, checked against `lens5-work/t1-rewrite.md`
with `lens2-verify.py`: numbered list stays a numbered list with the same
6 items; links 6/6, lost []; no math span from the rewrite lost (lost []
every round; the fix output's own added spans — two bare $A$, $\mathbf u$,
$\mathbf v$ — were already in the input and are unchanged); concrete facts
checked by reading each round (entry formula, five ways, properties list,
stepper, square-root eigenvalues line, rank condition).

Working files: `lens6d-work/t1rf-r0..r8.md`. Best gated version saved as
`lens5-work/t1r-fix2-surgery-best.md` (= t1rf-r6), re-verified after the
copy: local 0.232, links 6/6, math lost [].

## Headline

**0.610 -> 0.232 local** (pipeline 0.603 -> 0.240) after 8 rounds, all
gates passing, no markup damage. Target below 0.20 NOT reached, but this
is the closest honest gated result on the rewritten T1: fix alone stopped
at 0.610 on this text, surgery on the raw rewrite (lens 6a) stopped at
0.730, and the previous programme bests on the old T1 were surgery 0.381
and V2-table+fix 0.303/0.277 with the table markup mangled. Chaining fix
first and surgery second is what moved it: fix broke the saturated
surface, then the flag-edit loop compounded steadily (rounds 2-6 all
improved; only the last two rounds, branched off the best, overshot).

Trajectory (local): 0.610 (r0) -> 0.623 (r1, raised, discarded) -> 0.485
(r2) -> 0.367 (r3) -> 0.316 (r4) -> 0.297 (r5) -> **0.232 (r6, KEPT)**
-> 0.239 (r7, raised, discarded) -> 0.284 (r8, raised, discarded).
Pipeline at the checks: 0.603 (r0) -> 0.494 (r2) -> 0.381 (r3) -> 0.325
(r4) -> 0.317 (r5) -> 0.240 (r6).

## Round 0 check (pipeline 0.603, local 0.610)

3 detector flags: item 4 outer-product sentence ("...means that we get
each entry by multiplying one element of...", +0.061); item 2 first
sentence ("the same product as a formula...", +0.052); item 1 first
sentence ("here you learn how to get each entry...", +0.033).

### Round 1 -> local 0.623 (RAISED, discarded)

Edits (flagged only):
- Item 1 -> "the entries of a product, one at a time: what each entry is
  when you multiply two matrices."
- Item 2 -> "here the product gets its formula, $c_{ij} = ...$, and five
  ways to compute it: row by column, ..."
- Item 4 -> "Written $A = \mathbf u \mathbf v^T$, it says each entry
  comes from a single pair: one element of $\mathbf u$ times one element
  of $\mathbf v$, so $a_{ij} = u_i v_j$."

### Round 2 -> local 0.485 (pipeline 0.494), branches from r0

Different edits for the same three flagged sentences:
- Item 1 -> "how a single entry of the product comes about when two
  matrices are multiplied."
- Item 2 -> "here the product gets its formula: $c_{ij} = ...$. Five
  ways to compute it. Row by column. A column at a time. A row at a time.
  As a sum of outer products. In blocks." (the five-ways enumeration
  fragmented into fragments, as in lens 6a round 6 — the biggest single
  lever in this run too)
- Item 4 -> "$A = \mathbf u \mathbf v^T$. Take one element of
  $\mathbf u$ and one of $\mathbf v$ and multiply them: that gives a
  single entry, $a_{ij} = u_i v_j$."

Round 2 check flagged 5: intro SVD sentence (+0.088), item 4 (+0.088),
item 6 definition (+0.056), item 2 opener (+0.050), intro first sentence
(+0.037).

### Round 3 -> local 0.367 (pipeline 0.381)

Edits:
- Intro -> "What follows is six pages, in the order to read them." and
  the SVD sentence split in two: "The SVD pages show the factorisation
  and the rank-1 approximations. A Python example checks the
  reconstruction."
- Item 2 -> "$c_{ij} = \sum_k a_{ik} b_{kj}$ is the product written as a
  formula. Five ways to compute it follow."
- Item 4 -> "One element of $\mathbf u$, one of $\mathbf v$, multiplied:
  $a_{ij} = u_i v_j$. That is all $A = \mathbf u \mathbf v^T$ says."
- Item 6 -> "independence means this: combine the vectors any way you
  like, and zero comes out only for the trivial combination."

Round 3 check flagged 2 detector (+0.045 each: the intro school-algebra
sentence; item 5's square-root eigenvalues sentence) plus 2 house-style
notes ("what follows is" banned phrase; "That is" contraction).

### Round 4 -> local 0.316 (pipeline 0.325)

Edits:
- Intro -> "Six pages follow, in reading order."; "School algebra is
  enough for most of it. The SVD example also asks for a little Python."
- Item 4 -> "That's all $A = \mathbf u \mathbf v^T$ says."
- Item 5 -> "Take square roots of the eigenvalues and you have the
  singular values of $A$." (fact and $A$ span kept)

Round 4 check flagged 3: item 4 pairs sentence (+0.055), intro start/
finish sentence (+0.039), "School algebra is enough for most of it"
(+0.038).

### Round 5 -> local 0.297 (pipeline 0.317)

Edits:
- Intro -> "Multiplication of two matrices comes first, the SVD last.";
  "Most of it needs nothing beyond school algebra."
- Item 4 -> "Each entry pairs one element of $\mathbf u$ with one of
  $\mathbf v$: $a_{ij} = u_i v_j$."

Round 5 check flagged 5: "Most of it needs nothing beyond school
algebra" (+0.056), item 4 both sentences (+0.046), item 2 formula
sentence (+0.042), item 6 (+0.039), intro SVD-pages sentence (+0.031).

### Round 6 -> local 0.232 (pipeline 0.240) — final best, KEPT

Edits:
- Intro -> "On the SVD pages you get the factorisation and the rank-1
  approximations."; "School algebra covers most of it."
- Item 2 -> "Written as a formula, the product is $c_{ij} = \sum_k
  a_{ik} b_{kj}$."
- Item 4 -> "For each entry you take one element of $\mathbf u$ and one
  of $\mathbf v$ and multiply them, $a_{ij} = u_i v_j$; $A = \mathbf u
  \mathbf v^T$ is just that, written as a matrix."
- Item 6 -> "a set of vectors is independent if no combination of them
  gives zero, apart from the trivial one."

Round 6 check flagged 3 detector: item 4 (+0.078, plus an AI-tell hit on
"just"), item 6 (+0.055), "School algebra covers most of it" (+0.038);
1 style note (choppy rhythm on the SVD-pages sentence).

### Round 7 -> local 0.239 (RAISED, discarded), branches from r6

Edits: item 4 -> "$A = \mathbf u \mathbf v^T$ builds the matrix entry by
entry out of pairs: $a_{ij} = u_i v_j$, one element of $\mathbf u$ times
one element of $\mathbf v$."; item 6 -> "the vectors in a set are
independent when the trivial combination is the only one that gives
zero."; intro -> "Nothing here goes much past school algebra."; SVD
sentence lengthened ("...the factorisation itself and the rank-1
approximations built from it.").

### Round 8 -> local 0.284 (RAISED, discarded), branches from r6

Different edits again: item 4 -> "$A = \mathbf u \mathbf v^T$ in words:
every entry is one element of $\mathbf u$ times one element of
$\mathbf v$, $a_{ij} = u_i v_j$."; item 6 -> "independence here means the
zero vector comes out of a combination of the vectors only when that
combination is the trivial one."; intro -> "For most of it, school
algebra is all you need."; SVD sentence -> "The SVD pages give the
factorisation and work through the rank-1 approximations."

## What this lens adds

1. fix -> surgery is a working chain where each alone stalls: on the
   rewritten T1, fix stopped at 0.610 and surgery on the un-fixed rewrite
   stopped at 0.730 (lens 6a); surgery on the fix output reached 0.232
   with all gates intact. The two methods attack different layers.
2. The same three sentences (item 4's outer-product explanation, the
   intro's school-algebra sentence, item 6's definition) were flagged in
   almost every round and each accepted a different shape per round —
   the detector keeps re-flagging the neighbourhood, but the whole-window
   score still compounded down while the edits varied the sentence
   shapes. Two of eight rounds raised the score; best-version-keeping
   remains mandatory.
3. Fragmenting item 2's five-ways enumeration (round 2) was again the
   single biggest lever, as in lens 6a.
4. Still not below 0.20. The last two rounds branched off the best
   version both overshot, and the remaining flags sit on sentences whose
   content is fixed by the gates (the outer-product entry formula, the
   independence definition, the background-requirements sentence).
