# Lens 11: consolidate the whole deslop programme into one place

## First step (mandatory)
Read in full: ~/workspace/custom-skills/deslop-pipeline/SKILL.md and
~/workspace/deslop-program/lens10-data-inventory.md (the map of
everything that exists and where).

## Task (Alexey, 26 Dec 2026: save all of this in one place)
The one place is the deslop repo (github alexeygrigorev/deslop),
folder research/program-2026-12-25/ (it already holds the 25 Dec
snapshot, commit 104d665; local clone ~/workspace/deslop-repo).
Bring it to the current, complete state:

1. Copy from ~/workspace/deslop-program/: STATE.md (current),
   ALL lens reports (lens1 through lens10, lens5-* and lens6-* and
   lens7/lens8/lens9 reports as they land), bench/ (60 texts),
   bench-tiers.md, bench1000/ (Mira's 143 + INDEX-mira.md),
   corpus/ (T1-T3), variants/, gold-stage1/ results, gold-stage2/
   sources, the programme scripts (preserve_gate.py,
   surface_normalize.py, lens2-verify.py) and briefs/.
2. The fleet 891 texts: pull them from hetzner
   /home/alexey/deslop-bench1000/ into bench1000/fleet/ with their
   per-model INDEX files, so the full 1,034-text corpus sits in
   the repo.
3. Big artefacts that cannot live in git (the PGX datasets:
   35,640 scored human targets, the 43k human pool, the five SFT
   datasets, trained model weights; the detector model weights on
   hetzner and pgx1) are NOT copied. They get exact pointers
   (host, path, size, what it is) in the index, taken from the
   lens 10 inventory.
4. Write research/program-2026-12-25/README.md as the single
   index: what the programme set out to do, the method that works
   (fix, then surgery, then the slop-bank pass, with the measured
   results per text), the detector results (incumbent 28/66 on the
   frozen suite, ours 66/66, with report paths in bots-management),
   standing rule 16, the closed routes, and a map of every folder
   and every external pointer. Someone opening this folder cold
   must be able to find everything from the README alone.
5. Commit and push to the deslop repo main. Verify with git log
   and a clean git status, and report the commit hash.

## Access (card-free only)
Local filesystem; hetzner via ssh -F /home/hatch/.ssh/config
hetzner; git push to our own repo. No browser, no fetches to
arbitrary domains.

## Deliverable
A short completion report to Mira's chat: commit hash, folder
tree summary, total size added, and anything that could not be
copied (with the reason). Append the summary to
~/workspace/deslop-program/STATE.md as the next A-entry.
