# Lens 9: rewriter training stage 2 - target production on PGX (GPU hours not spared)

## First step (mandatory)
Read in full: ~/workspace/custom-skills/deslop-pipeline/SKILL.md,
~/workspace/deslop-program/lens3-training.md (the costed plan),
~/workspace/deslop-program/lens5-training-stage1.md (stage 1 results:
gates ready, cloud-fix yield 0 of 7, fix expands ~15%),
~/workspace/deslop-program/preserve_gate.py and
~/workspace/deslop-program/bench-tiers.md (locked tier is RESERVED
for final go/no-go only; production runs on fresh texts and the
working tier).

## Standing change (Alexey, 26 Dec 2026)
GPU hours are NOT spared: the earlier 20 GPU-hour hard stop no
longer applies. Spend what the route needs; report hours used.

## Task
Produce SFT target pairs by the local PGX route from lens 3:
1. Build the source corpus: 2,000-5,000 fresh AI-voice texts (the
   fleet-1000 corpus on hetzner plus new generations if needed;
   genres mirroring bench/). Score them with the local scorer;
   keep sources above 0.75.
2. Target production on pgx1/pgx2: best-of-N sampling from the
   local models available there (the r2 deslop model route from
   lens 3 and/or the base Qwen with the fix prompt), every sample
   through preserve_gate.py with the score bar at 0.18, plus the
   length-repair step stage 1 called for (fix-style expansion is
   the known failure; targets must sit in the 0.90-1.10 length
   corridor vs their source).
3. GO/NO-GO CHECKPOINT after the first 500 sources are processed:
   if the gated yield is below 5%, stop, write the report with the
   numbers and do not burn more hours; if at or above 5%, continue
   to the full corpus.
4. Output: pairs.jsonl (source, target, source score, target score,
   gate results) in ~/workspace/deslop-program/gold-stage2/, plus
   the yield table per genre.
Do NOT run the SFT itself in this stage; it starts after the pair
yield is reported.

## Hard rules
Standing rule 16: no text added to targets beyond rewriting; garbage
phrases from the slop bank must not appear in targets (run the
slop-bank pass on a sample of targets and report hits).
Locked test tier (20 texts) is never used for production or tuning.

## Access (card-free only)
PGX boxes via ssh -F /home/hatch/.ssh/config pgx1 / pgx2 (GPU work
belongs there); hetzner via the same config for the fleet corpus;
local scorer ~/.local/bin/slop-detect on this VM or the pgx2
container scorer, state which one decided. No local fetches to
arbitrary domains, no browser.

## Deliverable
Report at ~/workspace/deslop-program/lens9-rewriter-stage2.md:
yield per stage, GPU hours used, checkpoint verdict, pair count,
sample pairs. Append the summary to
~/workspace/deslop-program/STATE.md as the next A-entry.
