# Lens 7: sentence surgery on the best best-of-N fix output (course text, 0.270)

## First step (mandatory)
Read in full: ~/workspace/custom-skills/deslop-pipeline/SKILL.md and
~/workspace/deslop-program/lens5-surgery.md (the surgery method and its
round discipline), plus ~/workspace/deslop-program/lens5-bestofn.md for
the input's provenance.

## Task
Input: the run-5 fix output on bench-course-lesson-05 in
~/workspace/deslop-program/lens5-runs/ (local score 0.270, the lowest
gate-passing fix output in lens 5a; identify the exact file from the
lens5-bestofn report). Baseline text for gates: the original
bench-course-lesson-05 in ~/workspace/deslop-program/bench/.
Apply sentence surgery exactly as in lens 5c: `unslop check` flags,
edit ONLY flagged sentences, rescore after each round with the local
scorer (~/.local/bin/slop-detect), keep the best gated version, at
most 10 rounds. After the final rescore, run the mandatory slop-bank
pass on the output (read .agents/skills/slop-bank/references/
slop-examples.md in the bots-management working clone
~/workspace/mira-curriculum/bm; remove banked phrases and structure
announcements; standing rule 16: garbage is removed even if the
score rises, and no text is added, rewrite only).

## Hard gates (every kept version)
Links, math spans, code and list structure preserved vs the baseline
(verify with ~/workspace/deslop-program/lens2-verify.py and
preserve_gate.py where applicable); word-count ratio within
0.90-1.10 of the fix output you started from; no added text beyond
rewriting flagged sentences.

## Access (card-free only)
Local scorer and files on this VM; unslop fix/check via hetzner SSH
(ssh -F /home/hatch/.ssh/config hetzner) if needed. No local fetches
to arbitrary domains, no browser.

## Deliverable
Report at ~/workspace/deslop-program/lens7-surgery-course.md: round
by round scores (local), the final best gated score, gate results,
and whether the fix-then-surgery chain crosses 0.20 on this second
text. Best version saved as
~/workspace/deslop-program/lens5-work/course270-surgery-best.md.
Append the summary to ~/workspace/deslop-program/STATE.md as the next
A-entry.
