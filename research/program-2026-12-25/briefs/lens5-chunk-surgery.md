# Lens 5c: detector-guided iterative sentence surgery (new attempt, 26 Dec 2026)

Access route: ssh hetzner (unslop check there) for flags; editing and scoring on this VM with ~/.local/bin/slop-detect. No local per-site fetches, no browser, no approval-raising commands.

Fact base: unslop check flags individual sentences, but nobody ever iterated edit-flagged-sentence -> rescore -> repeat on one saturated text. Lens 1: the score is a max over chunks; for a ~200-word text the whole text is one window, so every flagged sentence matters.

Task:
1. Text: bench-blog-opinion-01 (baseline 1.000, ~200-250 words) in ~/workspace/deslop-program/bench/.
2. Run unslop check, list flagged sentences. Edit ONLY flagged sentences by hand (vary length, concrete verbs, drop polished parallel structure; keep every fact, keep paragraph structure). Rescore. Repeat the loop up to 6 rounds, scoring after each round, keeping the best-scoring version each round.
3. Also apply the same loop to T1 (corpus/t1-c5-reading-list.md) for up to 4 rounds, with the hard gate: all 6 links and 4 math spans verbatim, list stays a list.
4. Report per-round scores and the exact edits in ~/workspace/deslop-program/lens5-surgery.md; append a summary line to STATE.md attempts log (next free A-number). Headline: lowest score reached per text and at which round.
All rounds are the task; a round that raises the score is data, not a stop.
