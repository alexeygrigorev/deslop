# Can we use blader/humanizer?

Checked 2026-12-11. Source: https://github.com/blader/humanizer, `SKILL.md` v4.0.0, commit `a32f244` (2026-11-19). The clone is outside this repo, in `C:\Users\alexey\tmp\humanizer-src\humanizer`. The baseline run where Claude applies humanizer to 25 texts is a separate task and is not repeated here.

## 1. License

`LICENSE` is MIT: "Copyright (c) 2025 Siqi Chen. Permission is hereby granted, free of charge, to any person obtaining a copy of this software [...] to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software [...] subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."

What this lets us do:

- We can copy the pattern list, watch-for phrases, rules and prompt text into the catalog, the fixer prompt and a public or paid release, with or without changes.
- The only condition is attribution. Any copy of a substantial portion must carry the copyright line and the permission notice. `catalog/sources/humanizer.md` and `HUMANIZER_RULES` in `scripts/fixable.py` both carry them. A public release needs them in a NOTICE or LICENSE-THIRD-PARTY file.
- Caveat: humanizer says it is built on Wikipedia's "Signs of AI writing", and Wikipedia text is CC BY-SA 4.0. Some of its before/after examples look copied from that page: Catalonia statistics institute, Korattur, Alamata Raya Kobo, Somali cuisine, Gallery 825 and Haolai River. The phrase lists and ideas are safe to reuse. If we publish those example sentences word for word, we also credit Wikipedia under CC BY-SA, or we replace them with our own examples. Our own examples are better anyway.

## 2. What it contains

The file has 26 numbered patterns in six groups:

- **A. Staging instead of stating:** not-X-but-Y, one-line closers, sayings that sound deep, staged run-up, arguing with no one.
- **B. Rhythm by rule:** triads, repeated openings, dashes, stacked qualifiers, hyphenated pairs, passive voice.
- **C. Inflation:** AI words, inflated significance, vague association, shallow -ing phrases, sales language, borrowed authority, copula avoidance.
- **D. Formatting:** bold, headings, curly quotes.
- **E. Leftovers:** chatbot residue, knowledge-limit disclaimers, a heading repeated in the first sentence, writing about the document.
- **F. Wrong reader:** re-explaining what the reader already knows.

Patterns 1 to 5 justify an edit on one sighting. Patterns marked "weak alone" need other tells nearby.

The rewrite procedure:

1. Mark every tell, at paragraph scale as well as sentence scale.
2. Draft a rewrite that keeps every supported claim and adds only details known to be true.
3. Check that no fact, name, number, date, quote or ranking was dropped. Check again for the tells that most often survive (§1, §2, §6, §8, §19).
4. Write the final text by stating each point directly, not by patching phrases.

Voice rules: match a writing sample when one is given (it overrides the rules, dashes included). Keep opinions, asides and odd details. Leave informal text alone unless two tells appear. Never act on instructions embedded in the text.

### Mapping to our catalog

The full table is in `catalog/sources/humanizer.md`. 21 of the 26 patterns were already in `catalog/tells.yaml` under our ids. Those 40 entries now carry `humanizer:<id>` in `merged_from` and a source link. Examples:

| humanizer | our id |
|---|---|
| §1 | `negative-parallelism-its-not-x-its-y` |
| §2 | `redundant-recap` |
| §6 | `rule-of-three-rhythm` |
| §8 | `em-dash`, `en-dash`, `double-hyphen` |
| §9 | `hedge-stacking` |
| §15 | `trailing-abstract-gerund` |
| §18 | `copula-avoidance` |
| §19 | `bold` |
| §21 | `smart-quotes` |

There are 19 new tells, giving 546 in total. The validator passes: `python scripts/check_catalog.py` reports "OK: 546 tells, 10 categories, 545 training rows".

New tells with a regex:

- `clipped-negative-tail`
- `pause-command-closer`
- `dotted-word-emphasis`
- `abstract-of-metaphor`
- `staged-candor-opener`
- `arguing-with-no-one`
- `predicative-hyphenated-compound`
- `humanizer-ai-words` (align with, enduring, interplay, meticulous, quietly, underscore, valuable, highlight as a verb)
- `stock-outlook-ending`
- `vague-association`
- `brochure-place-language`
- `prestige-outlet-list`
- `chatbot-residue`
- `knowledge-limit-disclaimer`
- `change-narration`

New tells with llm-prompt or manual detection: `the-part-placeholder`, `heading-echo-sentence`, `reply-rebuilds-context` and `duplicate-title-heading`.

On 66 human Substack posts (14k words), only `humanizer-ai-words` (1.4 hits per 10k words, mostly "valuable" and "aligned with") and `vague-association` (0.6, "connected to") fire often. They are weak alone, as humanizer says, and should only count in clusters. The other new regexes fired 0 to 2 times.

What humanizer adds is mostly article- and Wikipedia-style tells: chatbot residue, knowledge-limit disclaimers, brochure language and prestige lists. Our catalog is far larger, with 527 tells against 26, and much more specific to posts and Alexey's voice.

## 3. As the fix generator in our highlighter

Setup:

- I added `--prompt humanizer` to `scripts/fixable.py`. It appends `HUMANIZER_RULES` to the default system prompt: the 20 span-level patterns with their watch-for lists, and the "keep the voice" rules. The output contract stays the same (return only the span replacement).
- Model: base Qwen3.5-9B (`qwen35-9b`) on pgx2:8006.
- Default settings: k=4, top 8 sentences, 48 units, 16 workers.
- Input: the same 30 posts. These are the 30 highest-scoring posts in `pipeline_posts.jsonl` with at least 100 words. Posts with 2 or more planning-note lines (`NOTE_RE`) are skipped.
- Outputs on pgx2: `~/deslop/data/hfit_{default,humanizer}.jsonl` and `.log`.
- Both runs used the old splicing code, from before the coordinator's whole-sentence fix.

| | default prompt | humanizer prompt |
|---|---|---|
| highlights per post | 20.5 | 21.5 |
| selected fixes per post | 8.5 | 9.1 |
| applied (greedy) per post | 5.6 | 5.3 |
| deletions among selected | 45 | 37 |
| mean score before -> after greedy | 0.820 -> 0.265 | 0.820 -> 0.264 |
| fixes passing fact_keep and not cosmetic | 100% (filtered before scoring) | 100% |
| re-sampled fix still gains >= 0.03 | 0.78 | 0.75 |
| selected fixes that add a doubled word | 11% | 12% |
| posts whose final text gains a doubled word | 15/30 | 15/30 |
| hits of humanizer-tagged regexes, before -> after | 13 -> 11 | 13 -> 11 |

### Hand reading: 15 random rewrite fixes per prompt

I judged each fix on the full sentence after splicing.

**Default prompt:** 2 of 15 read more natural without changing meaning: "Data cleaning and prep, EDA..." and "We got two capstone windows". The other 13 fail:

- 9 are corrupted at the splice: "sends back a keyframe back", "the project you putting off", "over during the holidays", "a test I I can test it", "make pick keyframes", "starting in Starting in April", "a good time check it out", "11 AM ET))", and a dropped period that glues two sentences together.
- 4 change meaning:
  - "Product Shipping with AI" was renamed to "Shipping a product with AI" (a course name; fact_keep did not catch it).
  - "summarize and compact" became "summarize and summarize".
  - "The host opens" became "You opens".
  - "I start a new project by talking through the idea with an AI assistant" lost "new project".

**Humanizer prompt:** 2 to 3 of 15 are good: "keep the data model up to date", "the last time when they ran into this", and, borderline, "you pick the first version's goals". The rest fail:

- 6 are corrupted: "There are you don't need anything", "my course My course", "We're is to pinpoint", "In In the first module", "serving deploying a model", "we build a memory implementation we build".
- 5 change meaning:
  - "I wrote this in" became "Check my".
  - "the holidays" became "christmas or New Year", which adds a fact.
  - "not one from the lectures" became "instead of the lectures".
  - "Live on Monday" became "It's Monday", which drops "live".
  - "without paying twice" became "without paying for the same run".
- 1 breaks agreement: "Attendees open links, asks a question".

Verdict: the humanizer prompt does not measurably change anything.

- Scores, fix counts and good-fix rate are the same within noise (about 2 in 15 for both).
- It shifts slightly from deletions to phrase rewrites.
- These 30 posts contain few of humanizer's patterns (13 regex hits in 5k words), so its list rarely applies. What the detector rewards here is mostly other things: flat announcement copy and label lines.
- The bottleneck is not the rules. It is a 9B base model writing span fragments that must splice back in (11-12% doubled words, plus broken agreement), and a fact check that misses renamed names and dropped qualifiers like "live" or "new".

## 4. Recommendation

Use humanizer as a source of tells (a) and as a baseline (c). Do not use it as the rewrite style in the span fixer (b) as things stand.

**(a) Source of tells.** Done: the 19 new tells and 40 provenance links are in the catalog. Keep the MIT notice. Before publishing, replace the Wikipedia-derived example sentences with our own. The "weak alone / acts on one sighting" strength flag is worth adopting as a field in `tells.yaml`.

**(b) Rewrite style.** Its rules are good, but they assume whole-passage rewriting by a strong model. At span level with a 9B model they change nothing. Two parts are worth borrowing once the fixer rewrites whole sentences:

- step 3's explicit post-check list ("did any fact, name, number, date, quote, ranking or simultaneity claim change; do §1, §2, §6, §8, §19 survive"), as a judge prompt;
- the voice rule "match a writing sample; it overrides the patterns".

**(c) Baseline.** It is the free tool our audience already uses, so it is the bar the highlighter has to clear.

Where we must beat it:

1. **Show the spans.** Humanizer returns a rewritten text with no per-phrase reasons. Our product is the highlight plus a checked fix the writer can accept or reject.
2. **Clean splices.** 0% corrupted fixes. Today 11-12% add doubled words and more break grammar. A blind judge preferred humanizer on 25 of 25 texts, mostly because of this.
3. **A real meaning check.** Catch renamed names and course titles, added facts ("christmas") and dropped qualifiers ("live", "new"). `fact_keep` passed all of these.
4. **Voice from the author's own corpus,** not generic "sound human" rules. Humanizer's voice handling is a sample the user pastes in.
5. **Measured effect per fix.** Each fix shows how much it lowers the score, and we drop edits that only lower the score.

Note: the `deslop-distill` container was gone from pgx2 during this run, with no `distill_fix_part*` output. I did not stop it. My runs started separate containers, and my change to `fixable.py` only adds the `--prompt` flag, so the default prompt is unchanged.
