# Lens 6c: deslop r2 model as gated candidate generator on the rewritten T1 (26 Dec 2026)

Access route: ssh pgx2 with -F /home/hatch/.ssh/config (the r2 model lives there, see lens3-training.md for how it was served: container deslop-vllm-r2, port 8003). Scoring on this VM with ~/.local/bin/slop-detect. No local per-site fetches, no browser, no approval-raising commands.

Input: ~/workspace/deslop-program/lens5-work/t1-rewrite.md (local baseline 0.935). Target: below 0.20.
Background: lens 3 ran the existing deslop r2 on the OLD T1: best-of-4 scored 0.068 locally but every sample stripped all links and math. This time the gates decide, not the score.
Hard gates: numbered list stays a list, same 6 items; all 6 links and all 4 math spans verbatim in the output; concrete facts preserved (entry formula, five ways, properties, stepper, square-root eigenvalues, rank condition). Any sample failing a gate is rejected and reported as rejected.
Task: serve r2 as lens 3 did, sample 8 rewrites of the input at the historical settings (temperature 0.8, min_p 0.05), score each locally, gate each, report all 8 (score + gate result) in ~/workspace/deslop-program/lens6-r2.md; append a summary line to STATE.md (next free A-number). Save the best PASSING sample as ~/workspace/deslop-program/lens5-work/t1r-r2-best.md; if none passes, say so plainly. Stop the r2 container when done; leave base Qwen (8006) and unslop-srv (8010) running.
