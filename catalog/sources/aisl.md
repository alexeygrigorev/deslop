# AI Shipping Labs (AISL) repos

Collected 2026-12-11 from the AI Shipping Labs GitHub org.

Repos read (shallow clones; workshops-content has full history):

- `AI-Shipping-Labs/workshops-content` (private). This is "workshops-raw": Alexey's local checkout of it is `~/git/ai-shipping-labs-workshops-raw` (cited by `alexeygrigorev/agent-hub:ops/workshop-preparation.prompt.md` and `DataTalksClub/ai-dev-tools-zoomcamp:research/article3-deployment/project.yaml`). No repo with "raw" in its name exists in AI-Shipping-Labs, alexeygrigorev or DataTalksClub.
- `AI-Shipping-Labs/content` (private): `STYLING_GUIDE.md`, `README.md`, `.agents/skills/*`.
- `AI-Shipping-Labs/website`: `_docs/landing-pages/README.md`, `content/tests/test_internal_copy_lint.py`.
- `AI-Shipping-Labs/wiki` (private): `CONTENT_GUIDE.md`.
- Also checked, nothing relevant: `AI-Shipping-Labs/workshops`, `ai-buildcamp-course`, `website/_docs/audits/*` (hits for "slop" / "generic" were engineering usage).

The banned word/phrase/opener lists and the judgment prompts (`abstract-subject`, `noun-phrase-smell`, `empty-rhetoric`, `simplify`) and the `voice.md` / `formatting.md` / `polish.md` guides are NOT in AISL repos. `workshops-content/AGENTS.md`: "Banned words, phrases, and openers: maintained upstream in Stylint" (`alexeygrigorev/stylint`, `stylint/patterns.py`: `BANNED_WORDS`, `BANNED_PHRASES`, `BANNED_OPENERS`). Entries below only record what the AISL docs themselves state; catalog Stylint as its own source.

## Tells

```yaml
- id: banned-filler-words
  name: Banned filler words (stylint list, examples named in AISL docs)
  kind: word
  description: Filler words that add no meaning. The mechanical style step "catches banned words and phrases"; the full list lives upstream in Stylint.
  bad:
    - "actually"
    - "at this point"
    - "the shape of"
  detect: stylint:banned-words
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#run-the-validator
  notes: Examples only; full list in alexeygrigorev/stylint stylint/patterns.py BANNED_WORDS / BANNED_PHRASES.

- id: banned-sentence-openers
  name: Banned transitional sentence openers
  kind: phrase
  description: Formal connective openers at the start of a sentence. Caught by the mechanical style step.
  bad:
    - "Additionally"
    - "Moreover"
  good:
    - "additionally -> also"
  detect: stylint:banned-openers
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#run-the-validator
    - AI-Shipping-Labs/workshops-content commit e0de573 ("additionally -> also")
  notes: Full list in Stylint BANNED_OPENERS.

- id: framing-stock-phrases
  name: Stock framing phrases
  kind: phrase
  description: Common banned phrases to avoid up front in workshop drafts; they announce a point instead of making it.
  bad:
    - "the result is"
    - "the point is"
    - "in action"
    - "on the table"
  detect: stylint:banned-phrases
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#common-stylint-pitfalls

- id: new-stylint-word-rules-2026-07
  name: hand-verb, loose, wrinkle, signal
  kind: word
  description: Words added to Stylint in July 2026 and fixed across all workshops ("hand" as a verb, "loose", "wrinkle", "signal").
  bad:
    - "hand-verb, loose, wrinkle, and signal violations"
  detect: stylint:banned-words
  source:
    - AI-Shipping-Labs/workshops-content commit e2334a5 (2026-07-12)
  notes: Commit message only names the rules; exact patterns are in Stylint.

- id: em-dash
  name: Em dashes
  kind: formatting
  description: Em dashes are banned in workshop prose and in AI-drafted posts. Also banned (with en dashes) in timestamp ranges in event recaps.
  bad:
    - "Do not use em dashes"
    - "Do not use an en dash (`–`) or em dash (`—`) for timestamp ranges."
  good:
    - "## 00:00-09:55 | Course format, platform, and communication"
  detect: stylint:em-dash
  pattern: "[—–]"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#run-the-validator
    - AI-Shipping-Labs/workshops-content/_docs/ref-formatting.md
    - AI-Shipping-Labs/workshops-content/2026/04/2026-04-28-personal-brand-for-developers/06-draft-with-ai.md
    - AI-Shipping-Labs/content/.agents/skills/event-recap-from-recording/SKILL.md#timestamp-format
  notes: Conflict - AI-Shipping-Labs/content/README.md "Style guide" still says "Use em dashes (—) not double hyphens (--)". STYLING_GUIDE.md asks for " - " spacing around dashes. Treat the README line as stale.

- id: bold-italic-emphasis
  name: Bold and italic formatting
  kind: formatting
  description: No bold or italic in prose; no bold in AI-drafted posts.
  bad:
    - "DO NOT use bold formatting, italic formatting, or horizontal rules (`---`)."
    - "Do not use bold formatting"
  good:
    - "ALL CAPS for emphasis (sparingly)"
    - "Block quotes with `>` for important statements"
  detect: stylint:formatting
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#text-formatting
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md
    - AI-Shipping-Labs/workshops-content/2026/04/2026-04-28-personal-brand-for-developers/06-draft-with-ai.md

- id: tables-in-prose
  name: Tables
  kind: formatting
  description: No tables; use bulleted lists. "Tables are hard to read on mobile and don't render well in all formats."
  detect: stylint:formatting
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#text-formatting
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md

- id: smart-quotes
  name: Smart quotes
  kind: formatting
  description: Curly quotes are flagged by the mechanical style step.
  detect: stylint:formatting
  pattern: "[“”‘’]"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md

- id: semicolons-in-prose
  name: Semicolons in prose
  kind: formatting
  description: "No semicolons in prose. Use two sentences instead."
  detect: stylint:formatting
  pattern: ";"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#common-stylint-pitfalls

- id: deep-headings
  name: Headings deeper than H2
  kind: structure
  description: Only H1 and H2; no H3/H4 (except comparison subsections in content repo).
  detect: stylint:heading-depth
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#headings

- id: question-headings
  name: Question-word headings
  kind: formatting
  description: Headings starting with question words. Rewrite as a statement.
  bad:
    - "`What we did`, `Why X`, `How to Y`"
    - "`Why...`, `How...`"
  detect: stylint:question-heading
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#common-stylint-pitfalls
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md

- id: not-x-but-y-heading
  name: Rhetorical or "not X, but Y" headings
  kind: formatting
  description: "Section headings name the content plainly. No rhetorical or \"not X, but Y\" headings."
  bad:
    - "Let the model decide, not force it"
  good:
    - "Switch to automatic tool choice"
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#common-stylint-pitfalls

- id: not-only-but-also
  name: "not only X but also Y"
  kind: sentence-pattern
  description: Listed as generic AI phrasing in the post-drafting style guide.
  bad:
    - "not only X but also Y"
  detect: regex
  pattern: "(?i)not only\\b.{1,80}\\bbut also\\b"
  source:
    - AI-Shipping-Labs/workshops-content/2026/04/2026-04-28-personal-brand-for-developers/06-draft-with-ai.md
  notes: Scope - LinkedIn posts for developers.

- id: generic-ai-phrasing-list
  name: Generic AI phrasing words (post drafting)
  kind: word
  description: The style-guide prompt for drafting posts names these as "generic AI phrasing".
  bad:
    - "at its core"
    - "the idea is simple"
    - "unlock"
    - "seamless"
    - "robust"
    - "transformative"
    - "delve"
    - "leverage"
  detect: regex
  pattern: "(?i)\\b(at its core|the idea is simple|unlock\\w*|seamless\\w*|robust|transformative|delv\\w+|leverag\\w+)\\b"
  source:
    - AI-Shipping-Labs/workshops-content/2026/04/2026-04-28-personal-brand-for-developers/06-draft-with-ai.md#ask-for-a-draft-with-a-style-guide

- id: overused-phrases-posts
  name: Overused phrases (post drafting)
  kind: phrase
  description: "Avoid overused phrases" in the same post style guide.
  bad:
    - "game-changer"
    - "the best part"
    - "at the end of the day"
    - "unlock potential"
  detect: regex
  pattern: "(?i)(game[- ]changer|the best part|at the end of the day|unlock (the |your )?potential)"
  source:
    - AI-Shipping-Labs/workshops-content/2026/04/2026-04-28-personal-brand-for-developers/06-draft-with-ai.md#ask-for-a-draft-with-a-style-guide

- id: grandiosity-hype
  name: Making ordinary things sound grand
  kind: register
  description: Hype, vague marketing language, overpromising; ordinary things presented as revolutionary.
  bad:
    - "Do not make ordinary things sound grand or revolutionary"
    - "Avoid hype, vague marketing language, and overpromising"
  good:
    - "Write in a practical, clear, direct, specific, factual, grounded style"
    - "Keep the tone modest and useful"
  detect: llm-prompt
  source:
    - AI-Shipping-Labs/workshops-content/2026/04/2026-04-28-personal-brand-for-developers/06-draft-with-ai.md

- id: too-polished-generic
  name: Too polished and generic
  kind: register
  description: Draft that does not sound like the author; vague phrases instead of language from real experience. A style guide "reduces the AI phrasing but doesn't remove all of it. Some phrases remain, so you have to cut them by hand."
  bad:
    - "Does this sound like you, or is it too polished and generic?"
    - "Can you replace vague phrases with language from your real experience?"
  good:
    - "Remove generic phrasing and add exact details."
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/2026/04/2026-04-28-personal-brand-for-developers/06-draft-with-ai.md#edit-it-yourself

- id: invented-details
  name: Invented plausible details
  kind: content
  description: "The model will add plausible details that never happened." Drafting from raw transcript makes models fill gaps with "a command nobody ran, a reason nobody gave, a speed claim from a tweet". Stylint cannot catch it "because the invented sentence is well formed."
  bad:
    - "It invented a `git add -A` that the recording doesn't show, and a reason (\"not much cheaper\") that nobody gave."
    - "It stated a tweet's claim that Laya is faster than Jev as fact, although Laya was slower in our run."
    - "It still rewrote a dictated prompt to match the final code, invented a score table"
    - "the page doesn't invent `git restore .`"
  good:
    - "rolled back to the last commit (command not shown)"
    - "If no reason was given, write \"no reason given\". Don't make one up."
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/02-03-facts-sheet.md
    - AI-Shipping-Labs/workshops-content/2026/04/2026-04-28-personal-brand-for-developers/06-draft-with-ai.md
    - AI-Shipping-Labs/content/.agents/skills/event-recap-from-recording/SKILL.md#sourcing-rules
  notes: Mitigation is a facts sheet per part plus scripts/check_facts.py (numbers on the page missing from the sheet). Observed with glm-5.3-flash on the Jev workshop.

- id: unattributed-hearsay
  name: Hearsay stated as fact
  kind: content
  description: Claims by a co-host, the chat, a tweet or a vendor page stated as fact. "The page either attributes them or leaves them out, and never states them as fact."
  bad:
    - "It stated a tweet's claim that Laya is faster than Jev as fact"
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/02-03-facts-sheet.md#facts-to-record
    - AI-Shipping-Labs/workshops-content/_docs/04-02-fact-check.md

- id: self-contradiction
  name: Contradicts itself on the same page
  kind: content
  description: Drafting model contradicts itself; counts don't match their lists; same event told differently on two pages.
  bad:
    - "\"one prediction, not ten\" next to \"13 named answers\""
    - "A page that says \"five themes\" lists five, or says which three it shows."
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/02-03-facts-sheet.md#drafting-with-a-smaller-model
    - AI-Shipping-Labs/workshops-content/_docs/04-02-fact-check.md

- id: overconfident-claim
  name: Too definitive when unsure
  kind: register
  description: Use "it looks like" when not 100% certain about a claim.
  bad:
    - "Only Anthropic needs a use case submission"
  good:
    - "It looks like only Anthropic requires..."
  detect: manual
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#qualifying-language

- id: describe-not-show
  name: Describing instead of showing results
  kind: content
  description: Page describes the code or says something failed without the real output, error, fix or numbers. "A part that shows the code but not what it produced isn't finished."
  bad:
    - "A page that says \"the model did not fit\" and moves on is not finished."
    - "It described the code but left out the results: no scores, no timing."
    - "a section that says \"then we poll and fetch\" without showing the code"
    - "Do not only say \"the prompts are in the repo.\""
  good:
    - "When something fails, show the real error from the session logs - the actual traceback or message, not a paraphrase."
    - "If a value is not in the logs, keep it generic rather than fabricate a specific one."
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#show-the-real-thing-not-a-description
    - AI-Shipping-Labs/workshops-content/_docs/02-03-facts-sheet.md

- id: recording-recap-framing
  name: Live-session / recording / audience framing
  kind: content
  description: Page framed as a recap of a recording, live session, demo or audience discussion; the transcript is source material, not the subject. Added as a ban in commit 88e51a5.
  bad:
    - "in the live session we use X"
    - "the transcript says X."
    - "in the recorded session,"
    - "for the rest of the session,"
    - "the recording ends while..."
    - "an audience member asks"
    - "Removed all live-session references"
  good:
    - "we use X because..."
    - "If a point came from a question, just make the point."
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#treat-the-transcript-as-input
    - AI-Shipping-Labs/workshops-content/_docs/02-01-structure.md#no-live-session-references
    - AI-Shipping-Labs/workshops-content/_docs/05-01-checklist.md
    - AI-Shipping-Labs/workshops-content commits 88e51a5, 8d263b8, e2334a5
  notes: Exception - first-person experience that is the content ("I chose Lovable because...").

- id: production-meta-commentary
  name: Meta-commentary about how the document was made
  kind: content
  description: Notes about the content creation process, missing evidence, source files or editing decisions shipped to readers.
  bad:
    - "## Note on Video Content\nThe video notebook contains 24 cells. This template covers all the concepts taught in the video. Some cells with similar patterns are consolidated to keep the material focused."
    - "Internal editing notes like \"consider whether showing the full content adds value\""
    - "`stand-alone write-up`, `source material`, `local source`"
    - "the corpus says"
  good:
    - "name the workshop, course module, or article that supports the claim instead"
    - "If the exact prompt or file is not available, describe the repeatable workflow or omit the detail; do not publish a note about missing evidence."
  detect: manual
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#what-not-to-include-meta-commentary
    - AI-Shipping-Labs/workshops-content/_docs/03-01-readme.md#voice-and-links
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#treat-the-transcript-as-input
    - AI-Shipping-Labs/wiki/CONTENT_GUIDE.md ("Do not publish maintenance notes, agent instructions, or SEO scaffolding.")

- id: internal-vocabulary-as-copy
  name: Internal rationale shipped as public copy
  kind: content
  description: Decision rationale or data-model language pasted into visitor-facing copy. "Each read like a decision rationale written to justify an IA change and then pasted into the template as body copy."
  bad:
    - "Recordings from past events stay here for legacy discovery. When a recording has a linked workshop, the workshop is the canonical learning artifact."
    - "...without treating this page as the home for every community activity or recording."
    - "Workshop pages are durable hands-on learning artifacts..."
  good:
    - "rewrite the sentence as visitor-facing copy (what the visitor gets, in plain words)"
  detect: regex
  pattern: "(?i)(legacy discovery|canonical learning artifact|durable hands-on learning artifact)"
  source:
    - AI-Shipping-Labs/website/_docs/landing-pages/README.md#internal-ia-notes-shipped-as-public-copy
    - AI-Shipping-Labs/website/content/tests/test_internal_copy_lint.py
  notes: Audit 2026-07-21; enforced by a Django test (INTERNAL_PHRASES).

- id: abstract-subject
  name: Abstract nouns as grammatical subjects
  kind: sentence-pattern
  description: Abstract nouns used as the subject instead of the person or thing that acts. Judgment pass run by a subagent.
  bad:
    - "the scores and the costs land in one place for comparison."
    - "the reports can show what judging costs."
    - "The token counts explain where the saving comes from."
    - "a cheap judge means your evals do run."
  good:
    - "we can compare the scores and the costs side by side."
    - "we can compare what judging costs."
    - "The saving comes from the token counts."
    - "with a cheap judge, you actually run your evals."
  detect: llm-prompt
  pattern: "stylint --prompt abstract-subject"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#judgment-passes
    - AI-Shipping-Labs/workshops-content commit 82c3b17 (examples from the diff)

- id: noun-phrase-smell
  name: Noun phrases that hide the actor or decision
  kind: sentence-pattern
  description: "concrete noun phrases that hide the person, decision, sequence, or design constraint". Fixes often make "we"/the actor explicit.
  bad:
    - "Nothing is generated on the way out,"
    - "so the comparison with Jev is honest."
    - "The data folder ships with a sample set"
    - "the tool calls it made"
    - "You can then measure the Jev comparison rather than guess it."
    - "The send side retries"
  good:
    - "It generates no output tokens,"
    - "so we can compare Jev against it fairly."
    - "The data folder includes a sample set"
    - "the tool calls the agent made"
    - "You can then measure the difference rather than guess it."
    - "`send_jev_request` retries"
  detect: llm-prompt
  pattern: "stylint --prompt noun-phrase-smell"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#judgment-passes
    - AI-Shipping-Labs/workshops-content commit 8747bb9

- id: empty-rhetoric
  name: Empty rhetoric and repeated points
  kind: sentence-pattern
  description: "empty rhetoric and sentences that repeat an adjacent point". Judgment pass.
  bad:
    - "Now we have the numbers any replacement has to beat, and we replace the judge in the next part."
  good:
    - "Now we have the numbers any replacement has to beat."
  detect: llm-prompt
  pattern: "stylint --prompt empty-rhetoric"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#judgment-passes
    - AI-Shipping-Labs/workshops-content commit 8747bb9

- id: idioms-figurative
  name: Idioms and figurative verbs
  kind: word
  description: Many readers read English as a second language; "an idiom stops the reader even inside a five-word sentence. Write the literal word from the first draft."
  bad:
    - "the model is a passenger"
    - "caching kicks in"
    - "a Hetzner box"
    - "knows the world,"
    - "blow up the token bill."
    - "commits to good or bad"
    - "works as a guardrail."
    - "can't drift apart."
    - "shows the probabilities doing quiet work,"
    - "came back with"
    - "clips long inputs from the right"
  good:
    - "the model can't search again"
    - "caching applies"
    - "a Hetzner server"
    - "has broad general knowledge,"
    - "would cost many tokens."
    - "picks good or bad"
    - "works as an extra check."
    - "stay identical."
    - "was close,"
    - "wrote"
    - "cuts the end off long inputs"
  detect: llm-prompt
  pattern: "stylint --prompt simplify"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#write-literal-english
    - AI-Shipping-Labs/workshops-content commits 8747bb9, e0de573

- id: cleft-framing
  name: Cleft framings
  kind: sentence-pattern
  description: The simplify pass "removes cleft framings (`this is where`, `X is what lets Y`)".
  bad:
    - "this is where RAG helps most"
    - "X is what lets Y"
  good:
    - "RAG helps most here"
  detect: regex
  pattern: "(?i)\\b(this|that|here) is where\\b|\\bis what (lets|makes|allows)\\b"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#judgment-passes
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#write-literal-english

- id: meta-narration
  name: Meta-narration and signposting
  kind: sentence-pattern
  description: The simplify pass "cuts meta-narration and repeated points". Includes previewing later content and "Here we" signposts.
  bad:
    - "Here we swap the judge for Jev."
    - "Later we'll deal with this when we package the app"
    - "as we'll see in the next section"
    - "see Part 4"
  good:
    - "We swap the judge for Jev and keep everything else the same"
    - "State what the current step does, not what a future step will do."
  detect: llm-prompt
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#judgment-passes
    - AI-Shipping-Labs/workshops-content/_docs/02-01-structure.md#no-forward-references
    - AI-Shipping-Labs/workshops-content commit 8747bb9

- id: undefined-jargon
  name: Undefined terms and shorthand
  kind: content
  description: Terms, status codes, formats and patterns used without definition on first use. "A reader who has to look up your shorthand has been handed homework."
  bad:
    - "trajectory optimality"
    - "the card on file" (unexplained, fixed in vercel-faq-agent)
  good:
    - "trajectory optimality (whether the agent's tool calls were reasonable)"
    - "an HTTP 400 Bad Request"
    - "the loop calls the model twice"
    - "RAG has three parts: search, prompt, and LLM"
  detect: llm-prompt
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#show-the-real-thing-not-a-description
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#introduce-concepts-before-using-them
    - AI-Shipping-Labs/workshops-content commits 8747bb9, e2334a5

- id: vague-loop-metaphor
  name: "loop" as a vague metaphor
  kind: word
  description: Judgment-only smell named in the mechanical-style doc; the rule lives in Stylint polish.md.
  bad:
    - "the word \"loop\" used as a vague metaphor"
  detect: llm-prompt
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md#judgment-passes

- id: the-x-question
  name: '"the X question" construction'
  kind: phrase
  description: 'Do not use "the X question" or similar constructions in titles or prose. State the topic directly.'
  bad:
    - "The cost question"
  good:
    - "Cost"
    - "Whether prompt caching applies"
  detect: regex
  pattern: "(?i)\\bthe \\w+ question\\b"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/02-01-structure.md#writing-titles

- id: filler-titles
  name: Filler titles
  kind: structure
  description: Titles that could belong to any page.
  bad:
    - "The run"
    - "Next steps"
    - "The cost question"
    - "Session 2"
  good:
    - "Build the agent loop"
    - "Deploy to Vercel"
    - "Position the CV honestly"
    - "Human checkpoints and model tiering for agent teams"
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/02-01-structure.md#writing-titles
    - AI-Shipping-Labs/content/.agents/skills/event-recap-from-recording/SKILL.md

- id: weak-filler-words-content
  name: Filler and weak intensifiers (content repo list)
  kind: word
  description: '"Some words don''t add meaning and make writing less precise."'
  bad:
    - "Suddenly"
    - "Basically"
    - "Actually"
    - "In order to"
    - "Very"
    - "Really"
    - "Just"
  good:
    - "\"Suddenly\" - use \"Now\" or describe what actually changed"
    - "\"In order to\" - just use \"to\""
    - "\"Actually\" - remove unless correcting a misconception"
    - "\"Just\" - remove unless it means \"fairly\""
  detect: regex
  pattern: "(?i)\\b(suddenly|basically|actually|in order to|very|really|just)\\b"
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#words-and-phrases-to-avoid

- id: formal-discovery-phrase
  name: '"A clear pattern emerged"'
  kind: phrase
  description: Too formal.
  bad:
    - "A clear pattern emerged"
  good:
    - "I noticed"
    - "I saw that"
  detect: regex
  pattern: "(?i)pattern emerged"
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#words-and-phrases-to-avoid

- id: dramatic-reveal
  name: Dramatic twist filler
  kind: phrase
  description: Dramatic filler; just state what's different.
  bad:
    - "But there's a twist"
    - "Here's the catch"
    - "Plot twist"
  detect: regex
  pattern: "(?i)(there's a twist|here's the catch|plot twist)"
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#words-and-phrases-to-avoid

- id: bureaucratic-abstract-language
  name: Bureaucratic, abstract, fancy vocabulary
  kind: register
  description: '"Avoid abstract language, bureaucratic phrasing, and fancy words."'
  bad:
    - "participate through question submission mechanisms"
    - "substantial attention"
    - "We give projects substantial attention... Office Hours provide a venue for ongoing project work and feedback."
    - "If you cannot attend, you can still fully participate through the combination of recordings, documentation, and question submission mechanisms."
    - "conveys the same information"
  good:
    - "Ask your questions via Slack"
    - "a lot of attention"
    - "We give a lot of attention to projects... I'll make sure you get enough feedback."
    - "If you cannot attend, it's not a problem: ask your questions via Slido or in Slack, and I will cover them."
    - "says the same thing"
  detect: llm-prompt
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#tone
    - AI-Shipping-Labs/workshops-content commit 8747bb9 (conveys -> says)

- id: passive-instruction
  name: Indirect / passive instructions
  kind: register
  description: '"Be direct: \"Do this\" instead of \"This should be done\""; contractions are mandatory.'
  bad:
    - "This should be done"
    - "do not"
  good:
    - "Do this"
    - "don't"
  detect: stylint:contractions
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#tone
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md ("contractions are mandatory")

- id: third-person-author
  name: Third-person reference to the author
  kind: register
  description: '"Avoid third-person references like \"the instructor\" - use \"I\" instead." Check who the speaker is first (guest presenters).'
  bad:
    - "The instructor reads these questions during the live session"
  good:
    - "I will read these questions during the live session"
  detect: stylint:third-person
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#pronoun-usage
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md (--author-name)

- id: sentence-length-commas
  name: Long, comma-heavy sentences
  kind: sentence-pattern
  description: "sentences max 3 commas and 25 words"
  detect: stylint:sentence-length
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md

- id: choppy-rhythm
  name: Runs of very short sentences
  kind: paragraph-pattern
  description: "no run of three short sentences (9 words or fewer) or two very short ones (6 or fewer)"
  detect: stylint:choppy-rhythm
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md

- id: questions-in-prose
  name: Rhetorical questions in prose
  kind: sentence-pattern
  description: "No questions in prose outside Q&A pages. Turn into a statement."
  detect: regex
  pattern: "\\?\\s"
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#common-stylint-pitfalls

- id: label-colon-lists
  name: Repeated "Label:" + list pattern
  kind: structure
  description: '"Avoid repetitive patterns where every section is \"Label:\" followed by a list. This becomes bureaucratic and hard to read."'
  bad:
    - "What you'll learn:\n- Topic A\n- Topic B\n\nWeek goals:\n- Goal A\n- Goal B\n\nKey concepts:\nConcept A:\n- Item 1"
  good:
    - "You'll learn topic A and topic B. By the end of the week, you'll accomplish goal A and goal B."
  detect: manual
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#formatting-patterns-to-avoid

- id: missing-lead-in
  name: List or code block directly under a heading / stacked blocks
  kind: structure
  description: Lists or code blocks placed directly under a heading without a one-sentence lead-in; adjacent code blocks with no prose between them; prompt/result/explanation blocks stacked without saying which is which.
  detect: stylint:lead-in
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md
    - AI-Shipping-Labs/workshops-content/_docs/02-01-structure.md#context-before-content
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#code-blocks

- id: many-stub-sections
  name: Many tiny sections
  kind: structure
  description: Many small H2 sections with one code block each; "Every `##` section is substantial (not a one-block stub)."
  bad:
    - "## Downloading\n\n[One code block]\n\n## Opening\n\n[One code block]"
  detect: manual
  source:
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#section-structure
    - AI-Shipping-Labs/workshops-content/_docs/05-01-checklist.md

- id: prompt-construction-commentary
  name: Commentary on how a prompt was built
  kind: sentence-pattern
  description: Lead-ins that describe the prompt's properties or its effect on the agent instead of what we asked for.
  bad:
    - "Keep the prompt narrow so Claude does not reach for React or a component framework we do not need."
    - "I started with a prompt that names the destination clearly enough that the agent can make the architectural call."
  good:
    - "I don't want to memorize commands. Have Claude create the Makefile."
    - "In the first prompt we ask the agent to switch from FastAPI to Lambda."
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-03-clean-prompts.md#why-the-prompts-matter

- id: editor-voice-in-quoted-prompt
  name: Editorial additions to a quoted prompt
  kind: content
  description: Cleaned prompts must not add backticks, specifics or framing sentences the speaker did not say. "If it reads like an editor wrote it, cut further."
  bad:
    - "Framing sentences (\"One container, not two\")"
    - "Backticks around identifiers. The speaker did not dictate backticks."
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-03-clean-prompts.md#cleanup-recipe

- id: own-prose-over-speaker
  name: Writer's prose replacing the speaker's explanation
  kind: content
  description: '"Do not write your own prose when the speaker''s prose exists." Pull the explanation from the transcript with light cleanup.'
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#treat-the-transcript-as-input
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#transcript-accuracy

- id: coding-tool-called-agent
  name: Ambiguous "the agent"
  kind: word
  description: Calling the coding tool "the agent" when the workshop also builds an agent.
  bad:
    - "ask the agent to port the agent"
  good:
    - "Ask the AI assistant to port the agent"
  detect: manual
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#name-the-coding-tool-not-the-agent

- id: restating-readme
  name: Repeating points / restating the README
  kind: paragraph-pattern
  description: '"Say each point once, and don''t restate the README bullets in the page body." No calculation or explanation repeated on a page or across pages.'
  detect: llm-prompt
  source:
    - AI-Shipping-Labs/workshops-content/_docs/03-02-step-files.md#write-literal-english
    - AI-Shipping-Labs/workshops-content/_docs/04-02-fact-check.md

- id: walls-of-text
  name: Long paragraphs
  kind: paragraph-pattern
  description: '"Paragraphs are 2-4 sentences. No walls of text." About 40-60 words.'
  detect: stylint:paragraph-length
  source:
    - AI-Shipping-Labs/workshops-content/_docs/05-01-checklist.md
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#paragraph-length

- id: bare-urls-in-prose
  name: Bare URLs and weak link text
  kind: formatting
  description: Bare URLs in prose, "click here"/"link" text, URL-only code blocks.
  bad:
    - "click here"
    - "a code block that contains only a repo URL"
  detect: stylint:formatting
  source:
    - AI-Shipping-Labs/workshops-content/_docs/04-01-mechanical-style.md
    - AI-Shipping-Labs/workshops-content/_docs/ref-formatting.md#no-code-blocks-for-links
    - AI-Shipping-Labs/content/STYLING_GUIDE.md#links
```

## Data sources (raw -> edited pairs)

None of the AISL repos store raw transcripts. The pairs below exist as git history, as worked examples in the docs, or as transcript + published page.

- `AI-Shipping-Labs/workshops-content` git history: 27 "Polish <workshop> workshop: simplify pass" commits (one per workshop, before/after diff of the same page), plus 61 commits in total whose messages match polish / judgment / simplify / abstract-subject / noun-phrase / rhetoric / feedback / reword (`git log -i -E --grep=...`). Best pairs: `82c3b17` (abstract-subject), `8747bb9` and `4234121` (noun-phrase-smell + simplify), `e0de573`, `c4ad99a` (judgment + fact-check on PII workshop), `e2334a5` and `cc26f4f` (Alexey's inline editorial feedback across 5 workshops; the `origin/feedback` branch with the raw notes is deleted). Extract with `git show --word-diff=plain <sha>`.
- `AI-Shipping-Labs/workshops-content`: 32 workshops (`workshop.yaml`), 340 published markdown pages; 21 `workshop.yaml` files point to a YouTube recording, so raw transcript -> edited write-up pairs can be rebuilt by fetching the transcript (`_docs/01-01-collect.md`). Agent session logs (Claude Code / Codex JSONL) are the raw source for prompts, located with `scripts/find_session_logs.py`; not in the repo.
- `AI-Shipping-Labs/workshops-content/_docs/03-03-clean-prompts.md`: 3 raw dictated prompt -> cleaned prompt pairs (home-assignment brainstorm, notebook to FastAPI, vanilla-JS frontend).
- `AI-Shipping-Labs/workshops-content/_docs/02-03-facts-sheet.md`: described (not stored) glm-5.3-flash drafts of the Jev workshop with vs without a facts sheet.
- `AI-Shipping-Labs/content/STYLING_GUIDE.md`: 2 full-sentence before/after pairs (Tone section) plus the meta-commentary example.
- `AI-Shipping-Labs/content/events/recaps/`: 2 event recaps written from call transcripts (ai-dev-tools office hours sessions 1-2); transcripts live on the website (`Event.transcript_text` / S3), not in git.
- `AI-Shipping-Labs/website/_docs/landing-pages/README.md`: 3 shipped internal-copy sentences (bad only; the fixed copy is in current templates).
