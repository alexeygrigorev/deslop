# Lens 6b: multi-model human-style rewrites of the rewritten T1, then fix (26 Dec 2026)

Access route: ssh hetzner with -F /home/hatch/.ssh/config (claude CLI and unslop there), ssh pgx1 with the same -F flag (Glimmer endpoint http://100.94.38.85:8003/v1/chat/completions, model muse-glimmer-1.5, call from pgx1 itself). Scoring on this VM with ~/.local/bin/slop-detect. No local per-site fetches, no browser, no approval-raising commands.

Input: ~/workspace/deslop-program/lens5-work/t1-rewrite.md (local baseline 0.935). Target: below 0.20.
Hard gates: numbered list stays a list, same 6 items; all 6 links and 4 math spans verbatim; concrete facts preserved (entry formula, five computation ways, properties, stepper, square-root eigenvalues, rank condition).
Task: produce 4 rewrite candidates of the input: (a) Glimmer with a brief to write like a person explaining to a colleague, uneven sentence lengths, plain words; (b) claude CLI on hetzner, same brief; (c) claude CLI, different brief: terse wiki editor, shortest sentences that keep every fact; (d) Glimmer, brief (c). Score all 4 locally, discard gate failures, run unslop fix once on the best candidate, score again. Report every score in ~/workspace/deslop-program/lens6-multimodel.md; append a summary line to STATE.md (next free A-number). Save the best gated final as ~/workspace/deslop-program/lens5-work/t1r-multimodel-best.md.
