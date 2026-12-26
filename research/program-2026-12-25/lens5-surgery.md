# Lens 5c: detector-guided iterative sentence surgery (26 Dec 2026)

Method: run `unslop check` (hetzner, `--scope articles`), edit ONLY the
detector/tell-flagged sentences by hand, rescore locally with
`~/.local/bin/slop-detect`, repeat. The best-scoring version is kept each
round; a round that raises the score is discarded and reported, not hidden.
Working files: `lens5-work/blog-r0..r6.md`, `lens5-work/t1-r0..r4.md`;
best versions copied to `lens5-work/blog-best.md` (= blog-r6) and
`lens5-work/t1-best.md` (= t1-r3).

Scores are local `slop-detect` unless marked "pipeline" (the score printed
by `unslop check` itself). The two scorers differ slightly on the same
file; both are reported where both exist.

## Headline

- bench-blog-opinion-01: **1.000 -> 0.981** (local 0.9995 -> 0.981) after
  6 rounds. Never near 0.20. The loop grinds a few thousandths per round,
  but the detector-flag count collapsed: 7 detector flags + 1 tell at
  round 0, 1 detector flag and 0 tells by round 5.
- T1 (reading list): **0.960 local re-measure -> 0.381** at round 3
  (pipeline 0.447), with all 6 links and all 4 math spans verbatim and the
  list still a list. Round 4 raised it again to 0.518, so round 3 is the
  kept version. Still above 0.20, but this is the largest honest drop the
  programme has produced on T1 (previous best: fix 0.442, and fix
  saturated there; V2-table+fix 0.277 broke the table markup).

## Text 1: bench-blog-opinion-01 (baseline 1.000)

Round 0 check (pipeline 1.000, local 0.9995). Detector-flagged sentences:
"Students can use AI to avoid thinking altogether, and schools that
respond with bans and surveillance will teach nothing except resentment";
"The lecture was always the least human part of education"; "It means
their job finally changes from delivering information to doing what only
humans do well: motivating, mentoring, noticing when a student is
struggling with life rather than with algebra"; "Now it has a choice";
"The honest path is harder: redesign assignments so that the thinking is
the work, and teach students to use these tools critically and openly";
"Of course, there are real risks"; "The institutions that thrive will be
the ones that treat AI not as a threat to the old model, but as the first
real chance to build a better one". Tell-flagged: "Every generation of
technology promises to revolutionise education, and most of them
disappoint" (hype word "revolutionise").

### Round 1 -> local 0.999 (pipeline 0.999)

Edits (flagged sentences only):
- "Every generation of technology promises to revolutionise education,
  and most of them disappoint." -> "People keep announcing that some new
  technology will transform education completely. Most of those
  announcements age badly."
- "It means their job finally changes from delivering information to
  doing what only humans do well: motivating, mentoring, noticing when a
  student is struggling with life rather than with algebra." ->
  "Their job shifts. Less time spent delivering information. More time
  spent prodding a stuck student to try again, or sitting with one whose
  problem that week has nothing to do with algebra."
- "The lecture was always the least human part of education." ->
  "Reading a fixed explanation aloud to a room that has to keep up or
  fall behind was never the particularly human part of the job."
- "Of course, there are real risks." -> "The risks are not imaginary."
- "Students can use AI to avoid thinking altogether, and schools that
  respond with bans and surveillance will teach nothing except
  resentment." -> "Some students will use AI to skip the thinking
  entirely. A school that answers with bans and monitoring mostly teaches
  them to resent the place."
- "The honest path is harder: redesign assignments so that the thinking
  is the work, and teach students to use these tools critically and
  openly." -> "Schools have to set work where copying an answer does not
  get you the marks. Students should use these tools in the open and
  argue with what the tools produce."
- "Now it has a choice." -> "That constraint has gone."
- "The institutions that thrive will be the ones that treat AI not as a
  threat to the old model, but as the first real chance to build a better
  one." -> "Schools that do well out of this will probably be the
  practical ones. They will stop defending the old model out of habit and
  take the chance to change the parts of it that never worked well."

Round 1 check: 7 detector flags, now concentrated in the edited
paragraphs 4-5 (the new sentences themselves flag on their 3-sentence
neighbourhoods).

### Round 2 -> local 0.998

Flagged: "Some students will use AI to skip the thinking entirely"
(1.00); "Reading a fixed explanation aloud..." (0.99); "A school that
answers with bans and monitoring mostly teaches them to resent the
place" (0.98); "Let machines handle it" (0.98); "More time spent
prodding a stuck student..." (0.97); "Less time spent delivering
information" (0.94); "The risks are not imaginary" (0.89).

Edits:
- The three flagged sentences of paragraph 4 ("Less time spent...",
  "More time spent...", "Reading a fixed explanation...", "Let machines
  handle it") -> "Instead the hours go elsewhere: coaxing along a boy
  who has given up on fractions, say, or noticing that the quiet girl at
  the back has not eaten. Reading the same fixed explanation out loud,
  year after year, to pupils who needed it slower or faster, was never
  where a teacher earns their pay, and a machine can do it without anyone
  losing much."
  Note: this round added illustrative classroom detail (a boy stuck on
  fractions, a girl who has not eaten) that is not in the source. It is
  rhetorical illustration, not a factual claim about a real person, but
  it is the one round that stretches "keep every fact"; round 3 removed
  the invented specifics again.
- "The risks are not imaginary." -> "I don't think the risks are made up."
- "Some students will use AI to skip the thinking entirely." -> "Give a
  tired sixteen-year-old a tool that writes the essay in twenty seconds
  and some of them will hand that in."
- "A school that answers with bans and monitoring mostly teaches them to
  resent the place." -> "Block the sites and install monitoring software,
  and what pupils mostly learn is how much they dislike being treated as
  suspects."

Round 2 check: 5 detector flags, all in paragraphs 4-5.

### Round 3 -> local 0.991 (pipeline 0.995) - best so far at the time

Flagged: "Instead the hours go elsewhere..." (0.96); "Block the sites
and install monitoring software..." (0.93); "I don't think the risks are
made up" (0.89); "Their job shifts" (0.88); "Reading the same fixed
explanation out loud..." (0.83).

Edits:
- "Their job shifts." -> "What changes is where a teacher's time
  actually goes during the school day."
- "Instead the hours go elsewhere: coaxing along a boy who has given up
  on fractions, say, or noticing that the quiet girl at the back has not
  eaten." -> "More of it goes on pupils who are stuck, or upset, or
  quietly falling behind for reasons that have nothing to do with the
  lesson." (invented specifics from round 2 removed)
- "Reading the same fixed explanation out loud, year after year, to
  pupils who needed it slower or faster, was never where a teacher earns
  their pay, and a machine can do it without anyone losing much." ->
  "Delivering information was always the mechanical part of the job, and
  machines are fine at mechanical parts."
- "I don't think the risks are made up." -> "There are risks, and they
  are the obvious ones."
- "Block the sites and install monitoring software, and what pupils
  mostly learn is how much they dislike being treated as suspects." ->
  "Banning it and policing it mostly breeds resentment."

Round 3 check: detector flags collapse to ONE ("Banning it and policing
it mostly breeds resentment", 0.94) plus 2 tell flags on round-3 edits
("actually" in "where a teacher's time actually goes"; "quietly" in
"quietly falling behind").

### Round 4 -> local 0.993 (RAISED, discarded)

Flagged: the 3 sentences above.
Edits:
- "Banning it and policing it mostly breeds resentment." -> "A ban, plus
  software watching every screen, teaches resentment faster than it
  teaches anything else."
- "...time actually goes..." -> "...time goes..." ("actually" removed)
- "...or quietly falling behind..." -> "...or falling behind..."
  ("quietly" removed)
Score went UP (0.991 -> 0.993). Round discarded; round 5 branches from
the round-3 version.

### Round 5 -> local 0.989 (pipeline 0.993) - new best

Same 3 flagged sentences, different edit for the first:
- "Banning it and policing it mostly breeds resentment." -> "Schools
  that ban it and watch for it end up teaching resentment. That is a
  lesson pupils pick up fast."
- "actually" and "quietly" removed as in round 4.
Round 5 check: 1 detector flag left ("Schools that ban it and watch for
it end up teaching resentment", local 0.82), 0 tells.

### Round 6 -> local 0.981 - final best

Flagged: the single sentence above.
Edit: "Schools that ban it and watch for it end up teaching resentment."
-> "Ban it, watch for it, and the main thing pupils learn is resentment."
(The following sentence, "That is a lesson pupils pick up fast", was not
flagged and is unchanged.)

Blog trajectory (local): 0.9995 -> 0.999 -> 0.998 -> 0.991 -> 0.993
(discarded) -> 0.989 -> **0.981**. Total honest gain over 6 rounds:
about 0.019. Sentence surgery on a saturated opinion text barely moves
the whole-window score even when the flag count falls from 8 to 1,
because the score is the max over the window, not a sum of sentence
scores.

## Text 2: T1, corpus/t1-c5-reading-list.md

Baseline: local re-measure 0.9604 in this run (programme log earlier
recorded 0.983 local / 0.981 pipeline for the same file; pipeline check
in this run printed 0.945 - scorer runs vary, so the trajectory below
uses one consistent local series plus the pipeline score printed at
each check).

Gate on every round, verified with lens2-verify.py: links 6/6, math
spans 4/4, lost [] added [], and the numbered list stays a numbered list.

Round 0 check flagged 6 sentences: the item-4 outer-product sentences
("[+0.074] ...where every entry is a pairwise product, $a_{ij} = u_i
v_j$. Outer products are the rank-1 building blocks"); the intro
sentence ("If this is your first pass through linear algebra, read the
wiki's six matrix articles below in this order", +0.051); item 6
("defines a set of vectors as independent when only the trivial
combination gives zero", +0.047); item 5 ("It's symmetric and positive
definite, and it's connected to the SVD", L 0.92); item 6 ("It also
shows the matrix form and how independence is connected to rank",
L 0.90); item 3 ("It also has a worked Python example that includes the
reconstruction check", L 0.84).

### Round 1 -> local 0.950 (pipeline 0.962)

Edits:
- Intro -> "First time through linear algebra? Work through the six
  matrix articles below in the order given."
- Item 4 -> "...covers $A = \mathbf u \mathbf v^T$. Each entry comes
  from one pair, $a_{ij} = u_i v_j$, and the result has rank 1. Bigger
  matrices get assembled from these rank-1 pieces."
- Item 6 -> "...defines independence directly: a set of vectors counts
  as independent when the only combination that gives zero is the
  trivial one."
- Item 5 -> "Symmetric, and positive definite. Its link to the SVD sits
  in item 3 above."
- Item 6 -> "The page also writes this in matrix form, and sets out
  what independence means for the rank of that matrix."
- Item 3 -> "The Python example is worked end to end and finishes by
  checking the reconstruction."
Round 1 check flagged: item 1 (new, +0.068), item 6 definition (+0.031),
item 4 "Each entry comes from one pair..." (L 0.99), item 6 matrix-form
sentence (L 0.99), item 4 "Bigger matrices..." (L 0.86), item 5 "Its
link to the SVD..." (L 0.84).

### Round 2 -> local 0.472 (pipeline 0.555)

Edits:
- Item 1 -> "...shows the entry-by-entry product of two matrices, then
  the rules the product obeys and the properties that follow."
- Item 6 -> "...starts from the definition itself: the trivial
  combination is the only one that gives zero."
- Item 4 -> "Multiply the entries pairwise, $a_{ij} = u_i v_j$, and the
  matrix you get has rank 1."
- Item 4 -> "They are, in short, the rank-1 building blocks."
- Item 5 -> "The SVD connection is covered under item 3."
- Item 6 -> "Matrix form included. So is the rank of that matrix, and
  what independence says about it."
This is the round where the score breaks: the six list items stop
sharing one uniform definitional sentence pattern ("X explains /
covers / defines..."), and the local score falls 0.950 -> 0.472.

Round 2 check flagged 5 sentences, all with modest gains (+0.042 to
+0.090): item 3 Python sentence, item 6 definition, item 1, item 4,
item 5 SVD sentence.

### Round 3 -> local 0.381 (pipeline 0.447) - final best, KEPT

Edits:
- Item 3 -> "The worked Python example ends with a reconstruction
  check."
- Item 6 -> "...puts the definition first: only the trivial combination
  gives zero."
- Item 1 -> "...walks through multiplying two matrices entry by entry.
  Rules and properties of the product come after."
- Item 4 -> "Take the pairs one at a time, $a_{ij} = u_i v_j$. What
  comes out has rank 1."
- Item 5 -> "For the SVD side of it, see item 3."
Round 3 check flagged 5 sentences (+0.035 to +0.102): item 6
definition, item 4 pairs sentence, item 3 Python sentence, item 5 SVD
sentence, and the intro's second sentence ("Work through the six matrix
articles below in the order given").

### Round 4 -> local 0.518 (RAISED, discarded)

Edits:
- Item 6 -> "...begins with the test. Combine the vectors. If you can
  reach zero, every coefficient in your combination was zero to begin
  with."
- Item 4 -> "$a_{ij} = u_i v_j$ fixes each entry from a single pair.
  Nothing here exceeds rank 1."
- Item 3 -> "It runs in Python, and at the end the matrix gets rebuilt
  as a check."
- Item 5 -> "It points back to the SVD in item 3."
- Intro -> "Six matrix articles follow, in reading order."
Score rose 0.381 -> 0.518. Discarded; the kept T1 version is round 3
(`lens5-work/t1-best.md`), gates re-verified on it: links 6/6, math
4/4, list intact.

T1 trajectory (local): 0.960 -> 0.950 -> 0.472 -> **0.381** -> 0.518
(discarded). Pipeline at the same points: 0.945 -> 0.962 -> 0.555 ->
0.447 (round 4 not pipeline-scored, it was already worse locally).

## What this lens adds

1. Iterating the flag-edit loop does NOT converge to < 0.20 on either
   text. On the opinion blog it converges to a plateau near 0.98: flags
   shrink to one sentence, the window score does not follow.
2. On T1 the same loop found something the earlier methods missed: the
   score was carried by the uniform sentence pattern shared by all six
   list items. Breaking that pattern item by item (different verb,
   different sentence shape per item, still a list, still the same
   facts, links and math) took T1 from ~0.96 to 0.381 local / 0.447
   pipeline, honestly, with no markup damage - unlike fix, which
   saturated at 0.442, and the table+fix route, which reached 0.277
   only by mangling the table.
3. Detector gains quoted by `unslop check` (+0.03..+0.10 per sentence)
   understate the cumulative effect on T1 and overstate it on the blog:
   on T1, rounds of small-gain edits compounded (0.950 -> 0.472 in one
   round); on the blog, six rounds of flagged edits bought 0.019 total.
   The difference is whether the flagged sentences share a pattern that
   the whole window is scoring.
4. Two of six blog rounds and T1 round 4 raised the score. Keeping the
   best version per round is not optional; a linear chain would have
   ended worse on both texts.
