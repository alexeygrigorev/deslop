# Lens 7: sentence surgery on the best best-of-N fix output (course text, 0.270) (26 Dec 2026)

Method: exactly the lens 5c loop — `unslop check` (hetzner, `--scope
articles`) flags sentences, edit ONLY the flagged sentences by hand,
rescore with the local scorer (`~/.local/bin/slop-detect`), keep the
best gated version each round, discard rounds that raise the score.
After the final rescore, the mandatory slop-bank pass on the output
(slop-examples.md read in full; banked phrases and structure
announcements removed, rewrite only, no text added — standing rule 16).

Input: `lens5-runs/course-fix-5.md` — lens 5a run 5 on
bench-course-lesson-05, local 0.270, the lowest gate-passing fix output
in lens 5a (report lens5-bestofn.md). Baseline for gates: the original
`bench/bench-course-lesson-05.md`. The original carries no links, no
math spans, no code and no lists, so the structural gates reduce to
verbatim-preservation of what exists (0/0 on links and math, verified
every round with lens2-verify.py) plus the word-count band.

Working files: `lens5-work/course270-r0.md` (the input copy) through
`course270-r7.md`, plus `course270-bank.md` (the slop-bank pass).
Best version: `lens5-work/course270-surgery-best.md`.

## Headline

**The fix-then-surgery chain crosses 0.20 on this second text.**
bench-course-lesson-05: original local 0.591 -> best-of-N fix 0.270 ->
surgery 0.134 (round 5) -> slop-bank pass **0.106 local** (pipeline
scorer read the round-5 version at 0.182). This is the programme's
first honest gated crossing of 0.20 on a bench text, and it replicates
the lens 6d finding on a second text and a second genre: fix breaks
the saturated surface, then the flag-edit loop compounds.

## Round by round (local scorer; pipeline score at each check in brackets)

Round 0 (input, course-fix-5): local 0.270 [pipeline 0.251]. Check
flagged 3 sentences: the central-limit-theorem sentence ("When we take
many large samples and compute the average of each one, these averages
tend to follow a normal distribution", +0.051); "The first one is the
mean, which is where the curve has its center" (+0.031); "The empirical
rule helps us estimate how many values are close to the mean" (+0.031).

Round 1 -> local 0.285 [not pipeline-scored]. RAISED, discarded.
Edits: CLT sentence -> "Averages of many large samples tend to follow
a normal distribution themselves"; mean sentence -> "The mean comes
first. It sets the center of the curve"; empirical-rule sentence ->
"The empirical rule says roughly how many values fall close to the
mean."

Round 2 (branches from round 0) -> local 0.237 [pipeline 0.231]. KEPT
at the time. Edits: CLT sentence -> "Take many large samples and
average each one. The averages come out roughly normal"; mean sentence
-> "One is the mean, the center of the curve"; empirical-rule sentence
-> "For a quick estimate of how many values lie close to the mean,
there is the empirical rule." Check then flagged 4: the two new CLT
sentences (+0.076, +0.031), the bell-curve sentence (+0.070), the
phenomena sentence (+0.046), plus a house-style contraction note on
the empirical-rule sentence.

Round 3 -> local 0.202 [pipeline 0.191]. KEPT at the time. Edits: CLT
pair -> "If you draw large samples again and again and average each
one, the averages follow a normal distribution"; bell curve -> "It
also goes by the name bell curve, from the symmetric bell shape it
makes when graphed"; phenomena -> "Plenty of things follow it, at
least roughly: heights, measurement errors, test scores"; "there is"
-> "there's" in the empirical-rule sentence. Check flagged 2 detector
sentences: the closing methods sentence (+0.109) and the CLT sentence
(+0.051), plus a house-style banned-word note on "shape".

Round 4 (from round 3) -> local 0.214 [pipeline 0.213]. RAISED,
discarded. Edits: closing sentence split into "This is why so many
statistical methods rest on the normal distribution. Hypothesis tests
and confidence intervals are two of them, and we cover both in
upcoming lessons"; CLT -> "Draw large samples repeatedly, average
each one, and the averages follow a normal distribution"; "shape" ->
"after the symmetric bell it traces when graphed".

Round 5 (branches from round 3, different edits) -> local 0.134
[pipeline 0.182]. KEPT. Edits: closing sentence -> "Many methods in
statistics lean on the normal distribution for exactly this reason.
Hypothesis tests and confidence intervals are coming up in later
lessons"; CLT -> "Take a large sample, average it, and repeat that
many times: the averages follow a normal distribution"; bell curve ->
"It also goes by the name bell curve, because graphed it looks like a
bell, the same on both sides." Check flagged 4: the two new closing
sentences (+0.074, +0.060 — the first also carries unslop's own
"lean on" idiom tell, which is not in Alexey's slop bank), the
sampled-data sentence (+0.035), and the corpus header line
"Prompt: Write a course lesson introducing the normal distribution"
(+0.045) — bench metadata, not prose; not editable, present verbatim
in the baseline and the fix input.

Round 6 (from round 5) -> local 0.144. Above round 5, discarded.
Edits: "lean on" -> "rely on"; "are coming up in later lessons" ->
"We cover hypothesis tests and confidence intervals in later lessons";
sampled-data sentence -> "The data you sample from does not need to
be normal for this to hold."

Round 7 (from round 5, only the "lean on" sentence changed) -> local
0.160. Above round 5, discarded. Notable: removing the tell-flagged
"lean on" raised the local detector score both times it was tried
(0.134 -> 0.144 in round 6, 0.134 -> 0.160 isolated in round 7) — the
same detector behaviour Alexey named on the T1 text (removing garbage
can raise the score). The phrase stays in the kept version because it
is not in the slop bank; the bank pass below governs what is removed,
not the detector's tell list.

Local trajectory: 0.270 -> 0.285 (discarded) -> 0.237 -> 0.202 ->
0.214 (discarded) -> **0.134** -> 0.144 (discarded) -> 0.160
(discarded). 7 surgery rounds, within the brief's 10-round cap.

## Slop-bank pass (mandatory final step)

Bank read in full (`slop-examples.md`, bots-management working clone).
One hit in the round-5 text: "so we'll look at how it works in this
lesson" — a structure announcement of the "in this article we will"
family named in the bank's structure rule; it fails the deletion test
(the reader loses nothing). Removed, rewrite only, nothing added:
"The normal distribution is arguably the most important probability
distribution in statistics." No other banked phrase or structure
announcement is present in the text (checked against every bank
section; "follow it" in "Plenty of things follow it" is distribution
language, not container narration, and stays).

Post-pass rescore: **local 0.106** — the removal lowered the score
this time (0.134 -> 0.106). Per standing rule 16 the removal would
stand even if it had raised the score. Final best gated version:
`lens5-work/course270-surgery-best.md`, local 0.106.

## Gates on the final version

- lens2-verify.py vs the original bench text: links in=0 out=0,
  lost [] added []; math in=0 out=0, lost [] added []. (Nothing to
  lose: the text has no links or math; verified every round, not just
  at the end.)
- Word count (wc -w): fix input 264, final 245, ratio 0.928 — inside
  the brief's 0.90–1.10 band measured against the fix output. Every
  kept round was inside the band (round words: r0 264, r2 256, r3 252,
  r5 255, bank pass 245).
- preserve_gate.py vs the fix output (the surgery input): links,
  math, code all pass (missing []), coverage 1.0, length ratio 0.9237
  (its own counter, header lines excluded: 249 -> 230), structure pass
  (headings 0/0, list items 0/0). Stylint gate skipped (not part of
  this brief's gates).
- preserve_gate.py vs the original bench text: links/math/code pass,
  coverage 1.0, structure pass; its length gate reads 1.1111 against
  the original — marginally above that tool's 1.10 band. That residual
  expansion is inherited from the fix input (fix itself measured 1.189
  by wc against the original and passed lens 5a under its 0.85–1.20
  band); surgery only ever shrank the text (264 -> 245). The brief's
  word-count gate is the one measured against the fix output, and it
  passes.
- No added text: every round rewrote flagged sentences only; the bank
  pass only deleted. All facts of the fix input are preserved
  (68 / 95 / 99.7 percent, the empirical rule, the central limit
  theorem, hypothesis tests and confidence intervals in upcoming
  lessons) — coverage 1.0 on numbers and proper nouns per
  preserve_gate.

## Answer to the brief's question

Yes. On bench-course-lesson-05 the chain best-of-N fix (0.270) ->
sentence surgery (0.134 after 5 effective rounds) -> slop-bank pass
(0.106) crosses below 0.20 on the local scorer with all gates green —
the first such crossing in the programme, on a second text after the
rewritten T1 stalled at 0.232 (lens 6d). Two of seven surgery rounds
raised the score and were discarded, and the two attempts to remove
the detector's own "lean on" tell also raised it; keeping the best
gated version per round remains load-bearing.
