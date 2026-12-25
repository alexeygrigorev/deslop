# Deslop programme data, 25 Dec 2026

Working data of the programme that builds one skill taking a text with slop score near 1.0 to below 0.20 (owner: Mira, instruction from Alexey 25 Dec 2026).

- STATE.md: the attempts log and current state, the single source of truth.
- lens1-detector.md: detector science and false positives.
- lens2-pipeline-log.md: pipeline iteration chains on the test corpus.
- lens3-training.md: the existing models inventory and the bounded training plan.
- lens4-craft.md: the formatting hypothesis tests.
- GEN1000-SPEC.md: the 1000-text multi-model generation spec.
- bench60/: the first 60 generated bench texts with per-half indexes and scores.
- corpus3/: the three original test texts (T1 reading list, T2 benchmark post, T3 workshop article).
- variants/: the T1 formatting variants with scores.
- surface_normalize.py: the mechanical surface pass (list flattening removed 25 Dec on Alexey's instruction; he likes lists).

Pending: bench1000/ (1000 texts from seven models plus Mira's own 143) lands here when the generation fleet finishes and the files are synced and scored; the per-model baseline comparison goes with it.
