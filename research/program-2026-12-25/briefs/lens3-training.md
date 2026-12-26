Task: training assessment for the deslop programme: can a trained rewriter reach below 0.20 where prompting pipelines stall?
Access routes (only these): local files in ~/workspace/deslop-repo and ~/workspace/deslop-program; ssh -F /home/hatch/.ssh/config to pgx1 and pgx2 (the deslop work lives in ~/deslop on pgx1; unslop service and base Qwen are on pgx2). No web fetches, no browser.
Read ~/workspace/deslop-program/STATE.md, then inventory: ~/deslop on pgx1 (data, data_gold, scripts/build_sft.py, build_dpo.py, deslop_gated.py, logs), the recorded results (15 Dec: 240 texts, input slop 0.76 avg, base Qwen rewrite 0.77, deslop r2 0.43, Cadence-9B 0.42), and ~/workspace/deslop-repo/data_gold.
Write ~/workspace/deslop-program/lens3-training.md with:
1. What training data exists (pairs, sizes, how built), and what a run at the < 0.20 target would need.
2. The concrete training plan: base model, method (SFT/DPO), data build, GPU placement and hours on pgx1/pgx2, and the conflicts with what is running there now (Glimmer serving on pgx1:8003, the GLM 127-case bench run, base Qwen on pgx2:8006, unslop-srv on pgx2:8010).
3. If the existing deslop r2 model can be served or run as-is, run it on T1 (corpus/t1-c5-reading-list.md) and score its output with the local scorer (~/.local/bin/slop-detect on this VM) and record the number; if it cannot be run, say exactly what blocks it.
Report back: the file path, the r2-on-T1 score if you got one, and your costed recommendation.
