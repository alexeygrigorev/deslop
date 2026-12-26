# Lens 8: full measured chain on a fresh near-1.0 text (skill verification run) (26 Dec 2026)

Method: the deslop-pipeline skill's chain, in order, on a text no
chain had touched before: `unslop fix` (hetzner, detached nohup) ->
sentence surgery (lens 5c discipline: `unslop check --scope articles`
flags, edit ONLY flagged sentences, rescore locally per round, keep
best gated, discard rounds that raise the score, max 10 rounds) ->
mandatory slop-bank pass (bank read in full; standing rule 16:
garbage removed even if the score rises, rewrite only, no text
added). All scores are the LOCAL scorer (`~/.local/bin/slop-detect`),
which decides; pipeline scores from `unslop check` are noted where
they exist. Gates (lens2-verify.py + preserve_gate.py vs the
original) run at every kept step.

Text: `bench/bench-blog-opinion-04.md` (blog opinion, "Everyone
should learn basic data skills"). Baseline local **1.000** (measured
this run; 277 words by wc, 255 body words by preserve_gate's
counter). The only prior touch was a single stage-1 fix (0.854,
pipeline side); no surgery or bank pass had touched it.

Working files: `lens5-work/blogop04-r0.md` (the fix output),
`blogop04-r1.md` .. `blogop04-r5c.md` (surgery rounds/variants).
Best version: `lens5-work/blogop04-chain-best.md` (= r1).

## Step 1: unslop fix -> local 0.930

Fix ran on hetzner (766 s under parallel load; log: pre-pass 6% of
words changed; round 0 score 1.000, 6 highlighted; round 1 applied 6,
score 0.998, 3 highlighted; round 2 applied 3, score 0.951, 5
highlighted; grammar 1 fix; 31% of 277 words changed overall).
Fetched output: local **0.930**, pipeline check read it at 0.950.
Gates vs the original: links 0/0, math 0/0, code pass, structure
pass (headings 0/0, list items 0/0), coverage 1.0. Length: 292 body
words vs 255, ratio **1.1451** — fix expanded the text, as it
systematically does (lens 5a); the preserve_gate length band
(0.90–1.10) FAILS on this step and the failure is inherited by
every later step (surgery only ever shrank the text). Reported,
not hidden: 1.1451 sits inside the 0.85–1.20 band lens 5a gated
fix outputs under.

## Step 2: sentence surgery (5 rounds, 10 variants scored)

Round 0 check on the fix output (pipeline 0.950): 1 detector flag —
"They know that an average can hide a story, that a chart can lie
with its axis and that a correlation isn't a cause" (+0.099) — plus
2 house-style long-clause notes (the managers sentence, the career
sentence).

Round 1 -> local **0.927**. KEPT (the only kept surgery round).
Edits (flagged only): the triad sentence split into three plain
sentences ("An average can hide the story behind the numbers. A
chart can lie when its axis starts where the author wants it to.
And a correlation is still not a cause."); the managers sentence
split in two ("A manager who can build a simple analysis does not
have to argue from gut feeling. The numbers back up the argument.");
the career sentence shortened ("Working with data also helps your
career, in almost any job."). Gates: links/math/code/structure
pass, coverage 1.0, length 1.1412 (inherited).

Check on r1 (pipeline 0.956): 4 detector flags (the new manager
sentence +0.038; the headline sentence +0.034; the new chart
sentence L 0.99; the new correlation sentence L 0.76) + 2
house-style notes.

Round 2 (from r1, all four flagged sentences re-edited) -> local
0.971. RAISED, discarded.
Round 3 (from r1, different edits for the same four) -> local
0.986. RAISED, discarded. (Its gates all passed, length 1.0902;
the score decides keeping, so it is not kept.)
Round 4 (from r1, four single-sentence variants, one flagged
sentence each) -> 0.948 / 0.943 / 0.928 / 0.951. ALL RAISED,
discarded.
Round 5 (from r1, three combinations of the round-4 edits) ->
0.938 / 0.940 / 0.952. ALL RAISED, discarded.

Surgery stopped after round 5: every edit to the flagged set, in
every combination tried, raised the score from r1. The window is
saturated (314 words, 1 window) and the remaining flags sit in
paragraphs 3–4 while the whole window carries the score — the
lens 5c blog-opinion-01 behaviour exactly (there: 6 rounds, total
honest gain ~0.019; here: gain 0.003, 0.930 -> 0.927).

## Step 3: slop-bank pass on r1 -> local 0.927 (no change)

Bank read in full (`slop-examples.md`, bots-management working
clone) and the r1 text checked against every section, including
the structure-announcement rule. Result: **zero banked phrases and
zero structure announcements present** — fix had already removed
the original's announcement-shaped lines, and no "in this
article", "below/above", "follow", "on its own page" or banked
construction survives in r1. Nothing to remove, so nothing was
removed; the score is unchanged at 0.927. (The paragraph-2 closer
"these questions are a form of self-defence" is the original's own
wording, preserved by fix; it is not a banked phrase and stays.)

## Final gates on the best version (blogop04-chain-best.md = r1)

- lens2-verify.py vs the original: links in=0 out=0 lost []
  added []; math in=0 out=0 lost [] added []. (The text has no
  links or math; verified at every kept step, not just at the end.)
- preserve_gate.py vs the original: links PASS, math PASS, code
  PASS, coverage PASS (1.0 — every number and proper noun of the
  source present), structure PASS (headings 0/0, list items 0/0),
  length FAIL at 1.1412 against that tool's 1.10 band — the
  inherited fix expansion (fix step itself 1.1451; surgery shrank
  292 -> 291 body words, wc 314 -> 313). Stylint gate skipped (not
  part of this brief's gates, as in lens 7).
- Length ratio vs the original, stated plainly: 313/277 = 1.13
  by wc (headers included), 291/255 = 1.1412 by the gate counter.
  The final text is ~13–14% longer than the original, all of it
  from fix.

## Score trajectory (local scorer, the deciding one)

original 1.000 -> fix 0.930 -> surgery r1 0.927 (kept) -> r2 0.971
(discarded) -> r3 0.986 (discarded) -> r4 variants 0.928–0.951
(discarded) -> r5 variants 0.938–0.952 (discarded) -> bank pass
0.927 (no removals). Final best gated version: **0.927**.

## Verdict

**No.** On this fresh 1.000 text the full chain — fix, surgery,
bank pass, all gates run — does NOT take the text below 0.20, or
anywhere near it: 1.000 -> 0.927. Fix did almost all of the little
movement there was (−0.070, against its −0.478 on blog-opinion-01
in lens 2 and −0.27/−0.32 on the course lesson in lenses 5a/7);
surgery converged after one kept round and every further flagged
edit raised the score; the bank pass found nothing to remove.

This does not contradict lens 7's crossing (0.591 -> 0.106): that
text started mid-range, and its fix output (0.270) was already in
the band where surgery compounds. The pattern across the
programme is now consistent: the chain crosses 0.20 only when fix
lands low (course lesson: fix 0.204–0.270); from a saturated 1.000
opinion text, fix lands at 0.85–0.95 (stage-1 fix 0.854, this
run's fix 0.930) and surgery has nothing to compound — the
detector's window score is carried by the whole text's uniform
register, not by flaggable sentences. The skill's chain is
verified as the best honest procedure we have, and its limit on
saturated opinion prose is now measured on a second fresh text:
it does not reach 0.20 there.
