# unslop

A CLI for the posting agents and for Alexey's drafts. It does three things:

- `check` flags the sentences that read as AI. It reports how much a rewrite of each one lowers the slop score, plus rule hits.
- `fix` has Claude rewrite the flagged sentences. Only fixes that pass deterministic gates are applied.
- `write` drafts a post from Alexey's own material, then runs check and fix rounds on it.
- `rewrite` turns each AI-sounding paragraph into normal prose and keeps all its information. This is the core requirement (Alexey, 2026-12-12). See "`unslop rewrite`" below.

This is the "current best combination" from `STATUS.md`. Our highlighter picks the sentences, Claude writes the fixes, and the gates check them. That setup beat Claude + humanizer 8-1-6 in the blind test (`data_local/compare_v5`).

The slop score is a signal, not a verdict. 22-29% of human Simple English Wikipedia texts score above 0.2 (`docs/product/findings.md`). Fixes may not raise it. Alexey's verdicts are the target.

## Setup

You need:

- this repo checked out, because unslop imports `scripts/fixable.py`, `scripts/common.py` and `scripts/windows.py`, and reads `catalog/tells.yaml`. Set `DESLOP_REPO` if the package lives elsewhere;
- `ssh pgx2` working without a password prompt. Set `UNSLOP_HOST` for another box;
- the Claude Code CLI (`claude`) logged in, for `fix` and `write`;
- `uv`.

```
cd unslop
uv sync
uv run unslop --help
```

On pgx2 the service has to be running. It's a one-time step and restarts with Docker:

```
bash unslop/remote/deploy.sh      # from the repo root
```

The deploy script copies `scripts/fixable.py`, `common.py`, `gpu_score.py` and `remote/server.py` to `~/deslop/unslop-srv`. It then starts container `unslop-srv` from the `deslop-fixable` image (spaCy + torch scorer) on host network, at `127.0.0.1:8010`. Run it again after changing `fixable.py`. Base Qwen has to be serving on pgx2:8006 (`docker start deslop-vllm-fixable`).

## What runs where

| Step | Where | What |
|---|---|---|
| windows | local | `windows.split_text`: paragraphs grouped into windows of at most 350 words (under one detector chunk). A post is one window. |
| detector flags | pgx2, `unslop-srv` | `fixable.process_group`, the non-strict v3 gates, as in the v5 test. spaCy picks candidate units in the sentences whose deletion lowers the score most. Base Qwen (:8006) samples 4 in-context rewrites per unit. The rewrites pass the rule, LM-likelihood and meaning gates, and the GPU scorer rescores the window. A sentence's gain is how much its best gated rewrite lowers the score. The client reaches the service with `ssh pgx2 curl localhost:8010/...`. |
| stylint | pgx2 | `ssh pgx2 'cd ~/deslop/stylint && .venv/bin/stylint --no-next FILE'`. Each finding goes to the sentence it quotes. Paragraph-level findings are listed but not attached to a sentence. |
| catalog regex tells | local | Regex patterns from `catalog/tells.yaml` for the scope (posts, or articles for long texts). Tells that stylint also checks are skipped, unless stylint failed. |
| tell vs house style | local | `unslop/tell_calibration.json` holds the hit rates on human wiki prose vs our AI drafts (copied from `data_local/simplewiki`). A rule counts as an AI tell only when its ratio is at least 3x (e.g. prose-question, em-dash, exclamation-marks, casual-filler-added). Everything else is a house-style note (contraction, banned-word, semicolon, bold/italic/bare URLs). |
| fixes | local `claude -p` | `claude -p --output-format json --system-prompt-file F --tools "" --safe-mode --no-session-persistence`, run from an empty temp dir. The prompt has our voice rules, the catalog tells that hit plus 30 general sentence-level tells, the text, and the numbered flags with reasons. The answer is JSON fixes for the flags that really read as AI. |
| gates | local | See "Gates". |
| claim judge | local `claude -p` | Every fix (one call per round) and every draft is checked claim by claim against the source: a new detail, cause, mechanism, result or stronger claim is rejected (`fix.vet_fixes`, `fix.unsupported_claims`). For `fix` the source is the input text. |
| score guard | pgx2 | Each fix is applied alone to its window and rescored. Per window and then for the whole text, the fixes that raise the score most are dropped until the score is not higher than before (no tolerance). |
| grammar | local + `claude -p` | Last pass: deterministic a/an ("an Substack" -> "a Substack"), then Claude fixes grammar, typos and speech or word-for-word Russian phrasing ("I can be not actively involved") with minimal sentence edits, under the meaning gates. It also splits comma splices and brings commas to the light comma style (see "Commas"); the deterministic comma check's flags go in as must-fix items, and splices still flagged afterwards get one more focused call. |
| comma check | local | `unslop/commas.py`: flags comma splices (a comma between two main clauses, no conjunction; the comma that closes an introductory clause is fine) and missing list commas (three -ing words in a row; a run of names only when the source lists the same names separately). On the v3/v4 finals it finds the 4 known v4 splices and 1 in v3; on Alexey's 192 pre-2023 passages it flags 6 sentences, all real splices. Used as a draft gate (marked, not redrafted), a fix gate (a fix may not add a flag) and in the grammar pass. |

## Commands

```
unslop check FILE [--json] [--no-text] [--scope posts|articles|emails|pages] [--strict] [--min-gain 0.03] [--no-stylint]
unslop fix   FILE [--out OUT] [--json] [--model M] [--rounds 3] (same check options)
unslop write SOURCE [--kind linkedin|x|telegram|newsletter] [--brief "..."] [--out OUT] [--rounds 3] [-k 4] [--paragraphs] [--review-set NAME] [--model M]
unslop rewrite FILE [--version v3|v4|v2] [--kind article|post] [--out OUT] [--workers 6] [--json] [--model M] (same check options)
```

`FILE` can be `-` for stdin. Line endings are normalized, and 3+ blank lines collapse to one.

- `check` prints the post with flagged sentences marked `[[n: ...]]`, then the list. Each item shows the score gain (or `tell`/`style`), the paragraph, the sentence and why it was flagged. Detector flags come first by gain, then AI-tell rule flags, then house-style notes. `--json` returns everything: windows, flags with offsets, raw stylint findings, regex hits and timings.
- `fix` runs `check`, asks Claude, gates the answers, then prints a sentence-level diff (`-` old, `+` applied, `x` rejected with its gate). It writes `OUT` (default `FILE.unslop.md`).
- Long texts (more than 350 words) are windowed per paragraph group. The check prints one section per window (`== paragraphs 8-13 (window score ...) ==`) and the fix diff groups by paragraph.

### Gates (`unslop/fix.py: gate`) and the loop (`fix.loop`)

Since 2026-12-11 evening the highlighter decides where, and Claude rewrites every highlighted sentence substantively in Alexey's voice (it may cut a filler sentence, merge it with the next one, or split it). Only meaning gates remain. A fix is rejected when:

- it's unchanged, or adds a doubled word;
- a name, number or link of the old text is missing, or numbers or links differ;
- it brings in a name, number or link that is nowhere in the text (invented);
- it adds markdown, a dash used as punctuation, or filler/slang (Alexey's two hard style rules);
- a deletion would lose a fact that is not stated elsewhere, or would drop a link;
- the claim judge finds that it says something the source doesn't support (e.g. "Each worktree is a full copy of the files" when the source only says worktrees take a lot of space).

The earlier hedge, cosmetic and per-fix score gates are gone. The detector is a guide, reported per round. The one score rule: a round's fixes together must not raise the score at all (per window, then the whole text); the fixes that raise it most are dropped until it isn't higher.

Punctuation guard (2026-12-12). The detector rewards deleted commas: with commas stripped, the write-v3 finals drop from 0.155-0.462 to 0.003-0.322 (8 of 10 below 0.05), and the SFT r6 voice pass reached < 0.2 mostly by deleting commas (FEEDBACK.md). So every score comparison is made twice, on the text as written and on both texts with commas stripped (`fix.strip_commas`; commas inside numbers stay), and a gain counts only when it holds on both:
- per window and for the whole text, a round's fixes must raise neither score; the fixes that raised either one most are dropped first (gate `score_up_no_commas` when only the stripped score went up);
- a round counts as a gain (so the loop goes on) only when both scores drop by 0.005, or there are fewer real highlights;
- a fix that changes only punctuation is already rejected (`unchanged`: its words are the same);
- best of k: see `unslop write` step 2.
We chose stripping over restoring "standard" commas because restoring needs a model and stripping is exact. Since v5 the light comma style is the target, and the twin check still makes sense: it keeps a fix or a draft from winning on word changes that make the text more AI-like while fewer commas hide it.

### Commas (Alexey's decision, 2026-12-12)

Light comma style, like his writing before 2023. Commas stay where leaving them out would confuse the reader or break grammar: between list items (none before the final and/or), around non-restrictive clauses, after an introductory clause with its own subject and verb, and before and/but/so in a long compound sentence (or when the first clause has an "and" of its own). Optional ones go: after short introductory words and phrases ("Sometimes", "Currently", "In November", "So", "Last week") and before and/but in a short two-clause sentence. No comma splices: they're split. This is his real style, not detector gaming, because the grammar stays correct. The rule and 10 before/after examples (the "after" sentences are his own, from LinkedIn 2020-2022, Stack Exchange 2014-2015 and the DTC blog) are `commas.COMMA_STYLE`, which goes into the drafting prompt, the fix prompt and the grammar pass.

### Score guard: the final never scores above the draft

In write-v4 systemology the final (0.367) scored above its draft (0.342): the loop's rounds didn't raise it, but the mandatory contraction pass after them did ("You will" -> "You'll"). Since v5:
- `write` runs every candidate draft through the mandatory passes (house style, grammar with the comma style and the splice check) before the drafts are judged and scored, so the draft is already publishable and its score includes the passes;
- the loop ends with a guard: if the final passes take the text above round 0, the output is the round-0 text (it already passed them); `write` applies the same guard after the final claim repair, and the final is then the draft;
- `fix` runs the passes on its input first (`loop(prenorm=True)`), so its guarantee is against the normalized input.

`fix` and `write` run the same loop: highlight, fix the highlighted sentences, highlight again, up to `--rounds` (3). It stops when nothing is highlighted, nothing is applied, or a round brings no gain (score down by less than 0.005 and no fewer detector/tell highlights). Then the house-style pass and the grammar pass. The output shows the highlights of every round, what was applied or rejected (with the gate), and words changed. `fix --rounds 1` is the old single pass.

Saturated texts (a window scoring >= 0.9, e.g. a fully AI-written draft): no single rewrite moves the window score, so `check` highlights by local score instead: each sentence with its neighbours (one before, one after) is scored alone (this ranges 0.25-1.0 on frontier drafts, while single sentences sit near 0.5). Sentences at >= 0.75 are highlighted (at most 15 per window), and bold, emoji bullets, lead-ins, prose questions, hype and em dashes count as AI tells there. Above 0.97 the check suggests `unslop write` from the source.

### `unslop rewrite`

```
unslop rewrite DRAFT.md [--version v3|v4|v2] [--kind article|post] [--out OUT]
```

Paragraph in, the same paragraph out in normal prose, with all its information ("I want a model that turns a paragraph of AI slop into normal text without losing information there", Alexey, 2026-12-12). The text keeps its blocks 1:1 (paragraphs, lists, headings). Code, tables, quotes, link lines and hashtag lines stay as they are, and so do blocks without any tell. It writes `OUT` (default `FILE.rewrite.md`) and `OUT.json` with every step of every block. The code is `unslop/rewrite.py`.

v3 is the default since 2026-12-25. `--version v2` runs the conservative rewrite of 2026-12-12. `--version v4` rewrites the text as a whole, see below. The Claude model is the CLI default unless `--model` is given.

What v3 does for each block that has a tell (a detector or rule flag from `check`, or a house tell such as emoji, bold, a dash, "Here's", a rhetorical question with its answer, hype, a triad, a generic closer):

1. Bold rewrite. Claude writes the AI-sounding parts fresh in Alexey's voice. Sentences that are already plain stay.
2. Deterministic gates (one retry): names, numbers and links kept and none invented, list items kept, no markdown, dashes, semicolons or filler added, length within 0.5-1.4x. Then house style and the grammar pass.
3. Information diff, both ways. A strict judge splits the original into units (facts, numbers, qualifiers, opinions, requests) and marks each as kept, lost or changed. It also lists what the rewrite adds. The judge sees the previous paragraphs as context.
4. Repair loop. A minimal edit puts back what was lost and removes what was added. Then the gates and the diff run again, until the diff is clean or 3 repairs are used. A repair that makes the diff worse is dropped.
5. Punctuation gate. A rewrite that only changes commas is rejected and the original stays. A rewrite that only changes other punctuation is kept but gets no score credit.
6. Stylint gate, on the whole text. A block may not have more stylint findings of a tag than its original had. Such a block gets up to 2 style repairs, each rechecked by the gates, the diff and stylint.
7. Fallback. If a block still fails, the v2 conservative rewrite of it runs under the same checks. If that fails too, the original stays with its bold, italics and emoji removed.
8. Read-through. An editor call reads the whole rewritten text next to the original and lists the blocks where a reader would stumble: a sentence that got worse, padding, a line that no longer fits, a voice switch, a tell that is still there. Each listed block gets one targeted repair. It may put a plain original sentence back. The repair is adopted only if it passes the gates, the diff and stylint. Up to 2 rounds.

The detector score is reported per paragraph and never optimized. A gain is credited only when it holds with commas stripped too (`credited` in the JSON), because the detector rewards deleted commas (FEEDBACK.md, 2026-12-12).

#### Whole-text mode (`--version v4`)

Use it for a raw AI draft. It may merge, split and reorder paragraphs and drop closers, courtesy lines and label lines. The gates, the information diff (both directions) and the stylint gate run on the whole text. If the result fails one of them, or the text is over 1800 words, the text goes through v3 and the summary says so. The code is `unslop/rewrite4.py`.

It is not the default. In a blind comparison with v3 (30 texts, v4 run twice, Opus 5.6) it wins 13-2 on 15 raw drafts in both runs and loses 5-9-1 on 15 edited posts and long articles in both runs. Numbers: `research/rewrite-v4-eval.md`.

#### Evaluation (2026-12-25)

Scripts are in `scripts/rewrite_eval/`. Outputs are in `data_local/rewrite_eval_v3/`, which is not tracked. The summary tables and the judge prompts are in `research/rewrite-v3-eval.md`.

Three systems: v3, v2 (with the same new punctuation and stylint gates) and Claude + blader/humanizer. Two sets from pgx2 `~/deslop/data`: a dev set of 20 texts (10 frontier drafts, 8 pipeline posts, 2 long articles, seed 20261225) and a held-out set of 10 texts (5, 4 and 1, seed 20261226) that v3 was not tuned on. A blind Claude judge sees the original and two rewrites in a seeded random order.

| Pair | Set | Overall | More natural | Keeps information better | Items lost (judge's lists) |
|---|---|---|---|---|---|
| v3 vs v2 | dev, 20 | 13-2-5 | 13-2-5 | 2-0-18 | 10 / 6 |
| v3 vs v2 | held-out, 10 | 7-1-2 | 7-1-2 | 2-0-8 | 3 / 3 |
| v3 vs humanizer | dev, 20 | 11-7-2 | 3-14-3 | 14-0-6 | 11 / 64 |
| v3 vs humanizer | held-out, 10 | 4-6-0 | 3-7-0 | 5-1-4 | 7 / 23 |
| v2 vs humanizer | dev, 20 | 4-15-1 | 2-17-1 | 14-0-6 | 9 / 73 |
| v2 vs humanizer | held-out, 10 | 2-7-1 | 1-7-2 | 5-3-2 | 6 / 20 |

Each cell is wins of the first system, wins of the second, ties. v3 is the code at commit `5256100`.

- v3 beats v2 on both sets and keeps the same information. That is why it is the default.
- Against the humanizer v3 is about level overall: it wins the dev set and loses the held-out set (15-13-2 over the 30 texts). An earlier measurement of v3, three small fixes before, gave 8-11-1 and 3-6-1, and the two v3 runs tie each other 7-7-6 on the dev set. So about 3 texts of swing is noise.
- The humanizer reads more natural in 21 of 30 texts and drops information to get there.
- New stylint findings on the dev set: v3 2, v2 4, humanizer 39 (in 13 of 20 texts).
- The detector did not move: median 0.769 for the originals, 0.719 for v3, 0.753 for v2, 0.864 for the humanizer. No text is below 0.2.
- v3 costs more: about $1.70 of Claude per text against $1.20 for v2 on the dev set, and 3-4 minutes per 400-word text.
- The first v3 cut, without the read-through, lost to v2 7-10-3: its sentences were stiffer than the originals.

Caveats: the judge, the writers and the read-through editor are the same Claude model, the sets are small, and Alexey has not reviewed the outputs.

Known gaps of `rewrite`:

- It keeps blocks 1:1, so a text built as label-plus-paragraph or with a generic closer keeps that shape. `--version v4` changes the shape.
- Short posts that people already edited barely change.
- A repair can join two sentences with "so" or "because" and so claim a cause the original doesn't state. The judge now counts that as an addition. The pairwise judge still lists 3 invented items for v3 on the held-out set.
- Terse reference notes (a source list) get padded into full sentences.
- Alexey's own marked tells: the tells he marked in reviews (`merged_from: alexey-review:...` in the catalog) always go into the rewrite and read-through prompts. On the 3 posts his gold marks come from, 4 of 9 marked spans are still verbatim after a rewrite (6 of 9 before this was wired in). Platform framing ("a Lightning Lesson on Maven") stays, because the information gate treats it as information; there is no pre-clean step yet.
- The stylint gate enforces `choppy-rhythm` and `long-sentence`, which are open decisions in `catalog/README.md`. Its repairs sometimes make a sentence stiffer.

### `unslop write`

```
unslop write NOTES.md --kind linkedin [--brief "..."] [-k 4] [--paragraphs] [--review-set unslop-write-v2]
```

1. Plan: Claude lists the points the post must make, with their specifics, using names and numbers only as the SOURCE has them (a plan that brings in a name not in the SOURCE is redone once). Side details and points that rest on a name a transcript garbled ("Data с подкаст") are marked optional and written in general words; coverage counts only the required points. For a Russian source, plain translated names (US, Canada, Saturday) are left to the claim judge instead of the verbatim name check.
2. Best of k (default 4): k drafts in parallel. Each draft gets one extra instruction (angles: closest to the source wording; like his LinkedIn posts; like his StackExchange answers; like his DTC blog posts), all inside the voice rules. The prompt has a voice guide distilled from the pre-2023 examples (how he opens, varied sentence length, reasoning with because/so, steps in prose, his hedges, no lead-ins, stop when done), our tells, the comma rule with its examples and the 6 voice examples (below; many-shot is opt-in since v5). Each draft then goes through house style and grammar (see the score guard). Draft gates: no names, numbers or links that aren't in the SOURCE; no list unless the brief asks for one or the source has 6+ items; no markdown, no dashes, no "Here's how" lead-ins or colon lead-in lines, no filler; the length budget: the platform limit in characters (Telegram 4096, LinkedIn 3000, X 280, per post for an X thread) and the kind's word target +20% (LinkedIn and Telegram 220 words). A failing draft is redrafted once with the reasons (over budget: keep the required points, drop optional ones and side remarks first). Then one coverage call checks all drafts against the required points, the claim judge checks each draft against the SOURCE, the detector scores them as written and with commas stripped, and the lowest-scoring draft that passes everything wins, among the drafts whose comma-stripped score is within 0.05 of the best one (`NC_TOL`), so a draft can't win on a lead that disappears without commas. Ranking by the stripped score alone was dropped: most drafts score 0.003-0.04 without commas, so it picked on noise (if none passes, the one with the fewest problems; if it still has unsupported claims, one minimal repair edit removes them).
3. Optional `--paragraphs`: Claude writes 3 alternatives per paragraph, gated the same way, and the detector picks; it rewrites paragraphs nobody highlighted, so it's off by default. On 2 posts it gave about -0.04.
4. The highlight/fix loop above (fixes claim-checked against the SOURCE), where each round must also keep every required plan point (coverage) and pass the draft gates, or it's undone. Then house style and grammar, and a final claim check of the post. Since 2026-12-12 (v5 fix) the post is never shipped with flags: the check (`write.fact_flags`) is the claim judge plus `assistant_lines`, which flags sentences addressed to the assistant rather than the reader (notes like "you can already start suggesting what questions to ask"; the plan and draft prompts also tell Claude to drop such requests or turn them into his own next step). Flagged sentences get up to 3 minimal repair edits (each through house style, grammar, draft gates and coverage, where a plan point lost only because a flagged claim went doesn't count), then a recheck. If flags remain, the final falls back to the draft (when it was clean) or another clean candidate draft; only if none is clean does it ship, with an ERROR in the summary. The score guard reverts to the draft only when the draft is clean. The same check (claims + assistant lines) ranks the k drafts.
5. Output: the post, `OUT.json` (plan, all drafts with scores and gates, rounds with highlights, fixes, words changed draft->final and source->final, cost) and a summary. The review row carries highlights (`words`, `hl: "spans"`) on the draft and the final.

Many-shot voice examples (write-v4, 2026-12-12; opt-in since v5 because v4 scored worse than v3, median 0.343 vs 0.303; set `UNSLOP_VOICE_EXAMPLES=../data_local/voice_manyshot/examples.jsonl` to use them): 38 passages Alexey wrote before 2023, each scoring < 0.2 (19 LinkedIn posts 2019-2022, 12 Stack Exchange answers, 4 DTC blog passages, 3 course README passages; about 3,600 words), picked by hand from `data_local/sft_voice/passages_scored.jsonl` for being post-like: no giveaway name lists, no bullet-heavy announcements, no copied abstracts or sponsored hype. They come from his data export, so they live in `data_local/voice_manyshot/examples.jsonl` (not tracked). The prompt tells Claude to imitate his openings, sentence shapes and plainness, take no content from them, and follow the house rules where an example breaks them (dashes, emoji, lists, questions to the reader). By default `write` uses the 6 short examples below.

The fallback style examples (`examples/voice/examples.jsonl`) are prose Alexey wrote himself before AI drafting: before December 2022, sole author, taken from `data/voice/prellm.jsonl`. Headings are stripped, lines are unwrapped, and each example was rescored after trimming.

| Example | Date | Words | Score |
|---|---|---|---|
| DTC blog, "MLOps in 10 minutes" (model monitoring) | 2022-05-02 | 169 | 0.021 |
| DTC blog, "Data roles" (MLOps engineer) | 2020-12-14 | 148 | 0.041 |
| ML Zoomcamp 2021 article rules ("Not allowed") | 2022-08-29 | 119 | 0.030 |
| ML Zoomcamp 2021 article rules ("Requirements") | 2022-08-29 | 80 | 0.004 |
| StackExchange stats answer 135296 (signal classification), paragraphs 0-2, 4 | 2015-01-28 | 159 | 0.018 |
| StackExchange datascience answer 9423 (hashing trick), paragraphs 0, 1, 4 | 2015-12-17 | 58 | 0.051 |

Voice transcripts are never used as style examples, because they're speech and not written prose. They're fine as `SOURCE`. The personal site repo has no pre-2023 posts (only a CV and an index page), so the examples come from the DTC blog and the course repos.

## Examples (2026-12-11)

Inputs are `examples/*.md`, and the check, fix and diff outputs are in `examples/out/`. The 3 posts are from the v5 blind test (`data_local/compare_v5`). The long draft is `twa-long/community-observations`, the source of the `long-twa-fixable-v2` review set.

| Text | Words | Score before -> after | Flagged | Fixes applied / rejected | Time (check / total) |
|---|---|---|---|---|---|
| rag-lesson (post) | 115 | 0.954 -> 0.944 | 3 | 1 / 1 (score_up) | 37s / 47s |
| memory-workshop (post) | 184 | 0.977 -> 0.947 | 4 | 3 / 0 | 45s / 56s |
| qa-tool (post) | 191 | 0.939 -> 0.884 | 3 | 2 / 1 (cosmetic: added a markdown link) | 32s / 39s |
| community-observations (long draft, 3 windows) | 840 | 0.576 -> 0.539 (max window) | 28 | 20 / 6 (4 hedge, 2 score_up) | 130s / 158s |

`unslop check examples/rag-lesson.md` (abridged):

```
slop score 0.954 (115 words, 1 window(s), scope posts); a signal, not a verdict: 22-29% of human Simple Wikipedia texts score above 0.2
flagged: 2 by the detector, 0 by AI-tell rules; 1 house-style notes

My FAQ bot once filed a real question under the wrong course module.

[[1: On Friday 18 December 2026 at 17:00 CET (11:00 AM ET), I'll show how I turned that mistake into a regression test in a free 60 minute Lightning Lesson on Maven: Can You Trust Your RAG?]]
...
- [[2: Turn the failure into a regression eval.]] Specify the expected result so the same mistake fails the test next time.
...
Flagged (most score gain first):
   1. [+0.044] p2: On Friday 18 December 2026 ... Can You Trust Your RAG?
        why: detector: rewriting "I turned that mistake into a regression test in a free 60 minute Lightning Lesson on Maven" lowers the score by 0.044; AI tell [prose-question] question in prose; house style [long-clause-likely] sentence has 36 words and 1 comma
   2. [+0.038] p4: Turn the failure into a regression eval.
        why: detector: rewriting the whole sentence lowers the score by 0.038
   3. [ style] p5: Register here: https://maven.com/p/d65298/can-you-trust-your-rag
        why: house style [bare-url] bare URL in prose
```

`unslop fix examples/memory-workshop.md`:

```
slop score 0.977 -> 0.947; 4 flagged, Claude proposed 3, applied 3, rejected 0

  1. (stock phrase 'stuffing ... gets slow and expensive' with a tidy adjective pair; concrete verb, plainer cause and effect, window score -0.021)
  - The agent forgets what the user told it yesterday, and stuffing the whole history into the prompt gets slow and expensive.
  + The agent forgets what the user told it yesterday. If you put the whole history into the prompt, each call gets slower and costs more.

  3. (expanded 'they are'; contraction, window score -0.002)
  - Store facts about the user in long-term memory and retrieve them when they are relevant
  + Store facts about the user in long-term memory and retrieve them when they're relevant

  2. (filler 'actually'; drop filler, window score -0.004)
  - Check that memory actually improves answers
  + Check that memory improves answers
```

`unslop fix examples/qa-tool.md` shows a rejected fix:

```
  3. REJECTED by gate cosmetic (bare URL; wraps the link)
  - The code is here if you want to see how it works: https://github.com/DataTalksClub/dataqna
  x The code is on [GitHub](https://github.com/DataTalksClub/dataqna) if you want to see how it works.
```

Long draft, `unslop fix examples/community-observations-draft.md` (abridged, grouped by paragraph):

```
slop score 0.576 -> 0.539; 28 flagged, Claude proposed 26, applied 20, rejected 6

== paragraph 2 ==
  6. (dash joining clauses, 'cut across people' stock phrase; two plain sentences, window score +0.006)
  - Individual interview notes live in [interviews/](interviews/_index.md) - this file is for observations that cut across people.
  + Individual interview notes are in [interviews/](interviews/_index.md). This file covers observations that apply to more than one person.
  4. REJECTED by gate hedge:few (abstract brochure-style fragment with 'patterns noticed'; concrete subject, no 'patterns')
  - Patterns noticed across community members that might be worth acting on.
  x Things we noticed across several community members that might be worth acting on.

== paragraph 5 ==
  12. (fix inverted order and dash, window score -0.023)
  - What exactly is unclear, he has not been able to pull out of him so far - specifically where the blockers are.
  + So far he hasn't been able to get Jakob to say what exactly is unclear and where the blockers are.
```

### `write` v5 on 10 sources (review set `unslop-write-v5`, 2026-12-12)

Light commas, the comma check and the fixed score guard on v3's pipeline. Median final 0.208, 5/10 below 0.2 (v3 0.303 with 2/10, v4 0.343 with 0/10); no final scores above its draft; commas per 100 words 3.2 (v3 4.7, v4 5.1). Per post (draft -> final): agent-ideas 0.271 -> 0.271, cloudflare-git 0.280 -> 0.217, course-15-spots 0.152 -> 0.119, jobs-agent (telegram) 0.514 -> 0.514, knowledge-in-heads 0.041 -> 0.034, price-complaints 0.411 -> 0.411, problem-framework 0.058 -> 0.058, rule-of-100 0.436 -> 0.198, systemology 0.381 -> 0.333, telegram-issue-bot 0.095 -> 0.075. Outputs in `data_local/unslop_write/v5/` (not tracked).

### `write` on 3 sources (review set `unslop-write-v1`)

The sources are Alexey's notes from `~/deslop/data/voice/notes.jsonl` on pgx2. Local copies and outputs are in `data_local/unslop_write/`, which is not tracked.

| Source | Source score | Kind | Draft -> final | Rounds | Remaining flags | Time | Claude cost |
|---|---|---|---|---|---|---|---|
| telegram-issue-bot (written note, 2026-02-26) | 0.338 | linkedin | 0.321 -> 0.317 | 1 (2 fixes) | 0 | 101s | $0.07 |
| systemology (voice transcript, 2026-08-31) | 0.012 | linkedin | 0.232 -> 0.225 | 2 (1 fix) | 3 | 99s | $0.17 |
| jobs-agent (voice transcript, 2026-02-26) | 0.024 | telegram | 0.376 -> 0.372 | 1 (2 fixes) | 1 | 90s | $0.09 |

An earlier run of systemology, made before the fix prompt changed, drafted at 0.193. Draft scores vary by about ±0.05 between runs.

## Latency

- `check` on a post takes 30-45 s. Almost all of it is the detector on pgx2: spaCy units, about 200 Qwen rewrites with gates, and rescoring. stylint adds about 1 s.
- `check` on an 840-word draft (3 windows) takes 130 s.
- `fix` is `check` + Claude (4-30 s) + the score guard (about 1 s): 40-60 s for a post, about 160 s for 840 words.
- `write` is the draft (10-20 s) + 1-3 rounds of check, fix and coverage: 90-110 s for a post.
- The service handles one request at a time, so parallel calls queue. One test run waited about 4 minutes behind a long-draft fix.
- Claude cost (default model): $0.03-0.05 to fix a post, $0.17 for an 840-word draft, $0.07-0.17 per `write`.

## Known gaps

- Detector flags are stochastic. They come from sampled Qwen rewrites, so the same post can get 0-4 detector flags from run to run (memory-workshop got 0 in one check and 4 in another). `--min-gain` and the 4 samples per unit trade recall for speed.
- Claude rewrites only flagged sentences. A tell the detector misses stays unless a rule catches it, e.g. "Run the full suite to see what improved and what broke elsewhere" in rag-lesson.
- On short posts the score barely moves (0.95 -> 0.94). The detector scores the whole post, and sentence fixes don't change its genre (announcement, schedule, bullets). The lever for posts is `write`, which drafts from Alexey's material in his voice. In this run no `write` output is below 0.2 (0.225-0.372), so the north star isn't met yet.
- The hedge gates are strict. Changes to "may", "maybe", "roughly" or "few/several" reject some reasonable fixes. Facts are matched as tokens, so a change of meaning that keeps every name and number gets through. Example from qa-tool: "Building it piece by piece gives me a test". Alexey's review is the final check.
- `write` let a draft use a numbered list (telegram-issue-bot). The kind prompt asks for plain text, but no gate checks for lists.
- Stylint findings are mapped to a sentence by the term they quote or the sentence length they report. Paragraph-level findings are listed but not attached to a sentence.
- The tell calibration has only 25 AI drafts, so the ratios are rough.
- `fix` runs `check` itself. It can't reuse a saved check result yet.
- The claim judge is strict and a little noisy. On write-v3 the final check warned on 3 of 10 posts: one was a paraphrase the source supports, two were small added nuances ("simple enough for them to build"); the final repair fixed two, and price-complaints kept an inference the plan itself required. It caught "each worktree is a full copy of the files" twice in cloudflare-git.
- A transcript word that is garbled into a real word (RAG heard as "rack") is not recognized as garbled; the plan may still require it. Drafts then fail coverage until one generalizes it.
- The house-style contraction pass and the grammar pass are mandatory. Since v5 they also run on every draft before scoring, and if the last passes raise the final above the draft, the final falls back to the draft (it loses the loop's fixes then).
- The comma check is a regex heuristic. It misses splices whose second clause starts with a noun phrase ("The model works") or an uncommon verb after "it"/"this", and lists of multiword names. The grammar pass is the main fix; the check is a backstop.
