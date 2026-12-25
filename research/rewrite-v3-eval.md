# `unslop rewrite` v3: evaluation (2026-12-25)

What was tested: `unslop rewrite --version v3` (bold rewrite + information repair loop + read-through) against `--version v2` (the conservative rewrite of 2026-12-12) and against Claude + blader/humanizer (`SKILL.md` at commit `a32f244`, MIT). The task is Alexey's core requirement of 2026-12-12: a paragraph of AI slop in, normal text out, no information lost.

Result in short (two measurements: v3 at commit `971fd25`, and again at `5256100` after three fixes, called v3h below):

- v3 beats v2 in the blind pairwise judge at both commits: 13-2-5 and 13-2-5 on the dev set (20 texts), 6-1-3 and 7-1-2 on the held-out set (10 texts). Information kept is the same for both.
- Against the humanizer v3 is about level overall and not ahead: 8-11-1 then 11-7-2 on the dev set, 3-6-1 then 4-6-0 on the held-out set. Pooled over the 30 texts that is 11-17-2 at the first commit and 15-13-2 at the second. The two v3 runs tie each other on the dev set (7-7-6), so a swing of about 3 texts is run-to-run noise. v2 loses clearly: 6-22-2 pooled.
- The humanizer reads more natural in 21 to 23 of the 30 texts. It loses information: the judge listed 87 lost items for it against 18 for v3h.
- The detector score did not move. No system brought any text below 0.2, and the credited gain (a gain that holds with commas stripped too) has a median of 0.000 or 0.004.
- These are judgements by Claude. Alexey has not reviewed the outputs yet.

## Setup

- All Claude calls go through `claude -p` on hetzner with the CLI's login and its default model (`claude-fable-5-2`), no tools, `--safe-mode`, empty working directory. That covers the rewriters, the humanizer baseline, the read-through editor and both judges.
- Detector and stylint: `unslop-srv` on pgx2 (port 8010) and `~/deslop/stylint` on pgx2. The base Qwen sampler on pgx2:8006 was down for the whole evaluation (GPU reserved for other work), so `unslop check` produced local-score and rule flags but no gain flags. Paragraph selection in `rewrite` also uses house tells, so every text still had blocks to rewrite.
- v2 here is the 2026-12-12 conservative path plus the two gates added on 2026-12-25 (punctuation gate, stylint gate). Both versions got the same gates.
- Code: the first measurement is v3 at commit `971fd25`. Three fixes came after it (`63e46aa`, `5455525`, `5256100`) and all texts were measured again at `5256100`. See "Second measurement".

## Eval sets

Inputs come from pgx2 `~/deslop/data`: `eval/inputs_frontier.jsonl` (30 Claude Opus drafts, 6 per format), `pipeline_posts.jsonl` (154 DataOps promotion units) and `long_twa.jsonl` (5 long writing-assistant articles). The 20-text set of 2026-12-12 only existed on the laptop, so these are new sets.

- Dev set, 20 texts, seed 20261225 (`scripts/rewrite_eval/select_set.py`): 10 frontier drafts (2 per format: blog post, email, LinkedIn post, newsletter section, technical explainer), 8 pipeline posts (sampled from the 67 that have 80-350 words, one platform variant and real post copy), 2 long articles (`community-observations` 840 words, `ai-engineer-role-survey` 872 words).
- Held-out set, 10 texts, seed 20261226 (`scripts/rewrite_eval/select_heldout.py`): 5 frontier drafts (1 per format), 4 pipeline posts, 1 long article (`07-source-register` 852 words). None is in the dev set. It exists because the read-through phase was designed from the judge's reasons on the dev set.

## Blind pairwise judge

One call per text and pair (`scripts/rewrite_eval/judge.py pairs`). The judge sees the original and the two rewrites as VERSION A and VERSION B, never the system names. The order is drawn with `random.Random(seed)`, seed 20261225 for the dev set and 20261226 for the held-out set. Over all 120 dev judgements the verdict went to A 51 times, to B 57 times and was a tie 12 times, so there is no strong position bias.

Dev set (n = 20). v3a is the first v3 cut, without the read-through phase:

| Pair (X vs Y) | n | Overall X-Y-tie | Natural X-Y-tie | Info X-Y-tie | Items lost X / Y | Items invented X / Y | X shown as A |
|---|---|---|---|---|---|---|---|
| v3 vs v3a | 20 | 15-3-2 | 13-5-2 | 7-0-13 | 8 / 15 | 1 / 7 | 11/20 |
| v3 vs v2 | 20 | 13-2-5 | 13-2-5 | 2-0-18 | 6 / 9 | 0 / 2 | 14/20 |
| v3 vs humanizer | 20 | 8-11-1 | 2-16-2 | 14-0-6 | 7 / 66 | 0 / 10 | 13/20 |
| v3a vs v2 | 20 | 7-10-3 | 7-10-3 | 0-4-16 | 13 / 6 | 8 / 2 | 14/20 |
| v3a vs humanizer | 20 | 8-12-0 | 3-16-1 | 13-0-7 | 13 / 65 | 5 / 8 | 13/20 |
| v2 vs humanizer | 20 | 4-15-1 | 2-17-1 | 14-0-6 | 9 / 73 | 1 / 10 | 10/20 |

By source (overall, X-Y-tie): frontier: v3 vs v2 overall 9-0-1 (n=10); frontier: v3 vs humanizer overall 4-6-0 (n=10); frontier: v2 vs humanizer overall 2-8-0 (n=10); long_twa: v3 vs v2 overall 2-0-0 (n=2); long_twa: v3 vs humanizer overall 2-0-0 (n=2); long_twa: v2 vs humanizer overall 0-2-0 (n=2); pipeline: v3 vs v2 overall 2-2-4 (n=8); pipeline: v3 vs humanizer overall 2-5-1 (n=8); pipeline: v2 vs humanizer overall 2-5-1 (n=8).

Held-out set (n = 10):

| Pair (X vs Y) | n | Overall X-Y-tie | Natural X-Y-tie | Info X-Y-tie | Items lost X / Y | Items invented X / Y | X shown as A |
|---|---|---|---|---|---|---|---|
| v3 vs v2 | 10 | 6-1-3 | 6-1-3 | 1-0-9 | 6 / 5 | 3 / 2 | 6/10 |
| v3 vs humanizer | 10 | 3-6-1 | 1-7-2 | 4-3-3 | 6 / 19 | 5 / 2 | 7/10 |
| v2 vs humanizer | 10 | 2-7-1 | 1-7-2 | 5-3-2 | 6 / 20 | 4 / 2 | 9/10 |

By source (overall, X-Y-tie): frontier: v3 vs v2 overall 4-1-0 (n=5); frontier: v3 vs humanizer overall 1-4-0 (n=5); frontier: v2 vs humanizer overall 0-5-0 (n=5); long_twa: v3 vs v2 overall 1-0-0 (n=1); long_twa: v3 vs humanizer overall 0-1-0 (n=1); long_twa: v2 vs humanizer overall 0-1-0 (n=1); pipeline: v3 vs v2 overall 1-0-3 (n=4); pipeline: v3 vs humanizer overall 2-1-1 (n=4); pipeline: v2 vs humanizer overall 2-1-1 (n=4).

The judge prompt:

> You compare two rewrites of the same text. The ORIGINAL was drafted with AI and reads like it. The task of each rewrite was: turn it into normal text that reads like a person wrote it, without losing any information, and without changing what kind of text it is (a post stays a post, an article stays an article, same structure and purpose).
>
> Judge three things, each as "A", "B" or "tie":
> 1. natural: which version reads more like a person wrote it: plain, direct, natural rhythm, no AI tells (staging like "Here's the thing", rhetorical question plus answer, hype, slogans, tidy contrasts, lists of three for rhythm, emoji bullets, bold labels, em dashes, generic closers), and also no stiff, clumsy or broken sentences.
> 2. info: which version keeps the information of the ORIGINAL better: every fact, number, name, link, example, reason, qualifier, opinion and request to the reader, with nothing invented. Staging, hype and formatting are not information.
> 3. overall: which version is the better result for the task. Both parts matter: a version that reads well but dropped or invented information failed half of the task, and so did a version that kept everything but still reads like AI or reads stiff.
>
> Also list, for each version, the information items of the ORIGINAL it lost or changed (short phrases) and anything it invented (not in the ORIGINAL). Empty lists are fine. Say "tie" only when you really cannot separate them.
>
> Answer with JSON only, no code fence:
> {"natural": "A|B|tie", "info": "A|B|tie", "overall": "A|B|tie", "lost_a": ["..."], "lost_b": ["..."], "invented_a": ["..."], "invented_b": ["..."], "why": "<one or two sentences>"}

## Information audit

One call per text and system (`judge.py audit`). The judge sees the original and one rewrite, no system name, and lists what was lost, changed or invented. It is a different prompt from the one inside the rewrite loop.

Dev set:

| System | Audit: items lost | changed | invented | Texts with no loss, change or invention |
|---|---|---|---|---|
| v3 | 0 | 1 | 0 | 19/20 |
| v3a | 0 | 1 | 0 | 19/20 |
| v2 | 0 | 2 | 0 | 18/20 |
| humanizer | 15 | 2 | 1 | 11/20 |

Held-out set:

| System | Audit: items lost | changed | invented | Texts with no loss, change or invention |
|---|---|---|---|---|
| v3 | 1 | 1 | 0 | 8/10 |
| v2 | 1 | 1 | 0 | 8/10 |
| humanizer | 3 | 1 | 0 | 7/10 |

The audit is less strict than the pairwise judge about dropped emphasis words ("literally", "absolutely", "None whatsoever"), which is why it counts fewer items.

The audit prompt:

> You audit a REWRITE of a text against its ORIGINAL. The rewrite was supposed to change the style only and keep all the information.
>
> List every information item of the ORIGINAL that the REWRITE lost (it is gone) or changed (different meaning, number, actor, a stronger or weaker claim, a dropped or added hedge), and every item the REWRITE invented (a detail, reason, example, claim or opinion that the ORIGINAL does not state or clearly imply).
> An information item is something a reader learns: a fact, number, date, name, link, example, step, reason, result, condition, qualifier that limits a claim, opinion or judgment of the author, request to the reader. Not information: formatting (bold, emoji, bullets, headings style), staging and announcements ("Here's how", "Let me explain"), hype and emphasis words, rhetorical form, hashtags' order, wording and sentence order. An opinion or punchline counts as kept when the rewrite makes the same point in plain words.
> Be complete and strict about real losses and inventions, and do not list style differences.
>
> Answer with JSON only, no code fence:
> {"lost": ["<short phrase>"], "changed": ["<short phrase: original -> rewrite>"], "invented": ["<short phrase>"]}

## Deterministic metrics

`scripts/rewrite_eval/metrics.py`. Names, numbers and links come from `fix.facts`. A stylint finding is new when the rewrite has more findings of that tag than the original. The credited gain is the smaller of the two score drops (as written, commas stripped), floored at 0.

Dev set:

| System | Detector median (as written) | < 0.2 | Median with commas stripped | Credited gain, median | Score up (texts) | Stylint findings, total | New stylint findings (texts) | Names/numbers/links lost | invented | Words vs original, median | Words changed, median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| original | 0.769 | 0/20 | 0.776 | | | 325 | | | | 1.00 | |
| v3 | 0.708 | 0/20 | 0.748 | 0.000 | 7 | 106 | 2 (2) | 4 | 0 | 0.99 | 16% |
| v3a | 0.718 | 0/20 | 0.603 | 0.008 | 5 | 86 | 3 (3) | 7 | 0 | 1.04 | 29% |
| v2 | 0.753 | 0/20 | 0.810 | 0.000 | 5 | 102 | 4 (3) | 1 | 0 | 1.00 | 14% |
| humanizer | 0.864 | 0/20 | 0.872 | 0.000 | 10 | 185 | 39 (13) | 16 | 0 | 0.93 | 23% |

The 4 "lost names" of v3 are capitalized label words, not facts: "Need", "Reproducibility", "Zero" (now "zero") and "How" (a title that lost "How We Built").

Held-out set:

| System | Detector median (as written) | < 0.2 | Median with commas stripped | Credited gain, median | Score up (texts) | Stylint findings, total | New stylint findings (texts) | Names/numbers/links lost | invented | Words vs original, median | Words changed, median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| original | 0.928 | 0/10 | 0.827 | | | 232 | | | | 1.00 | |
| v3 | 0.927 | 0/10 | 0.851 | 0.000 | 6 | 106 | 2 (1) | 0 | 0 | 1.00 | 15% |
| v2 | 0.934 | 0/10 | 0.906 | 0.000 | 7 | 105 | 0 (0) | 0 | 0 | 0.99 | 14% |
| humanizer | 0.916 | 0/10 | 0.858 | 0.000 | 3 | 165 | 19 (4) | 4 | 0 | 0.98 | 12% |

Pipeline statistics, dev set:

| System | Blocks rewritten | of them bold / conservative | fell back to the original | unchanged | info repairs | style repaired | read-through flagged / fixed | Claude cost | median sec/text |
|---|---|---|---|---|---|---|---|---|---|
| v3 | 138 | 133 / 2 | 0 | 48 | 11 | 24 | 85 / 43 | $29.99 | 185 |
| v3a | 165 | 162 / 3 | 1 | 20 | 15 | 32 | 0 / 0 | $26.24 | 197 |
| v2 | 140 | 0 / 140 | 6 | 40 | 19 | 18 | 0 / 0 | $23.97 | 191 |


Held-out set:

| System | Blocks rewritten | of them bold / conservative | fell back to the original | unchanged | info repairs | style repaired | read-through flagged / fixed | Claude cost | median sec/text |
|---|---|---|---|---|---|---|---|---|---|
| v3 | 88 | 83 / 4 | 3 | 38 | 28 | 26 | 85 / 22 | $20.50 | 312 |
| v2 | 91 | 0 / 91 | 8 | 29 | 28 | 30 | 0 / 0 | $14.73 | 204 |


## Second measurement at `5256100` (v3h)

After the first measurement three things changed in the code: the emoji fix (`63e46aa`), the causal-link guard (`5455525`) and Alexey's reviewed tells in the prompts (`5256100`). All 30 texts were rewritten again at `5256100` (folder `v3h`) and judged with the same prompts, seeds and orders. One held-out run failed on an ssh timeout to pgx2 and passed on retry.

Dev set (n = 20):

| Pair (X vs Y) | n | Overall X-Y-tie | Natural X-Y-tie | Info X-Y-tie | Items lost X / Y | Items invented X / Y | X shown as A |
|---|---|---|---|---|---|---|---|
| v3h vs v3 | 20 | 7-7-6 | 6-6-8 | 2-4-14 | 16 / 7 | 1 / 0 | 11/20 |
| v3h vs v2 | 20 | 13-2-5 | 13-2-5 | 2-0-18 | 10 / 6 | 1 / 2 | 14/20 |
| v3h vs humanizer | 20 | 11-7-2 | 3-14-3 | 14-0-6 | 11 / 64 | 1 / 9 | 13/20 |
| v3 vs v2 | 20 | 13-2-5 | 13-2-5 | 2-0-18 | 6 / 9 | 0 / 2 | 14/20 |
| v3 vs humanizer | 20 | 8-11-1 | 2-16-2 | 14-0-6 | 7 / 66 | 0 / 10 | 13/20 |
| v2 vs humanizer | 20 | 4-15-1 | 2-17-1 | 14-0-6 | 9 / 73 | 1 / 10 | 10/20 |

| System | Audit: items lost | changed | invented | Texts with no loss, change or invention |
|---|---|---|---|---|
| v3h | 0 | 0 | 0 | 20/20 |
| v3 | 0 | 1 | 0 | 19/20 |
| v2 | 0 | 2 | 0 | 18/20 |
| humanizer | 15 | 2 | 1 | 11/20 |

| System | Detector median (as written) | < 0.2 | Median with commas stripped | Credited gain, median | Score up (texts) | Stylint findings, total | New stylint findings (texts) | Names/numbers/links lost | invented | Words vs original, median | Words changed, median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| original | 0.769 | 0/20 | 0.776 | | | 325 | | | | 1.00 | |
| v3h | 0.719 | 0/20 | 0.786 | 0.004 | 4 | 95 | 2 (2) | 3 | 0 | 0.99 | 17% |
| v3 | 0.708 | 0/20 | 0.748 | 0.000 | 7 | 106 | 2 (2) | 4 | 0 | 0.99 | 16% |
| v2 | 0.753 | 0/20 | 0.810 | 0.000 | 5 | 102 | 4 (3) | 1 | 0 | 1.00 | 14% |
| humanizer | 0.864 | 0/20 | 0.872 | 0.000 | 10 | 185 | 39 (13) | 16 | 0 | 0.93 | 23% |

| System | Blocks rewritten | of them bold / conservative | fell back to the original | unchanged | info repairs | style repaired | read-through flagged / fixed | Claude cost | median sec/text |
|---|---|---|---|---|---|---|---|---|---|
| v3h | 139 | 134 / 4 | 0 | 44 | 17 | 22 | 107 / 49 | $34.03 | 191 |
| v3 | 138 | 133 / 2 | 0 | 48 | 11 | 24 | 85 / 43 | $29.99 | 185 |
| v2 | 140 | 0 / 140 | 6 | 40 | 19 | 18 | 0 / 0 | $23.97 | 191 |


Held-out set (n = 10):

| Pair (X vs Y) | n | Overall X-Y-tie | Natural X-Y-tie | Info X-Y-tie | Items lost X / Y | Items invented X / Y | X shown as A |
|---|---|---|---|---|---|---|---|
| v3h vs v3 | 10 | 6-0-4 | 6-0-4 | 1-1-8 | 2 / 4 | 1 / 1 | 6/10 |
| v3h vs v2 | 10 | 7-1-2 | 7-1-2 | 2-0-8 | 3 / 3 | 0 / 2 | 6/10 |
| v3h vs humanizer | 10 | 4-6-0 | 3-7-0 | 5-1-4 | 7 / 23 | 3 / 0 | 7/10 |
| v3 vs v2 | 10 | 6-1-3 | 6-1-3 | 1-0-9 | 6 / 5 | 3 / 2 | 6/10 |
| v3 vs humanizer | 10 | 3-6-1 | 1-7-2 | 4-3-3 | 6 / 19 | 5 / 2 | 7/10 |
| v2 vs humanizer | 10 | 2-7-1 | 1-7-2 | 5-3-2 | 6 / 20 | 4 / 2 | 9/10 |

| System | Audit: items lost | changed | invented | Texts with no loss, change or invention |
|---|---|---|---|---|
| v3h | 0 | 1 | 0 | 9/10 |
| v3 | 1 | 1 | 0 | 8/10 |
| v2 | 1 | 1 | 0 | 8/10 |
| humanizer | 3 | 1 | 0 | 7/10 |

| System | Detector median (as written) | < 0.2 | Median with commas stripped | Credited gain, median | Score up (texts) | Stylint findings, total | New stylint findings (texts) | Names/numbers/links lost | invented | Words vs original, median | Words changed, median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| original | 0.928 | 0/10 | 0.827 | | | 232 | | | | 1.00 | |
| v3h | 0.937 | 0/10 | 0.905 | 0.000 | 8 | 93 | 1 (1) | 2 | 0 | 0.99 | 19% |
| v3 | 0.927 | 0/10 | 0.851 | 0.000 | 6 | 106 | 2 (1) | 0 | 0 | 1.00 | 15% |
| v2 | 0.934 | 0/10 | 0.906 | 0.000 | 7 | 105 | 0 (0) | 0 | 0 | 0.99 | 14% |
| humanizer | 0.916 | 0/10 | 0.858 | 0.000 | 3 | 165 | 19 (4) | 4 | 0 | 0.98 | 12% |

| System | Blocks rewritten | of them bold / conservative | fell back to the original | unchanged | info repairs | style repaired | read-through flagged / fixed | Claude cost | median sec/text |
|---|---|---|---|---|---|---|---|---|---|
| v3h | 101 | 94 / 2 | 2 | 30 | 26 | 29 | 90 / 26 | $22.79 | 233 |
| v3 | 88 | 83 / 4 | 3 | 38 | 28 | 26 | 85 / 22 | $20.50 | 312 |
| v2 | 91 | 0 / 91 | 8 | 29 | 28 | 30 | 0 / 0 | $14.73 | 204 |


Reading it: v3h keeps the lead over v2, and the audit finds no lost, changed or invented item on the dev set and one changed item on the held-out set. Against the humanizer it wins the dev set and loses the held-out set. On the held-out set the judge still lists 3 invented items for v3h against 0 for the humanizer. v3h costs more than v3 ($34.03 against $29.99 on the dev set), because the longer prompt and the stricter judge trigger more repairs.

## Losses and what they show

1. The first v3 cut (v3a) lost to v2 head to head, 7-10-3. The judge's reasons were stiff or over-split sentences, padded lead-ins ("To create the app, do the following:"), orphaned label lines, voice switches from "we" to "I", and edits to sentences that were already plain. The read-through phase and the "plain sentences stay" rule came from that. With them v3 beats v3a 15-3-2 and v2 13-2-5, and the held-out set confirms the direction (6-1-3 against v2).
2. v3 loses to the humanizer on naturalness in 23 of 30 texts. The humanizer rewrites the whole text freely: it merges blocks, drops closers and courtesy lines, and restyles headings. v3 keeps blocks 1:1 and every unit of information, so label-per-paragraph layouts, generic closers and tidy contrasts that carry a claim stay. The judge often calls the humanizer's losses "minor" and still prefers it.
3. On short pipeline posts v3 changes little (2-2-4 against v2, 2-5-1 against the humanizer on the dev set). Several outputs are the original with contractions. These posts were already edited by people and have few tells.
4. v3 dropped an emoji that carried meaning in 2 texts: "Received a 👍 reaction on 61% of answers" became "a reaction", and "reacting with the 🚩 emoji" became "the emoji". The formatting stripper deleted it before the information check could see it. Fixed in `63e46aa` (an emoji between two words stays visible to the rewriter and the judge). Both texts were rerun and keep the item now. The first-measurement tables are from before the fix.
5. v3 invents causal links when a repair joins two sentences with "so" or "because". Worst case, held-out `07-source-register`: "Indexed upload; use the instructor's original curriculum instead." became "This upload is indexed, so use the instructor's original curriculum instead." The bold rewrite had it right ("This is an indexed upload. Use the instructor's original curriculum instead."). Stylint flagged that as `choppy-rhythm` and `flat-definition`, and its advice for choppy sentences is to join them with "so" or "because". The style repair did, the information judge passed it, and the read-through repair that would have undone it failed the stylint gate. The pairwise judge counted 5 invented items for v3 on the held-out set against 2 for the humanizer. After the evaluation (`5455525` below) the information judge was told that a causal link the original doesn't state is an addition, and the style repair was told not to add one. On this pair the judge now rejects the "so" version in 3 of 3 calls. The style repair still wrote "so" in 1 of 3 calls, which the judge then catches. In the second measurement the pairwise judge lists 1 invented item for v3h on the dev set and 3 on the held-out set (first measurement: 0 and 5).
6. The same text shows that terse reference notes (a source appendix) should not be rewritten into full sentences. The humanizer left them alone and won.
7. Cost and time: v3 costs about 25-40% more Claude spend than v2 ($30 against $24 on the dev set, $20.50 against $14.73 on the held-out set) and took a median of 185-312 s per text.

## Caveats

- The judge, the rewriters, the humanizer baseline and the read-through editor are all the same Claude model. The read-through editor looks for the same things the pairwise judge punishes, so part of v3's gain over v2 may be agreement between the two prompts.
- n = 30 texts in total, single runs, one judgement per pair.
- The stylint gate enforces rules that are open decisions in `catalog/README.md` (12 `long-sentence`, 13 `choppy-rhythm`). In loss 5 it made the text worse.
- Alexey's verdict is the measure that counts. A review set was not built in this session.

## Reproduce

```
python scripts/rewrite_eval/select_set.py data_local/rewrite_eval_v3/inputs data_local/rewrite_eval_v3
python scripts/rewrite_eval/run_rewrite.py data_local/rewrite_eval_v3 --version v3 --lane 0 --lanes 2
python scripts/rewrite_eval/run_rewrite.py data_local/rewrite_eval_v3 --version v2 --lane 0 --lanes 2
python scripts/rewrite_eval/run_humanizer.py data_local/rewrite_eval_v3 /path/to/humanizer/SKILL.md
uv run --project unslop python scripts/rewrite_eval/judge.py pairs data_local/rewrite_eval_v3 --systems v3 v2 humanizer --seed 20261225
uv run --project unslop python scripts/rewrite_eval/judge.py audit data_local/rewrite_eval_v3 --systems v3 v2 humanizer
uv run --project unslop python scripts/rewrite_eval/metrics.py data_local/rewrite_eval_v3 --systems v3 v2 humanizer
```

The outputs (`data_local/rewrite_eval_v3`, `data_local/rewrite_eval_v3_heldout`) are on hetzner in `/home/alexey/git/burn-ws/deslop-unslop/data_local/` and are not tracked.
