# Lens 5d: bounded training attempt, stage 1 - gates and gold data (26 Dec 2026)

Access route: ssh hetzner (unslop fix runs there), ssh pgx1 and ssh pgx2 for GPU-side work. Local scorer on this VM: ~/.local/bin/slop-detect. No local per-site fetches, no browser, no approval-raising commands.

Authorization: Alexey's original deslop task (25 Dec 2026) already authorized training a new model if needed. This attempt is bounded by the lens 3 plan: hard stop 20 GPU-hours total, go/no-go measured only on the locked bench tier. Nobody needs to ask Alexey anything.

First step: read ~/workspace/deslop-program/lens3-training.md in full and follow it.

Stage 1 scope (this brief):
1. Split the bench 60 (~/workspace/deslop-program/bench/) into the locked test tier (20 texts, 2 per genre, never trained on) and the working tier (40) exactly as lens 3 specifies. Write the split to ~/workspace/deslop-program/bench-tiers.md.
2. Implement the deterministic preservation gates lens 3 requires: exact link and math-span preservation, coverage check, length ratio 0.90-1.10, stylint pass. A pair whose target fails any gate is rejected, no exceptions. Save the gate script in ~/workspace/deslop-program/ and test it on the known bad case: the deslop r2 sample that scored 0.068 while stripping all links and math must FAIL the gate.
3. Build gold pairs from the working tier: run the settled pipeline (unslop fix, single pass) on each working-tier text, keep only outputs passing every gate AND scoring below 0.18. Record yield honestly (expected 10-30%).
4. Report in ~/workspace/deslop-program/lens5-training-stage1.md: tier split, gate test result, pairs built and yield, GPU-hours used so far, and the exact next step (bench-train corpus build) with its estimate. Append a summary line to STATE.md attempts log (next free A-number).
Do NOT start SFT in this stage. If a step blocks, record the blocker with evidence in the report and continue with the steps that do not depend on it.
