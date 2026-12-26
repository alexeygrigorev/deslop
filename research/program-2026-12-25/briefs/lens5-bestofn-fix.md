# Lens 5a: best-of-N unslop fix (new attempt, 26 Dec 2026)

Access route: ssh hetzner only (unslop runs there: cd ~/deslop/unslop && uv run unslop ...). Local scorer on this VM: ~/.local/bin/slop-detect. No local per-site fetches, no browser, no approval-raising commands.

Fact base: lens 2 measured large run-to-run variance in `unslop fix` on the same text (bench-email-newsletter-02: plain fix 0.753 vs surface-arm fix 0.609). Best-of-N was never run systematically.

Task:
1. Take bench-course-lesson-05 (~/workspace/deslop-program/bench/, baseline 0.613, single fix best 0.204) and T1 (~/workspace/deslop-program/corpus/t1-c5-reading-list.md, baseline 0.983, single fix 0.442).
2. Run `unslop fix` 6 independent times on each text (fresh output file per run, on hetzner). Score every output with the local scorer (copy outputs back) AND verify preservation: all links and math spans of the input present verbatim in the output; word count within 0.85-1.20 of input. Discard outputs failing preservation.
3. Report every run's score in ~/workspace/deslop-program/lens5-bestofn.md and append a summary line to ~/workspace/deslop-program/STATE.md attempts log (next free A-number). Headline: lowest passing score per text, and whether any run crossed below 0.20.
Do not stop after the first run whatever it scores. All 12 runs are the task.
