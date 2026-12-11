# Unslop landing: audience research

Date: 2026-12-11. Role: Marketer. Page: alexeygrigorev.com/unslop. Goal: one waitlist, as an interest test (Alexey, 2026-12-11: "I'll use it for internal purposes and if people show interest I can make it. we can have a landing page at alexeygrigorev.com/unslop and if it gets traction we can do something about it").

Sources: `research/ai-slop-demand.md` (full evidence, method, raw data), `docs/product/positioning.md`, `highlighter.md`, `market.md`, `findings.md`. Quotes below are verbatim from those sources, with their links. Nothing new was posted or sent.

## 1. Audience

Primary: developers and technical writers who publish posts and newsletters (LinkedIn, Substack, their own blog, docs) and draft them with AI help. This is Alexey's own audience (LinkedIn, X, AI Shipping Blog, DataTalks.Club), so the test traffic is reachable without spend. Positioning ranks them first for fit with the stance ("natural writing, not detector evasion").

Secondary, served by the same page: LinkedIn creators and founders, Substack writers, freelance writers whose clients reject AI-sounding drafts.

Not for: students evading detectors, bulk SEO. Saying so on the page is required by the stance and makes the invitation stronger for the rest.

## 2. Job to be done

"When I draft a post with AI, show me which parts make it read as AI-written, so I can fix them in my own words before I publish, without losing my facts."

## 3. What they tried and why it disappointed

- Humanizers: "they either butchered the meaning of my text or barely moved the needle on detection scores" ([r/WritingWithAI](https://www.reddit.com/r/WritingWithAI/comments/1pyggen/is_originality_ai_deep_scan_reliable/oghczly/)); "just adds hallucinations it thinks are synonyms (my test text showed it changing "warranty" to "warrant"" ([reply on WriteHuman's post](https://www.reddit.com/user/WriteHuman/comments/1uwcayn/ai_wrote_it_we_make_it_sound_human/oyiibpc/)); Tom's Guide headline "I tested popular AI humanizers and they made my writing much worse" ([Tom's Guide](https://tomsguide.com/ai/i-tested-popular-ai-humanizers-and-they-made-my-writing-much-worse)).
- Free skills: "This is a de-AI-izer, not a "humanizer". It removes AI tics, it doesn't add human voice." ([HN, wavemode, 2026-11-09](https://news.ycombinator.com/item?id=50433896)); "even with humanizer skills and all the other bullshit, I can smell it from a mile away" ([HN, 2026-09-20](https://news.ycombinator.com/item?id=49776554)).
- Voice prompts: "Then paste in 3 or 4 of your actual posts as examples. Don't describe your writing style. Just show it." ([r/LinkedInTips, 2026-07-02](https://www.reddit.com/r/LinkedInTips/comments/1ul9i0p/why_most_aiwritten_linkedin_posts_sound_robotic/)); "I gave Claude several pieces of writing from myself ... and asked it to write skills that match my voice. I also incorporated the humanizer skill into it." ([HN, 2026-10-19](https://news.ycombinator.com/item?id=50153144)).
- Editing by hand: "an AI draft is confidently 80% there and 100% sure of itself, and that last 20% is where all the actual meaning lives, and it's buried under prose that sounds fine so your brain keeps sliding right over the hollow parts." ([r/content_marketing, 55 pts, 2026-07-22](https://www.reddit.com/r/content_marketing/comments/1v39e5a/the_actual_job_became_editing_ai_drafts_and/)). Sticky phrase: "the hollow parts". This is the exact gap a highlighter fills.
- Degrading their own writing: "I have to deteriorate my writing a bit (using extra words, unusual words that sound unnatural, dramatic changes to sentence length and structure)" ([r/copywriting, 42 pts, 2025-08-12](https://www.reddit.com/r/copywriting/comments/1mofq67/sanitizing_your_writing_because_of_ai/n8budys/)).

## 4. Why it matters to them now (reach and trust)

- "I'm reading your website/newsletter/email because I want to hear from you." ([HN, gortok, "AI;DR" thread 1,119 pts, 2026-08-17](https://news.ycombinator.com/item?id=49336966))
- "more than 1 million people have clicked the "seems like AI slop" button" ([Fortune, 2026-08-25](https://fortune.com/2026/08/25/1-million-people-clicked-linkedin-ai-slop/)); market.md: in two weeks.
- Substack readers can scan any post with Pangram ([The Next Web, 2026-07-22](https://thenextweb.com/news/substack-pangram-ai-detection-claudefishing)).
- "They suggested "just use ChatGPT" but their audience is sophisticated lawyers who can spot AI content immediately." ([r/linkedin, 2025-09-10](https://www.reddit.com/r/linkedin/comments/1nd3nra/client_wants_daily_linkedin_posts_but_wont_pay/))

## 5. Objections and fears (become the FAQ)

1. "Is this another humanizer / a cheating tool?" Ethics: "The only goal is to make AI detection harder, and that directly translates to more uneducated students." ([HN, tgv, 2026-11-10](https://news.ycombinator.com/item?id=50438817))
2. "Will it pass detectors?" We don't promise it. Our own finding: the detector rewards flat text and broken grammar (`findings.md`).
3. "Why not Claude plus the free humanizer skill?" Fair: in our blind judgement on 25 texts it beat the first span fixer 25/25 (`findings.md`, 2026-12-11).
4. "Just write it yourself." ("Maybe instead of using this, one should just have some pride and learn to write properly", [HN](https://news.ycombinator.com/item?id=50434093).) The page answers this by being a tool for people who already edit their own drafts, and by leaving every rewrite to the writer.
5. "When, and how much?" No date, no price: say so.
6. "What happens to my email?" Separate list, double opt-in, unsubscribe link.

## 6. Message angles

| # | Angle | Opening line | Source | Verdict |
|---|---|---|---|---|
| A | Find the phrases | "Find the phrases that make your post read as AI-written" | market.md step 4, variant B; highlighter is the working main feature; "the hollow parts" quote | Chosen |
| B | Your voice, every edit checked | "Your AI drafts, in your voice. Every edit checked." | market.md step 4, variant A | Rejected for now: the fixer is being repaired (89 of 154 posts corrupted) and voice is not shown yet. It would promise what does not work. |
| C | Readers can tell | "Readers can tell when a chatbot wrote your post" | Fortune, HN "AI;DR" | Rejected as headline: fear hook, invites the "write it yourself" reply. Used as context in "Why I built it". |
| D | Humanizers make it worse | "Humanizers make your writing worse" | Tom's Guide, Reddit | Rejected as headline: negative, puts us in the humanizer category. Used in the FAQ. |
| E | The tool I use myself | "The tool I use to check my own posts before I publish" | positioning.md decision (internal first) | Kept as the subhead and story. It is what makes the page honest and specific to Alexey. |

Chosen: A as headline with E as the subhead. Test variant (by `utm_content`): B2 "See which sentences in your draft sound like a chatbot wrote them", a plainer version of A that names sentences instead of phrases. Both describe the working highlighter only.

## 7. Facts the page may use (checked)

| Fact | Source | Date |
|---|---|---|
| Rewriting a whole post lowered its score from 0.99 to 0.23 and Alexey called the result "too transactional and boring" | `findings.md`, `STATUS.md` | 2026-12-10/11 |
| The first span fixer's splicing corrupted 89 of 154 posts | `highlighter.md`, `findings.md` | 2026-12-11 |
| Claude with blader/humanizer beat our fixer 25/25 in a blind judgement on 25 texts | `findings.md` | 2026-12-11 |
| The detector also rewards broken grammar and flat text | `findings.md` | 2026-12-10/11 |
| Example of a phrase-level giveaway Alexey marked: "how I turned that mistake" | `highlighter.md` (gold set) | 2026-12-11 |
| LinkedIn "seems like AI slop" button, 1M+ clicks in two weeks | Fortune | 2026-08-25 |
| Substack reader-side Pangram scans | The Next Web | 2026-07-22 |
| Alexey founded DataTalks.Club and writes the AI Shipping Blog on Substack | alexeygrigorev.com `_data/speaker.yml`, `_data/overview.yml` | 2026-12 |

Not used: detector score claims as a promise, "undetectable", user counts, testimonials (none exist), prices.
