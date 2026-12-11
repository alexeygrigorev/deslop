# Highlighter (main feature)

## What it does

Given a text, it marks the phrases that make it read as AI-written and offers a fix for each, with how much the fix lowers the "reads as AI" signal. The writer accepts, edits or ignores each fix.

## How it works today

| Version | Method | Status | Lesson |
|---|---|---|---|
| v1 occlusion | Delete every 3-8 word window, rescore, weight words by the score drop | Done; in stylint as `stylint --highlight` (a5df24e) | Alexey: boundaries are wrong ("module. In", "filed a"), misses sentence-level tells, too slow on CPU (17.5 min for 460 words) |
| Tagger v1 | Detector encoder fine-tuned on occlusion labels, one pass | Done (`runs/tagger-v1`), 0.14 s per page, Spearman 0.70 vs occlusion | Learned the same bad boundaries |
| v2 fixable spans | Candidate units are sentences, clauses and phrases (spaCy); each gets rewrites in context; highlighted only if a rewrite verifiably lowers the score and keeps facts | Done (`scripts/fixable.py`); 151 pipeline posts: mean 0.607 -> 0.122, **but invalid**: splicing corrupted 89/154 posts (doubled words, broken grammar) and broken text scores as human. Being fixed: whole-sentence edits + fluency and meaning gates | Right unit boundaries; hits most of Alexey's marks; some fixes change meaning or are slop themselves; cosmetic edits (dropping a period) now rejected |
| v2 on long texts | Same, per window of whole paragraphs (<= 350 words) | Done (`scripts/windows.py`) | Without windows, long articles never move (several chunks near 1.0) |

Alexey's marks (gold set, `data_gold/alexey_marks.jsonl`) define what good highlights look like: clause/phrase boundaries such as "The agent forgets what the user told it yesterday", "gets slow and expensive", "filed a real question under the wrong course module", "how I turned that mistake", "what improved and what broke".

## Rules for a fix

- Keeps every fact (names, numbers, links); adds none.
- Does not change meaning ("The goal" -> "We don't want" is wrong).
- Is not cosmetic (punctuation, case, whitespace) and adds no markdown to posts.
- Is not itself slop ("half-baked demo you've been putting off").
- Does not make a good sentence worse ("I used it for building a small replacement of Slido..." is wrong).

## Next

1. Alexey reviews fixes in the review tool (`review/`), marking good / bad / changes meaning / missed; his marks become the test set and training pairs.
2. A stronger judge for "changes meaning" and "makes it worse" (the base-model judge is too lenient).
3. Retrain the fast tagger on v2 labels (fixable spans with gains) plus catalog tell categories (`catalog/tells.yaml`), so highlighting is instant; fixes are generated on demand.
4. Replace the v1 highlighter in stylint with v2 + tagger.
5. Ship it as a free tool first (market research step 3) to test pull for the feedback angle.
