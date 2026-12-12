# Alexey's feedback

Every judgment Alexey gives on highlighter or rewrite output, with what was wrong and the lesson for the model. Machine-readable copies live in `data_gold/alexey_marks.jsonl` (test set) and new tells go into `catalog/tells.yaml`. Newest last.

## 2026-12-11: highlighter v1 (pipeline review page)

| What he marked | Verdict | Lesson |
|---|---|---|
| Highlights like "Maven: Can", "module. In", "eval, and", "filed a" | bad boundaries | Highlight whole units (sentence, clause, phrase), never fragments across words or sentences |
| "how I turned that mistake", "everything wastes your time. One that guesses can take the wrong action", "your own agent should pause" | good hits | Rhetorical set-ups and contrast pairs are real tells |
| "His FAQ bot once filed a real question under the wrong course module." / "filed a real question under the wrong course module" | missed, then marked as a tell | Planted-anecdote openers are a sentence-level tell; occlusion windows miss them |
| "The agent forgets what the user told it yesterday", "gets slow and expensive" | tells, correct boundaries | Problem set-up clause and stock consequence phrase |
| The whole first sentence of the 64-word early-bird post shaded | not useful | Only highlight what stands out (top words); short factual posts have little to fix |

## 2026-12-11: rewrite-and-restore, DPO r1 strict (before/after page)

| Post | What he said or marked | What was wrong | Lesson |
|---|---|---|---|
| When Should Your AI Agent Ask for Help? (0.99 -> 0.23) | "it's too transactional and boring now" | Dropped the argument paragraph; became an event listing; added "In this lesson, you'll learn:" and "This is a free 60-minutes long lesson. I'll do a live demo."; added an empty "The recording will be available here:" | The detector rewards flat template text; low score is not the goal. Keep the argument; gate on content coverage and a quality judge; no lead-ins or filler |
| same post | "no need to say it's LL on Maven, why do they care about it" | "Lightning Lesson on Maven" framing (also in his original) | Readers care what they get, not the format or platform; pre-clean it from the original (`platform-format-framing`) |
| same post | "i guess it's not a fault of the model here - but let's clean it from the original ones before desloping" | Tells that come from the source | Pre-clean step before deslopping |
| Teaser: choosing what to build | "i'm not sure what this even is" | The unit is planning notes for a writer, not a post | Skip DataOps units without post copy |
| all rewrites | "make sure we don't have markdown in posts" | Rewrites added `##` headings and `*` bullets | Posts are plain text; hard gate |
| Product Shipping with AI, Cohort 1 (0.94 -> 0.48) | struck "## A compliment is not a problem" | Added markdown heading, and a "not X" framing title | No headings in posts; no not-X framing |
| Product Shipping with AI, Cohort 1 (0.90 -> 0.53) | struck "## 1. Talk with an AI assistant" | Added a numbered markdown heading | Same |
| How I shipped a Q&A tool for live events (0.94 -> 0.74) | "makes no sense" on "I used it for building a small replacement of Slido for the live events of DataTalksClub." | The rewrite made a clear first sentence ("I built a small replacement for Slido for our live events at DataTalksClub.") wrong and clumsy: dangling "it", non-native phrasing | A rewrite must not make a sentence worse; the quality judge must compare sentence by sentence; leave good sentences alone (local edits) |
| RAG Lightning Lesson (0.95 -> 0.92) | "what improved and what broke - this is such slop our model was supposed to remove it" | "Run the full suite to see what improved and what broke elsewhere." kept | Paired "what X and what Y" contrast is a tell; the model must fix it |
| RAG Lightning Lesson | "I'll show how I turned this mistake - this wasn't removed too" | "I'll show how I turned this mistake into a regression test" kept (and the comma before it was dropped, making a run-on) | "I'll show how I turned X into Y" transformation promise is a tell; also: don't break punctuation |

## What this means for the model

1. The score alone is a bad target: flat, transactional text scores low. Gate on content coverage and a pairwise quality judge first.
2. Edit locally: the worst sentences, not the whole post. Good sentences must stay as they are.
3. The model leaves known tells in place ("what improved and what broke", "I'll show how I turned this mistake into"): train on tells it should fix, e.g. DPO pairs where the chosen side fixes a flagged tell and the rejected side keeps it.
4. Formatting: no markdown in posts; never break punctuation.
5. Pre-clean source tells (platform framing, lead-ins, filler) and skip units that are notes, not posts.

## 2026-12-11: "maybe because the text is too big?" (Memory workshop kept as original)

The best rewrite (0.29) was rejected for "invented: 2, Memory". Both were false positives of the fact check: "Duration: 2 hours" is the original's "two hours", and "Memory" came from an added `## Memory` heading (a real problem, but a markdown one). Length played a small part (more text, more chances to trip). Fix: `common.same_fact_present` treats number words and digits, and case, as the same fact; the heading is caught by the no-markdown gate.

## 2026-12-11: "we need to be better than humanizer, let's compare"

Blind Claude judge, 25 texts (10 frontier drafts, 15 pipeline posts), deslop span fixes vs Claude + blader/humanizer (a32f244): humanizer preferred 25/25 overall. Reasons: our fixer's splicing produced doubled words and broken grammar ("creates creates", "If if", "You need You need"), truncated sentences and dropped content; on short posts that already sound human, the version with the fewest edits won. Lesson: every edit must pass a fluency and meaning check, and the tool must leave good text alone. Scores alone said the opposite (deslop 8/15 below 0.2, humanizer 0/15).

## 2026-12-11: rematch, fixer v3 vs Claude + humanizer (blind Claude judge, 15 pipeline posts)

Overall: humanizer 11, deslop 2, tie 2 (was 15:0). Meaning: humanizer 10, tie 5, deslop 0. Text is no longer broken; losses now come from:
- meaning drift the base-model judge passes: "build with other people" -> "ship with others", "estimated" -> "checked", "regression eval" -> "test", "memory library" -> "library", "You draft a fix" (agent drafted it), "won't happen just by themselves" (changes a no-guarantee claim);
- casual filler and slang that is not Alexey's voice: "kick off", "chatting", "just", "right here", "jot down", "half-baked", "kickin' off";
- edits on posts that were fine: humanizer often changed nothing or one word and won.
Lessons: (1) a much stricter meaning gate (strong judge, both directions, any change of claim/term = reject); (2) ban slang/filler in fixes and add them as tells; (3) edit only where a fix clearly helps; leave good posts alone.

## 2026-12-11: rematch, fixer v4 vs Claude + humanizer (same 15 posts)

Overall: tie 11, humanizer 4, deslop 0. v4 is safe (no broken text, no drift in the pack) but changes little (6 of 15 posts) and some edits are stiffer ("held", "resulted in"). Humanizer won where it fixed a real artifact ("Register here, linking to") or dropped filler. Lesson: the local 9B rewriter is not the right fix engine; its value is in the flags and the gates. Next test: Claude writes the fixes for our highlighter's flagged sentences, under our gates.

## 2026-12-11: rematch, highlighter + Claude fixes (v5) vs Claude + humanizer (same 15 posts)

Overall: deslop v5 8, humanizer 1, tie 6 (meaning: tie 12, humanizer 2, deslop 1). First win. Our highlighter picked the sentences; Claude rewrote only the flagged ones with our tells catalog and rules (24 fixes in 14 posts). Wins came from fixing real artifacts ("ended up as deploying", "Register here, linking to", "a workshop: Memory."), cutting filler sentences and salesy lines. Caveats: the judge is Claude, and so are both fix writers; v5's writer could see humanizer outputs while building the pack; 15 posts only; detector mean barely moved (0.891 -> 0.875, 4 posts up by <= 0.016). Needs Alexey's review before it counts.

## 2026-12-12: SFT r6 as a voice pass on unslop-write-v3 finals (no Alexey review yet)

3/10 below 0.2 (knowledge-in-heads 0.176 -> 0.016, telegram-issue-bot 0.245 -> 0.034, course-15-spots 0.154 -> 0.108), but the diffs show the gain comes mostly from deleting commas after introductory phrases ("Sometimes,", "Currently,", "First,") and some meaning drift ("I'm listening to a [book]" -> "The author of the [book]", dropped opening line). price-complaints 0.462 -> 0.225 with only comma deletions and "had this phrase:" -> "says". Same lesson as the fixer: the detector rewards degraded punctuation and grammar. Not adopted. Any trained rewriter needs a gate that rejects punctuation-only and comma-deletion gains (score the output with the original punctuation restored, or require content-word changes for credit).

## 2026-12-12: blind judge, unslop write v5 (light commas) vs v3 (10 posts, from source notes)

Overall v3 5, v5 4, tie 1; publishable v3 10/10, v5 9/10. Quality about equal, while v5 gets 5/10 under 0.2 (v3 2/10). v5 failures: problem-framework kept a line addressed to the assistant from the notes ("You can already start suggesting...", not publishable); jobs-agent invented a "simpler version" framing (the fact checker flagged it, nothing removed it). Fixes in progress: drop assistant-directed meta lines; never ship a final with flagged claims.

## 2026-12-12: blind judge, current agent posts vs unslop write v5 (20 DataOps promo units)

unslop 17, current 3; natural: unslop 15, current 3, tie 2; publishable: unslop 20/20, current 5/20. Current posts lost on template hooks ("kickstart your journey", "Here's what happened"), "3 things" listicles, Date/Time/Format blocks, bullet lists, invented details, typos copied from sources. unslop lost 3 where it dropped specifics (tool count, savings, certifier names) or kept a dated list. Detector barely moved (median 0.684 -> 0.643): for announcements the score is a weak proxy for quality. Caveat: the judge is Claude and unslop drafts with Claude.

## 2026-12-12: unslop-scale-v5 is the wrong task

Alexey on saas-slido: "it was an article and it turned it into a social media post. not at all what I wanted. I want a model that turns a paragraph of AI slop into normal text without losing information there." The scale test ran `unslop write` (source -> new post) on article sources; the judge compared post formats, not deslopping. Lesson: the product is paragraph in -> same paragraph, normal prose, all information kept. Evaluate on that.

## 2026-12-12: blind judge, unslop rewrite v1 vs Claude + humanizer (20 texts: 4 articles, 16 posts)

Overall humanizer 19, unslop 1; natural humanizer 18; info unslop 9, humanizer 2, tie 9; information items lost: unslop 4, humanizer 28. Humanizer reads like a person but drops facts and qualifiers ("pragmatic beats dogmatic", "context switching is the real bottleneck", "gradually", "critically lacking"). unslop keeps information but is too timid: it rewrites only detector-flagged paragraphs, so unflagged ones keep emoji bullets, bold headers, em dashes, "Here's what I learned", rhetorical Q&A (90 of 322 prose paragraphs untouched). Target: humanizer-level naturalness with unslop's information gate.

## 2026-12-12: blind judge, unslop rewrite v2 vs Claude + humanizer (same 20 texts)

Overall humanizer 11, unslop 7, tie 2 (v1: 19-1); info unslop 11, tie 8, humanizer 1; lost items unslop 4, humanizer 28; natural humanizer 13, tie 7, unslop 0. v2 removes formatting tells and keeps the facts, but stays "stiff and close to the original" in many paragraphs. Next: rewrite boldly first, then restore lost information (free rewrite -> info diff -> minimal repair that re-inserts what was lost and removes additions).
