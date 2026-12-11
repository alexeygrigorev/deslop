# Plan

## Step 0. Baselines first (do we need to fine-tune at all?)

Before training anything, measure what existing models already do on the same eval set:

| Model | Where | Why |
| --- | --- | --- |
| `Qwen/Qwen3.5-9B` (base, no thinking) | pgx2, vLLM | Our training base; the floor |
| `abhisheke203/cadence-9b` | pgx1, vLLM | Already trained for exactly this; non-commercial |
| GLM 5.3 Flash (2-node, already deployed) | pgx1+pgx2 | Strong local model with a good rewrite prompt |
| Each model + best-of-N with stylint reranking | — | Cheap win without training |

Each model gets the same rewrite prompt (preserve facts, first person where the draft is, plain words, no dashes) and the Cadence-recommended sampling for Cadence (`temperature 0.9`, `min_p 0.05`, `repetition_penalty 1.02`, thinking off).

Metrics per model, on the held-out eval set:

- stylint slop score: mean, median, max, and the share below 0.18 / 0.35
- plain `stylint` findings per 1000 words
- fact preservation: an LLM judge lists the facts in the input and checks each in the output
- length ratio output/input

Decision rule: if a baseline (with best-of-N) already gets at least 80% of posts below 0.18 while preserving facts, wire it into the `deslop` CLI and stop. Otherwise, fine-tune.

## Step 1. Data

Sources, and what each one is:

| Source | What it is | Role |
| --- | --- | --- |
| `telegram-writing-assistant/articles/` (~159 md) | AI drafts generated from Alexey's notes, not yet edited by him | Sloppy inputs (real slop in his topics) |
| `telegram-writing-assistant/inbox/used/` (~524 items) | Alexey's raw notes and voice transcripts | Facts source; human but unpolished |
| `DataTalksClub/podwiki` (~1700 md) | AI-generated wiki pages | Sloppy inputs |
| aishippingblog.com (Substack, ~54 posts, `substack.csv`) | Alexey's published posts: AI drafts that he edited | Targets in his voice. Expected to score low; verify |
| Pre-2022 human text (OpenWebText, EnronSent, SHP), like Cadence | Human writing before ChatGPT | Bulk of the targets |

Every candidate target is scored with stylint. Only targets below 0.18 (posts) are kept as "preferred" text. Inputs are kept regardless of score.

Building the pairs (input → target):

1. **Synthetic slop from human text.** For each low-score human text H, generate a sloppy version S with a local model (base Qwen or GLM), using several "polish this for LinkedIn / make it professional / expand into an article" prompts. The pair is S → H. Facts match by construction. This is the main bulk, as in Cadence.
2. **Real slop from Alexey's pipeline.** Where a writing-assistant draft has a matching published Substack post (match by title or topic), the pair is draft → published post. Few pairs, but in his voice; oversample them.
3. **Unpaired real slop** (unedited writing-assistant drafts, podwiki pages): used as inputs for DPO rejections and as eval inputs, never as targets.

Clean the targets the Cadence way: strip em and en dashes, zero-width and invisible unicode, quote markers, email headers and timestamps, and walls of text without paragraphs. Check that no eval text overlaps the training set.

Splits: hold out about 10% of posts from each source for eval. All Substack posts used for eval are held out entirely.

## Step 2. SFT

- Base `Qwen/Qwen3.5-9B`, thinking disabled, chat template: system = rewrite instruction, user = sloppy draft, assistant = human target.
- LoRA r=64, one epoch (Cadence stage 1). Starting values: lr 1e-4, alpha 128, max sequence length 4096, bf16. Tune only if the eval says so.
- Stack: NGC `nvcr.io/nvidia/pytorch:25.11-py3` + TRL + PEFT on pgx2.

## Step 3. DPO

- Merge the SFT LoRA into the base; that is the reference policy.
- Pairs: preferred = the human target. Rejected = the model's own rewrite of the same input (on-policy), picked by a high stylint score. Add the base model's rewrites of the unpaired real slop as further rejections.
- Never put model-written text on the preferred side (Cadence: even a little hurt).
- LoRA r=32, beta 0.1 to start, one epoch.

## Step 4. Eval and anti-gaming

- Same metrics as step 0, on the held-out set, compared to the baselines.
- The detector is also a training filter, so check for Goodhart effects: read 20 outputs by hand, run plain `stylint`, check for typos, odd unicode or nonsense phrasing that lowers the score.
- Optional second opinion: GPTZero or Pangram on a small sample (paid, only if asked).

## Step 5. `deslop` CLI

- Serve the winning model with vLLM on pgx2 (LAN or tailnet only, no public port).
- `deslop FILE`: split long text into sections, rewrite each, score the whole document with stylint, generate N candidates, return the best one that passes the facts check, and print the score and `repo@revision` label.

## Open risks

- Qwen3.5 support in vLLM and TRL on aarch64 + GB10: check the versions in the containers first.
- Substack posts are LLM-edited; if they score high, drop them as targets and keep them only for eval.
- Alexey's raw notes are transcripts: human, but not good writing. Use them as fact sources, not as targets.

## Added 2026-12-10: self-improvement rounds (rejection sampling + DPO)

The target is the detector score itself (below 0.2 in Alexey's voice), so after SFT add rounds aimed straight at it:

1. For each real AI draft (writing-assistant articles and podwiki, minus eval), sample 8 rewrites from the current model.
2. Keep rewrites below 0.2 that pass the facts check and have no plain-`stylint` hard tells. Fine-tune on those (rejection-sampling SFT).
3. DPO pairs from the same samples: chosen = lowest score that passes facts, rejected = highest score. Mix with the human-target pairs.
4. Repeat while the eval share below 0.2 keeps rising. Read 20 outputs by hand each round to catch detector gaming.

Throughput: vLLM on one GB10 does ~190 tokens/s at 16 concurrent requests for a 9B bf16 model. Use 64-128 concurrent requests (`--max-num-seqs 128`) and both boxes for data generation.

## Added 2026-12-10: span highlighter model (Alexey)

Goal: a model that highlights the AI-sounding spans in one pass, built without manual labels.

1. `scripts/highlight.py`: attribution on the GPU scorer (integrated gradients and span occlusion), validated by deleting flagged phrases vs random spans.
2. Labels: run the most faithful method in batch over ~50k texts (eval-excluded drafts, slopified drafts, human corpus, deslop outputs), giving per-word weights.
3. Extra labels from edit pairs: in (draft -> human target) and (deslop input -> output) pairs, spans that were changed and whose removal lowers the score.
4. Train a token-classification tagger (start from the detector's own encoder, or a small ModernBERT-class encoder) to predict the span weights. Check it against occlusion on held-out texts: overlap of top spans and the deletion score drop.
5. Ship it as `deslop --highlight FILE` (terminal colors and HTML) and use the spans to steer rewrites (rewrite only flagged sentences, keep the rest of the text).

## Eval rule (Alexey, 2026-12-10)

Numbers are not enough. For every eval, read at least 10 outputs side by side with their inputs (mix of twa, podwiki and frontier; best and worst scores) before reporting: grammatical, complete, facts kept, nothing invented, no truncation, no odd unicode or detector gaming, sounds like Alexey. Quote one good and one bad example in LOG.md.

## Highlighter v2: fixable spans (Alexey, 2026-12-11)

Goal: a model that highlights AI-giveaway phrases which, when fixed, give an immediate drop in the slop score; especially patterns stylint cannot encode, and eventually a replacement for the line-based rules. Iterate on its output to reach good human text.

Feedback on v1 (occlusion over 3-8 word windows): boundaries are wrong ("Maven: Can", "module. In", "eval, and", "filed a"); some hits are right ("how I turned that mistake", "everything wastes your time. One that guesses...", "your own agent should pause"); sentence-level tells are missed ("His FAQ bot once filed a real question under the wrong course module.").

1. Candidate units, not windows: sentences, clauses, and noun/verb phrases (spaCy), never crossing a sentence boundary, trimmed of leading/trailing function words and punctuation.
2. Label by replacement, not deletion: for each unit, sample plain rewrites (and deletion), rescore the whole document, gain = score drop of the best rewrite that keeps the facts. Highlight only units with gain >= 0.03; each highlight carries its verified fix.
3. stylint rules as labels: extract character spans for the regex/NLP rules (65 tags, 133 patterns) with their tag; inject violations into low-slop human text to measure which rules move the detector.
4. Tagger v2: span tagging (BIO) + gain regression + rule-category head, trained on 2 and 3.
5. Gold set: good / bad / missed marks from Alexey on the review page; precision = share of flagged spans whose fix gives >= 0.03 drop; recall against stylint spans and the gold set.

## Objective, revised (Alexey, 2026-12-11: "it's too transactional and boring now")

The detector score alone rewards flat, transactional template text: the Ask-for-Help rewrite reached 0.23 by dropping its argument and turning into an event listing. A rewrite, a DPO "chosen" sample or an eval win counts only if:
1. Content coverage: every idea in the original is present (LLM judge, sentence by sentence), not just names, numbers and links.
2. No new plain-stylint violations (lead-ins like "In this lesson, you'll learn:", label lines, filler).
3. Quality: a pairwise judge rates it at least as specific and engaging as the original, in Alexey's voice.
4. Then: lower slop score.
Prefer local edits of flagged phrases over whole-post rewrites, so the argument and voice stay.
5. Pre-clean the original before deslopping (Alexey, 2026-12-11: "not a fault of the model here, clean it from the originals before deslopping"): remove content-level tells that are in the source, not added by the model: platform/format framing ("Lightning Lesson on Maven"), lead-ins ("In this lesson, you'll learn:"), filler that restates logistics. Rules come from the catalog (`detect: llm-prompt` content tells) and stylint; the pre-clean must pass the same coverage gate.
6. Posts are plain text (Alexey, 2026-12-11: "make sure we don't have markdown in posts"): no added `#` headings, bold, `*` bullets, markdown links, backticks or `>` quotes; plain `- ` lines only where the original has them. Hard gate in `deslop_gated.py`.
7. Only units with post copy go in: DataOps units whose body is planning notes (Angle:, Source idea:, "Do not approve ...", "Teaser text not written yet") are skipped. 3 of 154 pipeline units are like that.

## Distill the span fixer into the model (2026-12-11)

The span fixer (`scripts/fixable.py`) is the only method that brings real posts below 0.2 on average (151 pipeline posts: mean 0.607 -> 0.122) while keeping the author's text, but it is a slow search. Distill it:
1. Run the fixer (cosmetic and markdown-only edits rejected, `fixable.cosmetic`) on 600 real AI prose drafts (196 writing-assistant pieces, 404 podwiki pages), split over both boxes.
2. Training pairs: draft -> fixed draft, kept only if the fixed text keeps facts (fact_keep, no invented names), adds no markdown, length within 0.85-1.15, and its score is below the draft's.
3. SFT r5 from base (or from DPO r1) on these pairs plus Alexey's gold fixes from the review tool; eval on the prose and frontier sets; read outputs before reporting.
