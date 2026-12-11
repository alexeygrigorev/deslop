# Findings

What the experiments of 2026-12-10/11 taught us. Numbers are from the stylint slop detector (voi-slop-detect-380M, pinned), best of 4 samples unless noted. Details and dates in `LOG.md`.

## About the detector

- It rewards flat, transactional text. A rewrite of the "When Should Your AI Agent Ask for Help?" post dropped from 0.99 to 0.23 by removing its argument and turning into an event listing; Alexey: "too transactional and boring". A low score is not good writing.
- It can be gamed by cosmetic edits: dropping a final period lowered a score. Such edits are now rejected.
- It is noisy on short text. Posts under ~150 words barely move with real edits (a 120-word post: 0.986 original, 0.946 with flagged spans edited, 0.957 rewritten), and single fixes can swing 0.5+.
- The document score is the worst 510-token chunk. In long texts several chunks sit near 1.0, so one fix never moves the document score; measure per window instead.
- No single stylint rule moves it: injecting one violation into human text changes the score no more than a neutral sentence (+0.010). Fixing rules in AI text helps only for dash parentheticals (0.052), meta framing (0.031) and label colons (0.014). stylint rules and the detector catch different things.
- Alexey's English voice-note transcripts score 0.006-0.024, the lowest of anything measured, but they are speech, not written prose, so they are not a voice target (Alexey, 2026-12-11). His published Substack posts score a median 0.67 (edited AI drafts).

- Human baseline, Simple English Wikipedia (2022-03-01 dump, pre-ChatGPT; same corpus as Alexey's minsearch/sqlitesearch benchmarks, which use a 2026 dump): 2,000 article leads (~300 words) score median 0.033, 78% below 0.2, 10% above 0.33, 2% above 0.5; 2,000 single paragraphs median 0.080, 71% below 0.2. So about 1 in 4 human-written encyclopedic texts lands above 0.2; the highest are template-like biography and media leads ("(born ...) is a former American ... best known for ..."). A score above 0.2 alone does not prove AI writing.
- The same baseline shows which catalog regexes are not AI tells: on human wiki prose the 461 regex patterns fire 35.8 times per 1k words (our AI drafts: 83/1k). `tables`, `contraction`, `smart-quotes`, `en-dash`, `very`, `semicolon`, `rule-of-three-rhythm` and `banned-word` fire as often or more on human prose, so they are house-style rules, not tells. Strong ratios (AI vs wiki): `prose-question` 53x, `em-dash` 8x, `exclamation-marks` 6x, `casual-filler-added` 5x (bold, italic, bare URLs and emoji bullets are format/genre differences). Calibration: `data_local/simplewiki/tell_calibration.json`; AI side is only 25 drafts (6k words), so ratios are rough.

- The detector reacts mostly to commas (2026-12-12). Stripping commas takes unslop-write-v3 finals from median 0.30 to 0.03 and Alexey's own pre-2023 passages from 0.058 to 0.003. More commas -> higher score: v4 drafts (5-7 commas per 100 words) scored worse than v3 (3.5-5.6). Alexey's pre-2023 writing uses fewer commas, which is also what the voice-trained models learned (FEEDBACK.md 2026-12-12). So 'below 0.2' on clean drafts is largely a comma-count question.

## About rewriting models

| Model | Prose median | Frontier median | Facts kept | Note |
|---|---|---|---|---|
| Base Qwen3.5-9B | 0.897 | 0.894 | 1.00 | copies the draft |
| Cadence-9B (third party) | 0.385 | 0.350 | 0.73 / 0.57 | drops content |
| SFT r1 | 0.722 | 0.476 | 0.80 / 0.67 | copies the draft |
| SFT r2 | 0.332 | 0.367 | 0.31 / 0.45 | invents content |
| DPO r1 | 0.538 | 0.484 | 0.80 / 0.68 | closest to Alexey's voice (blind judge 17/20 vs Cadence) |
| SFT r4 | 0.333 | 0.408 | 0.50 / 0.53 | runs long, adds small invented opinions |

- Training pairs made by having a model "slopify" human text teach invention when the draft summarizes the target (r2). Faithful drafts and a facts filter fix most of it.
- Whole-post rewriting drops substance and invents details; low scores often come from that.
- A model trained on whole drafts invents freely when given one paragraph.
- Local span edits keep most of the author's text, but the first fixer's splicing corrupted text (doubled words, broken grammar in 89/154 posts), and the detector scores broken text as human, so its 0.607 -> 0.122 on pipeline posts is not valid. In a blind Claude judgement on 25 texts, Claude applying blader/humanizer beat it 25/25 on overall quality; on Alexey's short posts the near-unchanged original usually won. Every edit needs a fluency and meaning gate.
- The detector also rewards broken text: grammar errors and doubled words lower the score.
- A base-model quality judge is too lenient (accepted "Every new agent session starts from zero." -> "Each agent session is completely independent from other sessions.").

## About data and evaluation

- The eval set needed filtering: many podwiki pages are metadata lists, and some writing-assistant units are planning notes, not posts.
- A names/numbers/links fact check misses dropped ideas; it needs a content-coverage judge.
- Fact checks must normalize ("two" = "2", case).
- Posts must have no markdown.

## About process

- Read outputs, not only numbers (Alexey, 2026-12-10).
- Pre-clean tells that come from the source (e.g. "Lightning Lesson on Maven" framing) before deslopping.
