Task: pipeline iteration experiments for the deslop programme.
Access routes (only these): local files in ~/workspace/deslop-program; ssh -F /home/hatch/.ssh/config hetzner (unslop is set up there in ~/deslop/unslop with a logged-in claude CLI; the pgx2 service stack is up). No web fetches, no browser.
Read ~/workspace/deslop-program/STATE.md first. A separate chain (A4) is already running unslop rewrite v4 and fix on T1 on hetzner with outputs /tmp/c5-v4.md and /tmp/c5-fix.md; do not touch those files, use lens2- prefixed names for yours.
Experiments (log every score in ~/workspace/deslop-program/lens2-pipeline-log.md, with the exact command and the output file for each):
- On T2 (corpus/t2-benchmark-post-v1.md) and T3 (corpus/t3-workshop-article.md): unslop check (baseline), then rewrite v3, then check again; then a second rewrite v3 pass on the rewrite output, then check again.
- On T1: chained passes only (rewrite v3 on the A3 output, which is the current corpus file), check after each pass, up to 3 passes or until the score stops falling.
- For every output, verify mechanically that links and math spans survive (diff the link targets and $...$ spans against the input) and note any loss.
Copy the corpus files to hetzner yourself. Report back: the log path, the best score per text, and which chain got furthest.
