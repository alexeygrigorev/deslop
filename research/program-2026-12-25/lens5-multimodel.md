# Lens 5b: multi-model rewrite candidates, then fix on the best (26 Dec 2026)

Question: every rewrite tried before was unslop's own rewrite v3/v4. Does an external
model rewrite with an explicit human-style brief do better, and does `unslop fix`
on the best external candidate beat fix on the raw text?

Texts (local scorer ~/.local/bin/slop-detect, baselines re-measured on the full bench files):
- bench-blog-opinion-01: baseline 1.000
- bench-linkedin-post-01: baseline 0.999

Candidates scored on the body text (bench header lines Genre/Topic/Prompt stripped).
Files in ~/workspace/deslop-program/lens5/.

## Candidates

Brief A (human style): vary sentence length hard, concrete words, no polished triads,
keep all facts and the list structure, never flatten lists, no new facts, output only the text.
Brief B (practitioner): rewrite as a practitioner telling a colleague, first person where
natural, same facts, same structure rules.

| Text | (a) Glimmer, brief A | (b) Claude, brief A | (c) Claude, brief B |
|---|---|---|---|
| blog-opinion-01 (1.000) | 1.000 | 0.947 | 0.998 |
| linkedin-post-01 (0.999) | 0.999 | 0.991 | 0.999 |

Best candidate per text: Claude with brief A, both times, and only just
(opinion 0.947, linkedin 0.991). The practitioner brief gave no gain.
Glimmer's candidates scored at baseline: its rewrite chops the text into short
uniform sentences, and the detector reads that as the same surface.

Glimmer access note: a default call to the pgx1 endpoint burned the whole token
budget on reasoning (8192 reasoning tokens, finish=length, empty content).
With reasoning_effort=low the same prompts finished normally (296-389 reasoning
tokens) and produced the candidates above.

## Fix on the best candidate

| Text | Best candidate | After unslop fix | Lens 2 fix on raw text (for comparison) |
|---|---|---|---|
| blog-opinion-01 | 0.947 | 0.486 | 0.522 |
| linkedin-post-01 | 0.991 | 0.633 | 0.665 |

Fix runtime under heavy parallel load from other programme workers:
opinion 1136 s (36% of words changed), linkedin 2694 s (42% changed).

## Preservation check

Verified by reading each candidate and each fix output against the original:
- blog-opinion-01: all facts kept in all 3 candidates and in the fix output
  (TV/internet/tablet/MOOC did not replace teachers, scepticism reasonable,
  same content to everyone, textbook/video limits, AI explains ten ways at your
  pace in your language at 3 a.m. for almost no cost, teachers stay and their job
  changes to motivating/mentoring/noticing life vs algebra, lecture to machines,
  avoid-thinking risk, bans/surveillance teach resentment, redesign assignments,
  teach critical and open use, one-size-fits-all now has a choice, institutions
  that thrive). No links or math in the source text.
- linkedin-post-01: all facts kept in all 3 candidates and in the fix output
  (three years ago, broke every day, millions of records with no manual
  intervention, lessons no tutorial taught, the three lessons with the bold
  numbered list structure intact, validation in every step, 2 a.m. debugging,
  the runbook, tools change yearly, discipline/clarity/respect, the closing
  comment invitation, all three hashtags). Lesson headings are paraphrased
  in the Claude candidates and the fix output, substance unchanged. No links
  or math in the source text.

## Verdict

An external human-style rewrite is a weak pre-step, not a route. On its own it
moves a saturated text by at most 0.053 (Claude brief A on opinion). Fix on top
of it lands modestly below fix on the raw text on both texts (0.486 vs 0.522,
0.633 vs 0.665), so the combination is the best honest chain measured on these
two texts, but it is nowhere near the 0.20 threshold. Neither Glimmer nor the
practitioner voice changes the detector's reading in any material way.
