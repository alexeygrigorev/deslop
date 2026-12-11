# blader/humanizer

Collected 2026-12-11 from https://github.com/blader/humanizer, `SKILL.md` v4.0.0 at commit `a32f24407364c74c812b43c15926d638bee1e072` (2026-11-19). Source anchors below are `humanizer/SKILL.md#<section>`, i.e. https://github.com/blader/humanizer/blob/a32f24407364c74c812b43c15926d638bee1e072/SKILL.md.

## License

MIT (`LICENSE`): "Copyright (c) 2025 Siqi Chen. Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software [...] subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."

What this allows: copying the pattern list, watch-for phrases, rules and examples into this catalog, the fixer prompt and a public release, modified or not, commercially. The one duty: ship the copyright line and the permission notice with any copy of a substantial portion (keep this header; `scripts/fixable.py` carries it next to `HUMANIZER_RULES`).

Caveat: humanizer says its patterns come from Wikipedia's "Signs of AI writing" (WikiProject AI Cleanup). Wikipedia text is CC BY-SA 4.0. Several before/after examples (Statistical Institute of Catalonia, Korattur, Alamata Raya Kobo, Somali cuisine, Gallery 825, Haolai River) look taken from that page. Facts and short phrase lists carry no copyright problem; if we publish those example sentences verbatim, credit Wikipedia under CC BY-SA too, or use our own examples.

## How it maps to tells.yaml

| humanizer | our tells (existing) | added by this source |
|---|---|---|
| 1 not-x-but-y | negative-parallelism-its-not-x-its-y, not-only-but-also | clipped-negative-tail |
| 2 one-line-closers | redundant-recap, fragment-for-emphasis, epigram-tail, mirrored-aphorism-pair | pause-command-closer, dotted-word-emphasis |
| 3 sayings-that-sound-deep | mirrored-aphorism-pair, stock-phrases (at its core), the-heart-of, the-question-issue-framing | abstract-of-metaphor |
| 4 staged-run-up | throat-clearing-announcement, now-lets-overuse, the-hardest-part, honestly | staged-candor-opener, the-part-placeholder |
| 5 arguing-with-no-one | i-want-to-be-clear (one phrase) | arguing-with-no-one |
| 6 forced-triads | rule-of-three-rhythm, register-tri-list-cover | |
| 7 repeated-openings | parallel-sentences | |
| 8 dashes | em-dash, en-dash, double-hyphen | |
| 9 stacked-qualifiers | hedge-stacking | |
| 10 hyphenated-pairs | | predicative-hyphenated-compound |
| 11 passive-missing-subject | passive-voice, past-tense-fragment | |
| 12 ai-words | ai-style-vocabulary, banned-word and single-word entries | humanizer-ai-words |
| 13 inflated-significance | significance-puffery, testament-to, marks-a-pivotal-moment | stock-outlook-ending |
| 14 vague-association | | vague-association |
| 15 shallow-ing | trailing-abstract-gerund | |
| 16 sales-language | promotional-language, hype-words | brochure-place-language |
| 17 borrowed-authority | borrowed-authority, experts-argue | prestige-outlet-list |
| 18 copula-avoidance | copula-avoidance, serves-as, stands-as, boasts-a | |
| 19 bold-decoration | bold, bold-lead-in-bullets | |
| 20 decorative-headings | title-case-headings, emoji-heading, hr, aphoristic-heading | duplicate-title-heading |
| 21 curly-quotes | smart-quotes | |
| 22 chatbot-residue | | chatbot-residue |
| 23 knowledge-limit | | knowledge-limit-disclaimer |
| 24 heading-repeated | | heading-echo-sentence |
| 25 about-the-document | meta-about-the-text, internal-process-leak | change-narration |
| 26 wrong-reader | unrequested-content-in-reply (partly) | reply-rebuilds-context |

## Tells

```yaml
- id: not-x-but-y
  name: Not X but Y
  kind: sentence-pattern
  description: "The negative half names something no one claimed, so the positive half sounds larger. It adds weight without adding a claim. State the point directly. Keep a contrast only when the negative half corrects a belief the reader actually holds, or when both halves carry information."
  bad:
    - "It's not just about the beat riding under the vocals; it's part of the aggression and atmosphere. It's not merely a song, it's a statement."
    - "This does not mean every choice is equal. It means there is no external system that confirms which choice is right."
    - "The options come from the selected item, no guessing."
  good:
    - "The heavy beat makes the song sound more aggressive."
    - "The choices differ, but no outside system will tell you which one is right."
    - "The options come from the selected item, so the user does not have to guess."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#1-not-x-but-y
  notes: "Watch for: not X but Y; not just, not only, or not merely X, but Y; it's not X, it's Y; the reversed form X rather than Y; the same contrast split across sentences; a clipped negative tail (\"..., no guessing\"). Acts on one sighting."

- id: one-line-closers
  name: One-line closers and dramatic fragments
  kind: paragraph-pattern
  description: "The line asks the reader to pause on a claim instead of adding to it. Cut a closer that repeats, including one that explains an example the reader just saw. Merge a row of fragments into a sentence with a specific claim."
  bad:
    - "Then AlphaEvolve arrived. It had no preference for symmetry. No aesthetic prior. No nostalgia for human taste. The old rules were gone."
    - "Caching cuts repeat work.\n\nThat is the real win.\n\nRetries hide brief outages.\n\nThat is the real win."
  good:
    - "AlphaEvolve had no preference for symmetry or for designs that look human-made, so the old rules stopped applying."
    - "Caching cuts repeat work.\n\nRetries hide brief outages."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#2-one-line-closers-and-dramatic-fragments
  notes: "Watch for: \"That is the real win.\"; \"That distinction matters.\"; \"Read that again.\"; \"Let that sink in.\"; \"This shows the importance of...\", \"The message was clear:\", \"It was a lesson in patience.\"; one word in ALL CAPS or with periods between words (every. single. day.); a closing \"Overall\" or \"Ultimately\" sentence."

- id: sayings-that-sound-deep
  name: Sayings that sound deep
  kind: phrase
  description: "An ordinary point is dressed as a hidden truth or an aphorism, and the dressing adds no detail. Replace the saying with the specific claim."
  bad:
    - "The real question is whether teams can adapt. At its core, what really matters is organizational readiness."
    - "Symmetry is the language of trust. Efficiency becomes a trap when teams forget the human layer."
  good:
    - "The question is whether teams can adapt. That mostly depends on whether the organization is ready to change its habits."
    - "Symmetric layouts often feel more predictable to users. Teams can over-optimize workflows and miss how people use them."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#3-sayings-that-sound-deep
  notes: "Watch for: the real question is, at its core, in reality, what really matters, fundamentally, the deeper issue, the heart of the matter, X is the Y of Z, X becomes a trap, X is not a tool but a mirror, the language of, the currency of, the architecture of"

- id: staged-run-up
  name: Staged run-up before the point
  kind: phrase
  description: "The writer announces the point or stages a moment of candor instead of making the point. Remove the run-up, not just its tone. \"The part\" does the same work: \"the hard part is X\" stages X. Name the thing, or state X directly."
  bad:
    - "Let's dive into how caching works in Next.js. Here's what you need to know."
    - "Is it worth the price? Honestly? It depends on how often you'll use it."
    - "Sharing one build folder nearly works. This post is about the part that doesn't. The slow part is the dependencies."
  good:
    - "Next.js caches data at multiple layers, including request memoization, the data cache, and the router cache."
    - "Whether it's worth the price depends on how often you'll use it."
    - "Sharing one build folder saves space, but one checkout can end up running another checkout's code. Most of the build time goes to the dependencies."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#4-staged-run-up-before-the-point
  notes: "Watch for: Let's dive in, let's explore, let's break this down, here's what you need to know, now let's look at, without further ado, heads up, quick note, Honestly?, Look, Here's the thing, The thing is, Let's be honest, Real talk; the hard part is, the new part is that, the part that matters is, the part worth X. \"Honestly\" or \"look\" inside a casual sentence is ordinary; leave a literal part alone."

- id: arguing-with-no-one
  name: Arguing with no one
  kind: sentence-pattern
  description: "The text answers an objection or rejects an option that appears nowhere else, usually a leftover from an earlier draft. Remove the defense; if it holds a real claim, state the claim. Keep an objection the text attributes or answers in full, and keep an option a reader would actually weigh."
  bad:
    - "This isn't mainly about prompt length, and I'm not arguing that documentation doesn't matter. You could categorize the problem another way, but the issue is whether the agent can use the instruction when it acts."
    - "Session tokens are rotated every 24 hours. A tempting approach would be to rotate them by restarting the auth service on a cron job, but that would drop every active session. Rotation happens in place, and clients refresh transparently."
  good:
    - "The issue is whether the agent can use the instruction when it acts."
    - "Session tokens rotate in place every 24 hours, and clients refresh transparently."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#5-arguing-with-no-one
  notes: "Watch for: This isn't (mainly) about, I'm not saying, To be clear, Don't get me wrong, This is not to say, Some might say... but, A tempting approach would be, One might be tempted to, An obvious approach would be, You might think... but, It would be easy to just"

- id: forced-triads
  name: Forced triads
  kind: sentence-pattern
  description: "Ideas arrive in threes to sound complete, whether the meaning has three parts or not. Check that each item adds a distinct idea. Keep three real items when the meaning needs three."
  bad:
    - "The event features keynote sessions, panel discussions, and networking opportunities. Attendees can expect innovation, inspiration, and industry insights."
    - "A career can look promising and fail. A relationship can feel important and end. A skill can take years and remain useless. These decisions rarely explain themselves."
  good:
    - "The event includes talks and panels, with time for informal networking between sessions."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#6-forced-triads

- id: repeated-openings
  name: Repeated sentence openings
  kind: sentence-pattern
  description: "Several sentences in a row start with the same subject, often she or he. Merge the sentences, change the subject, or begin with the action. Writers also repeat an opening on purpose for rhythm."
  bad:
    - "She noted the door. She noted the lock on it. She filed both away."
  good:
    - "She noted the door and its lock, then filed both away."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#7-repeated-sentence-openings

- id: dashes
  name: Dashes as the universal connector
  kind: formatting
  description: "A dash lets the writer skip choosing how two clauses relate. The final rewrite must not contain em dashes or en dashes unless the writer's sample uses them. This includes spaced dashes and double hyphens used as dashes. One dash is weak alone."
  bad:
    - "The new policy — announced without warning — affects thousands of workers. The changes -- long overdue according to critics -- will take effect immediately."
  good:
    - "The new policy, announced without warning, affects thousands of workers. The changes, long overdue according to critics, will take effect immediately."
  detect: regex
  pattern: "[—–]| -- "
  source:
    - humanizer/SKILL.md#8-dashes-as-the-universal-connector

- id: stacked-qualifiers
  name: Stacked qualifiers
  kind: phrase
  description: "Repeated editing stacks qualifiers until every claim sounds uncertain. Keep a qualifier only when the source supports it and the meaning needs it. Ordinary hedges such as perhaps or tends to are human habits. Weak alone."
  bad:
    - "It could potentially possibly be argued that the policy might have some effect on outcomes."
  good:
    - "The policy may affect outcomes."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#9-stacked-qualifiers
  notes: "Watch for: to be fair, it's also possible, could potentially, might arguably, in some cases it may, this is an inference"

- id: hyphenated-pairs
  name: Hyphenated pairs everywhere
  kind: formatting
  description: "Compound modifiers keep their hyphen in every position. Keep the hyphen before a noun and drop it after the noun. Words the dictionary always hyphenates keep it everywhere. Weak alone."
  bad:
    - "The report is high-quality, the process is well-documented, and the plan is long-term."
  good:
    - "The report is high quality, the process is well documented, and the plan is long term."
  detect: regex
  source:
    - humanizer/SKILL.md#10-hyphenated-pairs-everywhere
  notes: "Watch for: high-quality, well-known, well-documented, long-term, real-time, client-facing after the noun they describe"

- id: passive-missing-subject
  name: Passive voice and missing subjects
  kind: sentence-pattern
  description: "The text hides who acts or drops the subject. Use active voice when it makes the actor and action clearer. Weak alone."
  bad:
    - "No configuration file needed. The results are preserved automatically."
  good:
    - "You do not need a configuration file. The system preserves the results automatically."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#11-passive-voice-and-missing-subjects

- id: ai-words
  name: Overused AI words
  kind: word
  description: "Models use these words far more often than people do, especially in clusters. These words are tells wherever they appear. A formal word outside these lists is not a tell by itself."
  bad:
    - "Additionally, a distinctive feature of Somali cuisine is the incorporation of camel meat. An enduring testament to Italian colonial influence is the widespread adoption of pasta in the local culinary landscape, showcasing how these dishes have integrated into the traditional diet."
  good:
    - "Somali cuisine also includes camel meat, which is considered a delicacy. Pasta dishes, introduced during Italian colonization, remain common, especially in the south."
  detect: regex
  source:
    - humanizer/SKILL.md#12-overused-ai-words
  notes: "Watch for: Actually, additionally, align with, bolstered, crucial, deep dive, delve, enduring, enhance, garner, gate/gated/gating (figurative; keep technical uses), highlight (verb), interplay, intricate/intricacies, key (adjective), landscape (abstract noun), meticulous/meticulously, pivotal, quietly, robust (figurative; keep technical uses), showcase, tapestry (abstract noun), testament, underscore (verb), valuable, vibrant"

- id: inflated-significance
  name: Inflated significance
  kind: phrase
  description: "An ordinary detail is said to mark a change, prove a legacy, or promise a future. The habit shows up as a phrase, a stock challenges-and-outlook section, or a closing paragraph. Keep the fact and drop the significance. End on the last concrete fact."
  bad:
    - "The Statistical Institute of Catalonia was officially established in 1989, marking a pivotal moment in the evolution of regional statistics in Spain."
    - "Despite these challenges, with its strategic location and ongoing initiatives, Korattur continues to thrive as an integral part of Chennai's growth."
    - "The future looks bright for the company. Exciting times lie ahead as they continue their journey toward excellence."
  good:
    - "The Statistical Institute of Catalonia was established in 1989 as part of a wider move across Spain to decentralize government work."
    - "Korattur has recurring traffic congestion and water shortages."
    - "(Cut the paragraph. End on the last concrete fact.)"
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#13-inflated-significance
  notes: "Watch for: stands as a testament, a pivotal or crucial moment, plays a key role, marking or shaping the, underscores its importance, reflects a broader, enduring or lasting legacy, setting the stage for, evolving landscape, indelible mark; Despite these challenges... continues to thrive, Challenges and Legacy, Future Outlook, Awards and recognition; the future looks bright, exciting times ahead, a step in the right direction"

- id: vague-association
  name: Vague connection or association
  kind: phrase
  description: "The text says two things are connected without saying how. Name the relationship. If you do not know it, keep the vague wording."
  bad:
    - "He is associated with the Rajhans Orchestra, which he founded and conducts. The concerts were organised in connection with the celebrations of Pakistan's 50th anniversary."
  good:
    - "He founded and conducts the Rajhans Orchestra. The concerts were part of the celebrations of Pakistan's 50th anniversary."
  detect: regex
  source:
    - humanizer/SKILL.md#14-vague-connection-or-association
  notes: "Watch for: associated with, in association with, connected to, in connection with, linked to, tied to"

- id: shallow-ing
  name: Shallow -ing phrases
  kind: sentence-pattern
  description: "An -ing phrase is bolted onto a simple fact to make it sound deeper. Keep the fact; keep the -ing phrase only when the source supports what it claims."
  bad:
    - "The temple's color palette of blue, green, and gold resonates with the region's natural beauty, symbolizing Texas bluebonnets, the Gulf of Mexico, and the diverse Texan landscapes, reflecting the community's deep connection to the land."
  good:
    - "The temple is painted blue, green, and gold to evoke Texas bluebonnets and the Gulf of Mexico."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#15-shallow--ing-phrases
  notes: "Watch for: highlighting, underscoring, emphasizing, ensuring, reflecting, symbolizing, contributing to, cultivating, fostering, encompassing, showcasing"

- id: sales-language
  name: Sales language
  kind: phrase
  description: "The text reads like an advertisement, especially for places, culture, products, or organizations. State what the thing is."
  bad:
    - "Nestled within the breathtaking region of Gonder in Ethiopia, Alamata Raya Kobo stands as a vibrant town with a rich cultural heritage and stunning natural beauty."
  good:
    - "Alamata Raya Kobo is a town in the Gonder region of Ethiopia."
  detect: regex
  source:
    - humanizer/SKILL.md#16-sales-language
  notes: "Watch for: rich (figurative), profound, exemplifies, commitment to, natural beauty, nestled, in the heart of, groundbreaking (figurative), renowned, featuring, diverse array, breathtaking, must-visit, stunning"

- id: borrowed-authority
  name: Borrowed authority
  kind: content
  description: "A name or an unnamed authority stands in for what was said. Unnamed experts prop up a claim; a list of prestige outlets props up a person. When you know the real source and what it said, name it. Otherwise cut the unsupported claim or the list. A missing citation alone is not a tell."
  bad:
    - "Due to its unique characteristics, the Haolai River is of interest to researchers and conservationists. Experts believe it plays a crucial role in the regional ecosystem."
    - "Her views have been cited in The New York Times, BBC, Financial Times, and The Hindu. She maintains an active social media presence with over 500,000 followers."
  good:
    - "In a 2024 New York Times interview, she argued that AI regulation should focus on outcomes rather than methods."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#17-borrowed-authority
  notes: "Watch for: experts argue, observers have cited, industry reports, some critics, several publications; cited, featured, or profiled in [a list of outlets], trade publications, independent coverage; active social media presence, over N followers"

- id: copula-avoidance
  name: Avoiding is, are, and has
  kind: phrase
  description: "Simple verbs are replaced with longer phrases. Use is, are, and has."
  bad:
    - "Gallery 825 serves as LAAA's exhibition space for contemporary art. The gallery features four separate spaces and boasts over 3,000 square feet."
  good:
    - "Gallery 825 is LAAA's exhibition space for contemporary art. It has four separate spaces and more than 3,000 square feet."
  detect: regex
  source:
    - humanizer/SKILL.md#18-avoiding-is-are-and-has
  notes: "Watch for: serves as, stands as, functions as, operates as, marks, represents [a]; boasts, features, offers, maintains [a]; refers to"

- id: bold-decoration
  name: Bold as decoration
  kind: formatting
  description: "Words are bolded without a reason, and vertical lists give every item a bold label and a colon. Remove the bold. Turn a labeled list into prose when the labels carry no information of their own."
  bad:
    - "It blends **OKRs (Objectives and Key Results)**, **KPIs (Key Performance Indicators)**, and visual strategy tools such as the **Business Model Canvas (BMC)** and **Balanced Scorecard (BSC)**."
    - "- **Performance:** Performance has been enhanced through optimized algorithms."
  good:
    - "It blends OKRs, KPIs, and visual strategy tools like the Business Model Canvas and Balanced Scorecard."
    - "The update adds a new interface, faster algorithms, and end-to-end encryption."
  detect: regex
  source:
    - humanizer/SKILL.md#19-bold-as-decoration

- id: decorative-headings
  name: Decorative headings
  kind: formatting
  description: "Headings capitalize every main word, and headings or list items carry emojis or arrows as decoration. A horizontal rule sits between every section, or the document opens with a top-level heading that repeats its own title. A heading written for effect should name what the section holds."
  bad:
    - "## Strategic Negotiations And Global Partnerships"
    - "🚀 **Launch Phase:** The product launches in Q3"
    - "The decision, on one screen"
  good:
    - "## Strategic negotiations and global partnerships"
    - "The product launches in Q3. Users prefer simplicity."
    - "How the six options compare"
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#20-decorative-headings

- id: curly-quotes
  name: Curly quotation marks
  kind: formatting
  description: "Curly quotes appear where the writer or target format uses straight quotes. Most editors auto-curl, so this is weak alone."
  bad:
    - "He said “the project is on track” but others disagreed."
  good:
    - "He said \"the project is on track\" but others disagreed."
  detect: regex
  pattern: "[“”‘’]"
  source:
    - humanizer/SKILL.md#21-curly-quotation-marks

- id: chatbot-residue
  name: Chatbot residue
  kind: phrase
  description: "A chatbot's greeting, praise, offer, or closing remains in text that should stand on its own. It is the clearest tell in this list and the easiest to miss when it wraps real content. Remove the wrapper and keep the content."
  bad:
    - "Great question! Here is an overview of the French Revolution. It began in 1789 when a financial crisis and food shortages led to widespread unrest. I hope this helps! Let me know if you'd like me to expand on any section."
  good:
    - "The French Revolution began in 1789 when a financial crisis and food shortages led to widespread unrest."
  detect: regex
  source:
    - humanizer/SKILL.md#22-chatbot-residue
  notes: "Watch for: I hope this helps, Of course!, Certainly!, Great question!, You're absolutely right, Would you like..., Want me to...?, Should I continue?, let me know, here is a... Salutations, sign-offs, and a plain \"let me know\" in a message predate chatbots."

- id: knowledge-limit
  name: Knowledge-limit disclaimers and guesses
  kind: content
  description: "The text mentions where the model's knowledge ends, or admits it found no source and then fills the gap with a plausible guess. State what the source does not show, or cut the sentence."
  bad:
    - "While specific details about the company's founding are not extensively documented in readily available sources, it appears to have been established sometime in the 1990s."
    - "Information about her early life is not publicly available, suggesting she maintains a low profile. She likely grew up in a middle-class household, which shaped her later interest in education reform."
  good:
    - "The sources do not give the company's founding date. (Or cut the sentence.)"
    - "The sources say nothing about her early life. (Or omit the section.)"
  detect: regex
  source:
    - humanizer/SKILL.md#23-knowledge-limit-disclaimers-and-guesses
  notes: "Watch for: as of [date], up to my last training update, while specific details are limited, based on available information, not publicly available, not widely documented or disclosed, in the provided or available sources, maintains a low profile, keeps personal details private, likely [grew up, studied, began], it is believed that"

- id: heading-repeated
  name: A heading repeated in the first sentence
  kind: structure
  description: "A heading is followed by a one-line paragraph that restates it before the real content begins. Remove the repeated sentence."
  bad:
    - "## Performance\n\nSpeed matters.\n\nWhen users hit a slow page, they leave."
  good:
    - "## Performance\n\nWhen users hit a slow page, they leave."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#24-a-heading-repeated-in-the-first-sentence

- id: about-the-document
  name: Writing about the document instead of its subject
  kind: content
  description: "The text describes itself instead of its subject. Mention a previous version only in change logs, release notes, migration guides, and other documents about change. Keep a source credit the reader can follow; cut the account of how you worked. A single description of the page is weak alone."
  bad:
    - "This function was added to replace the previous approach of iterating through all items, which caused O(n²) performance."
    - "The figures below are drawn from each vendor's published pricing; anything we could not confirm is flagged rather than guessed."
  good:
    - "This function uses a hash map for O(1) lookups, avoiding the O(n²) cost of iterating through every item."
    - "Prices are each vendor's published rate. Two vendors publish nothing; call them."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#25-writing-about-the-document-instead-of-its-subject
  notes: "Watch for: what the text replaced (\"was added to replace\"); how it was assembled or sourced (\"generated from\", \"compiled from\", \"anything unconfirmed is flagged rather than guessed\"); a legend, layout, or order the reader can already see (\"the table below compares\", \"this section is organized by owner\")."

- id: wrong-reader
  name: Re-explaining what the reader knows
  kind: paragraph-pattern
  description: "In a reply the reader already has the context, so rebuilding it adds nothing and buries the point. Lead with the decision and keep only the reasoning that would change whether the reader agrees. Act when you can see the surrounding conversation or the text is clearly a reply."
  bad:
    - "Yeah, you're right, this works around the issue rather than fixing it. The real fix is in `MergeService`: when we move a child under a new parent, it should update `pipeline_id` along with `parent_id`. [...] Since `MergeService` is shared and not specific to this account, I'd rather open a separate ticket than widen this PR."
  good:
    - "Agreed, this is a workaround. I'd rather keep this PR account-specific and open a separate ticket for the `MergeService` fix and the backfill."
  detect: llm-prompt
  source:
    - humanizer/SKILL.md#26-re-explaining-what-the-reader-knows
  notes: "Watch for: a short reply that restates the problem, walks through the diagnosis, and lays out the evidence before it reaches the decision; background the other person wrote or already agreed to; the answer itself sitting in the last line."
```
