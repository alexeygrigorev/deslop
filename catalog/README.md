# Deslop tells catalog

This folder is the single place for the AI-writing tells that were spread across Alexey's repos: stylint, the AI Shipping Labs repos and the assistant skills (bots-management, telegram-writing-assistant and a few others). The deslop model, the highlighter and the review prompts all read from here.

Files:

- `tells.yaml`: the merged, deduplicated list (524 tells at the merge; 551 on 2026-12-25 after tells from Alexey's reviews were added). Edit this file from now on.
- `tells_for_training.jsonl`: 545 highlighter labels cut from the tells' bad examples.
- `SCHEMA.md`: the entry format of the source extracts.
- `sources/stylint.md`, `sources/aisl.md`, `sources/assistants.md`: the raw extracts collected on 2026-12-11 (442 + 54 + 132 = 628 entries). Kept as evidence. Do not edit them.
- `../scripts/check_catalog.py`: the validator. Run `python scripts/check_catalog.py` from the deslop root after every edit.

## How the merge was done

Two entries were merged when they describe the same tell (same banned word or phrase, same construction), even under different ids. 75 merged groups absorbed 104 entries, so 628 became 524.

- The stylint id wins when stylint has the tell. Otherwise the first source's id is kept.
- `source` lists are unioned. All distinct `bad` and `good` examples are kept verbatim.
- `description` is the most specific one (the longest). The other descriptions are kept in `notes` with a `[source:id]` prefix.
- `detect`, `pattern` and `notes` become lists when the merged sources disagree.
- `merged_from` lists every source entry (`stylint:cleft`, `aisl:cleft-framing`, `assistants:cleft-sentence`).
- Family entries that group many banned words (`ai-style-vocabulary`, `hype-words`, `stock-phrases`, ...) stay as their own tells. Their `related` field points to the single-word stylint entries they overlap.
- Lists that only restate stylint's banned lists were folded into the stylint umbrella tags `banned-word`, `banned-phrase` and `banned-opener`.
- stylint listed one tell twice (`abstract-subject` tag plus the `abstract-noun-subject` judgment prompt), so those two are merged too.

Fields added on top of `SCHEMA.md`:

- `category`: one of the 10 below.
- `scope`: `posts`, `emails`, `pages`, `articles`, or `all` when every scope applies. It comes from the source paths and notes. stylint-only entries default to `articles, pages`, because stylint lints technical markdown prose.
- `conflicts`: quoted disagreements between sources, with dates and ids.
- `merged_from` and `related`.

## How to use it

- **Lint or highlight:** take tells whose `detect` is `regex` or `stylint:<tag>`. Their `pattern` runs as is, except entries written as `substring, case-insensitive: ...` or `logic: ...`, which describe stylint code.
- **LLM review pass:** take tells with `detect: llm-prompt` in the right `category` and `scope`, and put their `description` plus one bad/good pair into the prompt.
- **Writing rules for a channel:** filter by `scope` (for example `posts` or `all`), then read `conflicts` before you enforce a rule there.
- **Highlighter training:** use `tells_for_training.jsonl`. Every row has `tell_id`, `category`, `text` (a bad example), `span` (the exact substring that is the tell) and `fix` (the paired good example, or null). `span_from` tells you how the span was found:
  - `pattern` (300 rows): the tell's regex matched. A bare `?` is widened to its sentence.
  - `whole` (245 rows): the example is one short sentence-level instance of a judgment tell, so the whole example is the span.
- Rows were dropped when the bad example is an instruction ("Do not use em dashes"), a comma list of banned words, a template ("X is A. Y is B."), or a bare term with no context. 227 tells have at least one row. 184 rows have a fix.

## Taxonomy

| category | what it covers | tells | regex / stylint | llm-prompt | detector-only | manual | training rows |
|---|---|---|---|---|---|---|---|
| vocabulary | banned words, idioms, stock phrases | 174 | 157 | 16 | 0 | 1 | 83 |
| framing-meta | signposting, throat-clearing, evaluative lead-ins, process leaks | 100 | 83 | 14 | 0 | 3 | 112 |
| hype-register | hype, puffery, announcement register, inflated intensity | 65 | 56 | 7 | 0 | 2 | 34 |
| rhetorical-pattern | not-X-but-Y, mirrored pairs, triads, clefts, staged reveals, rhetorical questions | 47 | 28 | 18 | 0 | 1 | 86 |
| sentence-construction | abstract or inanimate subjects, nominalizations, passive, vague pointers | 46 | 23 | 22 | 0 | 1 | 107 |
| content-fabrication | invented or unsourced facts, contradictions, lost reasons, no position | 34 | 5 | 21 | 0 | 8 | 22 |
| formatting-punctuation | dashes, quotes, bold, emoji, tables, links, code blocks | 32 | 25 | 6 | 0 | 1 | 33 |
| structure-headings | headings, sections, lists and lead-ins, templates, landing-page design | 27 | 9 | 9 | 0 | 9 | 24 |
| rhythm | sentence and paragraph length, fragments, uniformity, density | 13 | 9 | 2 | 2 | 0 | 22 |
| voice-register | stiffness, third person, corporate "we", sanded voice, the slop score | 13 | 6 | 4 | 0 | 3 | 22 |
| **total** | | **551** | **401** | **119** | **2** | **29** | **545** |

The detect columns count each tell's first method: `regex` and `stylint:*` go to regex/stylint, `detector` goes to detector-only. Scope counts: 480 articles, 69 pages, 61 posts, 55 emails, 38 all. Counted from `tells.yaml` on 2026-12-25; the training rows were cut at the 524-tell merge and do not cover tells added later.

## Conflicts that need Alexey's decision

`tells.yaml` holds 47 quoted conflicts on 39 tells. Several of them come down to one decision, so they are grouped into the 24 decisions below. Each line names the tell id and the options.

1. `em-dash`: ban it everywhere (t2215u; newsletter alexey-style.md 2026-12-02), or allow one dash for an aside, as in his own edit "works offline too – also on planes" (critique-style 2026-10-30)?
2. `double-hyphen` / `dash-parenthetical` (spaced ` - `): banned in BM posts, emails and landings (t2215u, t827u), but it is the house connector in TWA articles and DTC docs (AGENTS.md 2026-12-09 "Always put spaces around dashes"). Options: ban everywhere, or allow it in articles only, at most one per sentence.
3. `en-dash`: a hard tell (stylint, t827u), but DataTalksClub/docs article.md (2026-12-09) requires a spaced en dash. Should docs follow the ban?
4. `tables`: stylint and TWA voice.md ban them, while TWA style-polished (2026-04-23), the field guides and DTC docs allow them. A table row also measured lowest (0.206, E20). Options: keep the ban, or allow tables for comparisons and pricing on pages.
5. `heading-too-deep`: no H3 (stylint, voice.md), or allow H3 when truly nested (style-curation 2026-05-16, field guides, DTC docs)?
6. `heading-question-word`: ban question headings (TWA), or keep FAQ-style ones on pages (BM human-copy: they scored 0.37-0.49 and were listed under "what worked")?
7. `title-case-headings`: sentence case (BM t118u, 2026-11-14), or Title Case as in the TWA archive "good" headings (measured effect only about 0.03)?
8. `prose-question`: ban all questions (stylint, TWA), or allow a real closing question in posts (BM posts; his 2026-10-30 edit added a rhetorical question)?
9. `label-colon`: banned, but BM social allows "Why:", "Skip for now:", "Today:" and cost-post labels (t143u-t156u). Keep that posts-only exception?
10. `count-list`: banned, but BM social says "Announce the structure in the hook" ("2 things I use ..."). Keep it as a posts-only exception?
11. `lead-in` / `colon-inline`: should an inline colon list become bullets (stylint, TWA), or prose without the colon (his critique-style edit: "feels formal — almost like documentation")?
12. `long-sentence`: keep the 25-word / 3-comma cap, or relax it (his edits fuse short sentences into compounds; the archive runs 26-48 words; AGT prose-write says "Let sentences breathe")?
13. `choppy-rhythm` / `fragment-for-emphasis`: ban fragments, or allow them "sparingly, as verdicts" (TWA archive) and as a short reaction before the cause (post checklist)?
14. `mirrored-aphorism-pair`: banned (E47/E48 measured +0.4 to +0.8), but TWA social.md (2026-08-20) uses one as a GOOD hook. Fix social.md?
15. `redundant-recap` / `manufactured-ending` / `meta-narration`: ban recap closes and roadmaps, or keep TWA voice.md's "restate the arc, extract the principle, nudge to subscribe" and "In this post, I'll share:"?
16. `bridging-paragraphs`: cut them (his 2026-10-30 edits), or add a short bridge between sections (TWA style-polished 2026-04-23)?
17. `tell-then-show`: cut the rationale sentences, or "Explain the reason behind each important design choice" (newsletter alexey-style 2026-12-02)?
18. `parenthetical-jargon-definition`: no inline definitions (his edit: "slows everyone down"), or "Define terms at first use, inline" (TWA voice.md 2026-11-27)?
19. `invented-reader-scene`: allow a second-person hook ("Your RAG pipeline works in testing...", TWA social.md), or require a concrete third-person scenario (BM X threads)? E37 measured "you need" raising the score.
20. `banned-word` vs his archive: wire, hand and point at (TWA "use as-is"); signal versus evidence (both banned); honest (allow-listed on the DTC website); survive and gap (BM good examples); the hard way (newsletter allows, posts ban). Options: unban some, or make the bans scope-specific.
21. `vague-evaluative-adjective` / `post-banned-words`: keep "quite convenient", "and friends" and mild "many" as his voice (TWA voice.md; critique-style restored "many"), or ban them?
22. `contraction`: always contract, or allow "I would love to invite you" in formal invites (t3377u)?
23. `negative-parallelism-its-not-x-its-y`: is "Not because X, but because Y" allowed (approved in a story post, t67u), or banned with the rest of the pattern?
24. `slop-score` gates: 0.10 (stylint default), 0.18 (posts, t2665u), 0.35 (pages, field guide) or chunk_mean 0.60 (TWA eval)? And should articles be gated on a stylint zero only (TWA shoot-the-article) or also on the slop score?

These are stale or one-sided and only need a fix, not a decision: the AISL content README still says "Use em dashes"; the newsletter alexey-style.md uses curly apostrophes; a vendored Codex prompt says "use gradients"; an AGT example sentence is a cleft; the announcement-register good rewrite uses label lines, a question and fragments; `foster` false positive (Miki Foster); `bare-url` differs by scope (articles `[name](url)`, posts a visible URL), which is intended; "Many people ask me" (BM) vs "People keep asking me" (TWA good opener); AGT `stylint` skill says not to lint prose written by the user.

## Measured findings: what moves the slop detector

Setup for all numbers: `VoightKampffLabs/voi-slop-detect-380M` (ONNX q8, revision a109d591, v6 17 Nov 2026), max over 510-token chunks. Runs are single, so deltas under about 0.05 can be chunk-boundary noise. The sources are the `Measured findings` sections of `sources/stylint.md` and `sources/assistants.md`.

**Register is the trigger, not vocabulary.** The stylint slop-trigger ablation (57 Typefully posts, 2026-11-18) found:

- Phrase edits move the score by at most 0.01. Contractions, bullets, title case and em dashes are noise.
- The podcast-announcement template is worth +0.68. Event-announcement phrasing scores at least 0.99.
- A balanced concessive hook ("can look impressive in a demo and still be hard to trust in production") scores about 0.997 whatever the topic words.
- A chat-style rewrite (guest line, `Topic:` line, questions, fragment CTA) dropped 0.999 to 0.456.
- Stylint finding count vs slop score: r = -0.29. The two tools measure different things.

**Edits that lower the score:**

- Delete meta sentences about the text: -0.162 and -0.061 (stylint ablation). Meta sentences added 0.18 to their chunk (E51).
- Break mirrored sentence pairs: 0.939 vs 0.519 with the symmetry broken (E47); 0.989 to 0.171 (E48).
- Report borrowed facts as speech: "they write that ..." took 0.785 to 0.149 (E34). "According to" scored 0.306 (E35), "The page says" 0.721 (E33). Swapping "On their page they write" for "Its page says" raised 0.41 to 0.78 (E31).
- Put a specific date in the sentence: 0.866 to 0.620 (E28). An invented time anchor scored 0.191 vs 0.56-0.65 without it, but it is fabrication.
- Use labelled bullets or tables for dense facts: bullets 0.366 vs the same facts as a paragraph 0.847 (E18). A table row scored 0.206 (E20). Lists after a colon lead-in lowered sections (E62, E75, E82); comparison page 0.601 to 0.529 (E81-E83).

**Edits that raise the score or do nothing:**

- Fluent prose rewrites raise it: the comparison page went 0.610 to 0.980 (E59), and a narrative rewrite scored 0.970.
- Merging a two-sentence contrast into one semicolon sentence: +0.142.
- Shorter sentences and casual fragments raised it (E25, E26). Second person "you need" raised a paragraph (E37). Removing all headings: +0.139 (E4).
- Pasting a "data-roles" voice over the page ("Let's start with", "The first is") raised it to 0.801 (E80). Isolated voice markers moved it less than 0.07 (E61, E64-E68).
- Noise level: Title Case to sentence case 0.610 to 0.583 (E2), removing bold 0.610 to 0.578 (E3), contractions, heading depth and links similar (E7-E12). Removing the no-dashes rule moved the score about 0.03 (t374u).
- Scores do not add up: paragraphs of 0.14, 0.48 and 0.92 scored 0.63 together (E49).
- Automated rewriting did not reach the gate. 65 model variants (opus, codex, Gemini, kimi; plain, few-shot, persona, rewrite, detector-loop, outline) all stayed at or above 0.357. Persona briefs were worst (0.62-0.68). A coordinate-descent optimizer went 0.675 to 0.591 and stalled.

**Features that separate human from LLM text** (67 docs, Pearson r vs mean chunk score, human-copy-experiments 2026-11-25):

| feature | human | LLM | r |
|---|---|---|---|
| sentence length SD | 13.8 | 7.0 | -0.65 |
| sentence length CV | 0.67 | 0.42 | -0.60 |
| first-person words / 100 | 2.21 | 0.10 | -0.55 |
| connectives (so, but, because) / 100 | 0.18 | 0.04 | -0.48 |
| questions / 100 sentences | 5.6 | 0.4 | -0.46 |
| paragraph length SD | 23.7 | 15.0 | -0.41 |
| concrete numbers / 100 words | 1.83 | 0.56 | -0.38 |
| type/token ratio | 0.34 | 0.48 | +0.68 |
| bold / 100 words | 0.46 | 1.34 | +0.47 |
| dashes / 100 words | 0.08 | 0.40 | +0.27 |
| hedges, contractions, list share | similar | similar | abs(r) < 0.13 |

**Baselines:**

- Luna-100 (stylint, 2026-09-08), 100 AI drafts vs 50 Substack references:
  - `dense-paragraph-run` fired on 62/78 drafts vs 0/50 references.
  - Median sentences per paragraph: 1 in the references vs 4 in the drafts. Sentence length is the same, 14 words.
  - Drafts had zero contractions.
  - Rule: a tell must occur in at least 5 dev drafts and at most 5% of references.
- Human writing scores high too:
  - Alexey's 180 published posts: median 0.46, 3 under 0.18, none under 0.10.
  - His pre-LLM post "Roles in a Data Team" (2020) scores 0.351.
  - His own `voice.md` scores 0.989.
  - Edited Substack: 0.45 mean.
- Raw text scores low: his raw paragraphs score 0.001 and voice transcripts 0.015. AI-polished sections score 0.6-1.0 even after passing stylint.
- Detector limits (model card): it misses 74% of StealthGPT rewrites and 99% of DIPPER paraphrases. It was trained on 2017-2023 human text with no marketing, course or docs copy, and q8 drifts up to 0.106 from PyTorch.

## Data sources for training

**Raw to edited pairs (AISL, `sources/aisl.md#data-sources`):**

- `AI-Shipping-Labs/workshops-content` git history:
  - 27 "Polish <workshop>: simplify pass" commits, plus 61 polish, judgment, simplify or feedback commits.
  - Best pairs: `82c3b17` (abstract-subject), `8747bb9` and `4234121` (noun-phrase-smell + simplify), `e0de573`, `c4ad99a`, and `e2334a5` / `cc26f4f` (Alexey's inline feedback across 5 workshops).
  - Extract with `git show --word-diff=plain <sha>`.
- 21 workshops link a YouTube recording, so transcript to write-up pairs can be rebuilt (`_docs/01-01-collect.md`).
- Smaller sets:
  - `_docs/03-03-clean-prompts.md`: 3 dictated to cleaned prompt pairs.
  - `content/STYLING_GUIDE.md`: 2 sentence pairs.
  - `content/events/recaps/`: 2 recaps whose transcripts live on the website.
  - `website/_docs/landing-pages/README.md`: 3 bad-only sentences.

**Alexey's own edits:** the 2026-10-30 newsletter edit log (`BM:skills/newsletter-editor/references/critique-style.md`) has draft, his version and his reason for each edit. These are the highest-signal pairs and the source of most conflicts above. The newsletter `before-after-examples` and the writing-assistant drafts that have a matching published Substack post add more (deslop `PLAN.md` step 1).

**Voice corpus (deslop `LOG.md`, pgx2 `~/deslop/data/voice/`):** about 21k words of Alexey's English below 0.2:

- 23 Substack sections below 0.2 (13 posts, of 576 chunks, median 0.549).
- 63 pre-LLM texts: Stack Exchange answers, 2021 ML Zoomcamp READMEs, mlbookcamp articles, the DTC blog, the 2022 DE/MLOps zoomcamps.
- 6 English voice transcripts (0.006-0.024).

That makes 85 unique targets (`build_targets.py`). `prellm_candidates.jsonl` (132) and `prellm_src/` hold the pre-LLM candidates.

**Gold marks:** `data_gold/alexey_marks.jsonl` holds 9 marks from 2026-12-11 on highlighter output:

- 6 `tell` spans (clause or phrase level).
- 1 `missed` sentence.
- 1 `bad-boundary` (spans cut mid-phrase: "Maven: Can | module. In | eval, and | filed a").
- 1 `not-useful` (a plain factual opener).

This is the highlighter test set: never train on it. It shows that Alexey marks clause-level spans and unsourced anecdotes ("filed a real question under the wrong course module"), which matches `content-fabrication` and `sentence-construction` more than vocabulary.

**This catalog:** 545 labelled rows in `tells_for_training.jsonl`. stylint's bad examples include its test strings, which fire the rule by construction.
