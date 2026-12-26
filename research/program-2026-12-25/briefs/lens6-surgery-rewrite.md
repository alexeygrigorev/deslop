# Lens 6a: sentence surgery on the rewritten T1 (26 Dec 2026)

Access route: ssh hetzner with -F /home/hatch/.ssh/config (unslop check there), editing and scoring on this VM with ~/.local/bin/slop-detect. No local per-site fetches, no browser, no approval-raising commands. Plain ssh may fail after the VM replacement; always use ssh -F /home/hatch/.ssh/config and scp -F /home/hatch/.ssh/config.

Input: ~/workspace/deslop-program/lens5-work/t1-rewrite.md (Alexey-ordered full rewrite of the reading list, local baseline 0.935). Target: below 0.20.
Hard gates on every kept version: the numbered list stays a numbered list with the same 6 items; all 6 links and all 4 math spans verbatim; the concrete facts of the rewrite stay (entry formula, five ways, properties list, stepper, square-root eigenvalues line, rank condition). A version failing any gate is discarded whatever its score.
Method: the lens 5c loop - unslop check, edit ONLY flagged sentences, rescore, keep the best version each round, up to 8 rounds. Report per-round scores and edits in ~/workspace/deslop-program/lens6-surgery.md; append a summary line to STATE.md (next free A-number). Save the best gated version as ~/workspace/deslop-program/lens5-work/t1r-surgery-best.md.
