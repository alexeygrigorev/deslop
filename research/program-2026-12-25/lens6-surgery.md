# Lens 6a: sentence surgery on the rewritten T1 (26 Dec 2026)

Method: the lens 5c loop - `unslop check` (hetzner, `--scope articles`),
edit ONLY the detector/tell/style-flagged sentences by hand, rescore
locally with `~/.local/bin/slop-detect`, keep the best gate-passing
version each round, up to 8 rounds. Working files:
`lens6-work/t1r-r0..r8.md`; best version saved as
`lens5-work/t1r-surgery-best.md` (= r8).

Input: `lens5-work/t1-rewrite.md`, the Alexey-ordered full rewrite of
the reading list. Local baseline 0.935, pipeline (unslop check) 0.943.

Hard gates, verified with `lens2-verify.py` against the input on every
kept round: numbered list intact, 6 items; links 6/6 lost [] added [];
math spans 7/7 lost [] added [] (the verify script counts 7 spans in
this rewrite, including the standalone $A$ in item 5; the brief's "4"
was the old T1's count - the operative gate, no span lost or added,
held on every round). Concrete facts kept throughout: entry formula,
five ways, properties list, stepper, square-root eigenvalues line,
rank condition.

## Headline

**0.935 -> 0.730 local** (pipeline 0.943 -> 0.768 at the round-7
check) after 8 rounds. **Target below 0.20 NOT reached.** The loop
converged to a slow grind, not a breakthrough: rounds 2-5 bought
0.005-0.028 each, round 6 bought 0.096 (splitting item 2's five-ways
enumeration into fragments), rounds 7-8 bought 0.038 and 0.007. This
matches the lens 5c blog behaviour (plateau), not the old-T1 behaviour
(0.950 -> 0.472 in one round when the uniform item pattern broke).
Here the rewrite's items already varied in shape, so there was no
single shared pattern left to break; the flagged sentences rotated
round to round and the window score followed slowly.

## Rounds

Round 0 check (pipeline 0.943, local 0.935). Flagged: item 1 (L 0.91);
item 6 rank sentence (L 0.88); intro SVD sentence (L 0.85, house style
long-list); item 3 Python sentence (L 0.79); item 5 "It is" style note.

### Round 1 -> local 0.957 (RAISED, discarded)

Edits: intro split into "Multiplication comes first. The SVD comes
last: ..."; item 1 -> "...start here and multiply two matrices entry
by entry. An interactive stepper walks you through a full product.";
item 3 -> "Working Python code checks the reconstruction."; item 5
contraction "It's"; item 6 -> "Count the rank and you have the test:
...". Score rose 0.935 -> 0.957. Discarded; round 2 branches from r0
with different edits to the same flagged sentences.

### Round 2 -> local 0.930

Edits: intro -> "It starts with multiplying two matrices and ends
with the SVD. The SVD part covers the factorisation, ..."; item 1 ->
"[Matrix Multiplication](Matrix_Multiplication) walks through
multiplying two matrices entry by entry. An interactive stepper lets
you compute a full product yourself."; item 3 -> "The worked Python
example ends with a reconstruction check."; item 5 contraction kept;
item 6 -> "In matrix form: count the columns, count the rank.
Independence means the two numbers are equal."
Round 2 check (pipeline 0.940) flagged 7: both item-1 sentences, item
6 rank fragment, all three intro sentences after the first, item 5
eigenvalue sentence (L 0.76).

### Round 3 -> local 0.915

Edits: intro sentences reshaped ("It opens with two matrices being
multiplied and closes with the SVD." / "At the end, the SVD: ..." /
"You need no background beyond school algebra, ..."); item 1 ->
"Multiplying two matrices entry by entry is where [Matrix
Multiplication](Matrix_Multiplication) starts. Try a full product
yourself in the interactive stepper."; item 5 -> "Symmetric, and
positive definite. Take its eigenvalues, take square roots, and you
get the singular values of $A$."; item 6 -> "As a matrix, the same
test reads off the rank."
Round 3 check (pipeline 0.924) flagged 5: item 5 square-roots sentence
(+0.033), item 6 both sentences (L 0.99), item 1 both sentences
(L 0.97 / L 0.83).

### Round 4 -> local 0.887

Edits: item 1 -> "The first page, [Matrix Multiplication]
(Matrix_Multiplication), builds a product entry by entry. An
interactive stepper is there for working a full product yourself.";
item 5 -> "Each singular value of $A$ is the root of one of its
eigenvalues."; item 6 -> "[Linear Independence](Linear_Independence)
puts the definition first: combine the vectors, and zero comes out
only when every coefficient was zero." + "The matrix form counts
columns against rank."
Round 4 check (pipeline 0.907) flagged 6: item 2 properties sentence
(+0.039, first item-2 flag), item 4 formula sentence (+0.035), item 6
both sentences (L 1.00 / L 0.99), item 1 both sentences.

### Round 5 -> local 0.871

Edits: item 1 -> "Start with [Matrix Multiplication]
(Matrix_Multiplication): build a product entry by entry. Its
interactive stepper takes you through a whole product."; item 2 ->
"Three properties come with it. The product is associative and
distributive, but not commutative in general."; item 4 -> "$A =
\mathbf u \mathbf v^T$ says it in one line: $a_{ij} = u_i v_j$, one
pair per entry."; item 6 -> "[Linear Independence](Linear_Independence)
starts from the definition itself: ..." + "In matrix form: rank on
one side, number of columns on the other."
Round 5 check (pipeline 0.875) flagged only 3, all detector gains:
item 2 first sentence (+0.081, "the same product"), item 1 first
sentence (+0.042), item 6 first sentence (+0.035, plus banned-word
"itself").

### Round 6 -> local 0.775

Edits: item 1 -> "Open [Matrix Multiplication](Matrix_Multiplication)
first and multiply two matrices, one entry at a time."; item 2 ->
"[Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication) writes
the product as one formula, $c_{ij} = \sum_k a_{ik} b_{kj}$. Then it
computes that product five ways. Row by column. Column at a time. Row
at a time. As a sum of outer products. And in blocks."; item 6 ->
"...starts from the definition: no combination of the vectors gives
zero, except the trivial one."
Round 6 check (pipeline 0.812) flagged 5: item 4 formula sentence
(+0.156, "says it in one line"), item 6 first sentence (+0.060), item
1 first sentence (+0.049), intro first sentence (+0.043, "read in
order"), item 6 last sentence (+0.038, "the two numbers").

### Round 7 -> local 0.737

Edits: intro -> "Six pages, in the order you should read them.";
item 1 -> "First page: [Matrix Multiplication](Matrix_Multiplication).
Multiply two matrices, one entry at a time."; item 4 -> "Take $A =
\mathbf u \mathbf v^T$. Every entry is a pairwise product, $a_{ij} =
u_i v_j$."; item 6 -> "[Linear Independence](Linear_Independence)
begins with the test itself. Combine the vectors any way you like.
Zero comes out only when the combination was trivial." + "Match them,
and the vectors are independent."
Round 7 check (pipeline 0.768) flagged 5 + 1 style: item 6 "Zero comes
out..." (+0.123), item 4 pairwise sentence (+0.083), intro first
sentence (+0.067), item 5 first sentence (+0.041, "the dot products"),
item 2 first sentence (+0.035), item 6 "itself" style note.

### Round 8 -> local 0.730 - final best, KEPT

Edits: intro -> "Six pages. Start at the top and work down."; item 2
-> "On [Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication)
the product is one formula: $c_{ij} = \sum_k a_{ik} b_{kj}$."; item 4
-> "Each entry $a_{ij} = u_i v_j$ pairs one number from u with one
from v."; item 5 -> "[Gram Matrices](Gram_Matrices): take a set of
vectors and form $G = A^T A$. Its entries are their pairwise dot
products."; item 6 -> "[Linear Independence](Linear_Independence)
opens with a test." + "Zero shows up only for the trivial one."
Gates re-verified on r8: links 6/6, math 7/7, lost [] added [], list
intact. Saved as `lens5-work/t1r-surgery-best.md`.

Trajectory (local): 0.935 -> 0.957 (discarded) -> 0.930 -> 0.915 ->
0.887 -> 0.871 -> 0.775 -> 0.737 -> **0.730**. Pipeline at checks:
0.943 -> 0.940 -> 0.924 -> 0.907 -> 0.875 -> 0.812 -> 0.768.

## What this lens adds

1. On the rewritten T1, sentence surgery behaves like it did on the
   blog, not like on the original T1: no pattern-break windfall,
   because the rewrite's six items do not share one sentence pattern.
   Eight rounds of flagged-sentence edits bought 0.205 total, with
   diminishing returns in the last two rounds (0.038, 0.007).
2. The single biggest round (6, -0.096) came from fragmenting the
   longest enumeration sentence (item 2's five ways) into short
   fragments - varying sentence length inside one item, not across
   items.
3. Detector gains quoted per sentence (+0.03..+0.16) again did not
   predict the whole-window movement: round 7's edits carried +0.35
   of quoted gains and moved the local score by 0.038.
4. Below 0.20 was not reached and the curve was flattening; more
   rounds of the same loop do not look like the route on this text.
   The kept version is honest, gated and complete at 0.730.
