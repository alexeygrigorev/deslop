# Lens 3: training assessment

## Bottom line

A trained rewriter can cross 0.20 on some texts, especially with best-of-N sampling, but the existing models do **not** do it reliably while preserving content. The clearest evidence is SFT r2 on T1:

- I served the existing merged r2 model as-is on pgx2 (`deslop-vllm-r2`, port 8003) and ran `scripts/rewrite.py` with the historical eval settings: 4 samples, temperature 0.8, `min_p=0.05`.
- Sample scores from the pgx2 scorer were **0.4044, 0.0597, 0.4241, 0.2233**.
- With the requested local scorer (`~/.local/bin/slop-detect` on this VM):
  - sample 0 / single-sample output: **0.406**;
  - best-of-4 output (sample 1): **0.068**.
- That 0.068 is **not a usable pass**. Every r2 sample removed all **6 Markdown links** and all **4 math spans** from T1. The best sample also changed the reading order into generic recommendations, dropped the reconstruction check, and lost the specific Gram-matrix properties. `common.fact_keep` still reported 0.889 because it mainly tracks names/numbers, so deterministic link and math checks are essential.
- I stopped the r2 container after the test. Base Qwen on pgx2:8006 and `unslop-srv` on pgx2:8010 were left running.

Recommendation: fund **one bounded training attempt**, with a hard stop at about **20 GPU-hours**, only after rebuilding the data around faithful, structured, fully gated pairs. Do not simply train more epochs on the r2 recipe. The expected gain is a better candidate generator for a gated best-of-N system, not a dependable one-shot “any 1.0 text in, <0.20 and facts intact out” model.

**Scope note (widened 25 Dec, 22:44 Bangkok).** The target is the general case: arbitrary AI-written text, any genre, taken below 0.20 without losing information. T1/T2/T3 are three anecdotes, not validation. The general claim stands or falls on the bench corpus being built in `~/workspace/deslop-program/bench/` (first batch: 60 AI-generated texts, 10 genres, each with genre/topic/prompt header and a local-scorer score in the batch index). Section 1.5 defines how that corpus is used: locked eval first, training pairs second, with a strict contamination rule.

## 1. What training data exists

### 1.1 How the pairs were built

The established method is `scripts/slopify.py` on pgx1/pgx2:

1. Start with a human text already scored as low-slop.
2. Ask a local model to rewrite it in an AI/productivity style (“polished LinkedIn post”, “professional blog article”, “world-class ghostwriter”, and similar prompts).
3. Keep the synthetic high-slop rewrite as the draft and the original human text as the target.
4. In faithful mode, the slopify prompt requires every detail to be kept and only wording/style to change.

`scripts/build_sft.py` then filters pairs:

- draft score at least 0.5;
- at least 80% of the target's names/numbers must already be in the draft;
- draft length at least 85% of target length;
- targets are cleaned of tables of contents, anchor-only links, and em/en dashes.

`scripts/build_dpo.py` builds preference pairs from scored samples. A chosen output normally has to be below 0.20 and keep at least 80% of facts; a rejected output is above 0.50. A relative-margin mode exists and is much weaker: the pgx1 DPO r1 file's chosen outputs average 0.505, and only 43/668 are below 0.20.

### 1.2 Main assets found

| Asset | Where | Size / content | Use and limitation |
|---|---|---:|---|
| Human target pool | pgx1 `~/deslop/data/human/targets.jsonl` | 35,640 texts, all scored <0.20; mean 0.027. Sources: OpenWebText 17,820, SHP 11,437, Enron 6,383 | Large target supply. Mostly generic prose, not Alexey voice, wiki documentation, lists, links, or math. |
| Broader scored human pool | pgx1 `~/deslop/data/human/scored.jsonl` | 43,272 texts; 39,886 below 0.20 | More targets, but needs the same <0.18 and quality filtering before use. |
| Voice pairs, round 1 | pgx2 `~/deslop/data/pairs/sft_voice.jsonl` | 325 pairs; draft mean 0.847, target mean 0.069, all targets <0.20 | Real Alexey/Substack and course-page material. Small. |
| Voice pairs, round 2 | pgx2 `~/deslop/data/pairs/sft_voice_s2.jsonl` plus scored version | 340 pairs; target mean 0.069 | Same distribution as round 1. |
| Voice training pairs | pgx1 `~/deslop/data/sft_voice/pairs_train.jsonl` | 504 pairs, all targets <0.20 | Useful voice supply, still small relative to generic human data. |
| SFT r2 dataset | pgx2 `~/deslop/data/sft_r2.jsonl` | **9,849 rows**: 9,192 human, 657 voice | Built from 10,665 candidates: 325 + 340 voice and 3,000 + 3,000 + 4,000 human pairs; 816 dropped. See the r2 warning below. |
| SFT r4 dataset | pgx2 `~/deslop/data/sft_r4.jsonl` | 7,779 rows: 7,154 human, 570 voice, 55 notes-voice | “Faithful” correction to r2. Better data discipline, but evaluated fact retention was still only about 0.50–0.53. |
| SFT r6 wiki dataset | pgx2 and pgx1 `data/sft_r6.jsonl` | 6,138 rows: 4,942 human, 1,196 voice | Built from 16,677 scored Simple Wikipedia pairs plus voice pairs repeated four times. Draft median 174 words but target median only 76 words, so it teaches shortening; the project status says its apparent gains came largely from comma deletion and it was not adopted. |
| Simple Wikipedia pairs | pgx2 `~/deslop/data/pairs/sft_wiki_all_scored.jsonl` | 16,677 pairs; target mean 0.026, all targets <0.20; draft mean 0.395, only 5,650 drafts >=0.50 | Useful only after selecting genuinely high-slop drafts and fixing length mismatch. Most target/draft pairs are paragraphs, not complete structured documents. |
| Real AI draft pool | pgx1 `~/deslop/data/draft_pool.jsonl` | 2,009 drafts: 1,641 PodWiki, 368 Telegram Writing Assistant | Good on-policy inputs for sampling, DPO rejections, and evaluation. They are not targets. |
| DPO samples r1 | pgx1 `~/deslop/data/pairs/dpo_samples_r1_scored.jsonl` | 8,400 samples; input mean 0.924; output mean 0.710; only 284 outputs <0.20 | Shows how rarely the SFT-era model produced a passing sample. |
| DPO r1 pairs | pgx1 `~/deslop/data/dpo_r1.jsonl` | 668 pairs; chosen mean 0.505, rejected mean 0.889 | Relative pairs, not true “good below threshold” pairs. This explains why DPO r1 preserved facts better but did not solve the score. |
| Span labels | pgx1 `~/deslop/data/hl/draft_pool_spans.jsonl` | 2,009 labelled drafts, 62.9 MB | For the highlighter, not a rewrite SFT dataset. |
| Alexey gold marks | local repo and both boxes, `data_gold/alexey_marks.jsonl` | 9 span marks only | A highlighter test set. It is not enough to train a rewriter. |

### 1.3 What the historical results actually say

The programme brief records the 15 December summary as 240 texts, input slop 0.76 average, base Qwen rewrite 0.77, deslop r2 0.43, and Cadence-9B 0.42. The surviving pgx2 eval logs use the 60-item standard set and 30-item frontier set and report means over all samples, while `STATUS.md` reports the more relevant prose subsets and fact retention:

| Model | Standard/frontier result | Prose-subset result from `STATUS.md` | Interpretation |
|---|---|---|---|
| Base Qwen3.5-9B | single mean 0.755 standard, 0.900 frontier | median 0.897 prose, 0.894 frontier; 0 passing in either subset | Prompting the base model is not enough. |
| SFT r1 | single mean 0.629 / 0.667; best-of-4 mean 0.540 / 0.506 | median 0.722 / 0.476; facts 0.80 / 0.67 | Learns some style but copies the draft. |
| SFT r2 | single mean 0.432 / 0.453; best-of-4 mean 0.286 / 0.353 | median 0.332 / 0.367; only 8/33 prose and 3/29 frontier below 0.20; facts **0.31 / 0.45** | Score improves by dropping or inventing content. The project status explicitly says r2 was rejected. |
| DPO r1 on SFT r1 | single mean 0.630 / 0.620; best-of-4 mean 0.495 / 0.524 | median 0.538 / 0.484; facts 0.80 / 0.68 | Best usable historical model, but nowhere near reliable <0.20. |
| SFT r4 | single mean 0.433 / 0.485; best-of-4 mean 0.300 / 0.378 | median 0.333 / 0.408; facts 0.50 / 0.53 | More faithful data did not fix fact retention. |
| Cadence-9B | single mean 0.430 / 0.563; best-of-4 mean 0.280 / 0.353 | median 0.385 / 0.350; facts 0.73 / 0.57 | Similar score to r2 with better fact retention than r2, but still drops content. It is also CC BY-NC, so it is a benchmark, not a safe base or teacher for this product line. |

Two protocol warnings matter for the programme:

1. **Best-of-4 is not one-shot performance.** r2's best-of-4 standard mean is 0.286, but its single mean is 0.432 and its prose-subset median is 0.332.
2. **T1 is out of domain for the old eval.** The old prose subset requires at least 60% ordinary prose and excludes most list/heading/link material. T1 is a compact structured reading list with six Markdown links and four math spans. A model can score well on the old prose eval and still destroy T1, as r2 did.

### 1.4 What a serious <0.20 run needs that the old data does not provide

A new run should not start until the dataset passes these gates:

- **Target quality:** target score <0.18, not merely <0.20, to leave margin.
- **Input difficulty:** draft score >=0.50, with a substantial slice >=0.80 and some saturated 0.95–1.00 examples. Training mostly on 0.50–0.70 inputs will not teach the programme's actual use case.
- **Full content coverage:** 100% of links, code, formulas, headings, and list items preserved; at least 98% of named facts/numbers preserved; an idea-coverage check, not only `fact_keep`. The old 80% fact threshold is too weak.
- **Length discipline:** output/input word ratio 0.90–1.10 for ordinary pairs. Reject summary pairs. r2 and r6 both show the failure mode when this is loose.
- **Structured-document slice:** at least 3,000 examples containing real headings, lists, Markdown links, tables, code, or formulas. The current corpora are overwhelmingly paragraph prose.
- **Document-level slice:** at least 1,000 examples in the 500–1,500 word range, not only isolated paragraphs. The detector is applied to whole documents and windows.
- **Voice slice with real weight:** at least 2,000–3,000 Alexey-voice or real-pipeline pairs after gating. In r2, voice was only 657/9,849 rows (6.7%).
- **Locked validation:** the bench corpus (section 1.5) is the primary general-case validation, backed by the existing standard/frontier sets and a larger internal validation file. T1, T2, and T3 must remain held out and must not be trained on.

A practical SFT target is **12,000–15,000 pairs**:

- 6,000 faithful general-prose pairs rebuilt from the existing human target pools;
- 3,000 voice/real-pipeline pairs with human or fully gated targets;
- 3,000 structured wiki/docs pairs, including Markdown links and formulas;
- 1,000–2,000 long-document pairs;
- the remainder as hard saturated examples from the real draft pool with verified targets.

The raw target supply is sufficient. The expensive part is creating **faithful high-slop inputs and verified targets**, especially for structured and real-pipeline texts.

### 1.5 The bench corpus: eval first, training second

The bench corpus (`~/workspace/deslop-program/bench/`) is AI-generated text across 10 genres: linkedin-post, blog-howto, blog-opinion, marketing-landing, email-newsletter, wiki-definition, technical-docs, course-lesson, report-summary, faq-answer. First batch: 60 texts (generation in progress at the time of writing; the six wiki-definition files present run 207–245 words each). Every file carries its genre, topic, and generation prompt in a header, and each batch gets an index with local-scorer scores. This is the first corpus in the programme whose inputs are **real AI output on the target distribution**, rather than human text slopified after the fact. That difference is exactly what the old pairs lack.

**How it doubles as eval data.** The bench is the programme's general-case validation set, used in three tiers:

| Tier | Size (of 60) | Use | Rule |
|---|---:|---|---|
| Locked test | 20 (2 per genre) | Final measurement only | Never trained on, never used to tune the pipeline or pick thresholds. This tier produces the honest generalisation number. |
| Working / dev | 40 (4 per genre) | Pipeline iteration, model selection, threshold setting during development | Once a working-tier text's pipeline output is consumed as a training target, that text is **retired from eval permanently**. |
| Replenishment | future batches | Restore eval size | Each new bench batch (fresh topics, same genre recipe) refills the locked tier, so the eval never silently shrinks into the training set. |

Reporting on the bench must be **per genre and per length**, not one pooled mean: report single-sample pass rate, best-of-4 pass rate, facts-adjusted pass rate, and the worst-genre pass rate. A model that fixes blog posts and destroys technical docs has not solved the general task. One gap to close in the next batch: the wiki-definition files are all ~200–250 words, i.e. a single detector window. Lens 1's evidence says longer texts behave differently (no system got any of 30 longer real texts below 0.20), so later batches need a deliberate length spread, including 500–1,500-word texts in the prose genres.

**Training pairs built from the bench.** For each working-tier text, run the best pipeline the programme has (mechanical surface normalization, then the unslop fix/rewrite chain, then best-of-N sampling from the current best model) and keep the best output that passes **all** gates: score <0.18, fact/idea coverage, exact link/formula/code preservation, length ratio 0.90–1.10, stylint clean, manual audit on a sample. That gives pairs of the form:

- **SFT pair:** AI original (input, typically 0.8–1.0) → best gated pipeline output (target). These are the highest-value pairs in the programme: the input is genuine AI output, and the target is achievable by construction, because a real system already produced it from that input.
- **DPO pair:** chosen = best gated pipeline output; rejected = the AI original itself (or the worst on-policy sample). This works even when the best output is only 0.30–0.50: it is a true relative pair on the real distribution, unlike the old DPO r1 file whose “chosen” outputs averaged 0.505 without being pipeline bests.

Expected yield, stated honestly: low at first. The pipeline evidence so far (unslop fix saturates at 0.442 on T1; lens 1 found no sub-0.20 result on 30 longer texts; r-era sampling produced a passing sample in only 284/8,400 tries) suggests perhaps **10–30% of bench texts will yield a sub-0.18 gated target** with the current pipeline. From 40 working-tier texts that is roughly 4–12 SFT pairs and up to ~40 DPO pairs. That is a seed set and a dev signal, **not training scale** — and it is biased toward the texts the pipeline already finds easy. The hard texts, which are the actual problem, produce no SFT target this way.

So the bench recipe has to be scaled into a separate **bench-train corpus**: generate 2,000–5,000 fresh AI texts with the same genre/topic/prompt recipe (new topics, never the eval topics), run the same best-pipeline-plus-gates process, and keep the passing pairs. At the same 10–30% yield that gives roughly 200–1,500 gold pairs on the true input distribution, which then anchor the much larger slopified-pair bulk from section 1.4. Cost control matters here: the Claude-based fix chain cost about $0.31 and ~4 minutes for one T1 rewrite, so Claude targets for 3,000 texts would run to roughly $900 and days of wall time. Use the local pipeline (fix chain + best-of-8 sampling + gates, an estimated 2–4 GPU-hours per ~3,000 texts based on the Phase 3 sampling budget) for bulk target production, and reserve Claude-assisted targets for a 200–300-text hard-case subset (roughly $60–90 at the T1 rate), where a human-quality target is the only way to teach the hard cases at all.

## 2. Concrete training plan

### Phase 0: benchmark and gates first — 1–2 hours

Before training:

1. Run r2, r4, DPO r1, base Qwen, and Cadence on the bench corpus (working tier for iteration, locked tier untouched until final measurement) with four samples each, reported per genre.
2. Report single-sample and best-of-4 separately.
3. Add deterministic gates for exact link preservation, formula preservation, code preservation, list-item count, and heading structure.
4. Add an idea-coverage judge and a manual read of at least 20 outputs.
5. Freeze the success rule before seeing the new model's results:
   - at least 70% of held-out texts below 0.20 in a single sample;
   - at least 85% below 0.20 at best-of-4;
   - median fact retention at least 0.95;
   - zero unexplained link/formula/code loss;
   - no systematic shortening outside 0.90–1.10 length ratio.

This prevents another r2-style result being declared a win from the score alone.

### Phase 1: rebuild the data — 6–12 GPU-hours, split across both boxes

1. Re-score and re-filter the existing human, voice, and wiki pair files.
2. Regenerate slopified drafts in faithful mode for targets whose existing draft is too weak, too short, or not difficult enough.
3. Build the structured slice by slopifying human documentation/wiki documents while masking and restoring links, formulas, and code during quality checks.
4. Generate targets for real PodWiki/TWA drafts only where a human target exists or a candidate passes score, coverage, stylint, length, link, math, and manual-audit gates. Cap model-generated targets at 25% of the SFT set.
5. Build the bench-train corpus from section 1.5: generate 2,000–5,000 fresh AI texts on the bench genre recipe (new topics only), run the best local pipeline plus all gates on each, and keep the passing outputs as gold pairs (AI original → best pipeline output). Add the bench working-tier pairs the same way, retiring those texts from eval.
6. Build `sft_r7.jsonl` with 12,000–15,000 accepted pairs and a separate locked validation file. The bench-derived gold pairs are a minority of the rows but are never diluted below ~10% of the set: they are the only pairs whose inputs are real AI output.

Historical throughput supports this estimate: GPU scoring processed roughly 66–117 documents/second in the r2 build logs, so scoring is not the bottleneck. Generation, coverage judging, and filtering are.

### Phase 2: SFT r7 — about 3.5–5 GPU-hours on one GB10

Use the existing training stack (`scripts/train/sft.py`):

- **Base:** Qwen/Qwen3.5-9B, thinking disabled. This keeps the existing tokenizer, merge script, vLLM serving path, and scorer comparisons.
- **Method:** LoRA SFT, rank 64, alpha 128, dropout 0.05, the existing attention/MLP target-module list.
- **Length:** max sequence length 4,096.
- **Batch:** 1 per device with gradient accumulation 16, as in the existing scripts.
- **Epochs:** 1 first. Do not repeat r2's 2 epochs.
- **Learning rate:** 1e-4 cosine. r2 used 2e-4 for 2 epochs and overfit/invented; r4's 1-epoch run is the safer precedent.
- **Loss:** completion-only, as in `sft.py`.

Measured precedents:

- r2: 9,849 examples, 2 epochs, 1,232 steps, **24,199 seconds = 6.72 GPU-hours**, peak reserved memory 23.0 GB.
- r4: 7,779 examples, 1 epoch, 487 steps, **11,036 seconds = 3.07 GPU-hours**, peak reserved memory 23.0 GB.
- r6: 6,138 shorter examples, 1 epoch, 384 steps, **4,960 seconds = 1.38 GPU-hours**.

A 12,000–15,000-example r7 with longer structured documents should therefore be budgeted at **3.5–5 GPU-hours**, plus about 0.5 hour to merge, serve, and evaluate.

Train **fresh from base**, not from r2. r2's problem is learned behaviour, not a lack of epochs.

### Phase 3: gated rejection sampling and DPO — 6–10 GPU-hours

Only do this phase if SFT r7 passes the fact/structure gates. If it does not, stop and fix the data instead of adding DPO.

1. Sample 8 rewrites each for:
   - the 2,009 real PodWiki/TWA drafts;
   - the bench working-tier originals and the bench-train generation batch (fresh topics, never the locked tier); and
   - about 1,000 structured synthetic validation-like training inputs, excluding all locked tests.
2. Score every sample and apply the deterministic and coverage gates.
3. Build a small rejection-sampling SFT set from 2,000–4,000 verified samples below 0.18. Continue training briefly, or fold these into a second SFT epoch only if validation improves.
4. Build **2,500–4,000 DPO pairs**:
   - preferred: a human target where one exists, otherwise a fully gated sample below 0.18;
   - rejected: the highest-slop on-policy sample for the same input, preferably above 0.50;
   - reject pairs whose chosen output loses links, formulas, code, list items, or ideas.
5. DPO settings from the existing stack: LoRA rank 32, alpha 64, beta 0.1, learning rate 1e-5, 1 epoch, max length 4,096.
6. Merge, serve, and evaluate with the same locked protocol.

Budget:

- sampling and scoring: **2–4 GPU-hours**;
- rejection-sampling SFT: **1–2 GPU-hours**;
- DPO: **4–7 GPU-hours** because each pair carries prompt + chosen + rejected and a reference policy;
- merge/evaluation: **0.5–1 GPU-hour**.

### Phase 4: one optional iteration — 5–8 GPU-hours, only on evidence

Repeat Phase 3 once only if the first DPO round improves the **facts-adjusted pass rate**, not just the mean score. Stop if:

- single-sample pass rate does not rise at least 10 percentage points;
- fact retention falls;
- structured-document performance does not improve;
- or manual reading finds detector gaming, dropped arguments, or invented details.

### Total cost

| Scope | GPU-hours | Elapsed time if GPUs are reserved |
|---|---:|---:|
| Gates and baselines | 1–2 | 1–2 hours |
| Data rebuild (incl. bench-train target production) | 6–12 | 4–8 hours, parallelisable |
| SFT r7 + merge/eval | 4–5.5 | 4–6 hours |
| RFT + DPO + eval | 6–10 | 6–10 hours |
| **First full attempt** | **17–29 GPU-hours** | **about 14–24 hours** |
| Optional second DPO iteration | +5–8 | +5–8 hours |

There is no cloud-spend line in the inventory; these are owned GB10 boxes. The real cost is opportunity cost: exclusive GPU time, Glimmer/base-Qwen downtime, and delayed bench work. I recommend a hard cap of **20 GPU-hours before a go/no-go review**.

## 3. GPU placement and current conflicts

Inventory snapshot taken during this assessment:

### pgx1

- `pgx-glimmer15` is up and vLLM is serving **Glimmer on port 8003**.
- The Glimmer process was using **68,577 MiB** of GPU memory. Training peaks at about 23 GB reserved, but that does **not** make co-location safe: vLLM has reserved a 0.6 GPU-memory-utilisation budget, host memory is unified, and a training job can starve or destabilise the serving process.
- The GLM containers on pgx1 were exited at the time of the check, and no GLM compute process was visible. The brief says a GLM 127-case bench run is part of the current workload, so treat the box as **reserved/contended**, not free: if the bench run starts or resumes, it needs the same GPU and may switch the served model.
- pgx1 has the training scripts and much of the data, but its `~/deslop` tree does not currently expose the same `models/` and `runs/` layout as pgx2. The r6 precedent trained on pgx1 after copying the dataset and stopping the local vLLM service. A new pgx1 run needs that setup repeated and about 19 GB for the base model if it is not already in the mounted model path.

**Placement:** use pgx1 for the SFT only during an explicitly reserved window when Glimmer is stopped and the GLM bench is not scheduled. It is also a good second box for Phase 1 generation/scoring.

### pgx2

- Base Qwen3.5-9B is serving on **port 8006** (`deslop-vllm-fixable`, up about 5 hours at the check), using about 47.5 GB.
- `unslop-srv` is up on **port 8010** (13 days). Its process was using about 4.8 GB. The service depends on the base Qwen sampler for gain flags, so stopping base Qwen degrades `unslop check` even if the 8010 process stays up.
- The canonical deslop models and runs are here: base Qwen in `~/deslop/models/Qwen3.5-9B`, and merged SFT r1/r2/r4 and DPO r1 under `~/deslop/runs/`, each full run taking roughly 19–23 GB.
- I temporarily started r2 on port 8003 for the T1 test. It coexisted with base Qwen at `gpu-memory-utilization 0.35`, but generation was slow and this is not a model for a full training run.
- GLM containers on pgx2 were also exited at the check. As with pgx1, do not infer that the box is unreserved.

**Placement:** pgx2 is the natural home for data scoring, baselines, merged-model storage, and final serving/evaluation. A full SFT or DPO run there requires stopping base Qwen on 8006 and any r2/r4 server on 8003; `unslop-srv` should either be stopped or explicitly accepted as degraded during the run.

### Recommended schedule

1. **Phase 1 on both boxes** while services are live, using short scoring/generation jobs that can tolerate contention.
2. **Reserve pgx1** for SFT r7: stop Glimmer, confirm no GLM bench window, train, then restore Glimmer.
3. **Keep pgx2 live** during SFT for scorer and data work.
4. **Reserve pgx2** for DPO/evaluation if pgx1 must return to Glimmer; accept that base Qwen and full unslop gain flags are down in that window.
5. Do not train on both boxes simultaneously for the same model. Use the second box for generation and evaluation instead.

## 4. Costed recommendation

### Recommended decision

Proceed with **Phase 0 + Phase 1**, then make a data-quality decision before committing the full training budget.

- **Spend first:** 7–14 GPU-hours on baselines, gates, the bench-train build, and the rebuilt dataset.
- **Then:** 4–5.5 GPU-hours on SFT r7 if at least 12,000 pairs pass the strict gates, including at least 3,000 structured examples.
- **Then:** 6–10 GPU-hours on gated RFT/DPO only if r7 preserves facts and structure.
- **Hard stop:** 20 GPU-hours without a bench locked-tier result of at least 50% single-sample <0.20, 75% best-of-4 <0.20, median fact retention >=0.95, and zero systematic link/math loss, with no genre at 0% pass. Those are intermediate go/no-go thresholds; the final target remains 70% / 85% as above, measured on the locked tier only — a score on texts the model trained on proves nothing about the general case.

### What I expect

Based on r1, r2, r4, DPO r1, and r6, another SFT run will probably move the single-sample median from the historical 0.33 prose range toward roughly 0.25–0.35 and will produce more best-of-4 passes. That is a forecast from the plateau across four historical runs, not a measured result. I do **not** expect data scale alone to produce reliable <0.20 on saturated frontier or structured texts. The missing capability is not “more of the same pairs”; it is faithful structured data plus an objective that punishes content loss as strongly as it rewards a low detector score.

### Best use of a trained model

Even if r7/DPO succeeds partially, deploy it as a **candidate generator** inside the existing gated system:

1. sample 4–8 rewrites;
2. score each;
3. reject any candidate that loses links, formulas, code, list structure, facts, or ideas;
4. return the lowest-scoring surviving candidate;
5. fall back to span-level editing when no whole-text candidate survives.

That architecture can honestly reach <0.20 on the subset where a valid candidate exists. A claim that a single greedy rewrite will take any 1.0-scoring text below 0.20 without information loss is not supported by the inventory.

### What not to do

- Do not continue training r2; its fact retention is the worst in the table.
- Do not train on the r6 wiki mix as-is; its targets are systematically much shorter than its drafts.
- Do not use the old DPO relative-margin pairs as “good” examples; their chosen outputs average 0.505.
- Do not distil Cadence outputs into the preferred side without a licence decision, and do not use Cadence as the base for a product model. Its fact retention also fails the proposed gate.
- Do not optimise for the detector alone. The project history already contains the counterexample: low scores obtained by deleting commas, dropping substance, and turning a post into a flat listing.
