# Source: Alexey's writing assistant, agents repo and other repos

Collected 2026-12-11. Entries follow `../SCHEMA.md`.

Source prefixes used below:

- `TWA:` = `alexeygrigorev/telegram-writing-assistant` at commit 740f1a6 (HEAD, 2026-12-09). Per-file last change: `skills/shoot-the-article/references/voice.md` 2026-11-27, `articles/_meta/substack-writing-style.md` 2026-08-22, `process/style-polished.md` 2026-04-23, `process/style-curation.md` 2026-05-16, `articles/interviews/prompts/slop-tells.md` and `writers-council.md` 2026-10-09 (both copied from derekcedarbaum2/content-machine, i.e. third-party lists Alexey collected), `skills/shoot-the-article/references/social.md` 2026-08-20, `AGENTS.md` 2026-08-29, `clo/research/voi-slop-detect-380m-eval-2026-11-18.md` 2026-11-18.
- `BM:` = `alexeygrigorev/bots-management` at `origin/main` c26fd5a4 (2026-12-11). Per-file last change: `human-copy/SKILL.md` 2026-12-05 (created 2026-11-25), `human-copy/references/findings.md` 2026-11-25, `marketing/references/deslop.md` 2026-11-30 (created 2026-11-14), `social-content-studio/references/post-slop-checklist.md` 2026-12-06 (created 2026-12-02), `social-content-studio/references/alexey-style.md` 2026-12-05, `email-rules/references/drafting-and-style.md` 2026-12-10, `landing-pages/SKILL.md` 2026-12-09, `newsletter-editor/references/alexey-style.md` 2026-12-02, `newsletter-editor/references/critique-style.md` 2026-10-30 (Alexey's own edits of a draft, first person), `context/research/human-copy-experiments-2026-11.md` 2026-11-25, `context/communications/email/VOICE.md` 2026-12-05, `tools/slop-detect/slop_detect.py` 2026-11-21, `alexey-standing-corrections/references/wording-email-telegram.md` 2026-12-05.
- `.agents/skills/` is shortened to `skills/` for BM paths.

Scope words used in notes: "posts" = LinkedIn/X/Threads/Telegram/Slack copy; "emails"; "pages" = landings, comparison pages, guides; "articles" = Substack/newsletter long-form.

## Formatting and punctuation

```yaml
- id: em-dash
  name: Em dash
  kind: formatting
  description: The em dash ( — ) as punctuation. In slop-detect and stylint --slop it is a hard tell that fails the gate at any score.
  bad:
    - "There's a 'deployment gap' — the gap between a prototype and a working customer system"
  good:
    - "There's a 'deployment gap' - the gap between a prototype and a working customer system"
    - "Use a comma, a period, parentheses, or the archive's connector of choice, the spaced hyphen"
    - "For posts use a period, a comma or \"because\""
  detect: regex
  pattern: "—"
  source:
    - BM:tools/slop-detect/slop_detect.py#HARD_TELLS
    - BM:tools/slop-detect/README.md#usage
    - BM:skills/human-copy/references/detector.md#gate
    - BM:skills/social-content-studio/references/post-slop-checklist.md#rules-that-apply-to-posts (rule 1)
    - BM:skills/social-content-studio/references/alexey-style.md#formatting-rules
    - BM:skills/alexey-standing-corrections/references/wording-email-telegram.md#wording
    - BM:skills/email-rules/references/drafting-and-style.md#style
    - BM:skills/marketing/references/deslop.md#copy-tells-and-fixes
    - BM:skills/landing-pages/SKILL.md
    - BM:skills/newsletter-editor/references/alexey-style.md#formatting
    - BM:context/communications/email/VOICE.md#what-he-never-says-anti-patterns
    - TWA:skills/shoot-the-article/references/voice.md#em-dashes
    - TWA:skills/shoot-the-article/SKILL.md
    - TWA:skills/shoot-the-article/references/social.md
    - TWA:process/style-curation.md#markdown-formatting-rules
    - TWA:articles/interviews/prompts/slop-tells.md#vocabulary-tells
  notes: >-
    Alexey t2215u (13 Nov 2026): "never use em dash (—) or en dash (–) as punctuation in posts, emails or other copy".
    Email: t656u, narrowed by t827u (26 Oct 2026). slop-tells.md frames it as density: "em-dash density far above the author's human baseline".
    TWA style-curation (2026-05-16) is softer: "Prefer ` - ` over em dashes", "Don't overuse em dashes for dramatic effect".
    CONFLICT: BM newsletter-editor critique-style.md (2026-10-30, Alexey's own edit log) has "Using an em dash for an aside, not a new sentence":
    Alexey's version "I like Google Recorder because it works offline too – also on planes." Why: "An em dash signals 'by the way' without forcing me to open a whole new sentence."
    The same skill's alexey-style.md (2026-12-02) says "Do not use em dashes." Email corpus: em/en dashes "almost never; 13 hits in 1482" outbound mails.
    Measured: dashes per 100 words 0.08 (clean human) vs 0.40 (LLM), r=+0.27 with chunk score (human-copy-experiments 2026-11-25). Removing the no-dashes rule moved the score only ~0.03 (t374u, E2/E3).

- id: en-dash
  name: En dash
  kind: formatting
  description: The en dash ( – ) as punctuation or in ranges. Hard tell in slop-detect.
  bad:
    - "14:30–15:30"
  good:
    - "14:30-15:30"
    - "17-30 Nov"
  detect: regex
  pattern: "–"
  source:
    - BM:tools/slop-detect/slop_detect.py#HARD_TELLS
    - BM:skills/alexey-standing-corrections/references/wording-email-telegram.md#wording
    - BM:skills/email-rules/references/drafting-and-style.md#style
  notes: "t827u (2026-10-26): in emails and messages use only a plain hyphen, e.g. \"14:30-15:30\". Never \"–\" or \"—\"."

- id: spaced-hyphen-dash
  name: Spaced hyphen or double hyphen used as a dash
  kind: formatting
  description: '" - " or "--" used as a clause separator in place of an em dash. Banned in BM posts, emails and landing pages; it is the house connector in TWA articles.'
  bad:
    - "A project like this - with all the integrations, the course management - would take..."
  good:
    - "Split with a period or a comma."
    - "Ranges and compounds use the plain hyphen without spaces: `14:30-15:30`, `17-30 Nov`, `follow-ups`"
  detect: regex
  pattern: " - |--"
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 1)
    - BM:skills/email-rules/references/drafting-and-style.md#style
    - BM:skills/landing-pages/SKILL.md
    - BM:skills/marketing/references/deslop.md#final-pass
    - BM:context/research/human-copy-experiments-2026-11/prompts/common.txt
    - TWA:AGENTS.md#markdown-style-guide
    - TWA:process/style-curation.md
    - TWA:articles/_meta/substack-writing-style.md#sentences-and-paragraphs
    - TWA:skills/shoot-the-article/references/voice.md#em-dashes
    - TWA:process/style-polished.md#things-to-avoid
  notes: >-
    CONFLICT. BM (posts t2215u, emails t656u/t827u, landing pages t2215u): "no em dash, no en dash, no hyphen used as a dash between clauses (` - `), and no bullet lines that start with `- `"; "no em or en dash, no spaced hyphen; compounds like layoff-proof keep the hyphen".
    Email list rule: "For lists use `1.` `2.` `3.` or plain paragraphs."
    TWA (AGENTS.md 2026-08-29, style-curation 2026-05-16): "Spaces around dashes: Use ` - ` not `-` when writing text"; substack-writing-style: "The spaced hyphen is the connector of choice"; voice.md (2026-11-27): "One dash per sentence at most."
    TWA style-polished: two dashes creating a parenthetical is a problem; one is "usually fine".
    BM wording-email-telegram t885u also says "Split into two sentences or use a comma/hyphen instead" for semicolons, which predates the stricter t2215u scan.
    Check command (BM deslop final pass, landing-pages): rg -n "—|–| - |;|·" copy.md

- id: semicolon
  name: Semicolons and semicolon chains
  kind: formatting
  description: Semicolons, especially in casual registers or chaining items, read as machine prose.
  bad:
    - "...realistic tasks; compare prompts; catch regressions."
  good:
    - "Commas or two sentences"
    - "It's close. A few edits before we publish:"
  detect: regex
  pattern: ";"
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 2)
    - BM:skills/alexey-standing-corrections/references/wording-email-telegram.md#wording
    - BM:skills/marketing/references/deslop.md#copy-tells-and-fixes
    - BM:context/research/human-copy-experiments-2026-11/prompts/common.txt
    - TWA:articles/interviews/prompts/slop-tells.md#vocabulary-tells
    - TWA:articles/_meta/substack-writing-style.md ("Semicolons are rare.")
  notes: "t885u (2026-10-27): never use \";\" in emails and messages; Alexey removed one from the Sam article-review email before sending. Email §8: \"No semicolons.\""

- id: curly-quotes
  name: Curly quotes and typographic apostrophes
  kind: formatting
  description: Smart quotes and apostrophes in newly written text.
  bad:
    - "it’s"
  good:
    - "it's"
  detect: regex
  pattern: "[“”‘’]"
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 3)
    - BM:skills/social-content-studio/references/alexey-style.md#formatting-rules
    - BM:skills/email-rules/references/drafting-and-style.md#style
    - TWA:process/style-polished.md#formatting-rules
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md (Wikipedia formatting tells)
  notes: >-
    Email: "Plain keyboard punctuation only in newly authored text ... Do not rewrite quoted correspondence to normalize it."
    CONFLICT (inconsistency): BM newsletter-editor/references/alexey-style.md itself writes contractions with curly apostrophes ("it’s, we’ll, don’t, I’ve", "let’s").

- id: bold-in-body
  name: Bold in body text
  kind: formatting
  description: Bold used for emphasis inside prose. Formatting doing the work thinking should do.
  bad:
    - "**Refer 3 friends**"
  good:
    - "Emphasis comes from sentence position and paragraph isolation, not markup."
  detect: regex
  pattern: "\\*\\*[^*]+\\*\\*"
  source:
    - TWA:AGENTS.md#markdown-style-guide
    - TWA:process/style-curation.md
    - TWA:skills/shoot-the-article/references/voice.md#the-stylint-gate
    - TWA:skills/shoot-the-article/SKILL.md
    - TWA:process/process.md (grep '\*\*' check)
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/SKILL.md
    - BM:skills/newsletter-editor/references/alexey-style.md#formatting
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 16)
    - BM:skills/human-copy/references/recipe.md (step 6)
  notes: >-
    Measured: bold per 100 words 0.46 clean human vs 1.34 LLM, r=+0.47 (human-copy-experiments). But removing bold from a page moved the score only 0.610 to 0.578 (E3, -0.032).
    TWA archive: bold list leads were common through Feb 2026 and "faded out of the essays by March"; bold survives only in the Tools apparatus.
    TWA social.md (2026-08-20) uses "bold" in the sense of a strong claim ("Bold thesis statement"), not markup.

- id: italic-emphasis
  name: Italic emphasis
  kind: formatting
  description: Italic for emphasis in prose.
  bad: []
  good: []
  detect: regex
  pattern: "(?<!\\*)\\*[^*\\s][^*]*\\*(?!\\*)|_[^_]+_"
  source:
    - TWA:AGENTS.md#markdown-style-guide
    - TWA:process/style-curation.md
    - TWA:skills/shoot-the-article/references/voice.md
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 16)
  notes: "BM social alexey-style.md uses italics for an event title inside a list item (\"*From Ad-Hoc SQL to AI Agents* with Madhu Gurramkonda...\") as the good example of a complete sentence."

- id: horizontal-rule
  name: Horizontal rules
  kind: formatting
  description: "--- separators between sections."
  bad: ["---"]
  good: []
  detect: regex
  pattern: "(?m)^---\\s*$"
  source:
    - TWA:AGENTS.md#markdown-style-guide
    - TWA:process/style-curation.md
    - TWA:skills/shoot-the-article/references/voice.md
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 16)
  notes: 'TWA archive: "horizontal rules never appear anywhere in the corpus".'

- id: markdown-tables
  name: Markdown tables
  kind: formatting
  description: Tables in prose drafts. Banned by stylint for articles; preferred by other guides for comparisons.
  bad: []
  good: []
  detect: stylint:table
  pattern: "(?m)^\\|.*\\|\\s*$"
  source:
    - TWA:skills/shoot-the-article/references/voice.md ("No bold, no italic, no horizontal rules, no markdown tables, anywhere.")
    - TWA:articles/_meta/substack-writing-style.md ("Tables are essentially absent, because lists do that job.")
    - TWA:process/style-polished.md ("Use tables for comparisons and pricing")
    - BM:skills/human-copy/SKILL.md ("keep labeled bullets (or a table if the house style allows one)")
    - BM:skills/human-copy/references/findings.md (E20)
    - BM:skills/email-rules/references/drafting-and-style.md (email tables as HTML <table>, 3 Dec 2026)
  notes: >-
    CONFLICT. TWA voice.md (2026-11-27) bans tables; TWA style-polished.md (2026-04-23) says use them for comparisons and pricing.
    Measured: "A markdown table row scored 0.206 (E20), the lowest format, but stylint bans tables." Posts: no tables (post checklist rule 16).

- id: deep-headings
  name: Headings deeper than H2
  kind: structure
  description: "### and #### sub-headings that fragment an article into a reference doc."
  bad:
    - "\"One command to restore everything\" (an H3 subsection)"
  good:
    - "`#` once for the title, `##` for everything else."
  detect: stylint:heading-depth
  pattern: "(?m)^###"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#the-stylint-gate
    - TWA:skills/shoot-the-article/references/structure.md
    - TWA:process/style-polished.md#structure
    - TWA:process/style-curation.md#organization
    - BM:skills/newsletter-editor/references/critique-style.md#whole-subsections-that-fragment-the-structure
  notes: >-
    CONFLICT. TWA voice.md/stylint: no ###. TWA style-polished.md (2026-04-23): "### only when truly nested". TWA style-curation.md (2026-05-16): "Use level 2 (##) and level 3 (###) headings only - no level 4".
    Measured: heading depth is noise for the detector; removing all headings raised the score (E4, +0.139).

- id: question-headings
  name: Question headings
  kind: structure
  description: Headings phrased as questions or starting with Why/How/What/When.
  bad:
    - "Why This Matters"
    - "How the Bot Got Built"
    - "Why Do AI Agents Need Memory?"
  good:
    - "RAG Beyond Q&A"
    - "Building the Bot"
  detect: stylint:question-heading
  pattern: "(?m)^#+\\s+(Why|How|What|When)\\b|^#+.*\\?\\s*$"
  source:
    - TWA:process/style-polished.md#structure
    - TWA:skills/shoot-the-article/references/voice.md#the-stylint-gate
    - TWA:articles/_meta/substack-writing-style.md#where-the-linter-is-stricter-than-the-archive
    - BM:context/research/human-copy-experiments-2026-11.md#hand-written-v4
    - BM:skills/human-copy/references/recipe.md (step 6)
  notes: >-
    CONFLICT. TWA bans question headings. BM human-copy recipe: "Do not 'fix' Title Case headings or FAQ question headings just to please the detector."
    Measured (2026-11-25): "headings written as questions with prose under them (section scores 0.37 to 0.49)" were listed under "What worked".

- id: title-case-headings
  name: Title Case section headings
  kind: formatting
  description: Title Case for ordinary section headings (a Wikipedia-listed formatting tell).
  bad:
    - "You Finish With Something Real"
  good:
    - "Section headings use sentence case. Course, event, session and program titles use Title Case (t118u)."
  detect: manual
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md#copy-tells-and-fixes
    - BM:skills/landing-pages/SKILL.md
    - BM:skills/human-copy/SKILL.md
    - BM:skills/human-copy/references/findings.md
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md
    - TWA:skills/shoot-the-article/references/voice.md#aphoristic-headings
  notes: >-
    CONFLICT. BM deslop/landing pages (t118u, 2026-11-14): sentence case for section headings.
    TWA archive headings are Title Case and are the "good" examples: "How Room Detection Works", "When Minsearch Is the Right Tool".
    BM human-copy: "Title Case headings and the no-dashes rule move the score by about 0.03; report that with evidence rather than dropping them (t374u, experiments E2, E3)." Measured 0.610 to 0.583 (E2).

- id: bold-lead-in-bullets
  name: Bold lead-in bullets (inline-header lists)
  kind: formatting
  description: Bullets that start with a bolded label and a colon.
  bad:
    - "Speed: the system is fast"
    - "- **Story generation (GPT-4o):** ..."
  good: []
  detect: regex
  pattern: "(?m)^\\s*[-*]\\s+\\*\\*[^*]{2,40}\\*\\*:"
  source:
    - BM:tools/slop-detect/slop_detect.py#SOFT_TELLS (bold-bullet)
    - TWA:articles/interviews/prompts/slop-tells.md#structural-tells
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md ("inline-header vertical lists")
  notes: 'Soft tell in slop-detect (listed, does not fail the gate). slop-tells.md: "Formatting doing the work thinking should do".'

- id: emoji-bullets
  name: Emoji bullets and emoji
  kind: formatting
  description: Emoji used as bullet markers or decoration.
  bad:
    - "✅ ..."
    - "🚀 ..."
  good:
    - "At most 3 emojis, never as bullet markers"
  detect: regex
  pattern: "(?m)^\\s*[✅❌\\U0001F680\\U0001F4A1\\U0001F449✨\\U0001F525]\\s"
  source:
    - BM:tools/slop-detect/slop_detect.py#SOFT_TELLS (emoji-bullet)
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 17)
    - BM:skills/social-content-studio/references/alexey-style.md#formatting-rules
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/SKILL.md ("no emoji")
    - BM:context/communications/email/VOICE.md ("emoji spam (emoji ~6 in 1482)")
    - TWA:articles/_meta/substack-writing-style.md
    - TWA:articles/interviews/prompts/voice-guide-template.md ("never use the rocket emoji")
  notes: "Posts: at most 3 emojis per post (t2215u rules). Pages: none. TWA archive: emoji never in prose except calendar glyphs in event listings and a star on CTA buttons."

- id: middle-dot-fact-line
  name: Middle-dot fact lines
  kind: formatting
  description: "Facts strung together with · separators, which reads as a template."
  bad:
    - "Berlin · 15 seats · Free"
  good:
    - "write one plain sentence"
  detect: regex
  pattern: "·"
  source:
    - BM:skills/landing-pages/SKILL.md
    - BM:skills/landing-pages/references/process.md#5-pre-publish-checklist
  notes: "Bad example is illustrative of the pattern named in the source, not quoted. Landing pages, 2026-11-14."

- id: curly-quote-punctuation-placement
  name: Punctuation inside quotation marks
  kind: formatting
  description: Period or comma placed inside the closing quote when the quote is not a full sentence.
  bad:
    - "we call this \"spec-driven development.\""
  good:
    - "we call this \"spec-driven development\"."
  detect: stylint:quote-punctuation
  pattern: "[.,]\""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#the-stylint-gate
    - TWA:process/style-polished.md#things-to-avoid
  notes: Ignored for posts (BM post-slop-checklist "Stylint rules to ignore for posts").

- id: bare-url
  name: Bare URLs in prose
  kind: formatting
  description: A raw link dropped into prose instead of a named link.
  bad:
    - "The source code is here: https://..."
  good:
    - "[name](url)"
    - "Full analysis: https://..."
  detect: stylint:bare-url
  pattern: "(?<!\\()https?://\\S+"
  source:
    - TWA:skills/shoot-the-article/references/voice.md
    - TWA:articles/_meta/substack-writing-style.md#where-the-linter-is-stricter-than-the-archive
    - BM:skills/social-content-studio/references/post-slop-checklist.md#stylint-rules-to-ignore-for-posts
    - BM:skills/social-content-studio/references/alexey-style.md#formatting-rules
  notes: "CONFLICT by scope: articles need [name](url); posts need a visible URL after a short label (`bare-url` is ignored for posts)."

- id: list-without-lead-in
  name: List without a lead-in sentence
  kind: structure
  description: A list that starts without a one-sentence lead-in ending in a colon, or a colon-run of 3+ items left inside a sentence.
  bad:
    - "Three things decide most of the choice."
  good:
    - "It revolves around three files:"
    - "Here is what each level means:"
  detect: stylint:count-list
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#lists-with-lead-ins
    - TWA:process/style-polished.md#lists-and-tables
    - BM:skills/human-copy/references/findings.md (E62, E75, E82)
    - BM:skills/newsletter-editor/references/critique-style.md#replacing-colon--list-with-comma--like
  notes: >-
    CONFLICT. TWA and stylint: enumerations become bulleted lists with a colon lead-in; "A colon-introduced run of 3 or more items inside a sentence becomes a bulleted list instead."
    Alexey's own newsletter edit (critique-style, 2026-10-30) goes the other way: Draft "Where it falls short is anything visual: judging a layout, reviewing a screenshot from an agent, or picking between design variants." Mine "But it's still not ideal for visual work, like reviewing screenshots or choosing between design variants." Why: "A colon followed by three parallel noun phrases feels formal — almost like documentation."
    Measured: lists after a colon lead-in lowered some sections; full comparison page 0.601 to 0.529 (E81-E83).

- id: exclamation-marks
  name: Excess exclamation marks
  kind: formatting
  description: Many exclamation marks.
  bad: []
  good: []
  detect: regex
  pattern: "!"
  source:
    - BM:skills/newsletter-editor/references/alexey-style.md#formatting ("Avoid excessive exclamation marks.")
    - TWA:articles/_meta/substack-writing-style.md#how-the-style-shifted-over-time ("few exclamation marks")
    - TWA:articles/interviews/prompts/voice-guide-template.md ("you never use exclamation points")

- id: code-block-hygiene
  name: Back-to-back or untagged code blocks
  kind: formatting
  description: Two code blocks with no connective sentence between them, or a fence without a language tag.
  bad: []
  good:
    - "One line of explanation ending in a colon, the block, a sentence or two on what happens and why"
  detect: stylint:consecutive-code
  pattern: ""
  source:
    - TWA:AGENTS.md#markdown-style-guide
    - TWA:process/style-curation.md
    - TWA:skills/shoot-the-article/references/voice.md
    - TWA:articles/_meta/substack-writing-style.md#concreteness

- id: excessive-parentheses
  name: Excessive parentheses
  kind: formatting
  description: Many parenthetical asides.
  bad: []
  good:
    - "So it's a 100% clone of Slido (but with extra features and better integration added on top)."
  detect: manual
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/alexey-style.md#formatting
    - TWA:skills/shoot-the-article/references/voice.md#lessons-from-alexeys-own-edits
  notes: TWA voice.md says plain informal parentheses are fine; the good example is Alexey's own edit (2026-11-27).
```

## Design tells (landing pages)

```yaml
- id: mono-caps-section-label
  name: Mono caps label above every section
  kind: formatting
  description: A small uppercase monospace eyebrow above each section.
  bad:
    - "01 / WHAT YOU WILL BE ABLE TO DO"
  good:
    - "Plain sentence-case headings."
  detect: manual
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md#design-tells-and-fixes
  notes: t7u, 2026-11-14 (Academy landings rejected as obviously AI-generated).

- id: accent-word-headline
  name: One italic or gradient accent word in every headline
  kind: formatting
  description: A single styled word in each headline.
  bad: []
  good:
    - "Drop it; the words carry the headline."
  detect: manual
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md#design-tells-and-fixes

- id: equal-cards
  name: Equal cards in a row
  kind: structure
  description: Three icons or two identical track cards with identical buttons.
  bad: []
  good:
    - "Unequal content, specific button text (\"Read about AI engineering\")."
  detect: manual
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md#design-tells-and-fixes

- id: decorative-graphic
  name: Decorative graphic instead of a real picture
  kind: content
  description: Seat grids, blobs, glow where a picture should be.
  bad: []
  good:
    - "A real photo or screenshot (Alexey teaching, a real project), or nothing."
  detect: manual
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md#design-tells-and-fixes
    - BM:skills/landing-pages/references/process.md ("A real photo of the speaker, not a decorative graphic.")

- id: uniform-section-spacing
  name: Same spacing and layout for every section
  kind: structure
  description: Every section gets identical layout and spacing.
  bad: []
  good:
    - "Tight where things belong together, one dense block, short sections stay short."
  detect: manual
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md#design-tells-and-fixes

- id: default-palette
  name: Default palette and fonts
  kind: formatting
  description: Indigo/purple and Inter everywhere.
  bad: []
  good:
    - "Choose one accent and one heading face on purpose."
  detect: manual
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md#design-tells-and-fixes
```

## Vocabulary

```yaml
- id: ai-style-vocabulary
  name: High-frequency LLM vocabulary
  kind: word
  description: Words that rose sharply in text after ChatGPT. One is weak evidence; many together are strong.
  bad:
    - "delve, tapestry, landscape, leverage, robust, seamless, unlock, elevate, journey, empower, foster, navigate, crucial, pivotal, game-changer, deep dive, at the end of the day, double-edged sword, treasure trove, testament to, boasts, vibrant, bustling"
  good:
    - "Say the plain thing: \"use\", \"show\", \"important\"."
  detect: regex
  pattern: "\\b(delve|tapestry|landscape|leverage|robust|seamless|unlock|elevate|empower|foster|navigate|crucial|pivotal|game-changer|deep dive|at the end of the day|double-edged sword|treasure trove|testament to|vibrant|bustling|moreover|furthermore|in today's|paradigm|unleash|supercharge)"
  source:
    - BM:tools/slop-detect/slop_detect.py#VOCAB (the regex above, soft tell)
    - TWA:articles/interviews/prompts/slop-tells.md#vocabulary-tells
    - TWA:process/style-curation.md ("Words to avoid")
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 4)
    - BM:skills/social-content-studio/references/alexey-style.md#banned-phrases
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md (Kobak et al.)
  notes: >-
    Per-source lists. TWA style-curation (2026-05-16): delve, crucial, pivotal, testament, underscore (verb), vibrant, intricate, garner, bolster, foster, showcase, enhance, emphasize, highlight, leverage (verb), multifaceted, realm, captivating, elevate, boasts (meaning "has"), key (overused adjective).
    BM post checklist rule 4 (2026-12-02, t77u): delve, crucial, pivotal, vibrant, leverage, showcase, enhance, elevate, robust, seamless, unlock, empower, navigate, game-changer, landscape, tapestry, paradigm, supercharge, multifaceted, realm, foster, bolster, intricate.
    slop-tells.md: leverage only as a verb, navigate only metaphorical.
    BM deslop.md: "Single words and em dashes are weak signals on their own. Readers notice structure... Fix those first." Literature notes: "the list changes with each model release."
    CONFLICT: TWA substack-writing-style "Vocabulary" lists "landscape"-free but uses "highlight"-type verbs; style-curation bans "highlight" and "key", which the archive does not police. "harness" is banned in newsletter-editor (as a verb) but "harness" is a core noun in the TWA archive vocabulary ("harness, orchestrator, subagent").

- id: hype-words
  name: Hype and marketing adjectives
  kind: word
  description: Adjectives that stand in for evidence.
  bad:
    - "game-changer, unlock, revolutionize, supercharge, leverage, seamless, paradigm shift, cutting-edge, robust, holistic, transformative"
    - "Game-changing, Cutting-edge, Unlock, Harness, Leverage, Seamless, Robust, Powerful, Transformative, Revolutionary"
    - "The tool provides a powerful and seamless development workflow."
    - "Phrases such as 'AI-powered platform,' 'innovative solution,' and 'intelligent system'"
  good:
    - "The tool generates the first version, runs the tests, and shows the diff before you commit the changes."
    - "A number, a name, a tool, a date, or delete."
  detect: regex
  pattern: "\\b(game-?chang\\w*|revolutioni[sz]e|revolutionary|supercharge|paradigm shift|cutting-edge|holistic|transformative|powerful|innovative|AI-powered)\\b"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#hype-words
    - TWA:skills/shoot-the-article/SKILL.md
    - TWA:articles/_meta/substack-writing-style.md#things-that-never-appear
    - BM:skills/newsletter-editor/references/alexey-style.md#language-to-avoid
    - BM:skills/marketing/references/deslop.md ("powerful", "seamless", "unlock", "transform your career")
    - BM:skills/social-content-studio/references/alexey-style.md#banned-phrases
  notes: "Newsletter-editor: \"Do not use adjectives as substitutes for evidence.\""

- id: corporate-fluff
  name: Corporate email fluff
  kind: phrase
  description: Business-speak Alexey never uses in email.
  bad:
    - "synergy, leverage, circle back, touch base, thrilled/excited to partner, align our goals, value-add ecosystem"
    - "Looking forward to our partnership"
  good: []
  detect: regex
  pattern: "\\b(synergy|circle back|touch base|thrilled|excited to (partner|announce)|align our goals|value-add)\\b"
  source:
    - BM:context/communications/email/VOICE.md#what-he-never-says-anti-patterns
    - BM:context/communications/email/voice-rules.json (must_not)
    - BM:context/personal/email-personal/VOICE.md
    - TWA:articles/interviews/prompts/voice-guide-template.md ("never say 'excited to announce'")
  notes: Mined from ~2372 outbound emails of alexey@datatalks.club (2025-2026 window).

- id: stylint-banned-words
  name: House banned words (stylint voice rules)
  kind: word
  description: Words that keep sneaking into AI drafts of Alexey's articles and that stylint bans.
  bad:
    - "itself, basically, very, love, signal, pattern, wire, hand (as a verb), at once, in the first place, source of truth, worth stating/noting/mentioning, \"buys you\""
  good:
    - "love -> \"like\" plus the reason"
    - "signal -> \"show\" or \"evidence\""
    - "pattern -> name the concrete structure"
    - "wire -> connect, pass, configure"
    - "source of truth -> \"the canonical version\" or \"the version we edit\""
  detect: stylint:voice
  pattern: "\\b(itself|basically|very|love|signal|pattern|wire[sd]?|at once|in the first place|source of truth|worth (stating|noting|mentioning)|buys you)\\b"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#the-stylint-gate
    - TWA:articles/_meta/substack-writing-style.md#where-the-linter-is-stricter-than-the-archive
  notes: >-
    CONFLICT. TWA substack-writing-style.md (2026-08-22) "Vocabulary" lists recurring verbs to use as-is: "`wire`, `point at`, `hand`". voice.md (2026-11-27) and stylint ban wire and hand. The same style doc admits "itself", "worth testing", "source of truth", "at once", "very", "signal" appear in the archive and "all are banned now".

- id: post-banned-words
  name: Post banned words (filler adverbs and pet nouns)
  kind: word
  description: Second banned list for posts, mostly adverbs and abstract nouns that AI drafts overuse.
  bad:
    - "basically, really, very, surprisingly, remarkably, suddenly, deliberately, awkward, twist, angle, trick, pattern, shape, signal, gap, cadence, mirror, box, survive"
  good: []
  detect: regex
  pattern: "\\b(basically|really|very|surprisingly|remarkably|suddenly|deliberately|awkward|twist|angle|trick|pattern|shape|signal|gap|cadence|mirror|box|survive)\\b"
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 4)
  notes: >-
    t77u (2 Dec 2026). CONFLICT: BM social alexey-style.md (X threads) uses "survive" in its good example ("A production agent has to survive deploys, timeouts, restarts, and late approvals.") and "Name the gap or failure mode"; TWA social.md good hook uses "The gap is almost always retrieval quality."
    CONFLICT: newsletter critique-style (Alexey's edit, 2026-10-30) restored "many" over "several" ("Mild emphasis words restored"), so mild emphasis is part of his voice.

- id: transition-openers
  name: Formal transition openers
  kind: word
  description: Moreover/Furthermore/Additionally as paragraph glue.
  bad:
    - "Additionally, Moreover, Furthermore, Notably, Importantly, Consequently"
    - "In addition, In conclusion, That said"
  good:
    - "You can open a paragraph with \"So\", \"But\", \"And\", \"That's why\", or \"Eventually\"."
  detect: regex
  pattern: "(?m)(^|\\.\\s+)(Additionally|Moreover|Furthermore|Notably|Importantly|Consequently|In addition|In conclusion|That said),"
  source:
    - TWA:process/style-curation.md#sentence-structure
    - TWA:articles/interviews/prompts/slop-tells.md
    - TWA:skills/shoot-the-article/references/voice.md#sentence-rhythm
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 6)
    - BM:skills/social-content-studio/references/alexey-style.md#banned-phrases
  notes: >-
    Measured: plain connectives ("so", "but", "because") per 100 words 0.18 human vs 0.04 LLM (r=-0.48). Hand ablation adding Moreover/Additionally to human chunks raised them only slightly (human-copy-experiments §4).

- id: copula-avoidance
  name: Copula avoidance
  kind: word
  description: Replacing "is" with serves as / stands as / represents / features / boasts.
  bad:
    - "serves as, stands as, represents"
    - "boasts a"
  good:
    - "Just use \"is\""
    - "Use simple copulas (\"is\", \"has\")"
  detect: regex
  pattern: "\\b(serves as|stands as|represents|boasts( a)?)\\b"
  source:
    - TWA:process/style-curation.md#voice
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 5)
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md (Wikipedia guide)

- id: significance-puffery
  name: Puffed-up significance
  kind: phrase
  description: Inflating the importance of ordinary facts.
  bad:
    - "marks a pivotal moment, a testament to, reflects broader trends"
    - "key turning point"
  good: []
  detect: regex
  pattern: "\\b(pivotal moment|a testament to|reflects broader trends|key turning point)\\b"
  source:
    - TWA:process/style-curation.md#sentence-structure
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md
  notes: Newsletter-editor equivalent - "Do not make ordinary work sound more important, innovative, or conclusive than it is."

- id: trailing-ing-clause
  name: Trailing -ing significance clause
  kind: sentence-pattern
  description: A sentence that ends in a vague participle clause adding significance.
  bad:
    - "...highlighting its importance"
    - "...reflecting the growing trend"
  good: []
  detect: regex
  pattern: ",\\s+(highlighting|underscoring|reflecting|fostering|showcasing|emphasizing)\\b[^.]*\\."
  source:
    - TWA:process/style-curation.md#sentence-structure
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md
  notes: Literature notes call copula avoidance and -ing clauses "plausible high-weight features for a fine-tuned classifier". BM post checklist rule 13 also bans a sentence that starts with an -ing phrase.

- id: promotional-language
  name: Promotional language
  kind: phrase
  description: Brochure phrasing.
  bad:
    - "boasts a, diverse array, commitment to excellence"
    - '"Now for the fun part", "on the table"'
  good: []
  detect: regex
  pattern: "\\b(diverse array|commitment to excellence)\\b"
  source:
    - TWA:process/style-curation.md
    - TWA:process/style-polished.md#voice-and-tone
  notes: "style-polished: CTAs like \"subscribe\" or \"follow along\" are fine because these articles are marketing content."

- id: stock-phrases
  name: Stock AI phrases
  kind: phrase
  description: Fixed phrases that frame instead of saying.
  bad:
    - "In order to, the key insight, the point is, the goal is, the idea is, the short answer, this matters because, at this point, this is useful because, deep dive, at the end of the day, in today's, the bigger picture, zooming out, low-hanging fruit, rule of thumb, works well, the power of, the beauty of, under the hood, the hard way, here's the catch, let me explain, I want to be clear, is a good example, serves as, boasts a"
    - "At its core, The idea is simple, In today's landscape, In the rapidly evolving world of, This is where X comes in, The result?, The best part?, Delve into, Navigate the complexities of, Take X to the next level, Whether you are a beginner or an expert, The possibilities are endless"
    - "game-changer, the best part, at the end of the day, unlock potential, at its core, the idea is simple, in today's landscape"
  good: []
  detect: regex
  pattern: "\\b(in order to|the key insight|the point is|the goal is|the idea is|the short answer|this matters because|the bigger picture|zooming out|low-hanging fruit|rule of thumb|the power of|the beauty of|under the hood|here's the catch|let me explain|at its core|this is where \\w+ comes in|take \\w+ to the next level|whether you('re| are) a beginner|the possibilities are endless|the best part)\\b"
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 5)
    - BM:skills/newsletter-editor/references/alexey-style.md#language-to-avoid
    - BM:skills/social-content-studio/references/alexey-style.md#banned-phrases
    - 'TWA:articles/interviews/prompts/openclaw-content-team.md ("Never use: \"In today''s world\", \"It''s worth noting\", \"At the end of the day\", \"game-changer\", \"leverage\"")'
  notes: >-
    CONFLICT: BM newsletter-editor before-after-examples lists "I learned the hard way" among direct phrases to use; post checklist bans "the hard way".
    TWA style-polished bans "at the end of the day" and "on the table" as unnatural idioms.

- id: literal-idioms
  name: Idioms non-native readers translate word by word
  kind: phrase
  description: Casual idioms that many readers misread.
  bad:
    - "kicks in, under the hood, lean on, house rules, earns its keep, moving parts, hits an endpoint, spin up, grab, nudge"
    - '"on the table", "at the end of the day"'
  good: []
  detect: regex
  pattern: "\\b(kicks? in|under the hood|lean on|house rules|earns its keep|moving parts|spin up|nudge)\\b"
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 19)
    - TWA:process/style-polished.md#things-to-avoid

- id: audience-foreign-jargon
  name: Jargon the audience does not search for
  kind: word
  description: Insider or invented terms instead of the reader's own words.
  bad:
    - '"agentic software factory", "candidate track"'
    - "pull request ceremony"
    - '"building with AI" (ambiguous)'
  good:
    - "Use the reader's and employers' words (job postings, survey answers)."
    - "\"Claude Code and Cursor\" beats \"modern AI tools\"."
  detect: manual
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/references/process.md
    - TWA:process/style-polished.md#things-to-avoid
  notes: 'TWA archive vocabulary: "coding agent" and "coding assistant", never "AI tool".'

- id: vague-ai-descriptions
  name: Vague or anthropomorphic descriptions of AI systems
  kind: phrase
  description: Magic words for what an AI system does.
  bad:
    - "magic, intelligent assistant that understands everything, thinks like a human, autonomous teammate, unlocks potential"
  good:
    - "evaluation, metrics, traces, failure modes, tool schemas, observability, reliability, latency, cost, retries, guardrails, structured outputs, regression tests"
  detect: manual
  pattern: ""
  source:
    - BM:skills/social-content-studio/references/alexey-style.md#ai-and-engineering-vocabulary

- id: abstract-benefit-claims
  name: Abstract benefit claims
  kind: phrase
  description: Generic benefit statements with no mechanism.
  bad:
    - "It is more flexible. It improves the developer experience. It makes the system more robust. It provides better scalability. It follows best practices."
    - "becoming a good product manager for AI agents, because when the specification is not good, the agent produces garbage"
  good:
    - "Fewer files to change; No local installation; One command instead of several; No CORS error"
    - "how to write clear specifications and manage a team of AI agents"
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/alexey-style.md#explain-why
    - TWA:process/style-polished.md#describing-features-and-courses

- id: inflated-word-choice
  name: Inflated or stiff word choice and nominalizations
  kind: word
  description: Formal or abstract words where a plain verb works; actions turned into nouns.
  bad:
    - "The implementation contains two primary artifacts."
    - "We conduct an evaluation of the model."
    - "In terms of the persistence layer, the initial implementation makes use of SQLite, which represents a sufficiently robust solution within the context of the workshop environment."
    - "I've had this idea for a long time to X"
    - "have the same story"
  good:
    - "The finished app has two main files: `App.jsx` for the page shell and `SnakeGame.jsx` for the game logic."
    - "We evaluate the model."
    - "run, call, or do, not execute; finished app, preview, file, or tool, not artifact; code repo, final code, or working version, not reference implementation"
    - "I wanted to X for a long time"
    - "share the same story"
  detect: llm-prompt
  pattern: "\\b(execute|artifact|reference implementation|conduct an? \\w+ of|makes use of)\\b"
  source:
    - BM:skills/newsletter-editor/references/alexey-style.md#use-reader-facing-words
    - TWA:process/style-polished.md#things-to-avoid
  notes: "Newsletter-editor also guards loose wording: \"The app is split into two bits.\""

- id: intensity-inflation
  name: Upgrading the source's intensity
  kind: word
  description: Editing that raises confidence or strength beyond the source.
  bad:
    - "works -> performs exceptionally well; simple -> effortless; useful -> essential; might -> will"
  good:
    - "Match the intensity of the source."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/alexey-style.md#preserve-the-source
    - BM:skills/social-content-studio/references/post-slop-checklist.md#write-like-him ("Do not upgrade one case into a universal claim.")
    - TWA:articles/_meta/substack-writing-style.md ("The posts never claim certainty about the future")

- id: car-travel-verbs
  name: Car "drive" for travel
  kind: word
  description: Transcripts come out as "we drove to X", always wrong because Alexey does not own a car.
  bad:
    - "we drove to X"
  good:
    - '"we went to X", "we travelled to X"'
  detect: regex
  pattern: "\\b(drive|drove|driving) to\\b"
  source:
    - TWA:process/style-curation.md#travel-vocabulary
  notes: Fact-accuracy rule, not an AI tell; compound adjectives like data-driven are fine.

- id: gendered-generic-nouns
  name: Gendered generic nouns
  kind: word
  description: '"guy", "man", "he" for a generic person.'
  bad:
    - "marketing guy"
  good:
    - "marketing person"
  detect: regex
  pattern: "\\b\\w+ guy\\b"
  source:
    - TWA:process/style-curation.md#inclusive-language

- id: neutral-generic-nouns
  name: Neutral stand-ins for personal nouns
  kind: word
  description: A draft uses a neutral generic word where Alexey would name the real relation.
  bad:
    - "child"
  good:
    - "son"
  detect: manual
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/critique-style.md#specific-names-instead-of-generic-terms
  notes: "\"'Child' is what a draft uses when it's trying to be neutral.\" (2026-10-30)"
```

## Sentence patterns

```yaml
- id: negative-parallelism
  name: Negative parallelism ("not X, it's Y")
  kind: sentence-pattern
  description: Defining a thing by what it is not, then what it is. "The single most recognizable LLM cadence of this era." Includes "not just X, but also Y", "more than just X", "beyond mere X", "The question isn't X. It's Y." and the myth-vs-reality pivot.
  bad:
    - "It's not about X. It's about Y."
    - "RAG isn't just about retrieval, it's about context."
    - "A Bildungsgutschein pays for a seat. It doesn't get you one."
    - "The hard part is not X. It is Y."
    - "It is not about X. It is about Y."
    - "Not only X, but also Y."
    - "Everyone calls it X. The reality is Y."
    - "not a star farm"
    - "Not for simple pages, but for complex projects."
  good:
    - "RAG is about feeding the model the right context at the right time. Retrieval is the mechanism, context is the goal."
    - "The voucher and the seat are separate decisions."
    - "A retry can create a duplicate ticket when the first request already succeeded."
    - "It's for complex projects where you can't just start a session and go."
    - "I trust them as much as before, and I approve every destructive step."
  detect: regex
  pattern: "\\b(?:it['’]s|this is|that['’]s|they['’]re|this isn['’]t|it isn['’]t) not (?:just |about |only )?[^.!?\\n]{3,60}[.;,]\\s*(?:it['’]s|this is|that['’]s|they['’]re|but)\\b"
  source:
    - BM:tools/slop-detect/slop_detect.py#HARD_TELLS (regex above, hard tell)
    - BM:skills/human-copy/references/detector.md#gate
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 7)
    - BM:skills/social-content-studio/references/alexey-style.md#x--twitter-threads
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/references/process.md#5-pre-publish-checklist
    - BM:skills/newsletter-editor/references/alexey-style.md#language-to-avoid
    - TWA:articles/interviews/prompts/slop-tells.md#structural-tells
    - TWA:skills/shoot-the-article/references/voice.md#negationcontrast-setups
    - TWA:skills/shoot-the-article/references/social.md
    - TWA:process/style-curation.md ("No \"not just X, but also Y\"")
    - TWA:process/style-polished.md#things-to-avoid
  notes: >-
    Hard tell: fails slop-detect / stylint --slop at any score. Washington Post analysis (secondhand): "not just X, but Y" in ~6% of July ChatGPT messages (literature-notes).
    CONFLICT: post checklist rule 7 - "\"Not because X, but because Y\" is allowed by the script, and the polish guide still calls \"Not X, but Y\" a rhythm trick. Alexey approved it in the story post (t67u), so keep it there."
    Wikipedia (via literature notes): "often correcting a misconception nobody raised".

- id: rule-of-three
  name: Rule of three / tricolon by reflex
  kind: sentence-pattern
  description: Three-item lists and triplets deployed everywhere to sound comprehensive.
  bad:
    - "Faster, cheaper, and more scalable"
    - "Build, test and ship"
    - "Save time. Work smarter. Scale faster."
    - "Try it for the one-command start. Stay for the architecture docs. Steal the patterns either way."
  good:
    - "Keep a list only when there really are that many items; vary list length."
    - "The one-command start makes it easy to try. Even if you don't adopt it, the architecture docs explain the design decisions well."
  detect: llm-prompt
  pattern: "\\b\\w+, \\w+,? and \\w+\\b"
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#structural-tells ("Rule-of-three deployed every third sentence")
    - TWA:process/style-curation.md ("No ... rule-of-three patterns to sound comprehensive")
    - BM:skills/marketing/references/deslop.md
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 14, "no three or more items joined by \"and\"")
    - TWA:skills/shoot-the-article/references/voice.md#epigram-tails-and-slogan-closes
  notes: BM deslop final pass - "Count fragments and three-item lists; rewrite most of them."

- id: staccato-fragments
  name: Staccato or dramatic fragments
  kind: sentence-pattern
  description: Verbless fragments or runs of very short sentences used for drama or swagger.
  bad:
    - "One instructor. Fifteen seats. Which track runs first?"
    - "About 495,000 lines of TypeScript, across roughly 250 packages, MIT-licensed."
    - "It never vetoes."
    - "An AI community platform, built by AI agents."
    - "Same approach as the other projects, one difference"
    - "Can't install plugins"
    - "I now rent a dedicated Linux server running 24/7. The agents run there persistently. I install everything on it: Claude Code, Codex, and OpenCode. They all live there."
  good:
    - "One plain sentence that says what it is and for whom."
    - "The repo contains about 495,000 lines of TypeScript across roughly 250 packages, under an MIT license."
    - "I can't install plugins"
    - "I now rent a dedicated Linux server available 24/7, and Claude Code, Codex, and OpenCode are running there."
  detect: stylint:choppy-rhythm
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md#copy-tells-and-fixes
    - TWA:skills/shoot-the-article/references/voice.md#spec-sheet-drama-fragments
    - TWA:skills/shoot-the-article/references/voice.md#sentence-rhythm ("two or more consecutive sentences under 10 words trip stylint's choppy-rhythm check")
    - TWA:process/style-polished.md#things-to-avoid
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 14, "no run of 3 very short sentences (under 9 words)")
    - BM:skills/newsletter-editor/references/critique-style.md#fusing-short-sentences-into-one-compound
    - BM:skills/newsletter-editor/references/alexey-style.md#sentence-and-paragraph-style
  notes: >-
    Alexey (critique-style, 2026-10-30): "Short staccato sentences feel like a manual or a slide deck."
    CONFLICT: TWA slop-tells.md (third-party, 2026-10-09) lists "No fragments. People write fragments. Constantly" as a rhythm tell of AI text.
    TWA archive allows fragments "sparingly, as verdicts": "No interface. No web app." Post checklist: "A short sentence is fine for a reaction when it is followed by a longer one that gives the cause."
    Measured: "Shorter sentences and casual fragments raised the score (E25, E26)."

- id: telegraphic-lines
  name: Telegraphic noun phrases and colon-joined headline fragments
  kind: sentence-pattern
  description: 'Lines without subject and verb, "Title, date: link" lines standing in for sentences.'
  bad:
    - "Four live DataTalks.Club podcast recordings are coming up, all about putting AI to work on real data."
    - "Madhu Gurramkonda, Tue, Nov 24, 17:00 CET: https://datatalks.club/events/123/example"
  good:
    - "We have four live podcast recordings coming up in the next few weeks."
    - "*From Ad-Hoc SQL to AI Agents* with Madhu Gurramkonda on Tuesday, Nov 24, at 17:00 CET. Register here: https://datatalks.club/events/123/example"
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/alexey-standing-corrections/references/wording-email-telegram.md#wording
    - BM:skills/social-content-studio/references/alexey-style.md#complete-sentences
    - BM:skills/email-rules/references/drafting-and-style.md#style
    - 'BM:skills/telegram-replies/SKILL.md (also no «label: value» dumps or arrow chains)'
    - BM:skills/human-copy/SKILL.md ("Required phrases must sit inside grammatical sentences, never as a pasted fragment.")
  notes: >-
    t2475u-t2476u. Scope: posts, emails, Telegram, Slack, announcements.
    CONFLICT: BM social alexey-style.md allows compact labelled stat bullets in data posts ("~1% of titles say junior/entry-level") and short-label checklists ("1. Users / 2. Workflow / 3. MVP"), and short labelled lines on Threads ("Skip for now:").

- id: sentence-starts-bare-verb
  name: Sentence starting with a bare past-tense verb or -ing phrase
  kind: sentence-pattern
  description: Dropped subjects and abstract subjects.
  bad:
    - "The growth followed."
    - "approval stays with me"
  good:
    - "Subscribers grew 9% that week."
    - "I approve each step"
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 13)

- id: punchline-appositive
  name: Colon reveal / punchline appositive
  kind: sentence-pattern
  description: Setup-twist rhythm stamped from a mold, a colon or dash before a reveal.
  bad:
    - "They're both right - and that's exactly the problem."
    - "different in one way that matters: it is small"
    - "The result?"
  good:
    - "This course has 15 people."
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#structural-tells
    - TWA:articles/interviews/prompts/writers-council.md#example-scoring
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/references/process.md#5-pre-publish-checklist
  notes: "writers-council: Alex Lieberman flagged \"They're both right, and that's exactly the problem\" as \"AI cringey\" in the source episode."

- id: mirrored-aphorism-pair
  name: Mirrored aphorism pairs and mirrored sentence pairs
  kind: sentence-pattern
  description: Two parallel short sentences on the same template used as a mic-drop; also any repeated sentence shape across adjacent blocks.
  bad:
    - "The star count is noise. The postmortems are signal."
    - "The short version: the star count tells you nothing. The code tells you a lot."
    - "Advisory guards beat silent vetoes."
    - "On the English page they write ... On the German page they write ..."
    - "No X, no Y"
  good:
    - "I don't trust the star count. The postmortems convinced me: they cite evidence by sequence number from the event log and list the guardrails that were added."
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#mirrored-aphorism-pairs
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 10)
    - BM:skills/human-copy/SKILL.md ("do not write mirrored sentence pairs (E47, E48)")
    - BM:skills/human-copy/references/findings.md#large-effects
  notes: >-
    Rejected verbatim by Alexey on the deepseek-harness draft: "this is noise too"; the second one he called "bad".
    Measured: mirrored "On the English page... On the German page..." 0.939, symmetry broken 0.519 (E47); WBS block 0.989 to 0.171 without the pattern (E48).
    CONFLICT: TWA social.md (2026-08-20) gives "Most LLM eval suites test the model. The right ones test the pipeline." as a GOOD statement hook, which is this pattern. Alexey's own newsletter edit (critique-style) kept an always/never symmetry: "The always/never symmetry in the second example reads more like a rule than a description."

- id: hedge-stacking
  name: Hedge stacking
  kind: sentence-pattern
  description: Several hedges on one claim; one is caution, three is no position.
  bad:
    - "could potentially help to somewhat improve"
  good:
    - "Hedge estimates honestly (\"around 40, maybe even 50, people\")"
  detect: llm-prompt
  pattern: "\\b(could|might|may) (potentially|possibly)\\b"
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#structural-tells
    - TWA:skills/shoot-the-article/references/voice.md#concreteness-everywhere
  notes: >-
    Direction differs by source: BM email-rules "No hypothetical hedging"; BM post checklist keeps "his qualifiers: probably, I think, at first, sometimes"; TWA style-polished prefers "\"may need\"" over "need" as "less presumptuous"; BM social cost posts (t150u) "Do not hedge the figures with \"about\"" while TWA praises "about 20 to 30 minutes".
    Measured: hedge words barely separate human and LLM text (|r| < 0.13).

- id: throat-clearing
  name: Throat-clearing announcements and topic-introducer sentences
  kind: sentence-pattern
  description: A sentence whose only job is to promise or label the next sentence.
  bad:
    - "The skeptics have a case, and it's worth stating plainly."
    - '"it''s worth noting", "worth mentioning", "let''s be clear", "to put it plainly", "the honest one-line summary is", "the docs state the invariant in plain terms"'
    - '"Here''s the thing", "So I did what any engineer would do:", "That''s the lesson."'
    - "The flow is simple. I open the app, tap Connect…"
    - "The result is ssh-auto-forward-android, written in Kotlin."
    - "A recent example: I needed to select banners…"
    - '"The idea:", "The idea was", "The result:", "One benefit of X is Y", "I want to be clear:", "X is a reminder that Y"'
    - '"let me tell you," "let me explain"'
  good:
    - "The stars may be inflated. Similar repos got 100k stars within days of launch."
    - "I open the app, tap Connect…"
    - "It created ssh-auto-forward-android in Kotlin."
    - "Recently I needed to select banners…"
  detect: stylint:worth-gerund
  pattern: "\\b(worth (stating|noting|mentioning)|let's be clear|to put it plainly|here's the thing|let me (tell you|explain)|I want to be clear)\\b"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#throat-clearing-announcements
    - TWA:process/style-polished.md#things-to-avoid
    - TWA:process/style-curation.md#sentence-structure
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 9, `stylint --prompt empty-rhetoric`)
    - BM:skills/newsletter-editor/references/critique-style.md#removing-topic-introducer-openers----this
    - BM:skills/social-content-studio/references/alexey-style.md#avoid-throat-clearing
  notes: >-
    Alexey on "worth stating plainly": "I'd never use anything like that." (deepseek-harness draft). critique-style marks this section "<--- THIS".
    voice.md: "This is broader than stylint's `worth <gerund>` check."

- id: stock-ai-opening
  name: Stock AI openings
  kind: paragraph-pattern
  description: Zero-information first lines, greetings, generic definitions, invented hypothetical scenes.
  bad:
    - "In today's rapidly evolving landscape..."
    - '"In an era where...", "As AI engineers, we...", "It''s no secret that...", "Let''s face it...", "Picture this...", "In the rapidly evolving field of..."'
    - "Your teammate demos a RAG pipeline that..."
    - '"I''ve been thinking about...", "In today''s world...", "Many people ask me...", "As you may know..."'
  good:
    - "I haven't properly updated my personal website since 2012."
    - "People keep asking me how to get started with coding agents."
    - "Over the last few days, Andrej Karpathy's autoresearch project has been widely shared and discussed."
  detect: regex
  pattern: "(?i)^(in today's|in an era where|as ai engineers|it's no secret|let's face it|picture this|in the rapidly evolving|i've been thinking about|as you may know|many people ask me)"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#stock-ai-openings
    - TWA:articles/interviews/prompts/slop-tells.md ("Zero information in the first 15 words")
    - 'TWA:articles/interviews/prompts/writers-council.md (Shaan Puri: "the piece starts by clearing its throat")'
    - TWA:articles/interviews/prompts/openclaw-content-team.md ("never a generic definition")
    - BM:skills/social-content-studio/references/alexey-style.md#avoid-throat-clearing
  notes: >-
    CONFLICT: BM social alexey-style.md bans opening with "Many people ask me...", while TWA voice.md lists the archive opener "People keep asking me how to get started with coding agents." as a good real opener.
    Measured: the lowest-scoring of 65 model variants (0.357) opened "If you're an experienced developer in Germany ... this page is for you", read as "fine but generic".

- id: summarizing-close
  name: Summarizing close and redundant recap sentences
  kind: paragraph-pattern
  description: Restating a point the reader just read, to sound like a conclusion.
  bad:
    - "Ultimately, the key takeaway is..."
    - "The short version: the star count tells you nothing. The code tells you a lot."
    - "That's the lesson."
  good:
    - "When you're tempted to recap, either say something new (the consequence, the next step) or end the section."
  detect: llm-prompt
  pattern: "\\b(ultimately|in conclusion|the key takeaway)\\b"
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#structural-tells
    - TWA:skills/shoot-the-article/references/voice.md#redundant-recap-sentences
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 9, "Cut a closing sentence that repeats the post.")
    - TWA:process/style-polished.md ("Redundant sentences that repeat what the previous sentence just said")
    - BM:skills/newsletter-editor/references/alexey-style.md ("Avoid repeating the same claim in different words.")
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md ("formulaic \"Despite these challenges\" and \"Future Outlook\" endings")
  notes: >-
    Alexey's reaction to the recap line: "there's no reason for this line to exist".
    CONFLICT: TWA voice.md "The close" asks to "restate the arc compactly, extract the principle, look forward".

- id: rhetorical-questions
  name: Rhetorical questions and hook questions
  kind: sentence-pattern
  description: Questions asked to the reader as hooks or pivots.
  bad:
    - "Why are we still shipping LLM apps without evaluation?"
    - '"Which track runs first?", "The result?"'
    - "Why does your RAG pipeline fail in production?"
    - "Ever wonder why LLM apps are hard to evaluate?"
    - '"And why not just...?", "But what about...?"'
    - "What could go wrong?"
  good:
    - "We're still shipping LLM apps without evaluation, and it shows."
    - "Plenty could go wrong."
  detect: stylint:prose-question
  pattern: "\\?"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#rhetorical-questions
    - TWA:skills/shoot-the-article/references/social.md
    - TWA:process/style-polished.md#things-to-avoid
    - BM:skills/marketing/references/deslop.md
    - BM:skills/newsletter-editor/references/alexey-style.md ("Avoid rhetorical questions used only as hooks.")
    - BM:skills/social-content-studio/references/post-slop-checklist.md
    - BM:skills/social-content-studio/references/alexey-style.md#threads
    - BM:skills/newsletter-editor/references/critique-style.md#replacing-a-declarative-anecdote-with-a-rhetorical-question
  notes: >-
    CONFLICT. TWA (articles and social) bans all questions in prose (stylint `prose-question`).
    BM posts ignore `prose-question` and `question-opener`: "a real closing question to the reader is wanted on Threads and LinkedIn ... but never open a paragraph with a rhetorical question"; Threads may open with a question ("Want to become an AI engineer fast?") and should end with one ("How are you evaluating your RAG app?").
    BM deslop: "Ask only a real question you want answered (a survey, a vote)."
    Alexey's own newsletter edit (2026-10-30) replaced a declarative anecdote WITH a rhetorical question: "Maybe you remember the incident I described in [link]?"
    TWA archive pivots on "What could go wrong? / Plenty".
    Measured: questions per 100 sentences 5.6 human vs 0.4 LLM (r=-0.46); removing questions from human chunks raised them slightly.

- id: label-colon-opener
  name: Label-colon paragraph openers and section-label lead-ins
  kind: sentence-pattern
  description: Paragraphs opened by an analysis label and a colon instead of a sentence.
  bad:
    - '"The problem: ...", "The short version: ...", "Model freedom: ...", "Who owns the loop: ...", "What the harness is for: ..."'
    - '"What worked:", "What did not work:", "Next:", "Where we are:", "Here is where it stands."'
    - '"What we used it for:", "Why replace it:", "What replaced it:"'
    - "One benefit of a private community: you can share things you would not discuss publicly"
    - "His summary:"
  good:
    - "Claude Code and Codex give you the vendor's loop with extension points. In dsh the loop is a plugin you can replace."
    - "A private community also means you can talk about things you wouldn't bring up publicly"
  detect: stylint:label-colon
  pattern: "(?m)^(The \\w+( \\w+)?|What \\w+( \\w+)?|Next|Where we are|Why \\w+ it):"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#label-colon-scaffolding
    - TWA:skills/shoot-the-article/references/voice.md#lessons-from-alexeys-own-edits
    - TWA:process/style-polished.md#voice-and-tone
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 8)
    - BM:skills/social-content-studio/references/alexey-style.md#banned-phrases
    - BM:skills/alexey-standing-corrections/references/content-courses-newsletter.md (item 10)
  notes: >-
    t73u, t74u (Wed 2 Dec 2026). Alexey deleted these himself in the replacing-saas-tools draft (2026-11-27).
    CONFLICT: BM social alexey-style.md allows "Why:" before the workshop anecdote (2026-10-20 owner edits), section labels such as "What I save with AI each month:" in cost posts (t143u-t156u), "September snapshot:", "Skip for now:" on Threads, and "Today:"/"Tomorrow:" event labels; it says these "are not the banned review labels".

- id: count-list-announcement
  name: Count-list announcements
  kind: sentence-pattern
  description: Announcing a count and then listing in prose.
  bad:
    - "Three things decide most of the choice."
    - "four things in the repo are worth stealing regardless"
    - "Three reasons:"
  good:
    - "A lead-in, bullets of concrete conditions"
  detect: stylint:count-list
  pattern: "(?i)\\b(two|three|four|five) (things|reasons|ways)\\b"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#count-list-announcements-and-persona-matrix-closes
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 8)
  notes: "CONFLICT: BM social alexey-style.md (2026-10-20 owner edits) says \"Announce the structure in the hook\" with \"2 things I use in my context engineering discipline:\", and resource roundups open \"10 AI agent workshops I created (with public code)\"."

- id: manufactured-decisiveness
  name: Manufactured decisiveness
  kind: sentence-pattern
  description: Dressing a plain action as the one dramatic, obviously correct move.
  bad:
    - "I did the only thing that settles an argument like that: I cloned it and read the code."
    - '"there was only one way to settle this", "the only real option was to..."'
  good:
    - "I cloned the repository and read the code."
  detect: regex
  pattern: "\\b(the only (thing|way|real option))\\b"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#manufactured-decisiveness
  notes: Rejected verbatim by Alexey.

- id: epigram-tail
  name: Epigram tails and slogan closes
  kind: sentence-pattern
  description: A paragraph ends on a compressed ironic reversal, a one-word appositive or a marketing triplet; rhythm performs a verdict.
  bad:
    - "That's a mature engineering culture, on a repo that's a week old."
    - "the 'run an agent in a loop until done' pattern, productized"
    - "cordis_* tools ... - self-modification with a seatbelt"
    - "which proves it can host a strong agent and nothing more"
  good:
    - "It works the way I need it to, and that's enough for me"
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#epigram-tails-and-slogan-closes

- id: trailing-word-emphasis
  name: Trailing comma plus single word for emphasis
  kind: sentence-pattern
  description: A sentence that ends with ", live" or ", fast".
  bad:
    - "build something together, live"
    - "ship it, fast"
  good: []
  detect: regex
  pattern: ", \\w+\\.?$"
  source:
    - TWA:process/style-polished.md#things-to-avoid

- id: anaphora-run
  name: Incantatory repetition (anaphora runs, roll-calls)
  kind: sentence-pattern
  description: The same clause template three or more times for rhythm.
  bad:
    - "The model adapter is a plugin. The tool registry is a plugin. The session log, the agent loop itself, the sandbox ... - all plugins, all replaceable"
    - "Fork a session, resume it, render a transcript, replay telemetry - all of it is a projection of the same stream"
  good:
    - '"It revolves around three files:" followed by the list'
  detect: manual
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#incantatory-repetition
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 14, "no run of 3 sentences with the same first word")

- id: bet-framing
  name: Bet framing and transactional metaphors
  kind: phrase
  description: A tool "makes a bet", a design "pays off", a feature "buys you" something, a system "hands you" the loop.
  bad:
    - "The bet dsh makes is that the harness itself is the product."
    - "That's what an open harness buys you: postmortems you don't have to wait for DeepSeek to write."
    - "dsh hands you the loop itself as a plugin."
    - "... and it pays off."
    - '"the wager", "the gamble", "dsh is betting that"'
  good:
    - "The DeepSeek team designed everything as a plugin, so you can replace the loop from configuration."
  detect: regex
  pattern: "\\b(the bet|makes a bet|is betting|wager|gamble|buys you|hands you|pays off)\\b"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#bet-framing-and-transactional-metaphors

- id: vivid-jargon-metaphor
  name: Vivid-verb jargon metaphors and literary metaphor
  kind: phrase
  description: Crime, weapon and network-slang verbs doing color work.
  bad:
    - "bookkeeping tools ... are excluded so they can't launder a loop"
    - "timeout-policy arms per-call deadlines"
    - "llm/stream sits on the wire to the model itself"
  good:
    - "excluded so repeated calls don't reset the counter; sets per-call deadlines; intercepts the model stream"
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#vivid-verb-jargon-metaphors
    - TWA:articles/_meta/substack-writing-style.md#things-that-never-appear
  notes: Allowed metaphors are homely and immediately cashed out - "blast radius", "flying blind", "grading its own homework".

- id: tool-character-judgment
  name: Tool character judgments and balanced antithesis
  kind: phrase
  description: Assigning virtues to software; "most X and least Y" symmetry.
  bad:
    - "the generator is honest in a way I haven't seen elsewhere"
    - "an operating system for agents, and an unusually disciplined one"
    - "the most architecturally serious open harness I've read, and the least proven"
  good:
    - "the generator boots each tool plugin and reads the schemas at runtime, so the catalog can't drift from the code"
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#tool-character-judgments
  notes: "Describing a tool's belief state is fine (\"Terraform believed nothing existed\")."

- id: anthropomorphism
  name: Anthropomorphizing products and agents
  kind: sentence-pattern
  description: A project asks, answers or decides.
  bad:
    - "OpenClaw asks, what is the permanent structure that owns the assistant?"
    - "Hermes answers with..."
    - "The agent decides"
    - "The router decides what to do."
  good:
    - "the agent picks"
    - "The router picks the tool based on the request."
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:process/style-polished.md#technical-writing
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 20)
    - BM:skills/newsletter-editor/references/alexey-style.md#decides
    - BM:skills/social-content-studio/references/alexey-style.md ("Anthropomorphic descriptions of AI systems")

- id: inanimate-actor
  name: Inanimate things as actors / noun phrases hiding the real actor
  kind: sentence-pattern
  description: Things take actions so the person who decided disappears.
  bad:
    - "The primary slot sits at the top."
    - "The newsletter goes out on Monday."
    - "the course takes you through the project"
    - "The work splits into two processes."
    - "The database starts as SQLite and becomes Postgres in containers."
    - "The app lets you submit a score and view the leaderboard."
    - "Two apps at the root would collide."
  good:
    - "We place the primary slot at the top."
    - "We send the newsletter on Monday."
    - "students build the project"
    - "We run two processes."
    - "You can submit a score and view the leaderboard."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/alexey-standing-corrections/references/wording-email-telegram.md#wording
    - BM:skills/email-rules/references/drafting-and-style.md#style
    - BM:skills/newsletter-editor/references/alexey-style.md#do-not-let-noun-phrases-hide-the-real-actor
    - BM:context/communications/email/VOICE.md
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 13)
  notes: >-
    t3060u (all communications); course example 5 Dec 2026. Newsletter-editor keeps sentences where the component genuinely acts: "Docker Compose starts Postgres."
    Watch-list verbs: allows, becomes, defines, decides, drives, enables, keeps, lets, moves, needs, owns, requires, starts, stays.

- id: flat-definition
  name: Flat definitions
  kind: sentence-pattern
  description: "\"X is a Y\" statements that read dull instead of leading with the action."
  bad:
    - "The first cohort is a full-time program"
  good:
    - "I'm running the first cohort as a full-time program."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 15)

- id: what-youll-construction
  name: "\"X is what you'll ...\" constructions"
  kind: sentence-pattern
  description: Awkward cleft sentences.
  bad:
    - "Scripts are what you'll write for most of the course"
  good:
    - "You'll write a lot of scripts in this course"
  detect: regex
  pattern: "\\b(is|are) what you'll\\b"
  source:
    - TWA:process/style-polished.md#things-to-avoid

- id: emphatic-do
  name: Emphatic "do" before verbs
  kind: word
  description: "\"do\" for emphasis."
  bad:
    - "Or you do start"
  good:
    - "Or you start"
  detect: manual
  pattern: ""
  source:
    - TWA:process/style-polished.md#things-to-avoid

- id: dash-parenthetical
  name: Dash-enclosed parenthetical mid-sentence
  kind: sentence-pattern
  description: Two dashes wrapping a clarification inside a long sentence.
  bad:
    - "A project like this - with all the integrations, the course management - would take..."
  good:
    - "Split into shorter sentences or drop the clarification"
  detect: regex
  pattern: " - [^.]{3,80} - "
  source:
    - TWA:process/style-polished.md#things-to-avoid

- id: forced-transition
  name: Forced transition phrases and evaluative lead-ins
  kind: phrase
  description: Phrases that announce a turn or an evaluation instead of making it.
  bad:
    - '"Now for the fun part", "Let me expand on a few of these"'
    - '"The useful part is", "The important part is", "That was the point"'
  good: []
  detect: regex
  pattern: "(?i)\\b(now for the fun part|let me expand|the (useful|important) part is|that was the point)\\b"
  source:
    - TWA:process/style-polished.md#things-to-avoid
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 11)
  notes: "stylint `now-lets-overuse` exists and is ignored for posts."

- id: sentence-length-budget
  name: Over-long, clause-stacked sentences
  kind: sentence-pattern
  description: Sentences over the word or comma budget, or stacking clauses.
  bad: []
  good:
    - "The archive's natural range is 8-20 words, one clause, subject-verb-object."
    - "Split it once at a natural boundary. Don't chop it into fragments."
  detect: stylint:sentence-length
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#the-stylint-gate ("max 25 words, max 3 commas")
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 14, "Under 25 words, at most 3 commas")
    - TWA:process/style-curation.md ("Use short sentences")
    - TWA:process/style-polished.md ("If there are several points, use a list instead of packing them into one long sentence")
  notes: >-
    CONFLICT: Alexey's newsletter edits (critique-style) fuse short sentences into one compound ending on the softer clause: "It doesn't work well for the terminal, and the input is messy, but the agents mostly understand what I mean."
    The archive occasionally runs 26-48 words with 4-5 commas; stylint caps at 25/3.

- id: uniform-sentence-length
  name: Uniform sentence length (low burstiness)
  kind: paragraph-pattern
  description: Machine drafts cluster near the mean sentence length; human writing mixes fragments and long runs.
  bad:
    - "Every sentence a complete thought politely delivered. No interruptions, no asides that trail off"
  good:
    - "Mix sentence lengths"
    - "short mixed with long sentences"
  detect: detector
  pattern: "stdev(sentence word counts) well below ~11"
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#rhythm-tells
    - TWA:skills/shoot-the-article/references/social.md
    - BM:context/research/human-copy-experiments-2026-11.md#3-corpus
    - BM:skills/human-copy/SKILL.md ("Human posts score through uneven sentence length")
  notes: "Measured: sentence length SD 13.8 words (clean human), 11.3 (human web) vs 7.0 (LLM), r=-0.65, the strongest single feature; CV 0.67 vs 0.42, r=-0.60. The pattern threshold is an inference from those means, not a source rule."

- id: symmetric-blocks
  name: Symmetric paragraphs and mirror-symmetric sections
  kind: structure
  description: Every paragraph the same shape and length; parallel blocks built on identical skeletons.
  bad:
    - "Every paragraph 3-4 sentences, same shape"
    - "Two tracks with \"Build, X and Y\" headlines and identical lead skeletons"
    - "A dense run of equally long paragraphs"
  good:
    - "Write each block from its own facts; let lengths differ."
    - "Humans write ragged; length should follow importance"
  detect: detector
  pattern: ""
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#structural-tells
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/references/process.md#5-pre-publish-checklist
    - BM:skills/social-content-studio/references/post-slop-checklist.md#write-like-him
    - BM:skills/human-copy/references/recipe.md ("Do not copy the same sentence shape in the next block.")
    - BM:skills/newsletter-editor/references/critique-style.md#intro-bullets-varied-openers-not-rigid-parallels
  notes: "Measured: paragraph length SD 23.7 human vs 15.0 LLM (r=-0.41). Alexey broke a rigid parallel \"How I…\" bullet pattern in his own edit."

- id: synonym-rotation
  name: Elegant variation (synonym rotation)
  kind: word
  description: Rotating synonyms for the same thing instead of repeating the term.
  bad:
    - "\"the tool,\" \"the platform,\" \"the solution\" for the same thing"
  good:
    - "the agent, the index, the judge"
  detect: detector
  pattern: ""
  source:
    - TWA:process/style-curation.md#voice
    - TWA:skills/shoot-the-article/references/voice.md#sentence-rhythm
    - TWA:articles/_meta/substack-writing-style.md
    - BM:skills/social-content-studio/references/post-slop-checklist.md#write-like-him
    - BM:context/research/human-copy-experiments-2026-11.md
  notes: "Measured: type/token ratio 0.34 human vs 0.48 LLM, r=+0.68 (it also tracks length, \"treat it with care\")."

- id: no-contractions
  name: Missing contractions / stiff tone
  kind: register
  description: Expanded forms where people use contractions.
  bad:
    - '"cannot", "they are", "is not", "do not", "I have", "we are"'
  good:
    - "it's, don't, I'll, wasn't, I'm, can't, they're"
  detect: stylint:contractions
  pattern: "\\b(cannot|do not|is not|are not|they are|I have|we are|it is)\\b"
  source:
    - TWA:skills/shoot-the-article/references/voice.md#the-stylint-gate
    - TWA:process/style-polished.md#voice-and-tone
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 12)
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/SKILL.md
    - BM:skills/newsletter-editor/references/alexey-style.md#point-of-view
  notes: >-
    Expanded form only at a sentence end or for deliberate emphasis.
    CONFLICT: BM standing correction t3377u gives the good example "I would love to invite you personally to present your capstone project at our Demo Day." with an expanded "I would".
    Measured: contractions barely separate human and LLM (|r| < 0.13); expanding contractions in human chunks raised them only slightly.

- id: passive-voice
  name: Passive voice
  kind: sentence-pattern
  description: Passive constructions instead of a named actor.
  bad:
    - "The command should be run"
    - "The database configuration is placed in Docker Compose."
  good:
    - "Run the command"
    - "We put the database configuration in Docker Compose."
  detect: stylint:passive-voice
  pattern: ""
  source:
    - TWA:process/style-curation.md#sentence-structure
    - BM:skills/newsletter-editor/references/alexey-style.md#point-of-view
  notes: stylint `passive-voice` needs `--nlp` and is ignored for posts.

- id: vague-demonstratives
  name: Vague "this/that/it" subjects
  kind: word
  description: Demonstratives hiding the specific actions or subject.
  bad:
    - "That's changed in the last few months."
  good:
    - "My approach changed in the last few months."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/critique-style.md#specific-noun-subjects-over-thats--it
    - BM:skills/newsletter-editor/references/alexey-style.md#editing-checklist

- id: implicit-logic
  name: Unconnected adjacent sentences
  kind: paragraph-pattern
  description: Problem, action and result left as separate facts with no stated relation.
  bad:
    - "I added WebSockets. Both participants can edit the diagram."
    - "We use `AsyncOpenAI`."
  good:
    - "Both participants need to see the same diagram state. I connect their browser sessions through one WebSocket room, so an update from either participant appears in both sessions."
    - "We use `AsyncOpenAI` because the model response arrives as a live stream rather than one finished string."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/alexey-style.md#make-the-logic-explicit
    - BM:skills/social-content-studio/references/post-slop-checklist.md#write-like-him ("Join with because, so, but, then.")
  notes: "Measured: plain connectives per 100 words 0.18 human vs 0.04 LLM (r=-0.48)."
```

## Content and register

```yaml
- id: no-position
  name: No position
  kind: content
  description: The piece surveys views and commits to none.
  bad: []
  good:
    - "Lead with an opinion or a claim. Openings like \"Zero evals is fine at the start\" ... fit Threads."
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#the-judgment-layer
    - BM:skills/social-content-studio/references/alexey-style.md#writing-for-reach-on-threads
  notes: "slop-tells root cause: \"a model emits the mean of its training data ... The fix is never word-swapping - it's taking a position, getting specific, and varying rhythm.\""

- id: specificity-vacuum
  name: Specificity vacuum and copy that fits any product
  kind: content
  description: No names, numbers, dates or quotes; sentences that could appear on any other page.
  bad:
    - "You finish with something real."
    - "modern AI tools"
  good:
    - "Every claim gets a number, price, duration, file path, or repo link: \"1,943,200 rows\", \"about 20 to 30 minutes\", \"$5-10 per month\"."
    - "\"Claude Code and Cursor\" beats \"modern AI tools\"."
    - "One sentence only Alexey could write (his course, his numbers, his decision)"
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#the-judgment-layer
    - TWA:skills/shoot-the-article/references/voice.md#concreteness-everywhere
    - BM:skills/marketing/references/deslop.md (Headings that fit any product; final pass step 3)
    - BM:skills/landing-pages/references/process.md ("could this appear on any other page?")
    - BM:skills/social-content-studio/references/post-slop-checklist.md#write-like-him
  notes: "Measured: concrete numbers per 100 words 1.83 human vs 0.56 LLM (r=-0.38). A specific date lowers the score: 0.866 to 0.620 (E28)."

- id: faux-specific-numbers
  name: Faux-specific, undated or unsourced numbers
  kind: content
  description: Numbers that look precise but cannot be checked.
  bad:
    - "It takes ten seconds"
    - '"85,000+ stars" with no date'
    - "one in ten job postings"
  good:
    - "Use only checkable numbers, with source and month."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/SKILL.md
    - BM:skills/human-copy/SKILL.md ("no unsourced stats")
  notes: Newsletter-editor - "Add the month and year to prices because they can change."

- id: borrowed-authority
  name: Borrowed authority / vague attribution
  kind: content
  description: Witnesses that don't exist.
  bad:
    - '"Experts agree", "studies show"'
    - '"experts argue", "industry reports suggest"'
  good:
    - "On the source page they write that ..."
  detect: regex
  pattern: "(?i)\\b(experts (agree|argue|say)|studies show|industry reports suggest|research shows)\\b"
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#the-judgment-layer
    - TWA:process/style-curation.md#sentence-structure
    - BM:context/research/human-copy-experiments-2026-11/literature-notes.md
    - BM:skills/human-copy/SKILL.md

- id: diluted-point
  name: One point diluted into five / survey sections
  kind: content
  description: A strong claim padded with adjacent but weaker claims, or a second example added to a section.
  bad:
    - "the draft added a second tactic to the visual-work section: agents posting screenshots directly to GitHub issues"
  good:
    - "Each section should have one clear example."
    - "One idea per post."
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#the-judgment-layer
    - BM:skills/newsletter-editor/references/critique-style.md#alternative-tactics--you-could-also-additions
    - BM:skills/newsletter-editor/references/before-after-examples.md
    - BM:skills/social-content-studio/references/post-slop-checklist.md#write-like-him
    - BM:skills/social-content-studio/references/alexey-style.md#x--twitter-threads

- id: rhetoric-without-stakes
  name: Rhetoric without stakes
  kind: content
  description: Devices (questions, twists, callbacks) deployed decoratively, with nothing riding on them.
  bad: []
  good: []
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:articles/interviews/prompts/slop-tells.md#the-judgment-layer

- id: overclaiming
  name: Overclaiming and superiority claims
  kind: content
  description: Claims stronger than the evidence; promises of jobs; one case upgraded into a universal claim.
  bad:
    - "The survey decides the curriculum."
    - '"layoff-proof" as a guarantee'
  good:
    - "I use the answers to shape the syllabus."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/marketing/references/deslop.md
    - BM:skills/landing-pages/references/process.md (rule 5)
    - BM:skills/human-copy/SKILL.md ("no job promises, no superiority claims")
    - TWA:articles/_meta/substack-writing-style.md ("No result without its limitation attached.")
  notes: "Related: TWA style-polished - \"Don't over-explain or over-sell. State what it is and move on\"; \"These are ideas, not promises\"."

- id: third-person-author
  name: Third person about the author on his own page
  kind: register
  description: The author refers to himself by name.
  bad:
    - "taught by Alexey Grigorev"
    - "Alexey used Claude Code to create the first version."
  good:
    - "I teach every session live."
    - "I used Claude Code to create the first version."
  detect: regex
  pattern: "\\bAlexey (Grigorev )?(used|teaches|built|wrote)\\b|taught by Alexey"
  source:
    - BM:skills/marketing/references/deslop.md
    - BM:skills/newsletter-editor/references/alexey-style.md#point-of-view
    - BM:skills/landing-pages/SKILL.md
  notes: "Measured: first-person words per 100: 2.21 human vs 0.10 LLM (r=-0.55), but first person as a single fix is mixed (E24 vs E30)."

- id: corporate-we
  name: "\"We\" for one person's tools and decisions"
  kind: register
  description: Plural voice for things Alexey did himself.
  bad:
    - "for our financial reports"
    - "What we used it for"
  good:
    - "for my bookkeeping reports"
    - "I used it for"
  detect: manual
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#lessons-from-alexeys-own-edits
    - TWA:process/style-polished.md ("Use \"we\" when talking about shared efforts, \"I\" when talking about personal decisions")
  notes: "Alexey's own edits, 2026-11-27. BM social alexey-style: \"'We' is fine for workshop work.\""

- id: internal-positioning
  name: Internal positioning and "on purpose" scope statements
  kind: content
  description: Strategy talk the reader doesn't care about; scope stated as a design virtue instead of personal need.
  bad:
    - "the focus is narrow on purpose"
    - "Live polls, quizzes, word clouds and gamification were left out on purpose"
    - "deliberately does not have"
  good:
    - "I didn't need live polls, quizzes, word clouds and gamification, so I didn't clone them. I only needed the Q&A part."
  detect: regex
  pattern: "(?i)\\b(on purpose|deliberately)\\b"
  source:
    - TWA:process/style-polished.md#things-to-avoid
    - TWA:skills/shoot-the-article/references/voice.md#lessons-from-alexeys-own-edits

- id: meta-about-the-text
  name: Meta sentences about the page, post or write-up
  kind: content
  description: Sentences about how the page or post was made, what was left out, or where things are logged.
  bad:
    - "I left prices out on purpose"
    - "I noted what they write about length..."
    - "I wrote down the numbers and my answers in the build log."
    - "This article went through the same flow I use for most writing from the phone."
  good:
    - "Put that in one FAQ answer"
    - "Say what is in the log, or give the link with a label and nothing else."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/human-copy/SKILL.md
    - BM:skills/human-copy/references/findings.md (E51, E52)
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 18)
    - BM:skills/newsletter-editor/references/alexey-style.md#remove-internal-process
    - BM:skills/newsletter-editor/references/critique-style.md#bridging--scaffolding-paragraphs-between-sections
  notes: "Measured: meta sentences added 0.18 to their chunk (E51); moving them only shifted the problem (E52). The post meta sentence \"scored among the top triggers\"."

- id: operator-meta
  name: Operator meta in outgoing mail
  kind: content
  description: Internal process notes leaking into an email or message.
  bad:
    - "(checked orin@ and alexey@)"
    - "waiting on Alexey"
  good:
    - "We have not received the vendor invitation yet"
  detect: regex
  pattern: "(?i)\\b(checked (orin|alexey)@|task id|SOP|draft card|waiting on Alexey)\\b"
  source:
    - BM:skills/email-rules/references/drafting-and-style.md#no-operator-meta-in-the-body-t724u
    - BM:skills/alexey-standing-corrections/references/wording-email-telegram.md (Email §7)
    - BM:skills/telegram-replies/SKILL.md (internal kitchen stays inside)
  notes: t724u-t725u. Agent-specific leak rather than a stylistic tell.

- id: bridging-paragraphs
  name: Bridging and scaffolding paragraphs between sections
  kind: structure
  description: Recap-and-preview paragraphs that warm up the next section.
  bad:
    - "The setup is solid: the server is accessible from anywhere, sessions persist across disconnects, agents launch with two keystrokes, and ports forward themselves. The final hurdle is input – getting the actual instructions into the agent."
  good:
    - "I want each section to open cold, not with a recap of what came before."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/critique-style.md#bridging--scaffolding-paragraphs-between-sections
    - TWA:process/style-polished.md#structure
    - TWA:articles/_meta/substack-writing-style.md#sentences-and-paragraphs
  notes: >-
    CONFLICT. Alexey's newsletter edits (2026-10-30) cut bridges. TWA style-polished.md (2026-04-23) asks for them: "When moving from one section to the next, add a short bridge that reminds the reader where they are and what comes next." TWA substack style: "the last sentence of a section often sets up the next heading".

- id: tell-then-show
  name: Tell-then-show self-explanation
  kind: paragraph-pattern
  description: A sentence describing what the next sentence or screenshot already shows.
  bad:
    - "This custom picker let me like, reject, or comment on each banner variant directly."
    - "Port 8030 in the screenshot above is llama.cpp running on the server. One tap and I'm in the chat UI."
  good:
    - "I keep only the show."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/critique-style.md#self-explanation-that-the-next-sentence-already-shows
    - BM:skills/newsletter-editor/references/critique-style.md#meta-explanations-of-why-something-is-hard
    - BM:skills/newsletter-editor/references/critique-style.md#rationale-sentences-for-setup-choices
  notes: >-
    Also cut: "Providing context, constraints, and specific task requirements is nearly impossible with a thumb-keyboard." and rationale sentences before a list.
    CONFLICT: BM newsletter-editor alexey-style.md (2026-12-02) "Explain the reason behind each important design choice ... Do not stop at what was done."

- id: padding-qualifiers
  name: Padding qualifiers, intensifiers and restated subjects
  kind: phrase
  description: Words that change nothing the reader learns.
  bad:
    - '"on its own", "standalone", "as one of several"'
    - '"Among those 408", "Employers required"'
    - '"You can find the dates and register for each session here", "want to share what I found", "what that work looks like"'
    - '"significant" in "any significant prompt", "comfortably", "far" in "far too slow"'
    - '"with him", "exactly", "go check the zip archive"'
  good:
    - "Too slow"
    - "check the zip archive"
  detect: llm-prompt
  pattern: "(?i)\\b(on its own|standalone|as one of several|comfortably)\\b"
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 21)
    - BM:skills/newsletter-editor/references/critique-style.md#hedges-and-intensifiers-that-dont-add-anything
    - BM:skills/social-content-studio/references/alexey-style.md#patterns-from-published-edits
    - BM:skills/newsletter-editor/references/critique-style.md#backward-references-to-earlier-setup
  notes: "t180u, t181u (Sun 6 Dec 2026). Alexey: «On its own зачем там», «Это слоп убери такой слоп из всех остальных постов везде где фразы не добавляют ценности посту». Backward re-anchoring (\"for all three\") \"makes the prose feel anxious\"."

- id: parenthetical-jargon-definition
  name: Parenthetical definitions of jargon
  kind: phrase
  description: Inline definitions of every term.
  bad:
    - '"(no confirmation prompts for commands or file edits)" after `csp`'
  good: []
  detect: manual
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/critique-style.md#parenthetical-definitions-of-jargon
    - TWA:skills/shoot-the-article/references/voice.md#jargon-defined-in-apposition
    - TWA:process/style-polished.md#technical-writing
  notes: >-
    CONFLICT. Alexey's newsletter edit (2026-10-30) removed it: "Defining every term inline slows everyone down for the benefit of nobody."
    TWA voice.md (2026-11-27) requires it: "Define terms at first use, inline: \"tmux (Terminal Multiplexer), a tool that manages...\"". TWA style-polished also requires defining project-specific terms.

- id: sensory-padding
  name: Sensory specifics that don't pull weight
  kind: content
  description: Vivid detail added everywhere by the draft.
  bad:
    - "My connection drops whenever a tram goes underground, and the signal at my gym is often patchy."
  good:
    - "…dealing with constant disconnects, which happen often when traveling."
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/critique-style.md#sensory-specifics-that-dont-pull-weight
  notes: "\"I sometimes keep one or two for color, but the draft tends to add them everywhere.\" Contrast: Alexey adds back personal asides and side tangents (\"Things I added back\")."

- id: sanded-voice
  name: Sanded-smooth voice (personal asides removed)
  kind: register
  description: The draft removes plugs, tangents, everyday qualifiers and gratitude because they are "off topic".
  bad:
    - "I haven't looked inside it, the same as I never looked inside the Python version."
    - "Then Valeria, my editor, did the final pass."
  good:
    - "And this Sunday, I'm traveling to Vienna again for a concert (drop me a line if you want to meet for coffee!)."
    - '"I used Zapier a lot", "it was still quite convenient", "with no luck", "it didn''t make much sense"'
  detect: manual
  pattern: ""
  source:
    - BM:skills/newsletter-editor/references/critique-style.md#things-i-added-back
    - TWA:skills/shoot-the-article/references/voice.md#lessons-from-alexeys-own-edits
    - BM:skills/newsletter-editor/SKILL.md ("Preserve useful roughness, blunt language, and personal specificity")
    - TWA:articles/_meta/substack-writing-style.md ("direct and slightly plain beats elegant variation")

- id: story-to-hypothetical
  name: Turning a real event into a hypothetical
  kind: content
  description: A story that happened is demoted to an abstract rule with a "for example".
  bad:
    - "if this were to happen"
  good:
    - "write it as a narrative of what happened"
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:process/process.md (CRITICAL rule on specific examples)
    - TWA:articles/interviews/prompts/writers-council.md (Morgan Housel - story-to-insight ratio)

- id: invented-anecdote
  name: Invented anecdotes and time anchors
  kind: content
  description: Made-up personal stories added to sound human or lower the detector score.
  bad:
    - "I run DataTalks.Club Academy, so take my view with a grain of salt. Last Tuesday I sat down ..."
  good:
    - "Do not chase the number with invented roughness, slang, typos or dropped facts"
  detect: manual
  pattern: ""
  source:
    - BM:context/research/human-copy-experiments-2026-11.md#hand-written-v4
    - BM:skills/human-copy/SKILL.md ("stop and report instead of inventing anecdotes")
    - BM:skills/social-content-studio/references/post-slop-checklist.md#threshold-guidance
    - TWA:articles/interviews/prompts/draft-from-transcript.md ("You may not add claims, examples, framings, or vocabulary the user didn't produce.")
  notes: "The fake time anchor scored 0.191 vs 0.56-0.65 without it; forbidden. Anti-gaming rule: no typos, padding, hidden characters, or dropping house rules (t374u)."

- id: persona-matrix-close
  name: Persona-matrix recommendation close
  kind: paragraph-pattern
  description: A reviewer's "use X if you want A, stick with Y if you want B" couplet.
  bad:
    - "Run dsh if you want model freedom... Stick with Claude Code or Codex if you want a vendor's polish"
  good:
    - "A lead-in, bullets of concrete conditions, then \"Beyond that, minsearch is no longer the right tool\""
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#count-list-announcements-and-persona-matrix-closes

- id: journalese
  name: Journalese cadence
  kind: register
  description: Press-release phrasing around news.
  bad:
    - "picked up 100,000 GitHub stars in a matter of days"
    - "the r/LocalLLaMA crowd adopted dsh on day one"
    - "Launch coverage keeps calling dsh 'the open-source rival to Claude Code'"
  good:
    - "Over the last few days, Andrej Karpathy's autoresearch project has been widely shared and discussed."
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#journalese-cadence

- id: coy-self-reference
  name: Coy self-reference
  kind: register
  description: Winking at one's own disclosure.
  bad:
    - "(you've met my disclosure by now)"
    - "so weigh my read accordingly"
  good:
    - "Since Flink is not my primary area of expertise, I relied on Zach's work"
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#coy-self-reference

- id: aphoristic-heading
  name: Aphoristic or generic headings
  kind: structure
  description: Quotable headings, or headings that fit any product.
  bad:
    - "The log is the truth"
    - "Guardrails that hold up in the wild"
    - "You finish with something real."
  good:
    - '"How Room Detection Works", "Ingestion Pipeline", "Incident Timeline", "When Minsearch Is the Right Tool"'
    - "The project"
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#aphoristic-headings
    - BM:skills/marketing/references/deslop.md

- id: clever-titles
  name: Clever, contrast or formula titles
  kind: content
  description: Titles proposed before a draft exists, built as a clever line or "I don't X until Y".
  bad:
    - "I don't X until Y"
  good:
    - "Build the title from a concrete real fact in the text, such as a real product he built or dropped"
  detect: llm-prompt
  pattern: ""
  source:
    - BM:skills/alexey-standing-corrections/references/content-courses-newsletter.md#titles-for-alexeys-articles-and-posts-t523u-t533u
    - BM:skills/social-content-studio/references/alexey-style.md#titles-t523u-t533u
    - BM:skills/newsletter-editor/references/alexey-style.md#titles-t523u-t533u
    - TWA:skills/shoot-the-article/SKILL.md (40-word colon-stacked subtitle rejected)
  notes: "t523u, t533u (Wed 2 Dec 2026). Alexey on a batch of titles proposed before any draft: «слоп на слопе»."

- id: notice-board-announcement
  name: Notice-board announcement
  kind: register
  description: A post that only lists the offer, date and link, with no personal hook.
  bad: []
  good:
    - "Open with an interesting hook or a short intro, so the post reads as an invitation from him"
  detect: manual
  pattern: ""
  source:
    - BM:skills/social-content-studio/references/alexey-style.md#voice
  notes: Valeriia, 11-12 Nov 2026, t2148u.

- id: invented-reader-scene
  name: Invented second-person scene
  kind: paragraph-pattern
  description: Opening on a hypothetical reader instead of the author's real situation.
  bad:
    - "Your teammate demos a RAG pipeline that..."
  good:
    - "Open on a concrete personal situation or a real news event, one to three sentences, with a number or proper noun in the first sentence or two."
  detect: llm-prompt
  pattern: ""
  source:
    - TWA:skills/shoot-the-article/references/voice.md#stock-ai-openings
  notes: >-
    CONFLICT: TWA social.md good hook "Your RAG pipeline works in testing and breaks in production." is second person; BM social alexey-style (X threads) wants a concrete scenario: "An agent investigates a failed payment and the worker restarts."
    Measured: second person "you need" raised a paragraph (E37).

- id: moralizing-you
  name: Second-person accusation and moralizing
  kind: register
  description: Telling the reader they are doing it wrong.
  bad:
    - "you're doing it wrong"
  good:
    - '"A wall of text.", "A stale README."'
  detect: manual
  pattern: ""
  source:
    - TWA:articles/_meta/substack-writing-style.md#things-that-never-appear

- id: email-greeting-signoff-fluff
  name: Email greeting and signoff fluff
  kind: phrase
  description: Formal openers, flattery mirroring the pitch, stacked signoffs.
  bad:
    - '"Hope this email finds you well", "I hope you''re doing great"'
    - '"Kind regards", "Warm regards", "Looking forward to our partnership"'
    - "Long mirror of their inbound (\"Taking learners from notebooks…\")"
  good:
    - '"Hi {{name}},", "Hey {{name}},", "Sure", "Happy to help!"'
    - "Best,\\nAlexey"
  detect: regex
  pattern: "(?i)(hope this (email )?finds you|kind regards|warm regards|looking forward to our partnership)"
  source:
    - BM:context/communications/email/VOICE.md#greeting
    - BM:context/communications/email/voice-rules.json
    - BM:context/personal/email-personal/VOICE.md
  notes: "Corpus: median outbound email ~22 words, default 2-6 short sentences. Articles: TWA voice.md - no signoff line; \"The corpus never signs 'Sincerely, Alexey'\"."

- id: unrequested-content-in-reply
  name: Reply content nobody asked for
  kind: content
  description: Repeating prices, packages or links the person did not ask about; thanks-only replies; offering redo/resend.
  bad:
    - "thanks for submitting the copy, Valeriia will review it"
  good:
    - "A dates question gets dates only."
  detect: manual
  pattern: ""
  source:
    - BM:skills/email-rules/references/drafting-and-style.md
    - BM:skills/alexey-standing-corrections/references/wording-email-telegram.md (Email §13)
  notes: t3115u, t3116u, t817u-t819u, t1710u ("don't reply with just thanks it's pointless").

- id: placeholder-tokens
  name: Template placeholders left in text
  kind: content
  description: "[TITLE]-style placeholders, template leftovers, dead links."
  bad:
    - "[TITLE]"
  good:
    - "Use the real title and link"
  detect: regex
  pattern: "\\[[A-Z_]{3,}\\]"
  source:
    - BM:skills/social-content-studio/references/post-slop-checklist.md#run-it
    - BM:skills/marketing/references/deslop.md#what-to-do-instead
  notes: "Placeholders \"raise the score\". Unknown facts in page drafts become `[PLACEHOLDER: Alexey: ...]` that never ship."
```

## Other repos (stylint, .agents, field guides, DataTalksClub)

Found with `gh search code --owner alexeygrigorev` / `--owner DataTalksClub` on 2026-12-11. Most rules trace back to `alexeygrigorev/stylint` (`stylint/patterns.py` last commit 2026-12-09, `stylint/style_guide/` 2026-11-18, `style-experiment/references/voice.md` 2026-09-03, an earlier copy of the TWA voice.md). Tells already catalogued above (em dash, negative parallelism, throat-clearing, mirrored pairs, label-colon, count-list, etc.) are not repeated; stylint is their mechanical implementation. Prefixes: `STY:` = alexeygrigorev/stylint, `AGT:` = alexeygrigorev/.agents. No style rules were found in alexeygrigorev.github.io, DataTalksClub/newsletter-archive, DataTalksClub/academy or DataTalksClub/content.

```yaml
- id: stylint-banned-words-full
  name: stylint BANNED_WORDS (full list)
  kind: word
  description: The 87-word whole-word, case-insensitive ban list in stylint, each with a fix hint. Superset of the BM post list and the TWA voice.md list.
  bad:
    - "awkward, deliberately, twist, angle, delve, crucial, pivotal, vibrant, intricate, garner, bolster, foster, showcase, enhance, emphasize, leverage, multifaceted, realm, captivating, elevate"
    - "suddenly, basically, very, really, underneath, surprisingly, remarkably, faithful, prose, itself, honest, honestly"
    - "evidence, non-negotiable, inspect, babysit, love, shape, contract, rhythm, latched, halves, trick, wire, wired, wiring, pattern, signal, trapped, wrinkle, terse, loose, harden, hardens, foreground, gap, bite, survive, mirror, cadence, synthesize, overkill, box, surviving, trap"
    - "tapestry, landscape, robust, seamless, unlock, empower, navigate, game-changer, bustling, paradigm, unleash, supercharge"
  good:
    - "delve: use 'look at' / 'dig into' / 'explore'"
    - "leverage: use 'use'"
    - "crucial: drop or use 'important' / 'essential'"
    - "evidence: never use it; name the concrete thing ('a link to your repo', 'the screenshot', 'the test output')"
    - "box: for a server say 'server' or 'machine'"
  detect: stylint:banned-word
  pattern: ""
  source:
    - STY:stylint/patterns.py#BANNED_WORDS
    - STY:stylint/patterns.py#WORD_EXCEPTION_RES
  notes: >-
    The last 12 were ported from voi-slop-detect on 2026-11-18. Inflections matched for signal, gap, bite, babysit, survive, trap, mirror, synthesize, box.
    Exceptions: shape (NumPy/tensor shapes), contract ("API contract"), box (UI boxes, "out of the box"), mirror (package mirrors), synthesize (speech), foreground (processes), navigate ("navigate to"), signal (queue sentinels).
    CONFLICT: TWA voice.md and STY style-experiment voice.md say replace "signal" with "show" or "evidence"; stylint bans "evidence". DataTalksClub/website copy-lint allow-lists "...deadlines that keep you honest." although "honest" is banned.
    Enforced in CI on DataTalksClub/website public template copy (`.github/workflows/copy-lint.yml`, 2026-12-09, stylint pinned a73e4868, only banned-word|banned-phrase|banned-opener).

- id: meta-narration
  name: Meta-narration and signposting
  kind: phrase
  description: Sentences that narrate the document's own structure.
  bad:
    - "what follows is, in this section we will, below you will find, the next few paragraphs, as we shall see, as mentioned above"
    - '"here we cover", "Below,", "Above,"'
    - '"first/second half" signposting, section self-narration'
    - '"The last line answers…", "What you''ll have at the end"'
  good: []
  detect: stylint:banned-phrase
  pattern: "(?i)\\b(what follows is|in this section we will|below you will find|the next few paragraphs|as we shall see|as mentioned above|here we cover)\\b"
  source:
    - STY:stylint/patterns.py#BANNED_PHRASES
    - STY:stylint/patterns.py#BANNED_PHRASE_PATTERNS
    - STY:stylint/style_guide/prompt-simplify.md ("cut meta-narration")
  notes: CONFLICT with the TWA roadmap requirement "In this post, I'll share:" (voice.md, style-experiment voice.md).

- id: the-x-of-framing
  name: '"The power/heart/core of" framing'
  kind: phrase
  description: Abstract nouns that announce importance.
  bad:
    - "the power/advantage/beauty/magic/strength/elegance/simplicity of"
    - "the backbone/heart/core/cornerstone/foundation of"
    - "the <advantage|key|core|gist|crux|essence> is that"
  good: []
  detect: stylint:banned-phrase
  pattern: "(?i)\\bthe (power|advantage|beauty|magic|strength|elegance|simplicity|backbone|heart|core|cornerstone|foundation) of\\b|\\bthe (key|core|gist|crux|essence) is that\\b"
  source:
    - STY:stylint/patterns.py#BANNED_PHRASES
    - STY:stylint/patterns.py (meta-framing regex)

- id: superlative-framing
  name: Superlative hype framing
  kind: phrase
  description: Phrases that rank a step or insight instead of describing it.
  bad:
    - "the single most, the hardest part, the trickiest step, the key insight, the big idea is, this is where it gets interesting, a clear pattern emerged"
    - '"The hard part" (as a process heading)'
  good: []
  detect: stylint:banned-phrase
  pattern: "(?i)\\b(the single most|the hardest part|the trickiest step|the big idea is|this is where it gets interesting|a clear pattern emerged)\\b"
  source:
    - STY:stylint/patterns.py#BANNED_PHRASES
    - AGT:skills/synced/.../google-workspace/references/docs.md (Writing)

- id: war-story-idioms
  name: War-story idioms
  kind: phrase
  description: Casual pain idioms.
  bad:
    - "that bites us, that bit me, we got burned"
    - "cut to the chase, the elephant in the room, if you squint, the bird's-eye view, stepping back"
  good: []
  detect: stylint:banned-phrase
  pattern: "(?i)\\b(that bites us|that bit me|we got burned|cut to the chase|elephant in the room|if you squint|bird's-eye view|stepping back)\\b"
  source:
    - STY:stylint/patterns.py#BANNED_PHRASES

- id: metaphor-verbs
  name: Metaphor verbs
  kind: word
  description: Verbs used figuratively where a literal verb exists.
  bad:
    - "pin, lock in, reach for, point to, fuel, carry, break down, makes…concrete, drive home, land, hand, buy (transactional), menu"
    - "kick in/off, bake in, close the loop, rough/sharp edges, speaks to, teaches us (non-human)"
    - "north star, move the needle, double-click, unpack, journey, landscape, moat, headwind, drag, safety net, clears the bar, land"
    - '"blow up the token bill", "shortcuts creep in", "a Hetzner box"'
  good:
    - "conveys->says, evaluates->checks, demands->needs, mirrors->matches, synthesizes->writes, consume->read"
  detect: stylint:banned-phrase
  pattern: ""
  source:
    - STY:stylint/patterns.py#BANNED_PHRASE_PATTERNS
    - STY:stylint/style_guide/prompt-simplify.md
    - AGT:skills/synced/.../google-workspace/references/docs.md
  notes: "\"loop\" only when literal (STY polish.md). \"carry\" as a metaphor seen in real rewrites (AGT prose-write)."

- id: cleft-sentence
  name: Cleft and pointer sentences
  kind: sentence-pattern
  description: '"This is what...", "X is what made it Y", "What matters is".'
  bad:
    - '"This is what X is about", "X is what made it Y", "this is where", "is what lets/stops…", "What matters/changes is"'
    - "A vague request makes this visible."
  good: []
  detect: stylint:cleft
  pattern: "(?i)\\b(this is what|is what (made|makes|lets|stops)|what (matters|changes) is|this is where)\\b"
  source:
    - STY:stylint/patterns.py
    - STY:stylint/style_guide/prompt-abstract-subject.md
  notes: "CONFLICT: AGT google-workspace references give \"The pricing change is what makes the target reachable\" as a good example."

- id: lazy-heading
  name: Lazy headings
  kind: structure
  description: Headings that are a bare abstract noun or "About X".
  bad:
    - '"## The Problem", "## The Solution", "## The Takeaway"'
    - "## About X"
  good: []
  detect: stylint:lazy-heading
  pattern: "(?m)^#+\\s+(The (problem|issue|challenge|solution|goal|idea|reason|answer|catch|fix|approach|trick|concept|point|result|way|story|principle|takeaway|insight|lesson)|About \\w+)\\s*$"
  source:
    - STY:stylint/patterns.py
  notes: Ignored for posts (BM post-slop-checklist).

- id: polysyndeton
  name: Polysyndetic "X and Y and Z"
  kind: sentence-pattern
  description: Three or more items joined by repeated "and".
  bad:
    - "X and Y and Z"
  good: []
  detect: regex
  pattern: "\\b\\w+ and \\w+ and \\w+\\b"
  source:
    - STY:stylint/patterns.py
    - BM:skills/social-content-studio/references/post-slop-checklist.md (rule 14)

- id: neither-nor
  name: '"Neither...nor" constructions'
  kind: sentence-pattern
  description: Neither/nor framing.
  bad: []
  good: []
  detect: stylint:banned-phrase
  pattern: "(?i)\\bneither\\b[^.]*\\bnor\\b"
  source:
    - STY:stylint/patterns.py#BANNED_PHRASE_PATTERNS

- id: evaluative-framing
  name: Evaluative framing of the point or lesson
  kind: sentence-pattern
  description: Sentences that label something as the point/lesson/takeaway.
  bad:
    - "The important/useful/interesting/practical part is"
    - "This/That/It is the (main/useful/important/practical/real) point/lesson/takeaway"
    - '"That''s the point.", "Bottom line:", "In other words,"'
  good: []
  detect: regex
  pattern: "(?i)\\bthe (important|useful|interesting|practical) part is\\b|\\b(this|that|it) is the (main |useful |important |practical |real )?(point|lesson|takeaway)\\b"
  source:
    - STY:stylint/patterns.py#EVALUATIVE_FRAMING_RE
    - STY:stylint/style_guide/prompt-empty-rhetoric.md

- id: announcement-register
  name: Announcement register
  kind: register
  description: Event-announcement phrasing that voi-slop-detect scores at about 0.99. A review flag, not a ban.
  bad:
    - '"joins the … podcast", "We will cover", "Join us live on"'
    - '"is one thing… is another", "can … and still …", "When you … When you"'
  good:
    - "Guest: Jane Smith, Master Gardener. Topic: do compost bins actually work? Three questions. Wednesday, 2 December, 12:30 CET. See you there."
  detect: stylint:register
  pattern: "(?i)\\b(joins the [^.]* podcast|we will cover|join us live on)\\b"
  source:
    - STY:stylint/patterns.py#REGISTER_PATTERNS
    - STY:stylint/rules/explanations.py
  notes: >-
    "Don't chase the score with phrase edits (measured effect <= 0.01); change the register (chat-style lines, questions, fragments) or route the post for human approval." The good rewrite scores ~0.46 instead of ~1.0.
    CONFLICT: that rewrite uses label lines, a question and fragments, which stylint's own label-colon, prose-question and fragment rules and BM t2475u forbid.

- id: vague-evaluatives
  name: Vague evaluatives, judgment words and trailing "etc."
  kind: word
  description: Soft judgment adjectives and list tails.
  bad:
    - "fiddly, tricky, nice, convenient, clean, elegant, slick"
    - "and friends, and so on, etc."
    - "actually, just, key, highlight, boasts, underscore"
    - "genuinely, truly, actually, clearly, significantly, robust, leverage, delve, actionable insights, learnings"
    - '"cut" as a noun'
  good: []
  detect: stylint:polish
  pattern: "(?i)\\b(fiddly|tricky|nice|convenient|elegant|slick|and friends|and so on|etc\\.|genuinely|truly|clearly|significantly|actionable insights|learnings)\\b"
  source:
    - STY:stylint/style_guide/polish.md
    - AGT:skills/synced/.../google-workspace/references/docs.md
  notes: "CONFLICT: TWA voice.md \"Lessons from Alexey's own edits\" keeps \"it was still quite convenient\" as his everyday qualifier; TWA SKILL.md persona lists \"and friends\" in its own text."

- id: empty-framing-sentence
  name: Empty framing sentences
  kind: sentence-pattern
  description: Setup sentences that carry no information.
  bad:
    - "We start from a finished project."
    - "Everything runs on a laptop."
    - '"This matters.", "Note the last line.", "Put simply,"'
  good: []
  detect: llm-prompt
  pattern: ""
  source:
    - STY:stylint/style_guide/polish.md
    - STY:stylint/style_guide/prompt-empty-rhetoric.md

- id: merge-short-sentence
  name: Very short sentence before a longer one / Now-Let's overuse
  kind: sentence-pattern
  description: Mechanical rhythm checks in stylint.
  bad:
    - '"Now let''s", "Let''s now"'
  good: []
  detect: stylint:merge-short
  pattern: "(?i)\\b(now let's|let's now)\\b"
  source:
    - STY:stylint/patterns.py (thresholds)
  notes: "Thresholds: merge-short = sentence of <=4 words before a longer one; choppy rhythm = 3+ sentences of <=9 words or 2 of <=6; Now/Let's openers at most 4 per file; parallel sentences = 3 in a row with the same opener; dense-paragraph run = 4 paragraphs each >=3 sentences and >=50 words; code block <=40 lines; blockquote <=3 lines; label fragments <=6 words."

- id: process-headings
  name: Process headings and feedback notes in deliverables
  kind: content
  description: Headings or lines that narrate the editing process.
  bad:
    - '"What I changed", "The hard part"'
    - "Updated per your feedback"
    - '"I do not invent a fifth.", "first name not recorded", "not documented", "TBD", "not verified in this pass", "this file keeps X anonymous", "filed as requested", "I did not", "we did not find", "unverified"'
  good: []
  detect: regex
  pattern: "(?i)\\b(updated per your feedback|not verified in this pass|filed as requested|TBD)\\b"
  source:
    - AGT:skills/synced/.../google-workspace/references/docs.md
    - alexeygrigorev/academy-build-log/AGENTS.md (2026-11-15)
  notes: "academy-build-log also: \"Use simple English, short sentences and plain words … Never use past perfect\"; required disclosure \"This log is written by AI from my notes.\""

- id: manufactured-ending
  name: Manufactured success story, lesson, reflection or subscribe request
  kind: content
  description: Endings added because a template expects them.
  bad:
    - "The workflow unlocked a new level of flexibility. The real win wasn't the technology. It was freedom from the desk."
  good: []
  detect: llm-prompt
  pattern: ""
  source:
    - STY:stylint/style_guide/alexey.md
    - STY:stylint/style_guide/prompt-alexey-draft.md
    - STY:stylint/style_guide/prompt-alexey-rewrite.md
  notes: >-
    "Do not manufacture a success story, a concluding lesson, a reflection heading or a subscription request." "Do not add casual slang, typos or jokes to simulate humanity."
    CONFLICT: TWA voice.md and STY style-experiment voice.md require the close to "extract the principle, look forward, and nudge the reader to subscribe", "The rule I took from it:" (which also trips label-colon) and the "In this post, I'll share:" roadmap. DataTalksClub/docs article.md asks for "Conclusion/final thoughts".

- id: generic-ui-visual-tells
  name: Generic AI UI and slide visual tells
  kind: formatting
  description: Visual defaults of generated interfaces and slides.
  bad:
    - "Default font stack — Inter"
    - "Gradient or tint-as-decoration — purple/blue gradients, pastel washes, glassmorphism"
    - '"Uniform rounding", "Chips for everything", "Eyebrow over everything", "Explainer sub-line under every heading", "Redundant icons", "dark sidebar + light content + 4-equal-stat metric row", "No tension"'
    - "Accent lines under titles … hallmark of AI-generated slides"
  good: []
  detect: manual
  pattern: ""
  source:
    - AGT:skills/adversarial-redesign/SKILL.md (2026-09-24)
    - AGT:skills/synced/.../google-workspace/references/slides.md (2026-11-16)
    - BM:skills/marketing/references/deslop.md#design-tells-and-fixes
  notes: "CONFLICT: a vendored Codex frontend prompt in AGT says \"use gradients… to build atmosphere\"."
```

Conflicts from these repos (added to the ones noted per entry above):

- Em dash alternatives: stylint's em-dash rule says "replace it with a hyphen"; `STY:style_guide/prompt-simplify.md` lists "Add em dashes" under Don't and says "Use a period, a comma, or parentheses"; `AGT:skills/prose-write` says "commas, colons"; AGT google-workspace allows em dashes "at most one in a paragraph … not an en dash or a spaced hyphen". stylint's dash-parenthetical rule flags paired spaced hyphens while ` - ` is the house connector in TWA, `DataTalksClub/data-engineering-zoomcamp/workshop-best-practices.md` (2026-03-03: "Use hyphens with spaces (` - `) instead"), `now-workshop-agents/CLAUDE.md` (2026-01-19) and `DataTalksClub/docs/AGENTS.md` (2026-12-09: "Always put spaces around dashes"). `ai-engineering-field-guide/STYLING.md` (2026-03-03): "Use `-` (single dash) for separators within text, not `--`."
- En dash: stylint calls it "a generated-prose hard tell"; `DataTalksClub/docs/.claude/commands/article.md` (2026-12-09) requires "` – ` (en-dash)" with spaces.
- Slop threshold default: stylint `DEFAULT_THRESHOLD = 0.10` and its docstring claims parity with BM slop-detect, whose repo default is 0.18; `data-engineering-field-guide/_internal/README.md` (2026-12-08) uses `--slop-threshold 0.35`.
- Sentence length: stylint 25 words / 3 commas; `AGT:skills/prose-write/SKILL.md` (2026-08-02): "Let sentences breathe. Longer sentences with subordinate clauses are welcome" and "Newer models tend to write in short declarative sentences, which reads clipped and cold"; old `DataTalksClub/podcast-summary-generation` prompt (2025-05-20) requires guest sentences "between 25 and 40 words", a "professional, polished, and energetic tone" and "three main themes".
- Tables, H3, bold: banned by stylint; `ai-engineering-field-guide/STYLING.md` (and the byte-identical agentic-engineering copy) allows tables "sparingly" and H3; DataTalksClub/docs article.md allows minimal bold, H3 and tables; DataTalksClub/docs AGENTS.md forbids tables.
- Scope of stylint: `AGT:skills/stylint/SKILL.md` (2026-10-10) says use it "only for AI-generated user-facing prose" and "Do not use `stylint` for prose written and edited by the user".
- Rule-making criterion (`STY:style-experiment/research/luna-100/guideline.md`, 2026-09-08): a tell must "occur in at least five development drafts and at most 5% of reference documents … Do not ban words the author commonly uses just because synthetic drafts also use them."
- Self-violations noted by the search: the TWA/stylint good RAG example "Retrieval is the mechanism, context is the goal." is itself a mirrored pair; the TWA Medium CTA says "deep dives" (banned phrase); stylint's own style_guide/voice.md contains an em dash.

## Measured findings

All detector numbers use `VoightKampffLabs/voi-slop-detect-380M` (ONNX q8). BM work pins revision a109d591 (v6, 17 Nov 2026); document score is the max over 510-token chunks (`stylint.slop.score_text`). Single runs; deltas under about 0.05 can be chunk-boundary noise.

### Gates in force (with dates)

- Posts, emails, social copy, newsletter issues: below 0.18. Set 18 Nov 2026 at 0.10, raised to 0.18 on 21 Nov 2026 (t2665u; marketing t345u, t347u); restated as "the gate in force" for posts (t3174u, t77u 2 Dec 2026). Source: BM `tools/slop-detect/README.md`, `skills/human-copy/references/detector.md`, `post-slop-checklist.md`.
- Factual pages (landings, comparisons, guides, AI Shipping Labs site pages): below 0.35 (25 Nov 2026).
- Hard tells fail at any score: em dash, en dash, "it's not X. It's Y". Soft tells (stock vocabulary, bold-label bullets, emoji bullets) are listed only.
- CONFLICT: TWA eval (2026-11-18) recommended `chunk_mean >= 0.60` as the domain-calibrated flag for TWA drafts, "instead of the shipped 0.4256", to keep 0% false positives on edited Substack while catching 100% of unedited LLM drafts. BM uses max-chunk with 0.18/0.35. stylint's `DEFAULT_THRESHOLD` is 0.10; the box copy of slop-detect defaulted to 0.10 on 2 Dec 2026 while the repo copy defaults to 0.18.
- CONFLICT: TWA `shoot-the-article` gates articles on stylint with zero findings (no slop score); TWA voice.md notes Alexey's raw paragraphs scored 0.001 on `slop-detect --score-only`, AI-polished sections 0.6-1.0 "even after passing stylint".
- Model bands: below 0.15 human, 0.15-0.75 AI-edited, 0.75+ AI-generated; card flag_min 0.4256 (1% FPR on human validation text).

### Baselines

- TWA eval (32 docs, 2026-11-18), first-512 mean: human voice transcripts 0.0154 (0/6 flagged); edited published Substack 0.4519 (6/10 flagged at 0.4256, matching Alexey's Pangram baseline of ~60% AI); unedited raw-article drafts 0.5074; unedited claw drafts 0.9616 (8/8). chunk_mean: Substack max 0.5293 vs claw drafts min 0.7094 (AUROC 1.000). Raw-articles vs Substack separate weakly (AUROC 0.537-0.600): both are "Alexey's brain dumps plus LLM synthesis/editing".
- Other detectors on the same set: fakespot roberta AUROC 0.792/0.575/0.838; ModernBERT detector inverted (0.000 substack vs claw); Hello-SimpleAI chatgpt-detector 0.0003 on all claw drafts ("Obsolete"); slop-tells regex heuristic AUROC 0.875 (voice vs claw), 0.512 (substack vs claw), 0.838 (substack vs raw) - "catches overt formatting/cliche tells ... but misses clean-prose 2026 AI slop".
- BM corpus (2026-11-25), doc max mean: DTC articles before 2023 untouched 0.190; later edited or 2023+ 0.315; public 2015-2021 comparison posts 0.157; LLM texts on similar topics 0.993.
- Alexey's own pre-LLM post "Roles in a Data Team" (13 Dec 2020): 0.351, seven of eight chunks above 0.18. Guest-author pre-LLM posts 0.018-0.291; Data Engineering Zoomcamp README (2022) 0.222.
- Newsletter-editor `*-final-text.md` examples: 0.577-0.941 (E57) - "Treat them as LLM-edited, not as a human floor."
- 180 published posts of Alexey (2 Dec 2026): median 0.46, 10 under 0.25, 3 under 0.18, none under 0.10. Passing posts are short: one plain claim, four or five one-sentence paragraphs, a date, a labelled link (scholarship deadline 0.075, learning-in-public 0.159). Lists, course outlines and incident write-ups 0.55-0.99. "Expect a dense status update or a story teaser to land at 0.5 to 0.8 even when it is clean."
- Replacing-saas-tools draft (2026-11-27): Alexey's own paragraphs 0.001; AI-polished sections 0.6-1.0.

### Features that separate human from LLM text (67 docs, Pearson r vs mean chunk score)

| feature | human clean | LLM | r |
|---|---|---|---|
| sentence length SD (words) | 13.8 | 7.0 | -0.65 |
| sentence length CV | 0.67 | 0.42 | -0.60 |
| first-person words per 100 | 2.21 | 0.10 | -0.55 |
| connectives ("so", "but", "because") per 100 words | 0.18 | 0.04 | -0.48 |
| questions per 100 sentences | 5.6 | 0.4 | -0.46 |
| paragraph length SD | 23.7 | 15.0 | -0.41 |
| concrete numbers per 100 words | 1.83 | 0.56 | -0.38 |
| type/token ratio | 0.34 | 0.48 | +0.68 |
| bold per 100 words | 0.46 | 1.34 | +0.47 |
| dashes per 100 words | 0.08 | 0.40 | +0.27 |
| hedge words, contractions, list share | similar | similar | abs(r) < 0.13 |

### Edits and their measured effect (E-numbers from `~/work/2026-11-25-academy-comparison/opus/EXPERIMENTS.md`)

- Reported speech for borrowed facts: "they write that ..." 0.785 to 0.149 (E34); "According to" 0.306 (E35); "The page says" 0.721 (E33); swapping "On their page they write" for "Its page says" raised 0.41 to 0.78 (E31).
- Fluent prose of dense facts raises: labeled bullets 0.366 vs same facts as a paragraph 0.847 (E18); full prose rewrite of the comparison page 0.610 to 0.980 (E59). Narrative rewrite 0.970. A markdown table row 0.206 (E20), lowest format.
- Mirrored sentence pairs raise: 0.939 vs 0.519 with symmetry broken (E47); 0.989 to 0.171 (E48).
- Scores are not additive: paragraphs of 0.14, 0.48, 0.92 scored 0.63 together (E49).
- Meta sentences about the page added 0.18 to their chunk (E51).
- Specific date in the sentence: 0.866 to 0.620 (E28).
- First person: mixed (E24 vs E30). Second person "you need" raised a paragraph (E37).
- Shorter sentences and casual fragments raised the score (E25, E26).
- Noise-level: Title Case to sentence case 0.610 to 0.583 (E2); removing bold 0.610 to 0.578 (E3); contractions, heading depth, link tweaks similar (E7-E12). Removing all headings raised the score +0.139 (E4).
- Lists after a colon lead-in lowered sections (E62, E75, E82); comparison page 0.601 to 0.529 (E81-E83).
- Pasting a "data-roles" voice over the page ("Let's start with", "The first is / The second is") raised it to 0.801 (E80); isolated voice markers moved less than 0.07 (E61, E64-E68).
- Coordinate-descent optimizer on the max chunk: 0.675 to 0.591, then stalled.
- Hand ablations on human chunks (adding Moreover/Additionally, expanding contractions, removing questions, merging sentences) raised them only slightly; none near 0.35.
- Model-generated variants (65, four models: claude opus, codex, agy/Gemini, kimi-k3; approaches plain/few-shot/persona/rewrite/detector-loop/outline): none got the in-document chunk below 0.35; best 0.357 (opus, outline). Persona briefs were worst on average (0.62-0.68); rewriting an existing paragraph was worst for opus (0.823); detector-in-the-loop gains did not survive in the document.
- Hand-written v4 with question headings and prose: body 0.660 (chunks 0.66, 0.55, 0.42, 0.52, 0.26) vs 0.549 for v3 and 0.344 for list-style v2 (rejected as not an article). Short probes swung 0.19-0.95 with small wording changes; an invented time anchor scored 0.191 vs 0.56-0.65 without it.
- stylint announcement register (`STY:stylint/patterns.py#REGISTER_PATTERNS`): event-announcement phrasing scores >= 0.99; phrase edits move it <= 0.01; a register rewrite (label lines, question, fragments) scored ~0.46 instead of ~1.0.
- Detector card limits: misses 74% of StealthGPT rewrites and 99% of DIPPER paraphrases; heavily edited text lands near 0.4; trained on 2017-2023 human text, no business/marketing copy, course material or technical documentation; quantized ONNX drifts up to 0.106 from PyTorch.
