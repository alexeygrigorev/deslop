# Detectors

## What we use

`stylint --slop`: VoightKampffLabs/voi-slop-detect-380M at revision a109d591 (pinned), quantized ONNX on CPU; document score = max over 510-token chunks. A torch rebuild runs on the GPU for bulk work (`scripts/gpu_score.py`, bf16 Pearson 0.9995 vs the CPU scorer). Limits: see [findings.md](findings.md).

## Commercial detectors (2026-12-11)

| Detector | Price | Notes |
|---|---|---|
| Pangram | API $0.05 per 100 words; $20/mo individual, $65 pro | Powers Substack's reader scans; widely seen as the most accurate; also trained on humanizer output |
| GPTZero | Paid plans and API | Popular with teachers; reported false positives; Superhuman (Grammarly) agreed to acquire it (Jun 2026, per search summary) |
| Originality.ai | $14.95/mo Pro | Used by SEO and content clients; reports of more false positives after an update |
| Sapling, Copyleaks, Winston AI | API plans | Not evaluated |

Prices and claims from `research/ai-slop-demand.md`; verify before buying.

## Treg

The team's tool catalog (`treg`, 4,300+ routed tools, on Hetzner) has no AI-text detector: searches for GPTZero, Pangram, Originality, Sapling, Copyleaks, Winston and "humanize" return nothing (2026-12-11). The closest matches are generic "AI judge" tools (`openrouter.ai-judge.decide`, $0.0005/call), which are LLM deciders, not detectors.

## How we may use them

Only as a second opinion in our own evaluation, to check that fixes generalize beyond one detector (e.g. score a held-out sample with Pangram's API before and after the highlighter's fixes). Never as an optimization target in the product, consistent with [positioning.md](positioning.md). Buying API credits is Alexey's call.
