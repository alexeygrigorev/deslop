# Lens 5b: multi-model rewrite candidates, then fix on the best (new attempt, 26 Dec 2026)

Access route: ssh hetzner (claude CLI there) and ssh pgx1 (Glimmer endpoint http://100.94.38.85:8003/v1/chat/completions, model muse-glimmer-1.5, call from pgx1 itself over ssh). Local scorer: ~/.local/bin/slop-detect. No local per-site fetches, no browser, no approval-raising commands.

Fact base: every rewrite tried so far was unslop's own rewrite v3/v4. No external model rewrite with an explicit human-style brief (vary sentence length hard, concrete words, no polished triads, keep all facts and the list structure, never flatten lists) was ever scored.

Task:
1. Texts: bench-blog-opinion-01 (baseline 1.000) and bench-linkedin-post-01 (baseline 0.999) in ~/workspace/deslop-program/bench/.
2. For each text produce 3 rewrite candidates: (a) Glimmer on pgx1 with the human-style brief above, (b) claude CLI on hetzner with the same brief, (c) claude CLI on hetzner with a different brief: rewrite as a practitioner telling a colleague, first person where natural, same facts. Score all 6 candidates locally.
3. Run `unslop fix` (on hetzner) once on the best candidate per text, score, verify facts/links preserved against the original.
4. Report all scores in ~/workspace/deslop-program/lens5-multimodel.md and append a summary line to STATE.md attempts log (next free A-number).
All candidates are the task; do not stop at the first good or bad score.
