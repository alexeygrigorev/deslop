# Lens 8: full measured chain on a fresh near-1.0 text (skill verification run)

## First step (mandatory)
Read in full: ~/workspace/custom-skills/deslop-pipeline/SKILL.md,
~/workspace/deslop-program/lens7-surgery-course.md (the chain that
crossed 0.20), ~/workspace/deslop-program/lens2-pipeline-log.md
(fix behaviour) and ~/workspace/deslop-program/lens5-surgery.md.

## Task
Text: bench-blog-opinion-04 in ~/workspace/deslop-program/bench/
(local baseline 1.000; only a single fix ran on it in stage 1,
scoring 0.854; no surgery or bank pass has touched it).
Run the full chain in order, measuring with the local scorer
(~/.local/bin/slop-detect) at every step:
1. unslop fix (hetzner route, detached nohup in ~/deslop/unslop,
   input synced there; fetch the output back).
2. Sentence surgery on the fix output (lens 5c discipline: flagged
   sentences only, rescore per round, keep best gated, max 10 rounds).
3. Mandatory slop-bank pass on the surgery output (bank at
   ~/workspace/mira-curriculum/bm/.agents/skills/slop-bank/references/
   slop-examples.md; standing rule 16: garbage removed even if the
   score rises; rewrite only, no text added).
Gates at every kept step (lens2-verify.py + preserve_gate.py vs the
original): links, math, code, list structure preserved; coverage
at least 0.98; report the length ratio vs the original honestly
(fix expands; do not hide it).

## Access (card-free only)
Local files and scorer on this VM; hetzner via
ssh -F /home/hatch/.ssh/config hetzner for unslop. No local fetches
to arbitrary domains, no browser.

## Deliverable
Report at ~/workspace/deslop-program/lens8-fullchain-fresh.md: the
score at every step (original, fix, each surgery round, bank pass),
gate results, final verdict on whether the chain takes a fresh
1.000 text below 0.20 honestly. Best version saved as
~/workspace/deslop-program/lens5-work/blogop04-chain-best.md.
Append the summary to ~/workspace/deslop-program/STATE.md as the
next A-entry.
