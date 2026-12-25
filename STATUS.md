# Status

Snapshot of every workstream: goal, status, latest numbers, where things are, next step. Updated as work lands; `LOG.md` has the full history. Last update: 2026-12-25 03:15 CET. Start with "Current state (2026-12-25)" at the end.

Use cases (Alexey, 2026-12-11), which decide what gets built: 1) social media on autopilot that doesn't look like slop, 2) help with Substack content. See `docs/product/use-cases.md`. Goal (Alexey, 2026-12-11 17:30, /goal): "make it possible to use unslop to write posts in my voice, no ai tells and to pass Alexey's review without rewriting - with the north star goal of less than 0.2 slop score". Success is measured by Alexey's verdicts and blind judgements; the slop score below 0.2 is a proxy and a guardrail (Alexey, 2026-12-11). Original goal (Alexey, 2026-12-10): a deslop model that outputs text below 0.2 on the stylint slop detector, in Alexey's voice. Since 2026-12-11 also: a highlighter that marks AI-giveaway phrases whose fix gives an immediate score drop, and one place (`catalog/`) with all deslop knowledge.

## Results so far

Best-of-4 on held-out drafts; "prose" = the 33 eval inputs that are prose and score >= 0.5; "frontier" = 29 drafts written by Claude Opus. Facts = share of names, numbers and links kept (`common.fact_keep`). Exact CPU scorer.

| Model | Prose median | Prose < 0.2 | Frontier median | Frontier < 0.2 | Facts (prose/frontier) | Note |
|---|---|---|---|---|---|---|
| Base Qwen3.5-9B | 0.897 | 0/33 | 0.894 | 0/29 | 1.00 / 1.00 | |
| Cadence-9B (third party, CC BY-NC) | 0.385 | 14/33 | 0.350 | 8/29 | 0.73 / 0.57 | drops content |
| SFT r1 | 0.722 | 1/33 | 0.476 | 0/29 | 0.80 / 0.67 | copies the draft |
| SFT r2 | 0.332 | 8/33 | 0.367 | 3/29 | 0.31 / 0.45 | invents content, rejected |
| DPO r1 (on SFT r1) | 0.538 | 0/33 | 0.484 | 0/29 | 0.80 / 0.68 | best usable so far |
| SFT r4 (faithful data, 1 epoch) | 0.333 | 7/33 | 0.408 | 3/29 | 0.50 / 0.53 | runs long, adds small invented opinions |

Voice: blind judge (Claude Opus, 3 reference Substack sections) preferred DPO r1 over Cadence in 17/20 pairs.

Not met yet: no model of ours gets frontier drafts below 0.2.

## Workstreams

### 1. Deslop model (SFT + DPO)

| Item | Status | Where |
|---|---|---|
| SFT r4 | done 11:19 (487 steps, 3.1 h); merged, served as `deslop-vllm-r4` on pgx2:8003 | `/runs/sft-r4`, data `data/sft_r4.jsonl` (7,779 pairs: faithful drafts, facts and length filters) |
| SFT r4 eval | done: see results table | `logs/r4_eval.log`, `runs/eval-r4-*.jsonl` |
| DPO r2 (iterative, on DPO r1) | stopped 11:40: too slow on the shared server (500/8,400 in 40 min), and its pairs pick the lower score with only a names/numbers check, which rewards flat text; redo with the gated pipeline's checks | `logs/r2_dpo.log`, `logs/r2_dpo_pgx1.log` on pgx2 |
| Notes -> text route | tested untrained (0.416 vs 0.481 direct on 10 frontier drafts); notes extraction for training paused | `scripts/notes_test.py`, `scripts/make_notes.py`, `data/pairs/notes_voice.jsonl` |

Lessons: drafts that summarize their target teach the model to invent (r2); facts filter needs the fixed proxy; 2 epochs at lr 2e-4 overfits; DPO on real drafts helps without losing facts.

Next: read r4 and DPO r2 outputs (not just numbers), then DPO on r4; notes-to-text SFT if r4 still copies.

### 2. Rewrite-and-restore on real posts (Alexey's idea)

| Item | Status | Where |
|---|---|---|
| Whole-post rewrite, first gate | done: big drops (0.95 -> 0.42, 0.91 -> 0.30) but outputs invented details and broke a URL | `data/restore_test_out.jsonl` on pgx1 |
| Whole-post, strict (URLs masked, no missing and no invented facts, n=8) | running on pgx1 | `logs/restore2.log` on pgx1 |
| Paragraph mode (prose paragraphs only, worst first, per-paragraph fact gate) | running on pgx1 | `logs/restore_par.log` on pgx1, `scripts/restore.py --unit paragraph` |

Result (strict, 10 worst posts): 8 changed, e.g. 0.99 -> 0.23, 0.94 -> 0.41, but low scores partly come from dropped substance; Alexey: the 0.23 version is "too transactional and boring". The detector rewards flat template text. Before/after page: https://claude.ai/artifact/GyhiQSUJe9eark7KjpJ2EW. Paragraph mode was paused (rewrote 0 of 1 paragraphs in post 1).

Gated pipeline result (15:20): 15 of 56 edits accepted on 8 posts; best 0.98 -> 0.73, 0.91 -> 0.64; but accepted edits are still weak (dropping a final period games the detector; wordier rewrites pass the base-Qwen quality judge). Review set `gated-v6`. Next: block punctuation/format-only gains; stronger judge. Earlier note: `scripts/deslop_gated.py`: pre-clean the original (platform framing like "Lightning Lesson on Maven", lead-ins, filler), local sentence edits first, gates: content coverage judge, no invented facts, no new stylint violations, pairwise quality judge, then lower score. See PLAN.md "Objective, revised".

### 3. Highlighter

| Item | Status | Where |
|---|---|---|
| v1 occlusion highlighter | done; Alexey: boundaries wrong, some hits right, sentence-level tells missed | `scripts/highlight.py` |
| v1 in stylint | pushed, `alexeygrigorev/stylint` a5df24e, CI green; too slow on CPU (17.5 min for 460 words); to be replaced by v2 | `stylint --highlight FILE` |
| Tagger v1 (fast model, 0.14 s/page) | done; Spearman 0.70 vs occlusion; inherits bad boundaries | `~/deslop/runs/tagger-v1` (pgx2), `scripts/tagger/` |
| v2 fixable spans (sentence/clause/phrase units, gain from verified rewrites) | subagent building, running on pgx1 (`deslop-vllm-fixable`) | `scripts/fixable.py`, review page to `scratchpad/fixable-review.html` |
| Sentence-level verified suggestions | test running on pgx1 | `scripts/suggest.py`, `data/suggest_test_out.jsonl` |
| Rule spans from stylint | done: 35,683/35,684 stylint findings reproduced as char spans | `scripts/rule_spans.py`, `data/rule_spans_*.jsonl` (pgx2) |
| Rule sensitivity | done: no single rule moves the detector; fixes help only for dash-parenthetical (0.052), meta-framing (0.031), label-colon (0.014) | `scripts/rule_sensitivity.py`, `data/rule_sensitivity_summary.json` |
| Gold set | started from Alexey's screenshots (9 marks) | `data_gold/alexey_marks.jsonl` |

Next: v2 results against the gold set; retrain the tagger on v2 gain labels + rule categories; add good/bad/missed buttons to the review page; replace the stylint highlighter with v2/tagger.

### 7. Review tool (Alexey, 2026-12-11)

Status: built. Local app in `review/`: `uv run --project review review` from the repo root (opens http://localhost:8765, or the next free port; 8766 when 8765 is taken). Post view (before/after, highlights, word diff) and long-text view (aligned paragraphs, "changed only" filter). Comments on spans, paragraphs or whole versions go to `data_gold/comments.jsonl`; `uv run --project review python review/export.py` turns them into gold rows, preference pairs and tell candidates. Sets in `review/sets/`: `posts-strict-dpo-r1` (8), `fixable-pipeline-v2` (151), `fixable-frontier-v2` (10), `long-twa-fixable-v2` (5 long articles, windowed span fixes, paragraph view), `gated-v6` (8). Add the long-text set with `python review/build_set.py long data/long_twa_par.jsonl --name long-twa-r1` once the pgx1 run finishes.

### 4. Titles (Alexey, 2026-12-11)

Status: planned. The detector cannot judge ~10-word text. Plan: catalog title rules (structure-headings), a small AI-vs-human title classifier (AI: writing-assistant, podwiki, frontier titles; human: pre-2022 Alexey and DTC blog titles), rewrite candidates ranked by it.

### 5. Catalog: all deslop knowledge in one place

Status: done (first version). `catalog/tells.yaml` 524 tells in 10 categories from stylint (rules and prompts), AISL workshops-content (`_docs`, 27 simplify-pass commits), telegram-writing-assistant, bots-management skills and other repos. `catalog/README.md` has counts, measured findings, and 24 conflicts waiting for Alexey's decision. `catalog/tells_for_training.jsonl` 545 training rows. Validate with `python scripts/check_catalog.py`.

Next: Alexey decides the conflicts; then sync stylint and skills to the catalog.

### 6. Pipeline review

Status: done. 154 unpublished DataOps promotion units scored and highlighted (median 0.595, 5 below 0.18). Page: https://claude.ai/artifact/NpBp5aETM5m49Bp1YrJM6G (private). Finding: posts under ~150 words barely move with edits; several units hold planning notes, not copy.

## Resume in a new session

- Read this file, then the end of `LOG.md`.
- Boxes: `ssh pgx1`, `ssh pgx2` from the laptop (WiFi power saving is off; if SSH times out, go through pgx2: `ssh pgx2 'ssh -i ~/.ssh/id_ed25519_pgx1 10.77.53.1 ...'`). Work dir `~/deslop` on both.
- What runs where: `docker ps` on both boxes; pipelines run as `nohup` scripts on pgx2 (`pgrep -fa "r4_eval|r2_dpo"`).
- Logs: `~/deslop/logs/` on each box. Training output is unbuffered (`docker logs <name> | grep loss`).
- Eval report: `python3 scripts/eval_report.py data/eval/inputs.jsonl runs/<run>.jsonl ...` (prose subset), same for `inputs_frontier.jsonl`.
- Subagents from the previous session do not survive it: if `scripts/fixable.py` or its page is missing or unfinished, restart that work from PLAN.md "Highlighter v2".
- GLM 5.3 Flash is stopped for this project; `docker start pgx-glm53-flash` on both boxes brings it back.

## Correction (2026-12-11 16:20)

The span fixer's results (pipeline posts 0.607 -> 0.122; long-text and gated numbers that use it) are inflated: splicing corrupted text in 89/154 posts (doubled words, broken grammar), which the detector scores as human. A blind judge preferred Claude + blader/humanizer on 25/25 texts. Distillation (SFT r5) stopped before training, since its data came from the same fixer. A subagent is fixing the fixer (whole-sentence edits, fluency and meaning gates); then rerun the humanizer comparison. Humanizer reuse check (license, patterns, prompt variant) also running.

## Current best combination (2026-12-11 17:40)

Highlighter flags sentences (detector + span search), Claude writes fixes for the flagged ones using catalog/tells.yaml and Alexey's voice rules, deterministic gates check facts/filler/markdown. Blind judge vs Claude + humanizer on 15 pipeline posts: 8 wins, 1 loss, 6 ties (v3 local fixer 2-11-2, v4 0-4-11). Local 9B rewriter is not the fix writer. Files: data_local/compare_v5. Next: Alexey reviews; then the `unslop` CLI (check = highlights, fix = Claude fixes under gates) for the posting agents.

## Current state (2026-12-12 14:45)

`unslop write` v5 is the default: v3 pipeline (claim check, grammar pass, length limits, house style) + light commas like Alexey's pre-2023 writing (decided 2026-12-12) + no assistant-directed lines + never ships flagged claims. 10 real sources: 5/10 under 0.2, median ~0.2; blind judge: quality about equal to v3, 9-10/10 publishable. Review set `unslop-write-v5`. Detector reacts mostly to commas (docs/product/findings.md). Trained models (SFT voice v1, r6) not adopted: gains came from comma deletion. Next: more sources (DataOps pipeline units) to measure at scale; wire `unslop write`/`check` into the posting agents.

## Current state (2026-12-25)

Direction (Alexey, 2026-12-25): continue on the tool line (`unslop`), not the trained-model line. The core requirement is unchanged: a paragraph of AI slop in, normal text out, no information lost (2026-12-12).

`unslop rewrite` v3 is the default; `--version v2` keeps the old path. v3 is a bold rewrite, an information diff in both directions, a repair loop (up to 3 rounds), a punctuation gate, a stylint gate and a read-through of the whole text. Details in `unslop/README.md`, evaluation in `research/rewrite-v3-eval.md`.

| Blind judge (Claude), overall | Dev set, 20 texts | Held-out set, 10 texts |
|---|---|---|
| v3 vs v2 | 13-2-5 | 7-1-2 |
| v3 vs Claude + humanizer | 11-7-2 | 4-6-0 |
| v2 vs Claude + humanizer | 4-15-1 | 2-7-1 |

Numbers are for commit `5256100`. v3 beats v2 and keeps information as well as v2 (judge's lists: 11 items lost on the dev set against 64 for the humanizer). Against the humanizer it is about level overall (15-13-2 over the 30 texts; an earlier v3 run gave 11-17-2, and two v3 runs differ by about 3 texts). The humanizer still reads more natural in 21 of 30 texts. The detector score did not move for any system (no text below 0.2). The 20-text set of 2026-12-12 was only on the laptop, so both sets are new, drawn from the frontier drafts, pipeline posts and long articles on pgx2.

Where it runs now: this repo cloned on hetzner, `claude -p` with the CLI login there, detector and stylint over `ssh pgx2` (`unslop-srv`, port 8010). The base Qwen sampler (pgx2:8006, container `deslop-vllm-fixable`) was down during this work, so `check` gave local-score and rule flags without gain flags.

Open, in order:

1. Alexey reviews v3 outputs in the review tool (`uv run --project review review`): sets `rewrite-long-v3` (11 texts with a paragraph table: 9 frontier drafts and 2 long articles) and `rewrite-posts-v3` (6 frontier posts), original next to v3, with highlights from local scores and rule tells (27 of 34 versions have some). The 12 pipeline posts and the source-register article are not in the public repo; their sets are on hetzner in `data_local/review_v3_private/sets/`.
2. Naturalness gap to the humanizer. What the judge names: block-by-block rewriting keeps the layout of the draft (a label line per paragraph, closers), and short edited posts barely change. Decided 2026-12-25: the rewriter may restructure across blocks. The whole-text pass is built (`--version v4`) and measured (`research/rewrite-v4-eval.md`): it wins 13-2 over v3 on raw AI drafts in both runs and loses 5-9-1 on edited posts and long articles, so v3 stays the default. The gap to the humanizer remains (natural 7-23 and 9-21). Next: test routing by kind of text on new texts.
3. The stylint gate enforces `choppy-rhythm` and `long-sentence`, which are conflicts 12 and 13 in `catalog/README.md`. Its repairs sometimes make sentences stiffer and once invented a causal link. Needs Alexey's decision on those two rules.
4. Highlighter against the gold set (`scripts/gold_recall.py`). Without the Qwen sampler: 9 of 9 of Alexey's tell marks that can be found in the pipeline posts sit in a flagged sentence (all by local score, since the posts score above 0.9), the one "not useful" mark is not flagged, and 24 of 57 sentences are flagged. With the sampler (3 runs, 25 Dec): also 9 of 9 in every run, but a gain flag covers only 1, 0 and 4 of the 9 marks, so the gain flags are unstable from run to run. The sampler is stopped again.
5. Alexey's own marks against v3: on the 3 posts his gold marks come from, 4 of 9 marked spans are still verbatim after `rewrite` (6 of 9 before his reviewed tells were wired into the prompts). The platform framing ("Lightning Lesson on Maven") stays because the information gate keeps it. A pre-clean step (his request of 2026-12-11) is not built for `rewrite`.
6. Unchanged from before: 24 catalog conflicts for Alexey, titles classifier, wiring `unslop` into the posting agents.

