# deslop

Goal: a local model that takes a draft (often AI-written) and returns the same content as well-written text that scores low on the stylint slop detector. Usage target:

```bash
deslop draft.md > clean.md      # rewrite, score with stylint --slop, keep the best of N
```

Target (Alexey, 2026-12-10): output below 0.2 slop score, in his voice. Gate: `stylint --slop` below 0.18 for posts, emails and social copy, and below 0.35 for factual pages. No new plain-`stylint` violations, and no lost or invented facts.

Inspiration: Cadence-9B by Abhishek Eswaran (https://newmeasure.ai/research/cadence-9b, model `abhisheke203/cadence-9b`, CC BY-NC, so we only use it as a baseline, never ship it).

Files:

- `PLAN.md`: the plan and the decisions behind it.
- `docs/product/`: positioning (natural writing, not detector evasion; highlighter is the main feature), findings, market, detectors.
- `STATUS.md`: current status and next step of every workstream, and how to resume. Start here.
- `FEEDBACK.md`: Alexey's judgments on outputs and the lessons for the model (machine copy: `data_gold/alexey_marks.jsonl`).
- `LOG.md`: dated log of every step, command and result. Append, never rewrite.
- `scripts/`: everything that runs (data build, training, eval, CLI).
- `data/`, `runs/`, `models/`: local only, git-ignored. The real copies live on pgx2 in `~/deslop`.

## Hardware

- `pgx2` (ThinkStation PGX, GB10, 121 GB unified memory, aarch64): training box. Work dir `~/deslop`.
- `pgx1`: same hardware. Used for baseline inference and data generation while pgx2 trains.
- Connection details: bots-management `.agents/skills/pgx-boxes/SKILL.md`.
- GLM 5.3 Flash normally runs across both boxes (`pgx-glm53-flash`). It is stopped for this project, with restart policy set to `no`. Bring it back with `docker start pgx-glm53-flash` on both boxes.

## Slop scorer

`stylint` from https://github.com/alexeygrigorev/stylint, installed with the `slop` extra in `~/deslop/stylint/.venv` on pgx2. The detector is `VoightKampffLabs/voi-slop-detect-380M@a109d591b8b62541f362d873765900380b2bd0ea` (pinned). The document score is the max over 510-token chunks. Short texts are noisy, so judge whole posts.

## Moving files between the boxes

The laptop route is slow (~3 MB/s). pgx2 can SSH to pgx1 over the direct link with a dedicated key: `ssh -i ~/.ssh/id_ed25519_pgx1 10.77.53.1` (pgx1 is 10.77.53.1, pgx2 is 10.77.53.2). A 19 GB model copies in about 1 minute: `sudo tar -C SRC -cf - DIR | ssh -i ~/.ssh/id_ed25519_pgx1 10.77.53.1 "tar -C DST -xf -"`. The key is labelled `deslop pgx2->pgx1` in pgx1's `~/.ssh/authorized_keys`; remove that line to revoke it.
