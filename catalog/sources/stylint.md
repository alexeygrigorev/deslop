# stylint

Source: https://github.com/alexeygrigorev/stylint, cloned fresh on 2026-12-11 at `a73e486 2026-12-09` (HEAD of main). Alexey's markdown style linter for technical prose. Every rule lives in `stylint/patterns.py` (data and regexes), `stylint/rules/*.py` and `stylint/lint.py` (logic), `stylint/nlp.py` (`--nlp` passive voice), `stylint/slop.py` (`--slop` voi-slop-detect-380M), with human explanations in `stylint/explanations.py` (`stylint --explain <tag>`). Judgment-level tells live in `stylint/style_guide/*.md` and are printed with `stylint --prompt <name>` / `--style-guide <name>`.

Entries below were generated from the stylint modules themselves (regexes and hints are verbatim), with bad examples harvested by running stylint on every string literal in `tests/` and keeping the ones that make the rule fire. Dates come from `git log -S` on the rule key (first commit that introduced it). Rules present in the initial commit (8b96ea6, 2026-05-16) came from the earlier `check_style.py`.

## Measured findings and history

- Slop-detector ablation (research/slop-triggers/analysis.md, 2026-11-18, 57 Typefully posts, voi-slop-detect-380M): the trigger is register, not vocabulary. Phrase edits move the score by at most 0.01; contractions, bullets, title case, em dashes are noise. The biggest lever was the podcast-announcement template (+0.68: hook -> 'X joins the ... podcast to talk about' -> 'We will cover A, B, and C' -> 'Join us live on'). A balanced concessive hook ('can look impressive in a demo and still be hard to trust in production') scores ~0.997 regardless of topic words. Deleting self-comment meta-sentences gave the largest legitimate single-edit drops (-0.162, -0.061). Merging a two-sentence contrast into one semicolon sentence raised the score +0.142. Chat-style rewrite (guest line, `Topic:` line, questions, fragment CTA) dropped 0.999 -> 0.456. Nothing coherent approached the 0.10 gate; Alexey's own voice.md scores 0.989. Stylint finding count vs slop score r = -0.29: the two tools measure different things.
- That analysis drove commit d956a51 (2026-11-18): en-dash and emoji-bullet tags, the regex form of negative parallelism, 17 vocab soft tells added to the banned lists (tapestry, landscape, robust, seamless, unlock, empower, navigate, game-changer, deep dive, double-edged sword, treasure trove, testament to, bustling, in today's, paradigm, unleash, supercharge), and the announcement-register tag.
- Luna-100 calibration (research/luna-100, 2026-09-08): 100 AI drafts from Alexey's 50 Substack bodies. dense-paragraph-run fired on 62/78 dev + 17/19 reserved drafts vs 0/50 references; evaluative-framing on 6/78 vs 0/50. Median sentences per paragraph: 1 in references vs 4 in drafts; sentence length the same (14 words). Drafts had zero contractions. Broad bans on comparisons or demonstratives were rejected (references use them too); 'recurrence alone is insufficient evidence for a new banned phrase'.
- Alexey-voice pilot (research/alexey-voice): the most useful intervention was preserving the author's reasons for decisions in the brief; stylint 'did not detect missing meaning, unnecessary conclusions or instructions copied into prose'. Old synthetic corpus had 0% sentences over 25 words vs 8.33% in the archive.
- Reversals: 'ship' was banned 2026-07-13 (6f2d46a) and removed the same day (467c42c) as 'too common in DevOps context' (26 legitimate uses). The OS-signal exception for 'signal' was dropped 2026-09-28 (35dd71b). 'now-lets-close' was dropped as too noisy (225a8ed). The choppy-rhythm threshold was tiered after it undid the simplify pass (efa915b).
- Many 2026-07 bans came from 'author's inline feedback across workshops' (6f2d46a: harden, foreground, source of truth, audience member, live session). 2026-09-25 (a72c1d0) banned the idioms the simplify pass kept removing. 2026-12-09: 'evidence', 'honest', 'honestly'.

## Rule tags

One entry per tag in `stylint/tags.py` (65). Description and bad/good pairs come from `stylint/explanations.py`; extra bad examples are test strings that make the tag fire. Umbrella tags point to the sub-entries below.

~~~yaml
- id: bold
  name: "Bold markdown"
  kind: formatting
  description: "Bold markers (** or __) appear in prose. This house style does not use bold for emphasis; it relies on plain text and structure."
  bad:
    - "This is **very important**."
    - "Call __set_timeout__ here."
    - "This is **bold** text."
    - "I **built** this library to use in a notebook."
    - "I **like** this library because it works in my notebook."
  good:
    - "This is very important."
    - "Call `set_timeout` here."
  detect: stylint:bold
  pattern: "logic: \"**\" or \"__\" in the line (inline code stripped)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: italic
  name: "Italic markdown"
  kind: formatting
  description: "Italic markers (*text* or _text_) appear in prose. This house style does not use italics."
  bad:
    - "a *quick* note"
    - "the _first_ step"
    - "This is *italic* text."
  good:
    - "a quick note"
    - "the first step"
  detect: stylint:italic
  pattern: "(?<![\\w*])\\*[^*\\s][^*]*\\*(?![\\w*])|(?<![\\w_])_[^_\\s][^_]*_(?![\\w_])"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: tables
  name: "Markdown tables"
  kind: formatting
  description: "A line starting with | is a markdown table. Tables are not used in this house style."
  bad:
    - "| col | col |"
    - "Lead-in.\n\n| col1 | col2 |"
    - "| Layer | Tool |\n|---|---|\n| UI | Vercel |"
  good:
    - "Use a bullet list or a short prose paragraph."
  detect: stylint:tables
  pattern: "logic: line starts with \"|\""
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: hr
  name: "Horizontal rule"
  kind: formatting
  description: "A line that is just --- is a horizontal rule. Horizontal rules are not used; use a heading to separate sections."
  bad:
    - "---"
  good:
    - "## Next section"
  detect: stylint:hr
  pattern: "logic: line.strip() == \"---\""
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: em-dash
  name: "Em dash"
  kind: formatting
  description: "An em dash character appears in prose. Replace it with a hyphen. When two dashes bracket a parenthetical aside, split that into two sentences instead of re-bracketing with commas."
  bad:
    - "The model - a 384-dim embedder - runs on CPU."
  good:
    - "The model is a 384-dim embedder. It runs on CPU."
  detect: stylint:em-dash
  pattern: "—"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#formatting-choices ('One dash per sentence')"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md (Don't: 'Add em dashes')"
  notes: "The slop-trigger analysis notes the em dash is a regex hard tell; the model score is insensitive to it. Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: en-dash
  name: "En dash"
  kind: formatting
  description: "An en dash character (–) appears in prose. Replace it with a hyphen. The en dash is a hard tell for generated prose; write ranges with a plain hyphen ('10-20') or spell them out."
  bad:
    - "The workshop runs 2020–2024."
  good:
    - "The workshop runs 2020-2024, or 'from 2020 to 2024'."
  detect: stylint:en-dash
  pattern: "–"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#formatting-choices"
  notes: "Called a 'hard tell for generated prose'. Ported from the voi-slop-detect tell list; the detector model itself doesn't care about dashes (inserting an em dash moved the score -0.003). Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint)."

- id: double-hyphen
  name: "Double hyphen"
  kind: formatting
  description: "A double hyphen (--) appears in prose outside HTML comments or URLs. Use a single hyphen. When the double dash brackets a parenthetical aside, split into two sentences."
  bad:
    - "git commit --amend"
    - "The file - created last week - is missing."
    - ". stylint --prompt"
  good:
    - "git commit -amend"
    - "The file was created last week. It is missing."
  detect: stylint:double-hyphen
  pattern: "(?<![<!/])--(?![/>])"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: emoji-bullet
  name: "Emoji bullet"
  kind: formatting
  description: "A list item starts with an emoji instead of a plain marker. Emoji bullets are a soft tell for generated prose; use '-' or a numbered marker."
  bad:
    - "- 🚀 Fast setup"
  good:
    - "- Fast setup takes under a minute"
  detect: stylint:emoji-bullet
  pattern: "^\\s*(?:[-*]|\\d+\\.)\\s+[\\U0001F000-\\U0001FAFF\\u2600-\\u27BF\\u2B00-\\u2BFF\\uFE0F]"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#formatting-choices"
  notes: "voi-slop-detect soft tell 'emoji-bullet'. Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint)."

- id: dash-parenthetical
  name: "Dash-enclosed parenthetical"
  kind: sentence-pattern
  description: "A parenthetical aside is enclosed by single dashes (word - aside - word). Split it into two sentences or fold the aside into the main clause."
  bad:
    - "We use Redis - it is fast - for caching."
  good:
    - "We use Redis for caching because it is fast."
  detect: stylint:dash-parenthetical
  pattern: "[a-zA-Z]\\s+-\\s+.*?\\s+-\\s+[a-zA-Z]"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: smart-quotes
  name: "Smart quotes"
  kind: formatting
  description: "Curly/smart quote characters appear in the text. Use straight quotes instead."
  bad:
    - "It had a curly apostrophe."
    - "She used curly double quotes."
    - "1. 💡 Pick a topic"
    - "We use this — sometimes."
    - "The course runs 2020–2024."
  good:
    - "Use a straight apostrophe."
    - "She used straight quotes."
  detect: stylint:smart-quotes
  pattern: "[‘’“”]"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: quote-punctuation
  name: "Punctuation inside quotation marks"
  kind: formatting
  description: "A closing period or comma appears inside quotation marks. Use logical punctuation: keep the punctuation outside unless it is part of code or another verbatim block."
  bad:
    - "We call this \"spec-driven development.\""
    - "The answer is \"yes,\" but we still verify it."
    - "She said \"This is a complete sentence.\""
    - "I rejected \"The useful part is that I can resume the session.\""
  good:
    - "We call this \"spec-driven development\"."
    - "The answer is \"yes\", but we still verify it."
  detect: stylint:quote-punctuation
  pattern: "\"[^\"\\n]+(?P<punct>[.,])\""
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#punctuation-inside-quotes"
  notes: "Added 2026-07-31 (0465256). Added 2026-07-31 (0465256: Add logical quote punctuation rule)."

- id: backticks-in-link
  name: "Backticks inside link text"
  kind: formatting
  description: "Link text contains backticks, e.g. [`module`](url). Remove the backticks from the link text. This tag is off by default; enable it with --enable backticks-in-link."
  bad:
    - "See [`module`](https://example.com)."
    - "See [`module`](https://example.com) for details."
  good:
    - "See the module."
  detect: stylint:backticks-in-link
  pattern: "logic: a backtick inside the text of \\[([^\\]]+)\\]\\([^)]+\\) (off by default)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Off by default (DEFAULT_OFF_TAGS); enable with --enable backticks-in-link. Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: bare-url
  name: "Bare URL"
  kind: formatting
  description: "A raw http:// or https:// URL appears in prose (not inside HTML or a table cell). Wrap it in a markdown link."
  bad:
    - "See https://example.com for details."
    - "Read more at https://example.com here."
    - "See [the docs](https://Lovable.dev/Lovable-generates) for more.\n\nOpen https://example.com/Docker/runs today.\n\n<img alt=\"Docker runs\" src=\"x.png\">"
  good:
    - "See [the docs](https://example.com) for details."
  detect: stylint:bare-url
  pattern: "\\bhttps?://"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: angle-url
  name: "Angle-bracket URL"
  kind: formatting
  description: "A URL in angle brackets <https://...> appears in prose. This form is not used; wrap it in a markdown link instead."
  bad:
    - "Open <https://example.com>."
  good:
    - "Open [example.com](https://example.com)."
  detect: stylint:angle-url
  pattern: "<https?://"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: frontmatter-blank
  name: "Missing blank line after frontmatter"
  kind: formatting
  description: "The closing --- of the YAML frontmatter is immediately followed by body text with no blank line between them. Insert a blank line."
  bad:
    - "---\\ntitle: X\\n---\\nSome text."
    - "---\ntitle: x\ncontent_id: a\n---\nBody starts immediately."
  good:
    - "---\\ntitle: X\\n---\\n\\nSome text."
  detect: stylint:frontmatter-blank
  pattern: "logic: closing --- of frontmatter followed directly by body text"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: blockquote-long
  name: "Blockquote too long"
  kind: formatting
  description: "A blockquote spans more than 3 lines. Rework it into prose or a subsection."
  bad:
    - "> A long quote spanning several lines..."
    - "Intro sentence.\n\n> One quoted line.\n> Two quoted lines.\n> Three quoted lines.\n> Four quoted lines."
  good:
    - "Summarise the quote in a sentence or two of your own prose."
  detect: stylint:blockquote-long
  pattern: "logic: blockquote longer than 3 lines"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: heading-question-word
  name: "Question-word heading"
  kind: structure
  description: "A heading starts with a question word (Why, How, What, When, Where, Which, Who). Use a statement heading instead. 'How it works' is an allowed exception."
  bad:
    - "## Why we need search"
    - "## How retrieval works"
    - "## Why this matters\n\nSome prose here."
  good:
    - "## Search requirements"
    - "## How it works"
  detect: stylint:heading-question-word
  pattern: "^#{1,6}\\s+(Why|How|What|When|Where|Which|Who)\\b  (allowlist: 'how it works')"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: heading-question-mark
  name: "Heading ends with a question mark"
  kind: structure
  description: "A heading ends with '?'. Use a statement instead."
  bad:
    - "## What is RAG?"
  good:
    - "## What RAG is"
  detect: stylint:heading-question-mark
  pattern: "^#{1,6}\\s+.*\\?\\s*$"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: heading-too-deep
  name: "Heading too deep"
  kind: structure
  description: "A heading at depth ### or deeper appears. Flatten the structure to use at most ## headings."
  bad:
    - "### Sub-detail"
    - "## Section\n\nLead-in.\n\n### subsection\n\nMore prose here."
  good:
    - "## Detail"
  detect: stylint:heading-too-deep
  pattern: "^#{3,}\\s"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: lazy-heading
  name: "Lazy 'The <abstract noun>' heading"
  kind: structure
  description: "A heading opens with 'The' and contains a vague abstract noun (problem, issue, challenge, solution, goal, idea, etc.). Name what the section is actually about."
  bad:
    - "## The problem"
    - "## The big idea"
  good:
    - "## Why the API times out"
    - "## Semantic search with embeddings"
  detect: stylint:lazy-heading
  pattern: "^#{1,6}\\s+The\\s+.*?\\b(?:problem|issue|challenge|solution|goal|idea|reason|answer|catch|fix|approach|trick|concept|point|result|way|story|principle|takeaway|insight|lesson)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: heading-about
  name: "Heading starts with 'About'"
  kind: structure
  description: "A heading opens with 'About'. It announces the topic instead of naming what the section says. Name the content directly."
  bad:
    - "## About GitHub Codespaces"
    - "## About the dataset"
    - "## About GitHub Codespaces\n\nSome prose here."
  good:
    - "## GitHub Codespaces"
    - "## The FAQ dataset"
  detect: stylint:heading-about
  pattern: "^#{1,6}\\s+About\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-09-28 (ebfee5d). Added 2026-09-28 (ebfee5d: Add heading-about rule: flag headings that start with About)."

- id: code-no-lang
  name: "Code block missing language tag"
  kind: formatting
  description: "A code fence has no language tag after the backticks. Add one so syntax highlighting works (```python, ```bash, ...)."
  bad:
    - "```"
    - "Lead-in prose.\n\n```\nprint('hi')\n```"
    - "````md\n```python\nNot prose.\n```\n````\n\nI wrote it."
  good:
    - "```python"
  detect: stylint:code-no-lang
  pattern: "logic: opening ``` fence with no language tag"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: code-too-long
  name: "Code block too long"
  kind: formatting
  description: "A code block has more than 40 lines. Split it with prose so the reader can follow the explanation between chunks."
  bad:
    - "# a 50-line block with no breaks"
  good:
    - "Split into two blocks with a sentence between them."
  detect: stylint:code-too-long
  pattern: "logic: code block longer than 40 lines (mermaid exempt)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: code-prompt
  name: "Shell prompt marker in code"
  kind: formatting
  description: "A line in a shell code block starts with '$ ', copying the terminal prompt. Remove the prompt marker."
  bad:
    - "$ pip install stylint"
    - "Run the command:\n\n```bash\n$ npm run fetch-faq\n```"
  good:
    - "pip install stylint"
  detect: stylint:code-prompt
  pattern: "logic: line in a bash/sh/shell/zsh/console block starts with \"$ \""
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#code-blocks"
  notes: "Added 2026-07-07 (7332303: Add --fix for contractions, split-point suggestions, ban trapped)."

- id: consecutive-code
  name: "Consecutive code blocks"
  kind: structure
  description: "Two code blocks appear with no prose between them. Add an introducing sentence between them."
  bad:
    - "```python\\n...\\n```\\n```bash\\n...\\n```"
    - "Lead-in prose.\n\n```python\nprint('a')\n```\n\n```python\nprint('b')\n```"
    - "## Section\n\nIntro prose.\n\n```python\nprint('a')\n```\n\n```python\nprint('b')\n```"
  good:
    - "```python\\n...\\n```\\nRun it with:\\n```bash\\n...\\n```"
  detect: stylint:consecutive-code
  pattern: "logic: two code blocks with no prose between them"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: lead-in
  name: "Code or list missing a lead-in"
  kind: structure
  description: "A code block or list appears right after a heading or another structural block with no introducing sentence. Add a lead-in sentence. Also fires when a lead-in starts with 'This is' before a code block."
  bad:
    - "## Setup\\n```"
    - "This is how we do it:\\n```"
    - "## Section\n\n```python\nprint('hi')\n```"
    - "## Section\n\n- first item\n- second item"
    - "## Section\n\nThis is the agent loop:\n\n```python\nprint('hi')\n```"
  good:
    - "## Setup\\nInstall the package first:\\n```"
    - "Run the command:\\n```"
  detect: stylint:lead-in
  pattern: "logic: code block or list directly after a heading or another block with no introducing sentence; also a code lead-in matching ^This is\\b.*:\\s*$"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: lead-in-multi
  name: "Multi-sentence lead-in before a block"
  kind: structure
  description: "A paragraph that ends with ':' has multiple sentences and then introduces a list or code block. Make the lead-in (the sentence with the colon) its own one-sentence paragraph."
  bad:
    - "We need two things. First the data. Then the model:\\n- item"
  good:
    - "We need two things:\\n- item"
  detect: stylint:lead-in-multi
  pattern: "logic: multi-sentence paragraph ending in ':' right before a list or code block"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (225a8ed: Drop now-lets-close rule (too noisy); add now-lets-combo for 'Now let's' / 'Let's now' redundant pairs; add lead-in-multi rule for multi-sentence colon paragraphs before lists/code)."

- id: chained-get
  name: "Chained .get().get() in code"
  kind: content
  description: "Python example code chains .get(...).get(...). Access known keys directly so the example is clear."
  bad:
    - "cfg.get('a').get('b')"
  good:
    - "cfg['a']['b']"
  detect: stylint:chained-get
  pattern: "\\.get\\([^)]*\\)\\.get\\("
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/code-style.md"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: double-blank
  name: "Double blank line in code"
  kind: formatting
  description: "Two consecutive blank lines appear inside a code block. Use one blank line between definitions."
  bad:
    - "def a():\\n\\n\\n    pass"
  good:
    - "def a():\\n\\n    pass"
  detect: stylint:double-blank
  pattern: "logic: two consecutive blank lines inside a Python code block"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: banned-word
  name: "Banned word"
  kind: word
  description: "A single banned word appears in prose (delve, crucial, leverage, showcase, very, really, etc.). The full list is maintained in patterns.py (BANNED_WORDS); the message names the specific word and gives a replacement. Some words have technical exceptions (e.g. 'shape' for NumPy arrays) that suppress the finding."
  bad:
    - "We delve into the details."
    - "This is a very important feature."
  good:
    - "We dig into the details."
    - "This is an important feature."
  detect: stylint:banned-word
  pattern: "umbrella over BANNED_WORDS: \\b<word><suffix>\\b, case-insensitive, with per-word exception contexts (see word entries)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: banned-phrase
  name: "Banned phrase"
  kind: phrase
  description: "A banned multi-word phrase or phrasing family appears in prose (in order to, at this point, reference implementation, close the loop, rough edges, etc.). The full list lives in patterns.py (BANNED_PHRASES and BANNED_PHRASE_PATTERNS); the message names the specific phrase and gives a fix. Regex-based phrase patterns also fire here."
  bad:
    - "In order to run it, use uv."
    - "There are some rough edges."
  good:
    - "To run it, use uv."
    - "There are a few limitations."
  detect: stylint:banned-phrase
  pattern: "umbrella over BANNED_PHRASES (case-insensitive substring) and BANNED_PHRASE_PATTERNS (regex), also checked across wrapped lines (see phrase entries)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: banned-opener
  name: "Banned sentence opener"
  kind: word
  description: "A sentence starts with a transition filler word: Additionally, Moreover, Furthermore, Notably, Importantly, or Consequently. Drop it or rewrite the transition."
  bad:
    - "Additionally, we add a cache."
    - "Moreover, the API is fast."
  good:
    - "We also add a cache."
    - "The API is also fast."
  detect: stylint:banned-opener
  pattern: "^(?:[-*]\\s+|\\d+\\.\\s+)?(Additionally|Moreover|Furthermore|Notably|Importantly|Consequently)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: abstract-subject
  name: "Abstract noun as the subject/actor"
  kind: sentence-pattern
  description: "An abstract noun or content noun sits as the grammatical subject of a claim, as if the document or an abstraction could act on its own. The fix is to recast with a real actor (we/you) or to name the concrete code/output. This is an umbrella tag: several specific patterns feed into it, and the message names which one fired."
  bad:
    - "This workshop turns theory into practice."
    - "The result is a JSON file with the embeddings."
    - "The work splits itself into two parts."
    - "The growth followed shortly."
  good:
    - "We turn theory into practice in this workshop."
    - "The command writes a JSON file with the embeddings."
    - "We split the work into two parts."
    - "Subscribers grew 9% that week because the post went viral."
  detect: stylint:abstract-subject
  pattern: "umbrella over the BANNED_PHRASE_PATTERNS labels in ABSTRACT_SUBJECT_LABELS (see entries marked stylint:abstract-subject)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Specific patterns under this tag: abstract subject splits itself, content as actor, folder/file as actor, the/a ... aim is, the/a ... fix is, the/a ... flow is, the/a ... followed, the/a ... hurdle is, the/a ... option is, the/a ... pattern is, the/a ... result is, the/a ... setup is. Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: third-person
  name: "Third-person self-reference"
  kind: register
  description: "The author's name (set via --author-name, default 'Alexey') appears in prose, reading as a third-person reference to oneself. Use first person. Pass --author-name '' to disable."
  bad:
    - "Alexey shows how to build this."
    - ", 1 file, author: Alexey)"
    - "Alexey dropped a database."
    - "Then Alexey opens the file."
  good:
    - "I show how to build this."
  detect: stylint:third-person
  pattern: "logic: author name (default 'Alexey') appears outside double quotes"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules ('Do not refer to yourself by name')"
  notes: "Most frequent finding on the 57-post corpus after bare-url, contraction and prose-question (25 hits). Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: anaphoric-no
  name: "'No X, no Y' anaphoric fragment"
  kind: sentence-pattern
  description: "A verbless 'No X, no Y' rhetorical fragment appears (including the 'There's no X, no Y' dodge). Describe what is actually happening instead. Do not just prepend 'There's' - that satisfies the regex without adding information."
  bad:
    - "No frameworks, no magic - just Python."
    - "There's no server, no cost."
  good:
    - "We use plain Python with no frameworks."
    - "It runs without a server, so there is no cost."
  detect: stylint:anaphoric-no
  pattern: "(?:^|[.!?]\\s+)(?:There(?:'s|\\s+is|\\s+are)\\s+no|No)\\s+\\w+(?:\\s+\\w+){0,2},\\s+no\\s+\\w+"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: semicolon
  name: "Semicolon in prose"
  kind: formatting
  description: "A semicolon appears in prose. Use two sentences instead."
  bad:
    - "It is fast; it is also cheap."
    - "Create a workshop folder with one markdown page; return (root, page)."
    - "The tagger needs nltk AND its downloaded data; mirror the CLI's\n    warm-up so the tests skip cleanly when either is missing."
  good:
    - "It is fast. It is also cheap."
  detect: stylint:semicolon
  pattern: "logic: \";\" in prose"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: cleft
  name: "Cleft construction"
  kind: sentence-pattern
  description: "A cleft construction appears: 'This is what X is about' or 'X is what made it Y'. State directly what X does or what the cause is."
  bad:
    - "This is what the workshop is about."
    - "Honesty is what made it work."
    - "Consistency is what made it useful."
    - "This is where RAG helps the most for library docs."
    - "You can pick any topic. What matters is that you narrow the field."
  good:
    - "The workshop covers semantic search."
    - "The honest tone earned the goodwill."
  detect: stylint:cleft
  pattern: "umbrella: THIS_IS_WHAT_ABOUT_RE, PSEUDO_CLEFT_MADE_RE, EXTRA_CLEFT_RES (see cleft-* entries)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md#what-to-fix (item 2)"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#write-for-readers-whose-first-language-may-not-be-english"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: gerund-opener
  name: "Gerund / participial opener"
  kind: sentence-pattern
  description: "A sentence opens with an -ing participial phrase followed by a comma and a new subject (e.g. 'Reading through it, I noticed...'). Rewrite so the -ing word is not a dangling participle."
  bad:
    - "Looking at the output, we see an error."
    - "Parsing the data, a bug appeared."
    - "Reading through it, I see X"
    - "Reading this, we see the point."
    - "Reading through it, I see the bug."
  good:
    - "The output shows an error."
    - "While parsing the data, we found a bug."
  detect: stylint:gerund-opener
  pattern: "^([A-Z][a-z]{3,}ing)\\b[^.!?]{0,150},\\s+(?:I|we|you|they|he|she|it|the|a|an|this|that|these|those)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: past-tense-fragment
  name: "Subjectless past-tense fragment"
  kind: sentence-pattern
  description: "A sentence starts with a past-tense action verb or participle with no subject (like a commit message: 'Ran the workshop.', 'Added tests.'). Add the actor ('I ran...', 'we add...'), rewrite in present tense, or restructure the participle clause."
  bad:
    - "Ran the workshop last week."
    - "Added tests for the parser."
  good:
    - "I ran the workshop last week."
    - "We add tests for the parser."
  detect: stylint:past-tense-fragment
  pattern: "(?:^|[.!?]\\s+)([A-Za-z][A-Za-z-]{2,}ed|ran|built|wrote|made|got|took|sent|found|kept|left|met|paid|held|told|drew|grew|knew|threw|flew|drove|broke|spoke|chose)\\s+(?!when\\b|while\\b|because\\b|if\\b|that\\b|which\\b)[a-zA-Z0-9`][^.!?\\n]{0,120}[.!?]?"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: paragraph-too-long
  name: "Paragraph too long"
  kind: paragraph-pattern
  description: "A paragraph has more than 5 sentences. Split it into 2-4 sentence paragraphs."
  bad:
    - "A six-sentence paragraph..."
  good:
    - "Split into two three-sentence paragraphs."
  detect: stylint:paragraph-too-long
  pattern: "logic: paragraph with more than 5 sentences"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: long-sentence
  name: "Sentence too long"
  kind: sentence-pattern
  description: "A sentence has more than 25 words and no commas. Fix: (1) split ONCE at a natural boundary into two sentences, not many short ones; (2) drop filler words; (3) convert to a list if there is embedded enumeration."
  bad:
    - "A 30-word sentence with no commas that runs on and on..."
  good:
    - "Split it once into two sentences at a natural boundary."
  detect: stylint:long-sentence
  pattern: "logic: sentence longer than 25 words without commas"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Cap set at 25, not 20: a tighter cap pushes authors to chop flowing sentences into staccato fragments. Alexey's archive has 8.33% sentences over 25 words vs 0% in the old synthetic corpus. Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: long-list-likely
  name: "Long sentence that looks like a list"
  kind: sentence-pattern
  description: "A sentence is over 25 words with multiple commas, and the commas look like enumeration (a colon or 'and X' closer is present). Convert the items to a bullet list. Use the parallel-completion test: if you can write one lead-in that all the commas finish, it is a bullet list."
  bad:
    - "We use numpy, pandas, scikit-learn, and matplotlib for the pipeline."
    - "The course covers a fairly wide range of related technologies all across the upcoming year, spanning several different ecosystems: MongoDB, Comet, Opik, Unsloth, ScyllaDB and ZenML."
  good:
    - "We use these libraries:\\n- numpy\\n- pandas\\n- scikit-learn\\n- matplotlib"
  detect: stylint:long-list-likely
  pattern: "logic: >25 words and >3 commas, classifier sees enumeration (COLON_BEFORE_COMMAS_RE :\\s+[^,.;:!?\\n]+, or TERMINAL_AND_OR_RE ,\\s+(?:and|or)\\s+[A-Za-z][^.!?\\n]*[.!?]?\\s*$)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (030e0eb: Split long-and-commas into long-list-likely + long-clause-likely)."

- id: long-clause-likely
  name: "Long sentence with clause-boundary commas"
  kind: sentence-pattern
  description: "A sentence is over 25 words with multiple commas, but the commas look like clause boundaries (subordinating conjunction, chain of actions, or mixed subjects). Fix: make ONE split at a natural clause boundary into two sentences. Do NOT chop into many short fragments (that trips choppy-rhythm) and do NOT convert to bullets (that would break the meaning)."
  bad:
    - "When the request arrives, the handler reads the body, which contains the query, and passes it to the retriever, that then searches."
    - "For each query, it calls the SearchAPI to retrieve search results, detects whether an AI Overview is present, extracts the cited domains, and checks whether the user's brand appears."
    - "Claude carefully segmented the original input image into many smaller individual pieces, converted each piece on its own, then assembled the final result, which Codex later refined even further."
  good:
    - "When the request arrives, the handler reads the body, which contains the query. It passes the query to the retriever, which then searches."
  detect: stylint:long-clause-likely
  pattern: "logic: >25 words with commas, classifier sees clause boundaries (CLAUSE_MARKER_RE ,\\s+(?:which|that|who|whom|whose|while|though|although|because|since|but|however|so|when|if|then|after|before|where|whereas)\\b, ACTION_CHAIN_RE, IRREGULAR_PAST_RE)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (030e0eb: Split long-and-commas into long-list-likely + long-clause-likely)."

- id: many-commas
  name: "Too many commas"
  kind: sentence-pattern
  description: "A sentence has more than 3 commas (but is not over the word limit). Fix: convert to a bullet list, or split into shorter sentences."
  bad:
    - "We install Python, set up venv, add dependencies, and run the tests."
    - "The library handles a wide range of common file types like CSV, Parquet, JSON, Avro, and others."
  good:
    - "We do four things:\\n- install Python\\n- set up venv\\n- add dependencies\\n- run the tests"
  detect: stylint:many-commas
  pattern: "logic: more than 3 commas in a sentence"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: colon-inline
  name: "Colon-introduced inline list"
  kind: sentence-pattern
  description: "A sentence uses a colon to introduce an inline run of 3+ items closed with and/or (the colon signals enumeration intent, so the items should be bullets). Fix: convert to bullets, drop the colon, or split the sentence."
  bad:
    - "We use these tools: numpy, pandas, and matplotlib."
    - "Rules mined from the workshop simplify pass: idioms, clefts, meta\nnarration, and fixes for the contraction and choppy-rhythm false positives."
  good:
    - "We use these tools:\\n- numpy\\n- pandas\\n- matplotlib"
  detect: stylint:colon-inline
  pattern: ":\\s+(?:[^,.;:!?\\n]+,\\s+){2,}(?:and|or)\\s+[^.!?\\n]+[.!?]?\\s*$"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: parallel-sentences
  name: "Parallel sentence openers"
  kind: paragraph-pattern
  description: "Three or more consecutive sentences start with the same two-word opener. That reads as a list written in prose. Fix: convert to a bullet list, or vary the openers if the items are not really parallel."
  bad:
    - "We install Python. We set up venv. We add dependencies."
  good:
    - "We do three things:\\n- install Python\\n- set up venv\\n- add dependencies"
  detect: stylint:parallel-sentences
  pattern: "logic: 3+ consecutive sentences sharing the same two-word opener"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: choppy-rhythm
  name: "Choppy rhythm"
  kind: paragraph-pattern
  description: "Three or more consecutive short sentences (9 words or fewer each), or two very short ones (6 words or fewer each), read as staccato. Also fires when a single very short sentence (4 words or fewer) sits right before a longer one and is too small to stand alone. Fix: combine them with a conjunction or restructure as a single longer sentence."
  bad:
    - "Retrieval becomes semantic. The data moves somewhere it survives restarts."
    - "One. Two."
  good:
    - "Retrieval becomes semantic, and the data moves to a store that survives restarts."
  detect: stylint:choppy-rhythm
  pattern: "logic: 3+ consecutive sentences of <=9 words, or 2 of <=6 words, or one <=4-word sentence before a longer one"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Tiered threshold since 2026-09-25 (efa915b): flagging every pair of <=9-word sentences hit plain one-idea-per-sentence prose and undid the simplify pass. Added 2026-05-17 (4959745: Add repeated-and (polysyndeton) and choppy-rhythm rules; ban 'non-negotiable')."

- id: label-fragment
  name: "Verbless label fragment"
  kind: sentence-pattern
  description: "A short verbless noun phrase or wh-fragment is used as a label or lead-in, terminated by a period ('The goal behind it.', 'Why not Postgres.'). It carries no subject and verb, so the idea is lost. Fix: fold it into the next sentence, or drop the label and state the point directly. Do not just swap the period for a colon (that is the label-colon pattern). Concrete proper-noun labels ('Railway.') are fine."
  bad:
    - "The goal behind it. I did not want to pay for a server."
    - "Why not Postgres. The hosts I looked at..."
    - "The catch. Free tiers drop the database once the trial ends."
    - "Why not Postgres. The hosts I looked at only run it on a trial."
    - "What now. We move the data to a store that survives restarts."
  good:
    - "The goal behind it was to avoid paying for an idle server."
    - "Why not Postgres: the hosts I looked at were too expensive."
  detect: stylint:label-fragment
  pattern: "logic: sentence of <=6 words, starts with a determiner + abstract noun (FRAGMENT_ABSTRACT_NOUNS) or a wh-word, and has no verb token"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: contraction
  name: "Expanded form should be a contraction"
  kind: register
  description: "An expanded form appears that should be contracted in this voice (it is becomes it's, do not becomes don't, we will becomes we'll, etc.). The voice uses contractions. Skip only at the end of a sentence, when 'will' is the final word before a list-introducing colon, or for deliberate emphasis."
  bad:
    - "It is a feature."
    - "We will add tests."
    - "Do not use bold."
    - "does not exist"
    - "It is that simple."
  good:
    - "It's a feature."
    - "We'll add tests."
    - "Don't use bold."
  detect: stylint:contraction
  pattern: "CONTRACTION_RES: \\bit is\\b->it's, \\bthat is\\b->that's, \\bthere is\\b->there's, \\bhere is\\b->here's, \\bwhat is\\b->what's, \\bwho is\\b->who's, \\bhe is\\b->he's, \\bshe is\\b->she's, \\bI am\\b->I'm, \\bwe are\\b->we're, \\byou are\\b->you're, \\bthey are\\b->they're, \\bwe will\\b->we'll, \\byou will\\b->you'll, \\bI will\\b->I'll, \\bthey will\\b->they'll, \\blet us\\b->let's, \\bdo not\\b->don't, \\bdoes not\\b->doesn't, \\bdid not\\b->didn't, \\bis not\\b->isn't, \\bare not\\b->aren't, \\bwas not\\b->wasn't, \\bwere not\\b->weren't, \\bcannot\\b->can't, \\bcan not\\b->can't, \\bwill not\\b->won't, \\bwould not\\b->wouldn't, \\bshould not\\b->shouldn't, \\bcould not\\b->couldn't, \\bhas not\\b->hasn't, \\bhave not\\b->haven't, \\bhad not\\b->hadn't"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules"
  notes: "The voice mandates contractions. Measured on voi-slop-detect: expanding contractions moves the score by noise (median +0.02). Luna drafts had zero contractions per 1,000 words vs 6.2 in Alexey's references; after revision 5.2. Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: count-list
  name: "Count-announced list in prose"
  kind: paragraph-pattern
  description: "The opening sentence announces a count of items ('two things', 'three reasons') and the paragraph then enumerates them across following sentences. That is a list. Fix: convert the items to a bullet list and drop the count."
  bad:
    - "There are two things to change. First, we swap the model. Second, we add a cache."
    - "We make a few changes. Retrieval becomes semantic. The data moves to Turso."
    - "We want to change two things here. Search is keyword only. The index lives in memory."
    - "There are three reasons for this. The first is cost. The second is speed. The third is scale."
  good:
    - "We change two things:\\n- swap the model\\n- add a cache"
  detect: stylint:count-list
  pattern: "\\b(?:one|two|three|four|five|six|seven|eight|nine|ten|a\\s+few|a\\s+couple\\s+of|a\\s+number\\s+of|several|\\d+)\\s+(?:[a-z]+\\s+){0,2}(?:things?|reasons?|points?|changes?|steps?|options?|ways?|problems?|issues?|parts?|items?|factors?|differences?|benefits?|advantages?|approaches?|choices?|properties?|aspects?|areas?|categories?|kinds?|types?|examples?|tasks?|goals?|rules?|process(?:es)?|stages?|phases?|components?|pieces?)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions ('Bare counts as list lead-ins: Two reasons:, Three things:')"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: flat-definition
  name: "Flat copular definition"
  kind: sentence-pattern
  description: "A sentence opens with 'The/Its/Our <noun> is a/an/the ...' or 'This is a ...' that just equates the subject with a category. It reads as dull and formal. Prefer active voice or lead with the thing itself: 'We use X', 'X does Y'."
  bad:
    - "The model is a 384-dim embedder."
    - "This is a check for passive voice."
    - "Its configuration is the shared settings module."
    - "The data is a file, not a running server you rent."
    - "The main difference is the type of code FDEs write."
  good:
    - "We use a 384-dim embedder."
    - "This checks for passive voice."
  detect: stylint:flat-definition
  pattern: "(?:^|[.!?]\\s+)(?:The|Its|Our|Their|This|That|These|Those)\\s+(?:[A-Za-z][\\w-]*\\s+){1,4}(?:is|are)\\s*(?:,\\s*)?(?:an?|the)\\b(?!\\s+(?:same|best|only|first|second|third|last|latest|next|right|wrong|opposite|case|point|default|norm)\\b)   |   (?:^|[.!?]\\s+)(?:This|That|These|Those)\\s+(?:is|are)\\s+(?:not\\s+)?an?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: short-list-period
  name: "Short list item ends with a period"
  kind: formatting
  description: "A list that is mostly one- or two-word items has periods at the end of the short items. Drop periods from mostly one- or two-word lists."
  bad:
    - "- Python.\\n- pip."
    - "Tools:\n\n- ChatGPT.\n- Claude.\n- GitHub Copilot.\n- Cursor."
  good:
    - "- Python\\n- pip"
  detect: stylint:short-list-period
  pattern: "logic: list of mostly one- or two-word items whose short items end with a period"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-06-10 (812654d: Add --nlp passive-voice check; ban 'close the loop' and 'rough/sharp edges')."

- id: label-colon
  name: "Label-colon pattern"
  kind: sentence-pattern
  description: "A paragraph or line opens with a label-colon pattern ('The problem: ...', 'Goal: ...', 'What we want: ...', or a short 2-3 word label line). Use colons only to introduce lists or code blocks, not to label a chunk of prose. Fix: drop the label and state the point directly. 'Note:' and 'Important:' are exempt callouts."
  bad:
    - "The problem: the API times out."
    - "Rule of thumb:"
    - "Next: fix the findings above"
    - "Next: fix the findings above and re-run this check."
    - "Not done yet: the static check covers mechanical rules only."
  good:
    - "The API times out."
    - "State the rule directly."
  detect: stylint:label-colon
  pattern: "^(?:The\\s+)?[A-Z][a-zA-Z]+(?:\\s+[A-Za-z]+){0,2}:\\s+\\w+\\s+\\w   |   ^[A-Z][A-Za-z'-]+(?:\\s+[A-Za-z][A-Za-z'-]+){1,2}:\\s*$  (exempt: Note:, Important:, Video:, Code:)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Requires 2+ words after the colon so 'Code: [link]' doesn't trip (1b9ebe3). Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: meta-framing
  name: "Meta-framing"
  kind: sentence-pattern
  description: "A sentence uses the '[The/A/Another] <abstract noun> [of X] is that <claim>' frame. The writer announces the shape of the claim ('here comes an advantage / limitation / insight') instead of just stating it. Fix: drop the framing noun phrase and lead with the actual claim."
  bad:
    - "A big advantage of Recorder is that it keeps recording."
    - "The main limitation is that it needs a GPU."
    - "An advantage of the approach is that you can iterate quickly."
    - "A big advantage of Recorder is that it keeps recording in the background."
    - "The thing is that I have not tested it yet."
  good:
    - "Recorder keeps recording."
    - "It needs a GPU."
  detect: stylint:meta-framing
  pattern: "(?i)\\b(?:the|a|an|another|one)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}(?:advantage|disadvantage|benefit|drawback|downside|upside|limitation|restriction|constraint|problem|issue|challenge|catch|gotcha|point|idea|insight|takeaway|lesson|trick|secret|magic|beauty|strength|elegance|simplicity|power|value|virtue|principle|intent|goal|reason|motivation|rationale|difference|distinction|hope|fear|fact|truth|reality|thing|key|core|gist|crux|essence)(?:\\s+(?:of|about|with|between|to|for|behind)\\s+\\S+(?:\\s+\\S+){0,4})?\\s+is\\s+that\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-17 (35b5db8: Add meta-framing rule: catch '[The/A/Another] <noun> [of X] is that <claim>')."

- id: question-opener
  name: "Paragraph opens with a question"
  kind: paragraph-pattern
  description: "A paragraph opens with a rhetorical question ('Why do we need search?'). Fix: drop the question and lead with the substantive claim, or rewrite the answer as the opening sentence."
  bad:
    - "Why do we need search? Because users ask in many ways."
    - "How do we wait for one async call?"
    - "Which skills stay human, and why does it matter?"
  good:
    - "We need search because users ask in many ways."
  detect: stylint:question-opener
  pattern: "^(?:Why|How|What|When|Where|Which|Who|Is|Are|Can|Could|Should|Will|Would|Do|Does|Did)\\b[^.!?\\n]*\\?"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md ('rhetorical questions used as hooks')"
  notes: "Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: prose-question
  name: "Question mark in prose"
  kind: sentence-pattern
  description: "A question mark appears in prose outside a Q&A section. In technical docs, use questions only in Q&A sections. Rewrite as a direct statement, move it under a Q&A heading, or ignore 'prose-question' for a real Q&A file."
  bad:
    - "Did the build pass?"
    - "We need to decide this first. How do we wait for one async call?"
    - "Question? Exclaim! Statement."
    - "How do we wait for one async call?"
  good:
    - "The build passed."
  detect: stylint:prose-question
  pattern: "logic: \"?\" in a paragraph outside double quotes, outside Q&A sections/pages"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-24 (d642cae: Add stricter prose style rules)."

- id: repeated-and
  name: "Polysyndetic 'and' chain"
  kind: phrase
  description: "Three or more items are joined by repeated 'and' instead of commas ('Claude Code and Codex and OpenCode'). Use the oxford comma form. Keep the repeated 'and' only when the rhythm is intentional (rare)."
  bad:
    - "Claude Code and Codex and OpenCode all work."
    - "We cover Groq and Z.ai and Gemini."
    - "Lions and tigers and bears were everywhere."
    - "I use Claude Code and Codex and OpenCode every day."
  good:
    - "Claude Code, Codex, and OpenCode all work."
  detect: stylint:repeated-and
  pattern: "(?:\\b[A-Za-z][\\w.]*(?:\\s+[A-Za-z][\\w.]*){0,3}\\s+and\\s+){2,}[A-Za-z][\\w.]*(?:\\s+[A-Za-z][\\w.]*){0,3}\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Added 2026-05-17 (4959745: Add repeated-and (polysyndeton) and choppy-rhythm rules; ban 'non-negotiable')."

- id: evaluative-framing
  name: "Evaluative lead-in"
  kind: sentence-pattern
  description: "A sentence begins with a vague evaluation such as 'The useful part is' or 'That was the point'. State the concrete action or consequence, and delete a recap that repeats the preceding explanation."
  bad:
    - "The useful part is that I can resume the session."
    - "That was the lesson: save the baseline before editing."
    - "That's the main lesson I took from the exercise."
    - "For me, the interesting part is that I can read the implementation."
    - "The important part for me was the saved baseline."
  good:
    - "I can resume the session after reconnecting."
    - "I save the baseline before editing."
  detect: stylint:evaluative-framing
  pattern: "^(?:For\\s+(?:me|us),\\s+)?(?:The\\s+(?:important|useful|interesting|practical)\\s+part(?:\\s+(?:for\\s+(?:me|us)|here))?\\s+(?:is|was)\\b|(?:This|That|It)(?:\\s+(?:is|was)|['’]s)\\s+the\\s+(?:(?:main|useful|important|practical|real)\\s+)?(?:point|lesson|takeaway)\\b)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#correct-the-habits-the-checker-cannot-settle"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md"
  notes: "Calibrated against Alexey's published article bodies and Luna drafts. This is a house-style preference, not an AI detector. Exact quotations and code are excluded. Ordinary distinctions such as 'the main difference' and concrete reasons are not banned. Calibrated on Luna-100: 6/78 development AI drafts, 0/19 reserved, 0/50 references. A house-style preference, not an AI detector. 'The main difference' and 'The valuable part' are deliberately not flagged. Added 2026-09-08 (743afdd: Add calibrated voice lint rules)."

- id: dense-paragraph-run
  name: "Run of dense paragraphs"
  kind: paragraph-pattern
  description: "Four or more consecutive prose paragraphs each have at least three sentences and 50 words. This recurring generated shape is denser than the author's reference articles. A structural block ends the run."
  bad:
    - "Four adjacent paragraphs each combine a need, an action and a result."
  good:
    - "Separate the need from the action where the topic changes; keep the result with the sentence it explains."
  detect: stylint:dense-paragraph-run
  pattern: "logic: 4+ consecutive paragraphs each with >=3 sentences and >=50 words"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#keep-the-rhythm-flexible"
  notes: "One finding covers a whole run. This does not ban an individual long paragraph or impose a sentence-length target. Don't add filler or decorative headings, and don't delete facts to satisfy the check. Calibrated on the Luna-100 experiment: fired on 62/78 development and 17/19 reserved AI drafts vs 0/50 of Alexey's reference articles. Median paragraph: 1 sentence in references vs 4 in drafts. 'This recurring generated shape is denser than the author's reference articles.' Added 2026-09-08 (743afdd: Add calibrated voice lint rules)."

- id: now-lets-overuse
  name: "Too many 'Now' / 'Let's' openers"
  kind: word
  description: "The file uses more than 4 sentence-starters that begin with 'Now', 'Let's', or 'Let us'. Overuse signals lazy transitions. Vary openers: try 'After that', 'Then', 'Next', or drop the softener and use a bare imperative."
  bad:
    - "Now we install it. Let's configure it. Now we run it. Let's test it. Now we deploy."
  good:
    - "Install it, then configure it. Run and test it. Finally, deploy."
  detect: stylint:now-lets-overuse
  pattern: "(?:^|[.!?]\\s+)(Now|Let's|Let us)\\b  (more than 4 per file)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Threshold raised to 4 on 2026-05-16 (b39d0e8). Added 2026-05-16 (3ab8d56: Refactor errors to Finding dataclass + Tag enum; add --ignore CLI; document tags in README)."

- id: now-lets-combo
  name: "Redundant 'Now let's' / 'Let's now' pair"
  kind: phrase
  description: "The redundant combo 'Now let's' or 'Let's now' appears. Almost always rewrite. If the sentence introduces a code block: drop both softeners and use the bare imperative. If it is explanatory: rewrite declaratively ('We use X')."
  bad:
    - "Now let's run the tests."
    - "Let's now use the cache."
  good:
    - "Run the tests."
    - "We use the cache."
  detect: stylint:now-lets-combo
  pattern: "(?:^|[.!?]\\s+)(Now\\s+let's|Let's\\s+now)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Replaced the noisy now-lets-close rule on 2026-05-16 (225a8ed). Added 2026-05-16 (225a8ed: Drop now-lets-close rule (too noisy); add now-lets-combo for 'Now let's' / 'Let's now' redundant pairs; add lead-in-multi rule for multi-sentence colon paragraphs before lists/code)."

- id: announcement-register
  name: "Announcement register flag"
  kind: register
  description: "The text matches a pattern from the register-class analysis of voi-slop-detect-380M: the guest-announcement template ('X joins the ... podcast to talk about ...'), 'We will cover ...', 'Join us live on ...', mirror pairs ('X is one thing. Y is another.'), balanced concessive hooks ('can ... and still ...'), tri-list covers, 'When you ... When you ...' pairs, or meta-sentences that comment on the text itself. The finding names the pattern it matched. This is a flag for review, not a ban: the first patterns fire on the legitimate DataTalks.Club announcement format, which the model scores >= 0.99. Phrase edits do not move that score (measured effect <= 0.01), so don't rewrite word by word - change the register (chat-style lines, questions, fragments) or route the post for human approval."
  bad:
    - "Jane Smith, Master Gardener, joins the DataTalks.Club podcast to talk about compost. We will cover where bins break down, how to check results, and what to buy. Join us live on Wednesday at 12:30 CET."
    - "The last line answers the main question."
    - "What you have at the end: a working RAG script."
    - "Join us live on Wednesday, 2 December at 12:30 CET."
  good:
    - "Chat-style rewrite: 'Guest: Jane Smith, Master Gardener. Topic: do compost bins actually work? Three questions. Wednesday, 2 December, 12:30 CET. See you there.' (scores ~0.46 instead of ~1.0)"
  detect: stylint:announcement-register
  pattern: "umbrella over REGISTER_PATTERNS (see register entries)"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Measured in Orin's clear-trigger analysis (2026-11-18): these regexes had no false positives below a 0.5 slop score on the 57-post corpus. Ignoring this tag is fine when the announcement format is approved as-is. Flag for review, not a ban. Measured (2026-11-18, 57-post Typefully corpus): these regexes had no false positives below a 0.5 slop score; the first four fire exactly on the legitimate DataTalks.Club announcement format, which the model scores >= 0.99. Phrase edits move the score by <= 0.01; change the register or route for human approval. Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint)."

- id: passive-voice
  name: "Passive voice"
  kind: sentence-pattern
  description: "A passive-voice construction appears (detected by an NLP tagger). This check only runs with --nlp enabled, which requires the optional 'nltk' dependency. Rewrite in active voice."
  bad:
    - "The file was deleted by the script."
  good:
    - "The script deleted the file."
  detect: stylint:passive-voice
  pattern: "nlp: nltk perceptron POS tagger; be-form + VBN within a short window, minus a participle allowlist (based, done, gone, located, allowed, expected, ...). Only with --nlp"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules ('Active voice. Do this, not This should be done')"
  notes: "Stative participles 'set/needed/required/meant' are flagged as fixable; 'allowed/expected' are exceptions (2ccb585, 2026-06-11). Added 2026-06-10 (812654d: Add --nlp passive-voice check; ban 'close the loop' and 'rough/sharp edges')."

- id: slop-score
  name: "AI slop classifier score"
  kind: detector
  description: "The document's score from VoightKampffLabs/voi-slop-detect-380M (quantized ONNX model, CPU) met or exceeded the threshold (default 0.10). Runs only with --slop enabled, which requires the optional 'stylint[slop]' extra. Rewrite flagged passages in plain, concrete prose."
  bad:
    - "In today's fast-paced digital landscape, this robust framework empowers teams to unlock seamless productivity."
  good:
    - "This tool cuts build time from 12 minutes to 90 seconds."
  detect: stylint:slop-score
  pattern: "model: VoightKampffLabs/voi-slop-detect-380M (ONNX q8, revision v6 17 Nov 2026); document score >= threshold (default 0.10). Only with --slop"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "The 0.10 gate was unreachable for coherent announcements: 0/57 posts below 0.28; Alexey's own voice.md scores 0.989. Stylint finding count vs slop score correlation r = -0.29. Added 2026-11-18 (10cb7cf: Add --slop (voi-slop-detect-380M) and clear-trigger analysis)."

- id: slop-trigger
  name: "Clear-trigger passage for slop score"
  kind: detector
  description: "A sentence or paragraph identified by leave-one-out ablation as driving up the VoightKampffLabs/voi-slop-detect-380M slop score. Removing or rewriting this specific passage lowers the document's slop score."
  bad:
    - "Moreover, it serves as a testament to how modern tooling elevates developer workflows."
  good:
    - "The script runs in 0.4s on a 10k-line repo."
  detect: stylint:slop-trigger
  pattern: "model: hierarchical leave-one-out ablation; a sentence/paragraph whose removal lowers the score by >= 0.02. Only with --slop"
  source:
    - "alexeygrigorev/stylint/stylint/tags.py"
    - "alexeygrigorev/stylint/stylint/explanations.py"
  notes: "Leave-one-out deltas on announcement posts were proportional to text removed, not to special phrases. Added 2026-11-18 (10cb7cf: Add --slop (voi-slop-detect-380M) and clear-trigger analysis)."
~~~

## Banned words

`BANNED_WORDS` in `stylint/patterns.py`. Whole-word, case-insensitive, with inflection suffixes and per-word exception contexts. Bad examples are stylint test strings that fire on the word (the parametrized single-word tests use templates like `This is {word} important.` and are not repeated here).

~~~yaml
- id: awkward
  name: "'awkward'"
  kind: word
  description: "Banned word. Hint: name the specific difficulty instead of using a vague judgment"
  detect: stylint:banned-word
  pattern: "\\bawkward\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-10-07 (86231f6: Ban 'deliberately', 'awkward', and Below/Above meta-narration openers)."

- id: deliberately
  name: "'deliberately'"
  kind: word
  description: "Banned word. Hint: drop the intensifier; if the choice matters, give the reason ('we use SQLite because it needs no setup')"
  bad:
    - "We use a deliberately ordinary stack."
  detect: stylint:banned-word
  pattern: "\\bdeliberately\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-10-07 (86231f6: Ban 'deliberately', 'awkward', and Below/Above meta-narration openers)."

- id: twist
  name: "'twist'"
  kind: word
  description: "Banned word. Hint: drop the narrative cliche; state what actually changed"
  bad:
    - "There was a plot twist."
  detect: stylint:banned-word
  pattern: "\\btwist\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: angle
  name: "'angle'"
  kind: word
  description: "Banned word. Hint: drop the vague writing-jargon; name the focus ('what the post is about', 'the decision you made')"
  bad:
    - "You need an angle for the post."
  detect: stylint:banned-word
  pattern: "\\bangle\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: delve
  name: "'delve'"
  kind: word
  description: "Banned word. Hint: use 'look at' / 'dig into' / 'explore'"
  bad:
    - "---\ntitle: Test\ncontent_id: abc\n---\n\nFirst paragraph is fine.\n\nSecond paragraph has a banned word: delve into this."
    - "First concrete sentence. Let us delve into the details.\n\nAnother concrete note. We delve deeper here too."
  detect: stylint:banned-word
  pattern: "\\bdelve\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: crucial
  name: "'crucial'"
  kind: word
  description: "Banned word. Hint: drop or use 'important' / 'essential'"
  detect: stylint:banned-word
  pattern: "\\bcrucial\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: pivotal
  name: "'pivotal'"
  kind: word
  description: "Banned word. Hint: drop the puffery"
  bad:
    - "The bustling market grew."
  detect: stylint:banned-word
  pattern: "\\bpivotal\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: vibrant
  name: "'vibrant'"
  kind: word
  description: "Banned word. Hint: drop the puffery"
  detect: stylint:banned-word
  pattern: "\\bvibrant\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: intricate
  name: "'intricate'"
  kind: word
  description: "Banned word. Hint: use 'detailed' or rewrite"
  detect: stylint:banned-word
  pattern: "\\bintricate\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: garner
  name: "'garner'"
  kind: word
  description: "Banned word. Hint: use 'gather' / 'get'"
  detect: stylint:banned-word
  pattern: "\\bgarner\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: bolster
  name: "'bolster'"
  kind: word
  description: "Banned word. Hint: use 'strengthen' / 'add'"
  detect: stylint:banned-word
  pattern: "\\bbolster\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: foster
  name: "'foster'"
  kind: word
  description: "Banned word. Hint: use 'build' / 'help'"
  detect: stylint:banned-word
  pattern: "\\bfoster\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6). Known false positive: flags the surname of participant Miki Foster (Luna-100, article 099); kept as a recorded source conflict."

- id: showcase
  name: "'showcase'"
  kind: word
  description: "Banned word. Hint: use 'show'"
  detect: stylint:banned-word
  pattern: "\\bshowcase\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: enhance
  name: "'enhance'"
  kind: word
  description: "Banned word. Hint: use a specific verb (improve / add / extend)"
  detect: stylint:banned-word
  pattern: "\\benhance\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: emphasize
  name: "'emphasize'"
  kind: word
  description: "Banned word. Hint: name the concrete thing"
  detect: stylint:banned-word
  pattern: "\\bemphasize\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: leverage
  name: "'leverage'"
  kind: word
  description: "Banned word. Hint: use 'use'"
  detect: stylint:banned-word
  pattern: "\\bleverage\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: multifaceted
  name: "'multifaceted'"
  kind: word
  description: "Banned word. Hint: drop or use the concrete description"
  detect: stylint:banned-word
  pattern: "\\bmultifaceted\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: realm
  name: "'realm'"
  kind: word
  description: "Banned word. Hint: drop the metaphor"
  detect: stylint:banned-word
  pattern: "\\brealm\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: captivating
  name: "'captivating'"
  kind: word
  description: "Banned word. Hint: drop the puffery"
  detect: stylint:banned-word
  pattern: "\\bcaptivating\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: elevate
  name: "'elevate'"
  kind: word
  description: "Banned word. Hint: use 'raise' / 'improve'"
  detect: stylint:banned-word
  pattern: "\\belevate\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: suddenly
  name: "'suddenly'"
  kind: word
  description: "Banned word. Hint: drop"
  bad:
    - "very short sentence"
  detect: stylint:banned-word
  pattern: "\\bsuddenly\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: basically
  name: "'basically'"
  kind: word
  description: "Banned word. Hint: drop"
  detect: stylint:banned-word
  pattern: "\\bbasically\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: very
  name: "'very'"
  kind: word
  description: "Banned word. Hint: drop"
  detect: stylint:banned-word
  pattern: "\\bvery\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: really
  name: "'really'"
  kind: word
  description: "Banned word. Hint: drop"
  detect: stylint:banned-word
  pattern: "\\breally\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: underneath
  name: "'underneath'"
  kind: word
  description: "Banned word. Hint: use 'inside' / 'behind', or name the layer ('the OpenAI client calls the HTTP API')"
  detect: stylint:banned-word
  pattern: "\\bunderneath\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: surprisingly
  name: "'surprisingly'"
  kind: word
  description: "Banned word. Hint: drop the editorializing"
  detect: stylint:banned-word
  pattern: "\\bsurprisingly\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: remarkably
  name: "'remarkably'"
  kind: word
  description: "Banned word. Hint: drop the editorializing"
  detect: stylint:banned-word
  pattern: "\\bremarkably\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: faithful
  name: "'faithful'"
  kind: word
  description: "Banned word. Hint: drop the metaphor; describe the concrete match"
  detect: stylint:banned-word
  pattern: "\\bfaithful\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: prose
  name: "'prose'"
  kind: word
  description: "Banned word. Hint: use 'text', 'explanation', 'paragraph', or a concrete noun"
  bad:
    - "bare URL in prose"
    - "Lead-in prose.\n\n```python"
    - "Short prose here.\n\n```python"
  detect: stylint:banned-word
  pattern: "\\bprose\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-05-20 (1474d29: Add style bans for vague wording)."

- id: itself
  name: "'itself'"
  kind: word
  description: "Banned word. Hint: use sparingly; if it does not change the meaning, drop it"
  bad:
    - "Keeping them separate is what stops an agent from approving itself."
  detect: stylint:banned-word
  pattern: "\\bitself\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: honest
  name: "'honest'"
  kind: word
  description: "Banned word. Hint: drop the moralizing; say what actually happens ('deadlines', 'a public score', 'peer review')"
  bad:
    - "The honest tone is what\nmade it useful to readers."
    - "The honest tone is what made\nit useful to readers."
    - "The honest tone is what made it useful to readers."
  detect: stylint:banned-word
  pattern: "\\bhonest\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-12-09 (a73e486: Ban the words 'honest' and 'honestly')."

- id: honestly
  name: "'honestly'"
  kind: word
  description: "Banned word. Hint: drop it; it adds nothing and implies the rest is not honest"
  detect: stylint:banned-word
  pattern: "\\bhonestly\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-12-09 (a73e486: Ban the words 'honest' and 'honestly')."

- id: evidence
  name: "'evidence'"
  kind: word
  description: "Banned word. Hint: never use it; name the concrete thing ('a link to your repo', 'the screenshot', 'the test output')"
  detect: stylint:banned-word
  pattern: "\\bevidence\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-12-09 (86fb570: Ban the word 'evidence')."

- id: non-negotiable
  name: "'non-negotiable'"
  kind: word
  description: "Banned word. Hint: drop the corporate-speak; name what is actually required"
  detect: stylint:banned-word
  pattern: "\\bnon\\-negotiable\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-05-17 (49277a2: Ban 'non-negotiable' - drop the corporate-speak; name what is actually required)."

- id: inspect
  name: "'inspect'"
  kind: word
  description: "Banned word. Hint: use 'look at' unless this is an exact API/tool word"
  detect: stylint:banned-word
  pattern: "\\binspect\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: babysit
  name: "'babysit'"
  kind: word
  description: "Banned word. Hint: say what needs monitoring, a response, or manual work"
  detect: stylint:banned-word
  pattern: "\\bbabysit(?:s|ting|ter|ters)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-12-05 (fde3e8b: Flag babysit and its variants in prose)."

- id: love
  name: "'love'"
  kind: word
  description: "Banned word. Hint: use 'like' or name the concrete reason"
  detect: stylint:banned-word
  pattern: "\\blove\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: shape
  name: "'shape'"
  kind: word
  description: "Banned word. Hint: use a concrete word like 'structure', 'version', or name the code directly; keep only for NumPy array shapes"
  bad:
    - "The starting point is the same FAQ agent shape:"
    - "The type below matches that shape."
  detect: stylint:banned-word
  pattern: "\\bshape\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-05-24 (d642cae: Add stricter prose style rules). Exception context (not flagged): \\.shape\\b|\\b(?:numpy|np|tensor|tensors|array|arrays|ndarray|matrix|matrices|vector|vectors|output|input|embedding|embeddings|batch|hidden|logits|dimension|dimensions)\\b[^.!?`]{0,25}\\bshapes?\\b"

- id: contract
  name: "'contract'"
  kind: word
  description: "Banned word. Hint: drop the metaphor; name the concrete thing ('the schema', 'the API', 'the settings'). Keep only for a legal or smart contract"
  detect: stylint:banned-word
  pattern: "\\bcontract\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-03 (2cef807: Ban 'contract' metaphor; name the schema/API/settings instead). Exception context (not flagged): \\bAPIs?\\s+contract\\b"

- id: rhythm
  name: "'rhythm'"
  kind: word
  description: "Banned word. Hint: use 'schedule', 'cadence', 'flow', or the concrete timing"
  bad:
    - "Rules mined from the workshop simplify pass: idioms, clefts, meta\nnarration, and fixes for the contraction and choppy-rhythm false positives."
  detect: stylint:banned-word
  pattern: "\\brhythm\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-06 (5003b9b: Add more banned prose patterns)."

- id: latched
  name: "'latched'"
  kind: word
  description: "Banned word. Hint: drop the metaphor; use 'picked it up', 'took it on', or name the action"
  detect: stylint:banned-word
  pattern: "\\blatched\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-09 (4bcaaf1: Ban 'latched' as metaphor)."

- id: halves
  name: "'halves'"
  kind: word
  description: "Banned word. Hint: drop 'halves'; name the parts directly (the two processes, 'ingest and serve')"
  bad:
    - "Both halves of the system share the configuration."
  detect: stylint:banned-word
  pattern: "\\bhalves\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: trick
  name: "'trick'"
  kind: word
  description: "Banned word. Hint: drop the framing; there is no trick, just state the action directly ('ask the agent to...', 'we do X')"
  bad:
    - "The trick is that everything routes through a single state machine."
  detect: stylint:banned-word
  pattern: "\\btrick\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-25 (c01a366: Add noun-phrase-smell guidance and ban 'live build' for the session)."

- id: wire
  name: "'wire'"
  kind: word
  description: "Banned word. Hint: use a concrete verb: connect, pass, add, configure, call, or name the exact change"
  bad:
    - "We wire up the handler."
    - "Additionally, we wire up the handler."
  detect: stylint:banned-word
  pattern: "\\bwire\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-25 (c01a366: Add noun-phrase-smell guidance and ban 'live build' for the session)."

- id: wired
  name: "'wired'"
  kind: word
  description: "Banned word. Hint: use a concrete verb: connected, passed, added, configured, called, or name the exact change"
  detect: stylint:banned-word
  pattern: "\\bwired\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-25 (c01a366: Add noun-phrase-smell guidance and ban 'live build' for the session)."

- id: wiring
  name: "'wiring'"
  kind: word
  description: "Banned word. Hint: use a concrete verb: connecting, passing, adding, configuring, calling, or name the exact change"
  detect: stylint:banned-word
  pattern: "\\bwiring\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-06-25 (c01a366: Add noun-phrase-smell guidance and ban 'live build' for the session)."

- id: pattern
  name: "'pattern'"
  kind: word
  description: "Banned word. Hint: drop the word; for regex use 'regex' or 'regular expression', otherwise name the concrete approach, structure, or repeated action"
  bad:
    - "The observer pattern handles events."
    - "We hid the pattern behind a helper function."
    - "I reuse the same pattern behind every endpoint."
  detect: stylint:banned-word
  pattern: "\\bpattern\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-abstract-subject.md ('pattern is now a banned word')"
  notes: "Added 2026-06-25 (3f61938: Ban 'pattern' outright; move 'decides->orchestrate' guidance to voice.md)."

- id: signal
  name: "'signal'"
  kind: word
  description: "Banned word. Hint: use 'show', 'indicate', or name the concrete thing directly"
  bad:
    - "## Other Signals to Track"
    - "Clicks send signals to the dashboard."
    - "Register an OS signal handler for SIGTERM."
  detect: stylint:banned-word
  pattern: "\\bsignal(?:s|ed|ing|ling)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-07-11 (599d43c: Fix banned-word crash: build WORD_RES over all BANNED_WORDS, report matched form). Exception context (not flagged): \\bsignal(?:s|ed|ing)?\\s+(?:the|a|an)\\s+(?:end|start|stop|done|completion)\\b|\\b(?:is|as|the)\\s+signal\\s+(?:that|for|to)\\b"

- id: trapped
  name: "'trapped'"
  kind: word
  description: "Banned word. Hint: data, files, and logs are not 'trapped' - say 'stuck in', 'held in', or describe the concrete problem instead"
  bad:
    - "They got trapped in planning."
  detect: stylint:banned-word
  pattern: "\\btrapped\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-07-07 (7332303: Add --fix for contractions, split-point suggestions, ban trapped)."

- id: wrinkle
  name: "'wrinkle'"
  kind: word
  description: "Banned word. Hint: drop the cliche; name the complication directly ('one complication is', 'a detail we need to handle')"
  detect: stylint:banned-word
  pattern: "\\bwrinkle\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-07-12 (6d13a50: Ban lean-into, wrinkle, terse, loose, the-X-question; fix hand verb regex)."

- id: terse
  name: "'terse'"
  kind: word
  description: "Banned word. Hint: use 'short', 'compact', or name what makes them short"
  detect: stylint:banned-word
  pattern: "\\bterse\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-07-12 (6d13a50: Ban lean-into, wrinkle, terse, loose, the-X-question; fix hand verb regex)."

- id: loose
  name: "'loose'"
  kind: word
  description: "Banned word. Hint: say what is actually wrong with the code: 'a single function with no structure', 'hardcoded dependencies', 'not reusable'. 'Loose' is vague"
  detect: stylint:banned-word
  pattern: "\\bloose\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-07-12 (6d13a50: Ban lean-into, wrinkle, terse, loose, the-X-question; fix hand verb regex)."

- id: harden
  name: "'harden'"
  kind: word
  description: "Banned word. Hint: name the specific improvement ('add safeguards', 'add retries', 'validate the input')"
  detect: stylint:banned-word
  pattern: "\\bharden\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-07-13 (6f2d46a: Ban ship, harden, foreground, source-of-truth, audience-member, live-session refs)."

- id: hardens
  name: "'hardens'"
  kind: word
  description: "Banned word. Hint: name the specific improvement ('adds safeguards', 'adds retries', 'validates the input')"
  detect: stylint:banned-word
  pattern: "\\bhardens\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-07-13 (6f2d46a: Ban ship, harden, foreground, source-of-truth, audience-member, live-session refs)."

- id: foreground
  name: "'foreground'"
  kind: word
  description: "Banned word. Hint: use 'highlight', 'emphasize', 'draw attention to', or name what you actually do"
  detect: stylint:banned-word
  pattern: "\\bforeground\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-07-13 (6f2d46a: Ban ship, harden, foreground, source-of-truth, audience-member, live-session refs). Exception context (not flagged): \\b(?:in|to)\\s+the\\s+foreground\\b|\\bforeground\\s+(?:process|job|task)\\b"

- id: gap
  name: "'gap'"
  kind: word
  description: "Banned word. Hint: name the concrete difference or what is missing ('we don't cover X', 'the two versions differ in Y')"
  detect: stylint:banned-word
  pattern: "\\bgaps?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-12 (d1f08ed: Ban gap and bite)."

- id: bite
  name: "'bite'"
  kind: word
  description: "Banned word. Hint: drop the metaphor; for 'bite-sized' say 'short' or 'small' and give the actual length"
  detect: stylint:banned-word
  pattern: "\\bbites?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-12 (d1f08ed: Ban gap and bite)."

- id: survive
  name: "'survive'"
  kind: word
  description: "Banned word. Hint: describe what remains or continues instead of using a survival metaphor"
  bad:
    - "The process survived the restart."
    - "The process survives the restart."
    - "The process is surviving the restart."
  detect: stylint:banned-word
  pattern: "\\bsurvive(?:s|d)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-18 (dda7558: Ban survive in stylint)."

- id: mirror
  name: "'mirror'"
  kind: word
  description: "Banned word. Hint: use 'match', 'copy', or 'follow'; keep only for a literal mirror (a package mirror, a mirrored repo)"
  bad:
    - "The layout mirrors the SDK example."
    - "The tagger needs nltk AND its downloaded data; mirror the CLI's\n    warm-up so the tests skip cleanly when either is missing."
  detect: stylint:banned-word
  pattern: "\\bmirror(?:s|ed|ing)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules). Exception context (not flagged): \\b(?:package|pypi|npm|apt|git|repo|registry|docker|local)\\s+mirrors?\\b|\\bmirror(?:s|ed|ing)?\\s+(?:repo|repository|registry)\\b"

- id: cadence
  name: "'cadence'"
  kind: word
  description: "Banned word. Hint: use 'pace', 'schedule', or say how often ('three posts a week')"
  bad:
    - "LinkedIn rewards a lighter cadence for new accounts."
  detect: stylint:banned-word
  pattern: "\\bcadence\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: synthesize
  name: "'synthesize'"
  kind: word
  description: "Banned word. Hint: use 'write', 'combine', or 'summarize'; keep only for speech synthesis"
  bad:
    - "Then the model synthesizes the answer from the snippets."
  detect: stylint:banned-word
  pattern: "\\bsynthesize(?:s|d)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules). Exception context (not flagged): \\bsynthesi[sz](?:e|es|ed|ing)\\s+(?:speech|audio|voice)\\b|\\b(?:speech|audio|voice)\\b[^.!?`]{0,30}\\bsynthesi[sz]"

- id: overkill
  name: "'overkill'"
  kind: word
  description: "Banned word. Hint: say what is too much ('a database is more than we need for 20 rows')"
  bad:
    - "A database would be overkill for twenty rows."
  detect: stylint:banned-word
  pattern: "\\boverkill\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: box
  name: "'box'"
  kind: word
  description: "Banned word. Hint: for a server say 'server' or 'machine'; keep for UI boxes ('text box', 'search box')"
  bad:
    - "We rent a Hetzner box for the agent."
  detect: stylint:banned-word
  pattern: "\\bbox(?:es)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules). Exception context (not flagged): \\b(?:text|input|check|search|dialog|chat|select|combo|message|comment|list|drop-down|dropdown|edit|prompt|answer|question|bounding|tool|black|white|gray|grey|call-?out|info|warning|note|password|email|login)[\\s-]+box(?:es)?\\b|\\bbox(?:es)?\\s+(?:model|shadow|plot)\\b|\\bout\\s+of\\s+the\\s+box\\b"

- id: surviving
  name: "'surviving'"
  kind: word
  description: "Banned word. Hint: describe what remains or continues instead of using a survival metaphor"
  detect: stylint:banned-word
  pattern: "\\bsurviving\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-18 (dda7558: Ban survive in stylint)."

- id: trap
  name: "'trap'"
  kind: word
  description: "Banned word. Hint: drop the metaphor; name the mistake or risk directly ('the common mistake', 'what goes wrong')"
  bad:
    - "## The Trap"
    - "There are two traps here."
    - "Many students fall into this trap."
  detect: stylint:banned-word
  pattern: "\\btrap(?:s|ped|ping)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-09-28 (6dcedb1: Ban trap in stylint)."

- id: tapestry
  name: "'tapestry'"
  kind: word
  description: "Banned word. Hint: drop the metaphor; name the concrete parts"
  bad:
    - "The data is a rich tapestry."
    - "---\ntitle: Test\n---\n\nPlain opening.\nThis weaves a rich tapestry."
  detect: stylint:banned-word
  pattern: "\\btapestry\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: landscape
  name: "'landscape'"
  kind: word
  description: "Banned word. Hint: drop the metaphor; name the concrete category or set ('the tools available', 'the job market')"
  bad:
    - "The hiring landscape changed."
    - "We ran the benchmark on a 4-core VM.\nIn today's fast-paced landscape, this robust tool unlocks value.\nTotal runtime dropped from 12s to 4s."
  detect: stylint:banned-word
  pattern: "\\blandscape\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: robust
  name: "'robust'"
  kind: word
  description: "Banned word. Hint: name the concrete property ('retries on failure', 'survives a restart')"
  bad:
    - "This makes the setup robust."
    - "We ran the benchmark on a 4-core VM.\nIn today's fast-paced landscape, this robust tool unlocks value.\nTotal runtime dropped from 12s to 4s."
  detect: stylint:banned-word
  pattern: "\\brobust\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: seamless
  name: "'seamless'"
  kind: word
  description: "Banned word. Hint: name what actually happens ('in one step', 'without manual work')"
  bad:
    - "Setup is seamless."
  detect: stylint:banned-word
  pattern: "\\bseamless\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: unlock
  name: "'unlock'"
  kind: word
  description: "Banned word. Hint: state the outcome directly ('now you can...')"
  bad:
    - "This will unlock everything."
    - "This will unlock new workflows."
  detect: stylint:banned-word
  pattern: "\\bunlock\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: empower
  name: "'empower'"
  kind: word
  description: "Banned word. Hint: drop the puffery; name what the reader can now do"
  bad:
    - "Tools empower the team."
  detect: stylint:banned-word
  pattern: "\\bempower\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: navigate
  name: "'navigate'"
  kind: word
  description: "Banned word. Hint: use 'go to' / 'open' ('go to Settings'), or name the action. The UI sense 'navigate to a page' is exempt"
  bad:
    - "navigate the complex API surface."
  detect: stylint:banned-word
  pattern: "\\bnavigate\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). Exception context (not flagged): \\bnavigate\\s+to\\b voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: game-changer
  name: "'game-changer'"
  kind: word
  description: "Banned word. Hint: drop the hype; name the concrete effect"
  bad:
    - "It is a game-changer for us."
  detect: stylint:banned-word
  pattern: "\\bgame\\-changer\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: bustling
  name: "'bustling'"
  kind: word
  description: "Banned word. Hint: drop the puffery"
  detect: stylint:banned-word
  pattern: "\\bbustling\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: paradigm
  name: "'paradigm'"
  kind: word
  description: "Banned word. Hint: drop the jargon; name the change ('a new approach', 'a different model of...')"
  bad:
    - "A new paradigm for search."
  detect: stylint:banned-word
  pattern: "\\bparadigm\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: unleash
  name: "'unleash'"
  kind: word
  description: "Banned word. Hint: drop the hype; name the action"
  bad:
    - "unleash the model on the data."
  detect: stylint:banned-word
  pattern: "\\bunleash\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: supercharge
  name: "'supercharge'"
  kind: word
  description: "Banned word. Hint: drop the hype; name the improvement ('twice as fast', 'cuts the build time')"
  bad:
    - "supercharge your workflow."
  detect: stylint:banned-word
  pattern: "\\bsupercharge\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_WORDS"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."
~~~

## Banned phrases

`BANNED_PHRASES`: case-insensitive substring match, also across wrapped lines.

~~~yaml
- id: in-order-to
  name: "'in order to'"
  kind: phrase
  description: "Banned phrase. Hint: use 'to'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: in order to"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: this-matters-because
  name: "'this matters because'"
  kind: phrase
  description: "Banned phrase. Hint: give the concrete reason directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: this matters because"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: at-this-point
  name: "'at this point'"
  kind: phrase
  description: "Banned phrase. Hint: use 'now' or cut"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: at this point"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: this-gives-us
  name: "'this gives us'"
  kind: phrase
  description: "Banned phrase. Hint: use 'now we have' / 'we'll use'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: this gives us"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: this-is-useful-because
  name: "'this is useful because'"
  kind: phrase
  description: "Banned phrase. Hint: name the use directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: this is useful because"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: is-what-makes-this
  name: "'is what makes this'"
  kind: phrase
  description: "Banned phrase. Hint: rewrite with a direct verb and concrete subject"
  bad:
    - "The document field is what makes this ground truth useful."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: is what makes this"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-03 (9c86b6f: Ban 'the/a ... fix is' topic-introducer phrase)."

- id: the-point-is
  name: "'the point is'"
  kind: phrase
  description: "Banned phrase. Hint: rewrite around what the reader should learn"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the point is"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-point-of
  name: "'the point of'"
  kind: phrase
  description: "Banned phrase. Hint: rewrite around what the reader should learn"
  bad:
    - "The point of the exercise is that you learn by doing."
    - "That was the point of the exercise: save a baseline first."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the point of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-intent-is
  name: "'the intent is'"
  kind: phrase
  description: "Banned phrase. Hint: name the action directly; abstract opener"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the intent is"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-goal-is
  name: "'the goal is'"
  kind: phrase
  description: "Banned phrase. Hint: state what we are doing, not the goal"
  bad:
    - "The goal is clear. We want search that matches on meaning."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the goal is"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-idea-is
  name: "'the idea is'"
  kind: phrase
  description: "Banned phrase. Hint: state the idea directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the idea is"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-short-rule
  name: "'the short rule'"
  kind: phrase
  description: "Banned phrase. Hint: drop the preamble; state the rule"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the short rule"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-short-answer
  name: "'the short answer'"
  kind: phrase
  description: "Banned phrase. Hint: drop the preamble; give the answer"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the short answer"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-longer-answer
  name: "'the longer answer'"
  kind: phrase
  description: "Banned phrase. Hint: drop the preamble; give the answer"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the longer answer"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-long-answer
  name: "'the long answer'"
  kind: phrase
  description: "Banned phrase. Hint: drop the preamble; give the answer"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the long answer"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-important-difference
  name: "'the important difference'"
  kind: phrase
  description: "Banned phrase. Hint: rewrite as a direct contrast"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the important difference"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-live-build
  name: "'the live build'"
  kind: phrase
  description: "Banned phrase. Hint: the workshop session is not a 'build'; state what happened directly, or say 'the session'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the live build"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#tone-first ('build' ... never for the workshop session)"
  notes: "Added 2026-06-25 (c01a366: Add noun-phrase-smell guidance and ban 'live build' for the session)."

- id: for-the-live-build
  name: "'for the live build'"
  kind: phrase
  description: "Banned phrase. Hint: the workshop session is not a 'build'; state what happened directly, or say 'in the session'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: for the live build"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-25 (c01a366: Add noun-phrase-smell guidance and ban 'live build' for the session)."

- id: reference-implementation
  name: "'reference implementation'"
  kind: phrase
  description: "Banned phrase. Hint: use 'finished app' / 'example app' / 'working version'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: reference implementation"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: demo-artifact
  name: "'demo artifact'"
  kind: phrase
  description: "Banned phrase. Hint: name the file/app/output"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: demo artifact"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: framework-agnostic
  name: "'framework-agnostic'"
  kind: phrase
  description: "Banned phrase. Hint: use 'works across frameworks'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: framework-agnostic"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: direct-command-interception
  name: "'direct command interception'"
  kind: phrase
  description: "Banned phrase. Hint: use 'run slash commands before the model sees them'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: direct command interception"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: further-reading
  name: "'further reading'"
  kind: phrase
  description: "Banned phrase. Hint: use 'to learn more'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: further reading"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: for-follow-up-reading
  name: "'for follow-up reading'"
  kind: phrase
  description: "Banned phrase. Hint: use 'to learn more'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: for follow-up reading"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: known-good-version
  name: "'known-good version'"
  kind: phrase
  description: "Banned phrase. Hint: use 'working version'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: known-good version"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: a-clear-pattern-emerged
  name: "'a clear pattern emerged'"
  kind: phrase
  description: "Banned phrase. Hint: drop the cliche"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: a clear pattern emerged"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: heres-the-catch
  name: "'here's the catch'"
  kind: phrase
  description: "Banned phrase. Hint: drop the cliche"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: here's the catch"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: now-for-the-fun-part
  name: "'now for the fun part'"
  kind: phrase
  description: "Banned phrase. Hint: drop the cliche"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: now for the fun part"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: fresh-struggle
  name: "'fresh struggle'"
  kind: phrase
  description: "Banned phrase. Hint: drop the cliche. Name the concrete feeling or situation ('you don't feel stuck when posting', 'you're not starting from scratch each week')"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: fresh struggle"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: hard-to-sit-with
  name: "'hard to sit with'"
  kind: phrase
  description: "Banned phrase. Hint: drop the cliche; say plainly what was difficult ('it was not easy to deal with all the hate')"
  bad:
    - "The hate was hard to sit with."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: hard to sit with"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: nothing-fancy
  name: "'nothing fancy'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler; state the concrete benefit"
  bad:
    - "Nothing fancy:\n\nless typing."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: nothing fancy"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: nails-it
  name: "'nails it'"
  kind: phrase
  description: "Banned phrase. Hint: use 'works' or name the concrete behavior"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: nails it"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: marks-a-pivotal-moment
  name: "'marks a pivotal moment'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: marks a pivotal moment"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: turning-point
  name: "'turning point'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery; name what actually changed"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: turning point"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-09 (114d5ff: Ban 'turning point' as puffery)."

- id: testament-to
  name: "'testament to'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery; state the concrete fact directly"
  bad:
    - "The runtime is a testament to the design."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: testament to"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: deep-dive
  name: "'deep dive'"
  kind: phrase
  description: "Banned phrase. Hint: use 'detailed look' / 'in depth', or name what is covered"
  bad:
    - "We take a deep dive into retrieval."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: deep dive"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: double-edged-sword
  name: "'double-edged sword'"
  kind: phrase
  description: "Banned phrase. Hint: drop the cliche; name both the benefit and the cost"
  bad:
    - "Caching is a double-edged sword."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: double-edged sword"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: treasure-trove
  name: "'treasure trove'"
  kind: phrase
  description: "Banned phrase. Hint: drop the cliche; name what it contains"
  bad:
    - "The repo is a treasure trove."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: treasure trove"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: in-todays
  name: "'in today's'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler; start with the fact, or name the timeframe"
  bad:
    - "In today's market, speed matters."
    - "We ran the benchmark on a 4-core VM.\nIn today's fast-paced landscape, this robust tool unlocks value.\nTotal runtime dropped from 12s to 4s."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: in today's"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). voi-slop-detect-380M vocabulary soft tell (ported 2026-11-18)."

- id: reflects-broader-trends
  name: "'reflects broader trends'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: reflects broader trends"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: experts-argue
  name: "'experts argue'"
  kind: phrase
  description: "Banned phrase. Hint: drop the vague attribution"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: experts argue"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: industry-reports-suggest
  name: "'industry reports suggest'"
  kind: phrase
  description: "Banned phrase. Hint: drop the vague attribution"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: industry reports suggest"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-wider-picture
  name: "'the wider picture'"
  kind: phrase
  description: "Banned phrase. Hint: use a concrete pivot"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the wider picture"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-bigger-picture
  name: "'the bigger picture'"
  kind: phrase
  description: "Banned phrase. Hint: use a concrete pivot"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the bigger picture"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: zooming-out
  name: "'zooming out'"
  kind: phrase
  description: "Banned phrase. Hint: use a concrete pivot"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: zooming out"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: stepping-back
  name: "'stepping back'"
  kind: phrase
  description: "Banned phrase. Hint: use a concrete pivot"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: stepping back"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: if-you-squint
  name: "'if you squint'"
  kind: phrase
  description: "Banned phrase. Hint: use a concrete pivot"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: if you squint"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-birds-eye-view
  name: "'the bird's-eye view'"
  kind: phrase
  description: "Banned phrase. Hint: use a concrete pivot"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the bird's-eye view"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: low-hanging-fruit
  name: "'low-hanging fruit'"
  kind: phrase
  description: "Banned phrase. Hint: drop the idiom"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: low-hanging fruit"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: off-the-table
  name: "'off the table'"
  kind: phrase
  description: "Banned phrase. Hint: say it directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: off the table"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: at-the-end-of-the-day
  name: "'at the end of the day'"
  kind: phrase
  description: "Banned phrase. Hint: drop the idiom"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: at the end of the day"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: in-the-first-place
  name: "'in the first place'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler idiom"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: in the first place"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-03 (9c86b6f: Ban 'the/a ... fix is' topic-introducer phrase)."

- id: cut-to-the-chase
  name: "'cut to the chase'"
  kind: phrase
  description: "Banned phrase. Hint: drop the idiom"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: cut to the chase"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-elephant-in-the-room
  name: "'the elephant in the room'"
  kind: phrase
  description: "Banned phrase. Hint: drop the idiom"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the elephant in the room"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: that-bites-us
  name: "'that bites us'"
  kind: phrase
  description: "Banned phrase. Hint: describe the event neutrally"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: that bites us"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: that-bit-me
  name: "'that bit me'"
  kind: phrase
  description: "Banned phrase. Hint: describe the event neutrally"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: that bit me"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: we-got-burned
  name: "'we got burned'"
  kind: phrase
  description: "Banned phrase. Hint: describe the event neutrally"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: we got burned"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: what-follows-is
  name: "'what follows is'"
  kind: phrase
  description: "Banned phrase. Hint: drop; let the headings show what is next"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: what follows is"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: in-this-section-we-will
  name: "'in this section we will'"
  kind: phrase
  description: "Banned phrase. Hint: drop the meta-narration"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: in this section we will"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: below-you-will-find
  name: "'below you will find'"
  kind: phrase
  description: "Banned phrase. Hint: drop the meta-narration"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: below you will find"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-next-few-paragraphs
  name: "'the next few paragraphs'"
  kind: phrase
  description: "Banned phrase. Hint: drop the meta-narration"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the next few paragraphs"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: this-section-is-short
  name: "'this section is short'"
  kind: phrase
  description: "Banned phrase. Hint: drop the meta-comment about length; go straight to the change"
  bad:
    - "This section is short, so let's get to it."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: this section is short"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-11 (edc67ed: Catch demonstrative flat definitions and filler scene-setting openers)."

- id: this-part-is-short
  name: "'this part is short'"
  kind: phrase
  description: "Banned phrase. Hint: drop the meta-comment about length; go straight to the change"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: this part is short"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-11 (edc67ed: Catch demonstrative flat definitions and filler scene-setting openers)."

- id: this-write-up-is-based-on
  name: "'this write-up is based on'"
  kind: phrase
  description: "Banned phrase. Hint: open with what the reader will build, compare, or do"
  bad:
    - "This write-up is based on a transcript."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: this write-up is based on"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: as-we-shall-see
  name: "'as we shall see'"
  kind: phrase
  description: "Banned phrase. Hint: drop the meta-narration"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: as we shall see"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: for-reasons-that-will-become-clear
  name: "'for reasons that will become clear'"
  kind: phrase
  description: "Banned phrase. Hint: give the reason on the same line"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: for reasons that will become clear"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-single-most
  name: "'the single most'"
  kind: phrase
  description: "Banned phrase. Hint: drop the superlative"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the single most"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-hardest-part
  name: "'the hardest part'"
  kind: phrase
  description: "Banned phrase. Hint: drop the superlative"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the hardest part"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-trickiest-step
  name: "'the trickiest step'"
  kind: phrase
  description: "Banned phrase. Hint: drop the superlative"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the trickiest step"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-key-insight
  name: "'the key insight'"
  kind: phrase
  description: "Banned phrase. Hint: drop the editorializing"
  bad:
    - "The key insight is that the agent uses its own code to build the next version."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the key insight"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-big-idea-is
  name: "'the big idea is'"
  kind: phrase
  description: "Banned phrase. Hint: state the idea directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the big idea is"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: this-is-where-it-gets-interesting
  name: "'this is where it gets interesting'"
  kind: phrase
  description: "Banned phrase. Hint: drop the editorializing"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: this is where it gets interesting"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: the-shape-of
  name: "'the shape of'"
  kind: phrase
  description: "Banned phrase. Hint: show the shape, do not announce it"
  bad:
    - "---\ntitle: Test\ncontent_id: abc\n---\n\nFirst paragraph is fine.\n\nWe describe the shape of\nthe thing here."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the shape of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: on-the-wire
  name: "'on the wire'"
  kind: phrase
  description: "Banned phrase. Hint: name the bytes/payload directly; 'on the wire' is network jargon"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: on the wire"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: out-of-the-box
  name: "'out of the box'"
  kind: phrase
  description: "Banned phrase. Hint: describe the default behavior in plain words"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: out of the box"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: tight-inner-loop
  name: "'tight inner loop'"
  kind: phrase
  description: "Banned phrase. Hint: describe the actual workflow (rebuild time, edit-test cycle)"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: tight inner loop"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: tight-loop
  name: "'tight loop'"
  kind: phrase
  description: "Banned phrase. Hint: describe the actual workflow (rebuild time, edit-test cycle)"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: tight loop"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: lean-on
  name: "'lean on'"
  kind: phrase
  description: "Banned phrase. Hint: use a direct verb: use / depend on / rely on / ask"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: lean on"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-17 (5bd2344: Ban lean on phrases)."

- id: leaned-on
  name: "'leaned on'"
  kind: phrase
  description: "Banned phrase. Hint: use a direct verb: used / depended on / relied on / asked"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: leaned on"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-17 (5bd2344: Ban lean on phrases)."

- id: lean-into
  name: "'lean into'"
  kind: phrase
  description: "Banned phrase. Hint: use a direct verb: focus on / invest in / build for / embrace"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: lean into"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-07-12 (6d13a50: Ban lean-into, wrinkle, terse, loose, the-X-question; fix hand verb regex)."

- id: leaned-into
  name: "'leaned into'"
  kind: phrase
  description: "Banned phrase. Hint: use a direct verb: focused on / invested in / built for / embraced"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: leaned into"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-07-12 (6d13a50: Ban lean-into, wrinkle, terse, loose, the-X-question; fix hand verb regex)."

- id: leaned-hard
  name: "'leaned hard'"
  kind: phrase
  description: "Banned phrase. Hint: use a direct verb: focused heavily on / invested heavily in"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: leaned hard"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-07-12 (6d13a50: Ban lean-into, wrinkle, terse, loose, the-X-question; fix hand verb regex)."

- id: reusable-principle
  name: "'reusable principle'"
  kind: phrase
  description: "Banned phrase. Hint: name the workflow or habit directly"
  bad:
    - "We name this a reusable\nprinciple for the team."
    - "This is a reusable principle for the team."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: reusable principle"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: serves-as
  name: "'serves as'"
  kind: phrase
  description: "Banned phrase. Hint: use 'is'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: serves as"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: stands-as
  name: "'stands as'"
  kind: phrase
  description: "Banned phrase. Hint: use 'is'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: stands as"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: stands-in-for
  name: "'stands in for'"
  kind: phrase
  description: "Banned phrase. Hint: use 'replaces', 'simulates', or 'we use X to fake Y'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: stands in for"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-24 (d642cae: Add stricter prose style rules)."

- id: packaged-up
  name: "'packaged up'"
  kind: phrase
  description: "Banned phrase. Hint: use 'created', 'stored', or name the object directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: packaged up"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-24 (d642cae: Add stricter prose style rules)."

- id: apply-the-same-pattern
  name: "'apply the same pattern'"
  kind: phrase
  description: "Banned phrase. Hint: name the concrete change instead"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: apply the same pattern"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-24 (d642cae: Add stricter prose style rules)."

- id: is-a-good-example
  name: "'is a good example'"
  kind: phrase
  description: "Banned phrase. Hint: start with 'For example,' and the concrete case"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: is a good example"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-24 (486dd9a: Ban vague example phrasing)."

- id: diverse-array
  name: "'diverse array'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: diverse array"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: commitment-to-excellence
  name: "'commitment to excellence'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: commitment to excellence"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: boasts-a
  name: "'boasts a'"
  kind: phrase
  description: "Banned phrase. Hint: use 'has'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: boasts a"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: let-me-tell-you
  name: "'let me tell you'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: let me tell you"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: let-me-explain
  name: "'let me explain'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: let me explain"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: let-me-expand-on
  name: "'let me expand on'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: let me expand on"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: i-want-to-be-clear
  name: "'i want to be clear'"
  kind: phrase
  description: "Banned phrase. Hint: state the thing directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: i want to be clear"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: you-could-also
  name: "'you could also'"
  kind: phrase
  description: "Banned phrase. Hint: avoid alternate-tactic padding; keep one clear path or example"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: you could also"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: as-mentioned-above
  name: "'as mentioned above'"
  kind: phrase
  description: "Banned phrase. Hint: drop the backward reference; trust the reader or move the content"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: as mentioned above"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: as-i-mentioned-above
  name: "'as i mentioned above'"
  kind: phrase
  description: "Banned phrase. Hint: drop the backward reference; trust the reader or move the content"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: as i mentioned above"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: as-described-earlier
  name: "'as described earlier'"
  kind: phrase
  description: "Banned phrase. Hint: drop the backward reference; trust the reader or move the content"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: as described earlier"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: is-a-reminder-that
  name: "'is a reminder that'"
  kind: phrase
  description: "Banned phrase. Hint: drop the abstract framing; state the point directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: is a reminder that"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: pull-request-ceremony
  name: "'pull request ceremony'"
  kind: phrase
  description: "Banned phrase. Hint: drop the jargon noun"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: pull request ceremony"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: one-benefit-of
  name: "'one benefit of'"
  kind: phrase
  description: "Banned phrase. Hint: state the benefit directly"
  bad:
    - "One benefit of doing it this way is that you keep ownership."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: one benefit of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: one-clear
  name: "'one clear'"
  kind: phrase
  description: "Banned phrase. Hint: name the exact value or property instead of using this filler"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: one clear"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-20 (1474d29: Add style bans for vague wording)."

- id: on-the-table
  name: "'on the table'"
  kind: phrase
  description: "Banned phrase. Hint: say it directly"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: on the table"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: in-action
  name: "'in action'"
  kind: phrase
  description: "Banned phrase. Hint: drop the cliche; describe what is actually happening"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: in action"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."

- id: rule-of-thumb
  name: "'rule of thumb'"
  kind: phrase
  description: "Banned phrase. Hint: state the rule directly"
  bad:
    - "Rule of thumb:\n\nIf briefing the agent takes longer, do it yourself."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: rule of thumb"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: the-power-of
  name: "'the power of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the abstract framing; describe what the design does"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the power of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."

- id: the-advantage-of
  name: "'the advantage of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the abstract framing; name the concrete benefit"
  bad:
    - "The advantage of Recorder explains the workflow."
    - "The advantage of Recorder comes from background recording."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the advantage of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."

- id: the-beauty-of
  name: "'the beauty of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery; describe the concrete property"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the beauty of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."

- id: the-magic-of
  name: "'the magic of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery; describe the concrete mechanism"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the magic of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."

- id: the-strength-of
  name: "'the strength of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the abstract framing; name the concrete property"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the strength of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."

- id: the-elegance-of
  name: "'the elegance of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the puffery; describe the concrete property"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the elegance of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."

- id: the-simplicity-of
  name: "'the simplicity of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the abstract framing; describe the concrete property"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the simplicity of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."

- id: the-backbone-of
  name: "'the backbone of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the metaphor; describe what the component actually does"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the backbone of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (702c021: Add metaphorical 'the backbone/heart/core/cornerstone/foundation of' to banned phrases)."

- id: the-heart-of
  name: "'the heart of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the metaphor; describe what the component actually does"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the heart of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (702c021: Add metaphorical 'the backbone/heart/core/cornerstone/foundation of' to banned phrases)."

- id: the-core-of
  name: "'the core of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the metaphor; describe what the component actually does"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the core of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (702c021: Add metaphorical 'the backbone/heart/core/cornerstone/foundation of' to banned phrases)."

- id: the-cornerstone-of
  name: "'the cornerstone of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the metaphor; describe what the component actually does"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the cornerstone of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (702c021: Add metaphorical 'the backbone/heart/core/cornerstone/foundation of' to banned phrases)."

- id: the-foundation-of
  name: "'the foundation of'"
  kind: phrase
  description: "Banned phrase. Hint: drop the metaphor; describe what the component actually does"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the foundation of"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (702c021: Add metaphorical 'the backbone/heart/core/cornerstone/foundation of' to banned phrases)."

- id: works-well
  name: "'works well'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler; name the concrete property that fits"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: works well"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (45e0dc7: Exempt 'Note:' and 'Important:' callouts from label-colon rule; add 'works well/great/fits well' as banned filler)."

- id: works-great
  name: "'works great'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler; name the concrete property that fits"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: works great"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (45e0dc7: Exempt 'Note:' and 'Important:' callouts from label-colon rule; add 'works well/great/fits well' as banned filler)."

- id: fits-well
  name: "'fits well'"
  kind: phrase
  description: "Banned phrase. Hint: drop the filler; name the concrete property that fits"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: fits well"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (45e0dc7: Exempt 'Note:' and 'Important:' callouts from label-colon rule; add 'works well/great/fits well' as banned filler)."

- id: all-of-this
  name: "'all of this'"
  kind: phrase
  description: "Banned phrase. Hint: name the concrete actions, files, screens, or behavior"
  bad:
    - "A pattern behind all of this was poor caching."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: all of this"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-06-25 (c01a366: Add noun-phrase-smell guidance and ban 'live build' for the session)."

- id: source-of-truth
  name: "'source of truth'"
  kind: phrase
  description: "Banned phrase. Hint: name what the file or system actually is: 'the canonical version', 'the editable version', 'the version we edit'"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: source of truth"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-07-13 (6f2d46a: Ban ship, harden, foreground, source-of-truth, audience-member, live-session refs)."

- id: audience-member
  name: "'audience member'"
  kind: phrase
  description: "Banned phrase. Hint: state the content directly without attributing it to an audience member. The workshop is standalone"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: audience member"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-07-13 (6f2d46a: Ban ship, harden, foreground, source-of-truth, audience-member, live-session refs)."

- id: an-audience-member
  name: "'an audience member'"
  kind: phrase
  description: "Banned phrase. Hint: state the content directly without attributing it to an audience member. The workshop is standalone"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: an audience member"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-07-13 (6f2d46a: Ban ship, harden, foreground, source-of-truth, audience-member, live-session refs)."

- id: in-the-live-session
  name: "'in the live session'"
  kind: phrase
  description: "Banned phrase. Hint: the workshop is standalone - state what happened directly, not when or to whom"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: in the live session"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-07-13 (6f2d46a: Ban ship, harden, foreground, source-of-truth, audience-member, live-session refs)."

- id: the-live-session
  name: "'the live session'"
  kind: phrase
  description: "Banned phrase. Hint: the workshop is standalone - state what happened directly, not when or to whom"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the live session"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#tone-first"
  notes: "Added 2026-07-13 (6f2d46a: Ban ship, harden, foreground, source-of-truth, audience-member, live-session refs)."

- id: house-rules
  name: "'house rules'"
  kind: phrase
  description: "Banned phrase. Hint: use 'project rules' or name the file ('the rules in AGENTS.md')"
  bad:
    - "Put the house rules in the file."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: house rules"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: earns-its-keep
  name: "'earns its keep'"
  kind: phrase
  description: "Banned phrase. Hint: drop the idiom; say what it does for the reader ('saves a deploy', 'catches the typo')"
  bad:
    - "Even this small version earns its keep in the repo."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: earns its keep"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: earns-its-place
  name: "'earns its place'"
  kind: phrase
  description: "Banned phrase. Hint: drop the idiom; say what it does for the reader ('saves a deploy', 'catches the typo')"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: earns its place"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: the-hard-way
  name: "'the hard way'"
  kind: phrase
  description: "Banned phrase. Hint: drop the idiom; say what went wrong ('I found out after the bill arrived')"
  bad:
    - "I learned the teardown step the hard way."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the hard way"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: the-expensive-way
  name: "'the expensive way'"
  kind: phrase
  description: "Banned phrase. Hint: drop the idiom; say what went wrong ('I found out after the bill arrived')"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: the expensive way"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: under-the-hood
  name: "'under the hood'"
  kind: phrase
  description: "Banned phrase. Hint: use 'inside' or name the layer ('the SDK sends an HTTP request')"
  bad:
    - "The SDK sends a POST request under the hood."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: under the hood"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: moving-parts
  name: "'moving parts'"
  kind: phrase
  description: "Banned phrase. Hint: name the parts ('the API, the worker, and the queue')"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: moving parts"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: next-step-up
  name: "'next step up'"
  kind: phrase
  description: "Banned phrase. Hint: use 'the next step' or name it"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: next step up"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: first-class
  name: "'first-class'"
  kind: phrase
  description: "Banned phrase. Hint: use 'built-in' or 'native'"
  bad:
    - "The framework has a first-class guardrail API."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: first-class"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: is-a-passenger
  name: "'is a passenger'"
  kind: phrase
  description: "Banned phrase. Hint: drop the metaphor; say what the component can't do ('the model can't search again')"
  bad:
    - "The fixed pipeline cannot retry, and the model is a passenger."
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: is a passenger"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: suffer
  name: "'suffer'"
  kind: phrase
  description: "Banned phrase. Hint: do not anthropomorphize - inanimate things don't suffer; describe what actually goes wrong ('the answer is wrong', 'the latency doubles')"
  detect: stylint:banned-phrase
  pattern: "substring, case-insensitive: suffer"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASES"
  notes: "Added 2026-05-16 (5bd7231: Add new rules: long-sentence, enum-list, label-colon, lazy-heading, Now/Let's, paragraph-question, semicolon, and ~20 banned phrases)."
~~~

## Banned phrase patterns

`BANNED_PHRASE_PATTERNS`: regex phrase families. Labels in `ABSTRACT_SUBJECT_LABELS` emit `abstract-subject`, the rest `banned-phrase`.

~~~yaml
- id: teaches-us-non-human
  name: "teaches us (non-human)"
  kind: phrase
  description: "Banned phrase family. Hint: don't make things the teacher; put a person in the subject ('We learn the most from failures', 'In this course, we learn ...')"
  bad:
    - "The failures teach us the most."
    - "This course teaches you how to build AI apps."
  detect: stylint:banned-phrase
  pattern: "(?<!')\\b(?!(?:I|we|he|she|they|you|who|people|instructors?|teachers?|mentors?|ll)\\b)[A-Za-z]+\\s+(?:teach(?:es)?|taught)\\s+(?:us|you)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-09-28 (3976b9d: Flag non-human subjects that 'teach us/you')."

- id: speaks-to
  name: "speaks to"
  kind: phrase
  description: "Banned phrase family. Hint: use 'is relevant to', 'fits', or 'matches'. Keep only the literal sense (a person or a client talking to a server)"
  bad:
    - "Pick a project that speaks to several companies."
  detect: stylint:banned-phrase
  pattern: "\\bspeak(?:s|ing)?\\s+to\\s+(?!(?:the|a|an|your|our|my)\\s+(?:agent|model|api|llm|server|endpoint|database)\\b)"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: kick-in-kick-off
  name: "kick in / kick off"
  kind: phrase
  description: "Banned phrase family. Hint: use 'start', 'apply', or 'take effect'"
  bad:
    - "Caching kicks in automatically for the shared prefix."
  detect: stylint:banned-phrase
  pattern: "\\bkick(?:s|ed|ing)?\\s+(?:in|off)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: bake-in
  name: "bake in"
  kind: phrase
  description: "Banned phrase family. Hint: use 'include', 'put into', or 'build into'; name what goes where ('we copy the model weights into the image')"
  bad:
    - "We bake the model weights into the image."
  detect: stylint:banned-phrase
  pattern: "\\bbak(?:e|es|ed|ing)\\s+(?:\\w+\\s+){0,3}?(?:in|into)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: agent-decides
  name: "agent decides"
  kind: phrase
  description: "Banned phrase family. Hint: a component doesn't decide; use 'picks', 'chooses', 'routes', or 'sets'. Keep 'decides' for people"
  bad:
    - "The model decides which tool to call next."
  detect: stylint:banned-phrase
  pattern: "\\b(?:agent|model|llm|router|orchestrator|assistant|workflow)s?\\s+(?:then\\s+|now\\s+|itself\\s+|still\\s+)?decide[sd]\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#tone-first ('decides')"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: here-we-cover-meta
  name: "here we cover (meta)"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop the meta-narration; the heading already says what the part covers. Start with the first real statement"
  bad:
    - "The script works. Here, we cover the deployment steps in order."
  detect: stylint:banned-phrase
  pattern: "(?:^|[.!?]\\s+)Here,?\\s+we(?:'ll| will)?\\s+(?:cover|list|give|make\\s+the\\s+case|walk\\s+through|go\\s+over|explain|talk\\s+about)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-09-25 (a72c1d0: Add simplify review prompt and plain-English rules)."

- id: below-above-meta
  name: "below/above (meta)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the document-position narration ('Below, I show', 'Above, we saw'); put the content where it belongs and start with the first real statement"
  bad:
    - "Above, we saw how the services layer works."
    - "Below, run the command from the project root."
    - "We write the spec first. Below, I show what that looks like on a real project."
  detect: stylint:banned-phrase
  pattern: "(?:^|[.!?]\\s+)(?:Below|Above),"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-10-07 (86231f6: Ban 'deliberately', 'awkward', and Below/Above meta-narration openers)."

- id: close-the-loop
  name: "close the loop"
  kind: phrase
  description: "Banned phrase family. Hint: drop the cliche; state plainly what now works or what connects to what"
  detect: stylint:banned-phrase
  pattern: "\\bclos(?:e|es|ed|ing)\\s+the\\s+loop\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-10 (812654d: Add --nlp passive-voice check; ban 'close the loop' and 'rough/sharp edges')."

- id: stay-human
  name: "stay human"
  kind: phrase
  description: "Banned phrase family. Hint: drop the AI-era slogan; name the task and who does it ('People still decide what to build', 'I review the pull requests myself')"
  bad:
    - "Taste remains uniquely human."
    - "Some parts of the job stayed human."
  detect: stylint:banned-phrase
  pattern: "\\b(?:stay|stays|stayed|staying|remain|remains|remained|remaining)\\s+(?:\\w+ly\\s+)?human\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-10-12 (cef98f4: Ban 'stay human' slogan as a banned phrase)."

- id: rough-edges
  name: "rough edges"
  kind: phrase
  description: "Banned phrase family. Hint: drop the cliche; name the concrete problems or limitations"
  detect: stylint:banned-phrase
  pattern: "\\b(?:rough|sharp)\\s+edges?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-10 (812654d: Add --nlp passive-voice check; ban 'close the loop' and 'rough/sharp edges')."

- id: failure-mode
  name: "failure mode"
  kind: phrase
  description: "Banned phrase family. Hint: name the concrete problem (timeouts, 500 responses, slow queries, late data) instead of 'failure mode'"
  bad:
    - "The failure modes overlap."
    - "We support every failure mode."
  detect: stylint:banned-phrase
  pattern: "\\bfailure\\s+modes?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-09-03 (3aae2a7: Add style-experiment corpus, reports, and failure-mode lint rule)."

- id: pin-verb
  name: "pin (verb)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the verb metaphor; use 'set', 'fix', 'force', or name the action. Keep only for the literal git/pip 'pin a version' sense"
  detect: stylint:banned-phrase
  pattern: "\\bpin(?:s|ned|ning)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-24 (5c9a749: Add --enable mechanism, ban pin/lock-in, refine lazy-heading tests). Exception context (not flagged): \\bpinned\\s+(?:commit|version|dependency|dependencies|sha|tag|release)\\b|\\bpin(?:s|ned|ning)?\\b[^.!?`]{0,25}\\b(?:version|versions|dependency|dependencies|commit|commits|python|requires-python|sha|hash|tag|release|uv\\.lock|pyproject)\\b|\\b(?:version|dependency|dependencies|commit|python|requires-python|repo|template|pyproject|toml|uv|prototype)\\b[^.!?`]{0,25}\\bpin(?:s|ned|ning)?\\b|\\b(?:the|a|this)\\s+(?:\\w+\\s+)?pin\\b|\\brelax(?:es|ed|ing)?\\s+the\\s+pin\\b"

- id: lock-in
  name: "lock in"
  kind: phrase
  description: "Banned phrase family. Hint: drop the metaphor; use 'set', 'fix', 'force', or name the action"
  detect: stylint:banned-phrase
  pattern: "\\block(?:s|ed|ing)?\\s+in\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-24 (5c9a749: Add --enable mechanism, ban pin/lock-in, refine lazy-heading tests)."

- id: reach-for-metaphor
  name: "reach for (metaphor)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'reach for' metaphor; use 'use', 'choose', or name the action ('for production you usually use a real agent framework')"
  detect: stylint:banned-phrase
  pattern: "\\breach(?:es|ed|ing)?\\s+for\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-25 (2b41292: Ban 'reach for' and 'point to' metaphors; dedupe noun-smell dataset (256->244))."

- id: point-to-metaphor
  name: "point to (metaphor)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'point to' metaphor; use 'show', 'reference', 'link to', or name the action. Keep only the literal pointer sense (DNS record, symlink, URL, variable)"
  detect: stylint:banned-phrase
  pattern: "\\bpoint(?:s|ed|ing)?\\s+to\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-25 (2b41292: Ban 'reach for' and 'point to' metaphors; dedupe noun-smell dataset (256->244)). Exception context (not flagged): \\bpoint(?:s|ed|ing)?\\s+to\\b[^.!?`]{0,30}\\b(?:dns|record|records|cname|domain|domains|subdomain|symlink|symlinks|pointer|pointers|url|urls|uri|variable|variables|address|addresses|endpoint|endpoints|path|paths|file|directory|bucket|repo|repository|branch|commit|ip)\\b|\\b(?:dns|record|records|cname|domain|domains|subdomain|symlink|symlinks|pointer|pointers|url|urls|uri|variable|variables|address|addresses|endpoint|endpoints|path|paths|file|directory|bucket|repo|repository|branch|commit|ip)\\b[^.!?`]{0,30}\\bpoint(?:s|ed|ing)?\\s+to\\b"

- id: fuel-verb
  name: "fuel (verb)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'fuel' metaphor; name what it provides ('that backlog gives you topics', 'feeds', 'supplies'). Keep only the literal noun sense (diesel fuel)"
  detect: stylint:banned-phrase
  pattern: "\\bfuel(?:s|ed|ing|led|ling)?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: carry-metaphor
  name: "carry (metaphor)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'carry' metaphor; say what it does plainly ('includes', 'sends', 'holds', 'has', 'persists', 'transfers')"
  detect: stylint:banned-phrase
  pattern: "\\bcarr(?:y|ies|ied|ying)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: break-down-explain
  name: "break down (explain)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'break down' cliche; use 'describe', 'outline', or 'discuss'. Keep the literal 'fails' sense ('where it breaks down')"
  detect: stylint:banned-phrase
  pattern: "\\bbreak(?:s|ing)?\\s+down\\s+(?:the|a|an|this|that|these|those|how|what|why|your|our|each|every|its)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: makes-concrete
  name: "makes ... concrete"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'makes X concrete' cliche; show the concrete thing directly (state the points, give the example)"
  detect: stylint:banned-phrase
  pattern: "\\bma(?:ke|kes|de)\\s+(?:[\\w'-]+\\s+){1,4}concrete\\b(?!\\s+[a-z])"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: drive-home-cliche
  name: "drive home (cliche)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'drive home' cliche; state the point directly"
  detect: stylint:banned-phrase
  pattern: "\\bdr(?:ive|ives|ove|iving|iven)\\s+(?:[\\w'-]+\\s+){0,3}home\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: one-of-these-vague-list-lead-in
  name: "one of these (vague list lead-in)"
  kind: phrase
  description: "Banned phrase family. Hint: name what the list contains instead of 'one of these'; the lead-in should describe the items"
  detect: stylint:banned-phrase
  pattern: "\\bone of (?:these|the following)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: walk-the-text
  name: "walk the text"
  kind: phrase
  description: "Banned phrase family. Hint: don't anthropomorphize iteration - code doesn't 'walk' the text; say what it does ('takes a window of N characters', 'iterates over the rows', 'slides across the text')"
  detect: stylint:banned-phrase
  pattern: "\\bwalk(?:s|ed|ing)?\\s+(?:through\\s+|across\\s+|over\\s+|down\\s+)?the\\s+(?:text|string|data|array|list|sequence|file|input|document|characters|chars|tokens|rows|bytes)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-06 (5003b9b: Add more banned prose patterns)."

- id: the-a-below
  name: "the/a ... below"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop the forward reference; name the thing directly"
  bad:
    - "## Section\n\nThe list below covers the main steps.\n\n- first item\n- second item"
    - "The type below matches that shape."
    - "## Section\n\nLead-in prose for the code below.\n\n```python\nprint('hi')\n```"
  detect: stylint:banned-phrase
  pattern: "\\b(?:the|a|an)\\s+[\\w`-]+(?:\\s+[\\w`-]+){0,3}\\s+below\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-21 (b4b33fa: Add style rules for weak code lead-ins)."

- id: the-a-result-is
  name: "the/a ... result is"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: name the actor or concrete output directly: 'we now have', 'this creates', 'the command prints', 'the script returns'"
  bad:
    - "The result is wrong on a reworded question."
    - "A small result was that the command stopped failing."
    - "The result is ssh-auto-forward-android, written in Kotlin."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}result\\s+(?:is|was)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: the-a-fix-is
  name: "the/a ... fix is"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: name the concrete change instead: 'we raise max_tokens', 'set X', 'add the flag'"
  bad:
    - "The fix is more room for the model to answer."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}fix\\s+(?:is|was)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-03 (9c86b6f: Ban 'the/a ... fix is' topic-introducer phrase)."

- id: the-a-flow-is
  name: "the/a ... flow is"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: drop the topic-introducer and start with the actions in the flow"
  bad:
    - "The flow is simple. I open the app and tap Connect."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}flow\\s+(?:is|was)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: the-a-setup-is
  name: "the/a ... setup is"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: drop the recap sentence and move to the next concrete point"
  bad:
    - "The setup is solid: the server is accessible from anywhere."
    - "The setup is worth changing in two places."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}setup\\s+(?:is|was)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: the-a-hurdle-is
  name: "the/a ... hurdle is"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: drop the abstract hurdle label and name the concrete problem"
  bad:
    - "The final hurdle is input from the phone."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an|another|final)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}hurdle\\s+(?:is|was)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: the-a-aim-is
  name: "the/a ... aim is"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: drop the 'the aim is' framing; state it directly ('you don't need a perfect post, just three clear drafts')"
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an|our|my)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}aims?\\s+(?:is|isn't|are|was|wasn't|is\\s+not|was\\s+not)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: the-a-example
  name: "the/a ... example:"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop the example label and start with the example itself"
  bad:
    - "A recent example: I needed to select banners."
  detect: stylint:banned-phrase
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an|another|recent)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}example:\\s+"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: the-a-option-is
  name: "the/a ... option is"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: avoid alternate-tactic padding; keep one clear path or example"
  bad:
    - "Another practical option is to post screenshots to the issue."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an|another)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}option\\s+(?:is|was)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: here-is-a
  name: "here is a ..."
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop the label and state the concrete point directly"
  bad:
    - "Here's a helper that formats the rows."
    - "Here is the helper that formats the rows."
  detect: stylint:banned-phrase
  pattern: "(?:^|[.!?]\\s+)here(?:'s|\\s+is)\\s+(?:a|an|the)\\s+[A-Za-z][\\w-]*\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: buy-transactional-metaphor
  name: "buy (transactional metaphor)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the transactional metaphor; name the concrete result. 'buys us X' -> 'gives us X'; 'buys nothing' -> 'is wasted', 'goes unused', 'does nothing for us'"
  bad:
    - "That buys us a shorter prompt."
    - "Most of that weight buys nothing on a free host."
  detect: stylint:banned-phrase
  pattern: "\\b(?:buy|buys|bought|buying)\\s+(?:us|you|me|them|nothing|little|much|anything|everything)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions ('Economic or transactional metaphors')"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: the-only-question-is
  name: "the only question ... is"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop the scaffolding; ask or state the question directly"
  bad:
    - "The only question that\nmatters is: what does `sim` actually compute?"
    - "The only question that matters is: what does `sim` actually compute?"
    - "The only question: what does `sim` actually compute?"
  detect: stylint:banned-phrase
  pattern: "(?:^|[.!?]\\s+)the\\s+only\\s+question\\b(?:\\s*:|(?:\\s+[A-Za-z][\\w-]*){0,8}\\s+is\\s*:)"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (3316af5: Ban only-question scaffolding)."

- id: pattern-behind-is
  name: "pattern behind ... is"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: abstract summary subject pointing back at the previous sentences; write a direct statement with a concrete subject and verb (e.g. 'you get exposure')"
  bad:
    - "The pattern behind these is exposure."
    - "The pattern behind those wins would be consistency."
    - "A pattern behind all of this was poor caching."
  detect: stylint:banned-phrase
  pattern: "\\b(?:the|a|an|this|that)?\\s*pattern\\s+behind\\b[^.!?]*?\\b(?:is|are|was|were|be|been|being)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-11 (3a76141: Add banned-phrase rule for 'pattern behind ... is' construction)."

- id: the-a-pattern-is
  name: "the/a ... pattern is"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: drop the 'pattern' framing; state the approach directly ('publish on a blog and republish to Substack')"
  bad:
    - "A common pattern is to retry."
    - "You can ship this two ways. A common\npattern is publishing twice."
    - "You can ship this two ways. A common pattern is publishing twice."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:a|an|one|another|the)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}pattern\\s+(?:is|was|here\\s+is)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: content-as-actor
  name: "content as actor"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: content does not act; write 'in the previous lesson, we added' or name the concrete code/output"
  bad:
    - "The landing page links to the docs."
    - "This section builds the final runner."
    - "This section explains the event loop."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:The|This|That|Next|Last|Previous|Final|Current)\\s+(?:[a-z]+\\s+)?(?:lessons?|sections?|chapters?|parts?|modules?|units?|tutorials?|workshops?|guides?|pages?|articles?|write-ups?|readmes?|documents?|docs?|notebooks?)\\s+[a-z]"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: need-ideas
  name: "need ... ideas"
  kind: phrase
  description: "Banned phrase family. Hint: name the concrete concepts, steps, or tasks instead of saying the reader needs ideas"
  bad:
    - "We need two ideas from Python async."
    - "You need a few ideas before running the code."
  detect: stylint:banned-phrase
  pattern: "\\b(?:we|you|i|they)\\s+need(?:\\s+\\w+){0,3}\\s+ideas?\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-24 (d642cae: Add stricter prose style rules)."

- id: first-how-do-we
  name: "first, how do we"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: avoid rhetorical question scaffolding; state the first action directly"
  bad:
    - "First, how do we wait for one async call?"
  detect: stylint:banned-phrase
  pattern: "(?:^|[.!?]\\s+)first,\\s+how\\s+do\\s+we\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-24 (d642cae: Add stricter prose style rules)."

- id: scope-source-material-opener
  name: "scope/source material opener"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: open with what the reader will build, compare, or do"
  bad:
    - "## Scope\n\nWe build the app."
    - "Source material: transcript and notes."
  detect: stylint:banned-phrase
  pattern: "^(?:#{1,6}\\s+)?(?:scope|source material)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-05-22 (44bcade: Add agent docs and style rules)."

- id: face-the-call
  name: "face the call"
  kind: phrase
  description: "Banned phrase family. Hint: drop the cliche; name the decision directly ('you may have to make the same choice')"
  bad:
    - "Those reasons matter, since you may face the same call."
    - "You will face the call sooner or later."
  detect: stylint:banned-phrase
  pattern: "\\bfac(?:e|es|ed|ing)\\s+(?:the\\s+)?(?:same\\s+)?call\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: neither-nor
  name: "neither ... nor"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop the 'neither ... nor' construction; it is hard to parse. Rewrite positively ('both X and Y read from disk') or with a plain negative ('X never hits the network')"
  bad:
    - "Neither ingest nor serve hits the network for the model again."
  detect: stylint:banned-phrase
  pattern: "\\bneither\\b[^.!?]{0,80}\\bnor\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: runs-on-a-laptop-filler
  name: "runs on a laptop (filler)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the filler scene-setting ('runs on a laptop'); list the actual prerequisites instead, or cut it"
  bad:
    - "You can run everything on a laptop."
    - "You can run the workshop on a laptop."
    - "Everything runs on a laptop, no GPU needed."
  detect: stylint:banned-phrase
  pattern: "\\b(?:everything runs|it all runs|you can run (?:everything|the workshop|it all|this(?:\\s+workshop)?))\\b[^.!?]{0,25}\\bon (?:a|your) laptop\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-11 (edc67ed: Catch demonstrative flat definitions and filler scene-setting openers)."

- id: has-none
  name: "has none"
  kind: phrase
  description: "Banned phrase family. Hint: vague; name what is actually missing instead of 'none' ('has no embedder', 'ships without one', 'does not include one')"
  bad:
    - "The starting project has none, so we build one."
  detect: stylint:banned-phrase
  pattern: "\\b(?:has|have|had|gets?|got)\\s+none\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: land-verb
  name: "land (verb)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'land' metaphor; data, files, and walkthroughs do not 'land'. Say it plainly: 'is committed to git', 'is written to', 'ends up in', 'goes on Turso', 'arrives'. (The noun 'land' and 'landing page' are fine.)"
  bad:
    - "The built index never lands in git."
    - "The walkthrough lands on Turso for the data layer."
    - "We do not want it to land in the repo."
  detect: stylint:banned-phrase
  pattern: "\\b(?:to\\s+land|land(?:s|ed|ing))\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions). Exception context (not flagged): \\blanding\\s+(?:page|pad|zone)s?\\b"

- id: hand-verb
  name: "hand (verb)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'hand' metaphor. A tool, system, or workshop does not 'hand' the reader anything. Use 'give', or say it plainly: 'gives you a system', 'you get a repeatable process', 'it sets up'. (The noun 'hand', 'hands-on', and 'hand off' are fine.)"
  bad:
    - "We start by handing you the finished project."
    - "This handed us a working agent in an afternoon."
  detect: stylint:banned-phrase
  pattern: "\\b(?:to\\s+hand|hand(?:s|ed|ing)?)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-12 (e81b846: Ban 'hand' giving metaphor, 'built around' and first/second-half signposting). Exception context (not flagged): \\bhands?-on\\b|\\b(?:to\\s+)?hand(?:s|ed|ing)?\\s+(?:off|over|back|out|in)\\b|\\b[a-z]+-handed\\b|\\bhand-written\\b|\\bby hand\\b"

- id: built-around-framing
  name: "built around (framing)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'built around X' framing. It narrates the document instead of delivering it. State the thing directly: 'You run one challenge after the session', 'We cover X, then Y'."
  bad:
    - "This session is built around a single end-to-end example."
    - "The whole workshop is built around one challenge you run later."
  detect: stylint:banned-phrase
  pattern: "\\b(?:whole\\s+|entire\\s+)?(?:workshop|session|course|class|tutorial|lesson|chapter|article|post|talk|guide)\\s+is\\s+built\\s+around\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-12 (e81b846: Ban 'hand' giving metaphor, 'built around' and first/second-half signposting)."

- id: structure-signposting
  name: "structure signposting"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop the 'first half ... second half' signposting. Use 'in the first ..., in the second ...' ('in the first part we work on mindset, in the second we get practical'), or just write the content of each part directly."
  bad:
    - "The second half covers the weekly drafting workflow."
    - "The first half is about mindset and the fear of posting."
  detect: stylint:banned-phrase
  pattern: "\\bthe\\s+(?:first|second|latter|former)\\s+half\\s+(?:is|covers?|focuses?|deals?|introduces?|explains?|walks?|goes?|gets?|starts?)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-12 (e81b846: Ban 'hand' giving metaphor, 'built around' and first/second-half signposting)."

- id: section-self-narration
  name: "section self-narration"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: don't narrate where content sits in the document ('this section ends with why', 'this part opens with setup'). Say what you do ('we explain why') or just deliver the content."
  bad:
    - "We focus on LinkedIn, and this section ends with why."
    - "This part opens with the project setup."
  detect: stylint:banned-phrase
  pattern: "\\b(?:this|the)\\s+(?:section|part|chapter|page|post)\\s+(?:ends?|opens?|closes?|starts?|begins?|finishes?|wraps?)\\s+(?:up\\s+)?(?:with|by)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: abstract-subject-splits-itself
  name: "abstract subject splits itself"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: abstract subject acting on its own - 'the work' does not split itself. Prefer active voice with a real actor: 'we split the work into ...', 'we run two processes'"
  bad:
    - "The pipeline breaks into an ingest step and a serve step."
    - "The work splits into two processes that never run at once."
  detect: stylint:abstract-subject
  pattern: "\\b(?:the\\s+)?(?:work|task|job|project|process|pipeline|flow|workflow|build|setup|code|logic)\\s+(?:splits?|divides?|breaks?|separates?|falls?)\\s+(?:up\\s+|down\\s+|apart\\s+)?into\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: worth-gerund
  name: "worth <gerund>"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'worth X' framing; it is passive-sounding filler. State the point or the action directly ('we change two things here', 'these reasons matter because...')"
  bad:
    - "Those reasons are worth recording for later."
    - "The setup is worth changing in two places."
    - "It is worth noting that the free plan never expires."
  detect: stylint:banned-phrase
  pattern: "\\bworth\\s+(?:[a-z]+ing|a\\s+(?:look|read|mention|try|shot))\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-11 (4449173: Add prose rules for chopped fragments, contractions, and flat definitions)."

- id: menu-metaphor
  name: "menu (metaphor)"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'menu' metaphor; name the options directly ('post ideas fall into three groups')"
  bad:
    - "You get a wider menu of options."
  detect: stylint:banned-phrase
  pattern: "\\b(?:wider|broader|bigger|fuller|full|whole)\\s+menu\\b|\\bmenu\\s+of\\s+(?:options|ideas|choices|topics)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: for-good-permanently
  name: "for good (permanently)"
  kind: phrase
  description: "Banned phrase family. Hint: drop 'for good'; it just solves the problem"
  bad:
    - "It solves the problem for good."
  detect: stylint:banned-phrase
  pattern: "\\bfor good\\b(?!\\s+(?:results?|reasons?|measure|practices?|examples?|luck))"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: at-once
  name: "at once"
  kind: phrase
  description: "Banned phrase family. Hint: drop 'at once' and let the editor pick the contextual replacement: 'in one go' / 'in a single call' / 'in one batch' for the single-operation sense, or 'at the same time' for the simultaneous sense"
  bad:
    - "They post two articles at once."
    - "We stream tokens rather than buffering the full response at\nonce."
    - "The work splits into two processes that never run at once."
  detect: stylint:banned-phrase
  pattern: "\\bat once\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: the-a-followed
  name: "the/a ... followed"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: abstract noun as the actor of a vague consequence ('the growth followed'). Name what happened and why: 'subscribers grew 9% that week because ...'"
  bad:
    - "The growth followed, and we grew."
    - "We shipped the release. The growth\nfollowed."
  detect: stylint:abstract-subject
  pattern: "(?:^|[.!?]\\s+)(?:the|a|an|our)\\s+(?:[A-Za-z][\\w-]*\\s+){0,2}followed(?=[.,;:]|\\s+(?:soon|quickly|shortly|naturally|then|next)\\b)"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-06-18 (97c9641: Add abstract subject prompt workflow)."

- id: the-question-issue-framing
  name: "the ... question (issue framing)"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop 'the X question' framing; state the topic directly ('cost', 'the cost of running the eval', 'whether prompt caching applies')"
  bad:
    - "The question is whether this similarity score is useful."
  detect: stylint:banned-phrase
  pattern: "(?:^|[.!?]\\s+)the\\s+(?:[a-z]+(?:\\s+|\\s*-\\s*)){0,3}question\\b(?=\\s+(?:is|was|remains|comes|arises|of))"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-07-12 (127cb28: Tighten 'the X question' regex: require verb after to avoid false positives)."

- id: folder-file-as-actor
  name: "folder/file as actor"
  kind: sentence-pattern
  description: "Abstract noun as subject/actor. Hint: a folder or file does not 'hold' or 'ship' anything - use a real subject: 'the Flex code is in a separate folder', 'the repo contains...' becomes 'we keep... in the repo'"
  detect: stylint:abstract-subject
  pattern: "\\b(?:a|the|this)\\s+(?:separate\\s+|new\\s+)?(?:folder|file|directory|repo|repository)\\s+(?:holds|contains|ships|houses|stores|provides|gives|owns)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-07-13 (1dcfea5: Add folder/file-as-actor abstract-subject pattern)."

- id: negative-parallelism-its-not-x-its-y
  name: "negative parallelism (it's not X, it's Y)"
  kind: sentence-pattern
  description: "Banned phrase family. Hint: drop the 'It's not X, it's Y' rhetorical template; state both sides plainly ('The star count doesn't measure quality. The postmortems do.')"
  bad:
    - "That's not a bug, but a missing feature."
    - "Its not the model, but the retrieval that fails."
    - "They're not slow, but throttled to the free tier."
  detect: stylint:banned-phrase
  pattern: "\\b(?:it'?s|this is|that'?s|they'?re)\\s+not\\s+[^.!?\\n]{2,80}[.;,]\\s*(?:it'?s|this is|that'?s|but)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-empty-rhetoric.md (template 'Not X. Y.')"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns ('Not X, but Y')"
  notes: "Added 2026-11-18 (d956a51: Incorporate voi-slop-detect-380M clear-trigger analysis into stylint). Previously only in the empty-rhetoric LLM prompt; ported to regex 2026-11-18 from the voi-slop-detect tell list."

- id: is-plenty
  name: "is plenty"
  kind: phrase
  description: "Banned phrase family. Hint: drop the 'is plenty' filler; use 'is enough' or state the requirement directly ('Write a sentence or two')"
  bad:
    - "SQLite is plenty here."
    - "A sentence or two\nis plenty."
  detect: stylint:banned-phrase
  pattern: "\\bis\\s+plenty\\b(?!\\s+of\\b)"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_PHRASE_PATTERNS"
  notes: "Added 2026-11-23 (878b4ca: Flag 'is plenty' filler as a banned phrase (#2))."
~~~

## Banned openers

`BANNED_OPENERS`, matched at line start (optionally after a list marker), case-sensitive.

~~~yaml
- id: additionally-opener
  name: "'Additionally,' sentence opener"
  kind: word
  description: "Transition filler opener at line start. Hint: drop or rewrite"
  bad:
    - "Additionally, we wire up the handler."
  detect: stylint:banned-opener
  pattern: "^(?:[-*]\\s+|\\d+\\.\\s+)?(Additionally|Moreover|Furthermore|Notably|Importantly|Consequently)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_OPENERS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: moreover-opener
  name: "'Moreover,' sentence opener"
  kind: word
  description: "Transition filler opener at line start. Hint: drop or rewrite"
  detect: stylint:banned-opener
  pattern: "^(?:[-*]\\s+|\\d+\\.\\s+)?(Additionally|Moreover|Furthermore|Notably|Importantly|Consequently)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_OPENERS"
  notes: "In the initial commit 2026-05-16 (8b96ea6). voi-slop-detect lists moreover/furthermore too."

- id: furthermore-opener
  name: "'Furthermore,' sentence opener"
  kind: word
  description: "Transition filler opener at line start. Hint: drop or rewrite"
  detect: stylint:banned-opener
  pattern: "^(?:[-*]\\s+|\\d+\\.\\s+)?(Additionally|Moreover|Furthermore|Notably|Importantly|Consequently)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_OPENERS"
  notes: "In the initial commit 2026-05-16 (8b96ea6). voi-slop-detect lists moreover/furthermore too."

- id: notably-opener
  name: "'Notably,' sentence opener"
  kind: word
  description: "Transition filler opener at line start. Hint: drop or rewrite"
  detect: stylint:banned-opener
  pattern: "^(?:[-*]\\s+|\\d+\\.\\s+)?(Additionally|Moreover|Furthermore|Notably|Importantly|Consequently)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_OPENERS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: importantly-opener
  name: "'Importantly,' sentence opener"
  kind: word
  description: "Transition filler opener at line start. Hint: drop or rewrite"
  detect: stylint:banned-opener
  pattern: "^(?:[-*]\\s+|\\d+\\.\\s+)?(Additionally|Moreover|Furthermore|Notably|Importantly|Consequently)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_OPENERS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."

- id: consequently-opener
  name: "'Consequently,' sentence opener"
  kind: word
  description: "Transition filler opener at line start. Hint: drop or rewrite"
  detect: stylint:banned-opener
  pattern: "^(?:[-*]\\s+|\\d+\\.\\s+)?(Additionally|Moreover|Furthermore|Notably|Importantly|Consequently)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#BANNED_OPENERS"
  notes: "In the initial commit 2026-05-16 (8b96ea6)."
~~~

## Cleft patterns

Sub-patterns of the `cleft` tag.

~~~yaml
- id: cleft-this-is-what-about
  name: "'This is what X is about'"
  kind: sentence-pattern
  description: "Cleft framing. Hint: pointless cleft '[This/That/It] is what X is about'; state directly what X does or is"
  bad:
    - "We keep it small. That is what the project is\nabout for users."
  detect: stylint:cleft
  pattern: "\\b(?:This|That|It)\\s+is\\s+what\\s+\\w+(?:\\s+\\w+){0,3}\\s+(?:is|are|was|were)\\s+about\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py"

- id: cleft-is-what-made
  name: "'X is what made it Y'"
  kind: sentence-pattern
  description: "Cleft framing. Hint: pseudo-cleft 'X is what made it Y'; state the cause directly ('people found it useful because ...', 'the honest tone earned the goodwill')"
  bad:
    - "Consistency is what made it useful."
    - "The honest tone is what\nmade it useful to readers."
  detect: stylint:cleft
  pattern: "\\b(?:is|are|was|were)\\s+(?:\\w+\\s+)?what\\s+(?:made|makes|make)\\s+(?:it|them|this|that|him|her|us)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py"

- id: cleft-this-is-where
  name: "'This is where X'"
  kind: sentence-pattern
  description: "Cleft framing. Hint: cleft 'this is where X'; state X directly ('RAG helps most here', 'input guardrails stop bad requests early')"
  bad:
    - "This is where RAG helps the most for library docs."
  detect: stylint:cleft
  pattern: "\\b(?:this|that|which|here)\\s+(?:is|was)\\s+where\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py"
  notes: "Added 2026-09-25 (a72c1d0, simplify pass)."

- id: cleft-is-what-lets
  name: "'X is what lets/stops Y'"
  kind: sentence-pattern
  description: "Cleft framing. Hint: pseudo-cleft 'X is what lets/stops Y'; drop 'is what' and use the verb directly ('keeping them separate stops the agent from ...')"
  bad:
    - "Keeping them separate is what stops an agent from approving itself."
  detect: stylint:cleft
  pattern: "\\b(?:is|are|was|were)\\s+(?:exactly\\s+|really\\s+)?what\\s+(?:lets|let|stops|stop|keeps|keep|gives|give|turns|turn|allows|allow|drives|drive|decides|decide|prevents|prevent|protects|separates|ties|connects|holds)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py"
  notes: "Added 2026-09-25 (a72c1d0, simplify pass)."

- id: cleft-what-matters-is
  name: "'What matters/changes is X'"
  kind: sentence-pattern
  description: "Cleft framing. Hint: cleft 'What matters/changes is X'; state X directly ('Narrow the field first', 'Only the input changes')"
  bad:
    - "You can pick any topic. What matters is that you narrow the field."
  detect: stylint:cleft
  pattern: "(?:^|[.!?:]\\s+)What\\s+(?:matters|changes|stays|counts|helps)\\s+(?:most\\s+)?is\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py"
  notes: "Added 2026-09-25 (a72c1d0, simplify pass)."
~~~

## Announcement-register patterns

`REGISTER_PATTERNS`: register-class flags from the 2026-11-18 voi-slop-detect-380M clear-trigger analysis. Guidance, not bans.

~~~yaml
- id: register-guest-announcement
  name: "guest-announcement"
  kind: register
  description: "Announcement-register flag (guidance, not a ban): guest-announcement template ('X, Title at Company, joins the ... podcast to talk about ...')"
  bad:
    - "Jane Smith, Master Gardener, joins the DataTalks.Club podcast to talk about compost bins."
  detect: stylint:announcement-register
  pattern: "\\bjoins?\\s+the\\s+[^!?\\n]{3,60}?\\b(?:podcast|course|workshop|webinar|session|stream)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). 6 hits on the 57-post corpus, all scored >= 0.995. Adding the guest sentence to a gardening hook raised 0.735 -> 0.959. In isolation (neutral sandwich) 0.688."

- id: register-we-will-cover
  name: "we-will-cover"
  kind: register
  description: "Announcement-register flag (guidance, not a ban): 'We will cover ...' announcement opener"
  bad:
    - "We will cover where they break down, how to check their results, and what to buy."
  detect: stylint:announcement-register
  pattern: "^We(?: will|'ll|’ll) cover\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). 3 hits, all >= 0.994. Adding the 'We will cover' sentence raised 0.959 -> 0.999; in isolation 0.798. Dropping it from post 2 cost -0.227."

- id: register-join-us-live
  name: "join-us-live"
  kind: register
  description: "Announcement-register flag (guidance, not a ban): 'Join us live on ...' call to action"
  bad:
    - "Join us live on Wednesday, 2 December at 12:30 CET."
  detect: stylint:announcement-register
  pattern: "\\bJoin us live on\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). 3 hits, all >= 0.994. CTA in sandwich 0.616, alone 0.318."

- id: register-mirror-pair
  name: "mirror-pair"
  kind: register
  description: "Announcement-register flag (guidance, not a ban): 'X is one thing. Y is another.' mirror pair"
  bad:
    - "Shipping a demo is one thing.\nMaking it useful is another."
    - "Shipping a demo is one thing. Making it useful is another."
  detect: stylint:announcement-register
  pattern: "\\bis one thing\\b[.!?\\n]+\\s*[^!?\\n]{3,80}\\bis another\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). 'Shipping an AI demo is one thing. Making a feature that people actually use is another.' scored 0.996. Merging a balanced 2-sentence contrast into one sentence raised a post by +0.142: balanced parallel pairs are a positive trigger."

- id: register-concessive-still
  name: "concessive-still"
  kind: register
  description: "Announcement-register flag (guidance, not a ban): balanced concessive hook ('X can look great in A and still be hard to trust in B.')"
  bad:
    - "AI agents that query live data can look impressive in a demo and still be hard to trust in production."
  detect: stylint:announcement-register
  pattern: "\\b(?:can|will|may|might)\\b[^!?\\n]{5,70}?\\band still\\b[^!?\\n]{3,70}[.!?]"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). 'AI agents that query live data can look impressive in a demo and still be hard to trust in production.' = 0.997; swapping topic words keeps 0.997/0.998. Sentence shape beats topic. 4 hits, 0.57-0.999, no false positives < 0.5."

- id: register-tri-list-cover
  name: "tri-list-cover"
  kind: register
  description: "Announcement-register flag (guidance, not a ban): 'cover where ..., how ..., and ...' tri-list enumeration"
  bad:
    - "We cover where pipelines fail, how to verify each stage, and what to monitor."
    - "We will cover where they break down, how to check their results, and what to buy."
  detect: stylint:announcement-register
  pattern: "\\bcover (?:where|how|what|why)[^!?\\n]{10,80},\\s*(?:how|what|where|why)[^!?\\n]{3,80},\\s*and\\s"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). 1 hit, 0.999."

- id: register-when-you-pair
  name: "when-you-pair"
  kind: register
  description: "Announcement-register flag (guidance, not a ban): 'When you X. When you Y.' balanced sentence pair"
  bad:
    - "When you host a workshop, you plan the run of show. When you write the post, you reuse the outline."
  detect: stylint:announcement-register
  pattern: "When you [^!?\\n]{5,80}\\.\\s+When you "
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). 2 hits, 0.608/0.909."

- id: register-self-comment-line-narration
  name: "self-comment (line narration)"
  kind: sentence-pattern
  description: "Announcement-register flag (guidance, not a ban): meta-sentence commenting on the text itself ('The last line answers the main question.'); delete it - the content already says it"
  bad:
    - "The last line answers the main question."
  detect: stylint:announcement-register
  pattern: "(?:^|[.!?]\\s+)(?:The|This|That)\\s+(?:last|first|next|final|previous|following|above|below)\\s+(?:line|sentence|paragraph|section|block|part)\\s+(?:answers?|shows?|explains?|covers?|summarizes?|sums|makes|holds|tells|gives)\\b[^.!?\\n]{0,60}\\b(?:question|point|answer|main|idea|summary|argument)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). Deleting 'The last line answers the main question.' dropped the slop score by -0.162, the largest legitimate single-edit drop measured."

- id: register-self-comment-what-you-have-at-the-end
  name: "self-comment (what you have at the end)"
  kind: sentence-pattern
  description: "Announcement-register flag (guidance, not a ban): meta-sentence commenting on the text itself ('What you have at the end:'); state the concrete outcome instead"
  bad:
    - "What you have at the end: a working RAG script."
  detect: stylint:announcement-register
  pattern: "(?:^|[.!?]\\s+)What\\s+you(?:'ll|’ll|\\s+will)?\\s+(?:have|get|end\\s+up\\s+with)\\b"
  source:
    - "alexeygrigorev/stylint/stylint/patterns.py#REGISTER_PATTERNS"
    - "alexeygrigorev/stylint/research/slop-triggers/analysis.md"
  notes: "Added 2026-11-18 (d956a51). Deleting 'What you have at the end:' dropped the slop score by -0.061."
~~~

## Prompt-only tells (LLM review passes)

Tells described in `stylint/style_guide/` (prompt-empty-rhetoric, prompt-abstract-subject, prompt-noun-phrase-smell, prompt-simplify, prompt-alexey-brief/draft/rewrite, polish, voice, alexey, agents, formatting, code-style) that no regex catches. Where a guide describes a tell that is also a regex rule, the guide is added to that rule's `source` instead of creating a duplicate entry. `agents.md` contains workflow only (draft/edit/final stages, run each smell prompt in its own subagent) and no tells of its own.

~~~yaml
- id: throat-clearing-announcement
  name: "Throat-clearing announcement"
  kind: sentence-pattern
  description: "The sentence announces that a point is coming, or that a point deserves attention, instead of making it. AI drafts add them as scaffolding around real claims."
  bad:
    - "The skeptics have a case, and it's worth stating plainly."
    - "It's worth noting that ..."
    - "It's worth pausing on this."
    - "Let's be clear: ..."
    - "To put it plainly, ..."
    - "Put simply, ..."
    - "Here's the thing."
    - "This matters."
    - "This deserves a closer look."
    - "There's an important point here."
    - "One thing stands out."
  good:
    - "The skeptics have a case, and it's worth stating plainly. -> delete it and start with the skeptics' case."
    - "It's worth noting that the agent ignored the lint config. -> The agent ignored the lint config."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-empty-rhetoric.md#target (kind 1)"
  notes: "Added 2026-10-07 (dd92d83). Candidate words to scan: worth, plainly, clear, simply, short version, bottom line, the thing is, matters, important, only, in other words. Regex neighbours: banned-phrase 'worth <gerund>', 'here is a ...', 'i want to be clear', 'let me explain'."

- id: attention-directing-imperative
  name: "Attention-directing imperative"
  kind: sentence-pattern
  description: "Imperatives that tell the reader where to look instead of saying what is there."
  bad:
    - "Pay most attention to the second half of the prompt."
    - "Note the last line."
    - "Look closely at ..."
    - "Keep an eye on ..."
  good:
    - "In the second half of the prompt, we ask Lovable to put every backend call in one services layer and to add a mock backend."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-empty-rhetoric.md#target (kind 1)"
  notes: "Added 2026-10-07 (dd92d83, 'attention-directing imperatives')."

- id: mirrored-aphorism-pair
  name: "Mirrored short-aphorism pair"
  kind: sentence-pattern
  description: "Two short sentences (or two clauses around a colon or semicolon) built on the same template, contrasting two things for a punchy beat. The pair has no fact that the surrounding text doesn't already give."
  bad:
    - "The star count is noise. The postmortems are signal."
    - "The short version: the star count tells you nothing. The code tells you a lot."
    - "X is A. Y is B."
    - "X tells you nothing. Y tells you everything."
    - "X is the easy part. Y is the hard part."
    - "Less X. More Y."
    - "Not X. Y."
  good:
    - "The postmortems show how the team handles outages."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-empty-rhetoric.md#target (kind 2)"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md ('mirrored aphorisms')"
  notes: "Leave alone a short contrast that carries a fact: 'The first run took 14 minutes. The cached run took 40 seconds.' Parallel shape alone isn't the smell; empty contrast is. The 'X is one thing. Y is another.' form is caught by announcement-register 'mirror-pair'; 'It's not X, it's Y' by banned-phrase 'negative parallelism'."

- id: manufactured-decisiveness
  name: "Manufactured decisiveness"
  kind: sentence-pattern
  description: "A plain action dressed up as a dramatic, singular, inevitable choice. It often uses a colon to stage a reveal."
  bad:
    - "I did the only thing that settles an argument like that: I cloned it and read the code."
    - "There was only one way to find out: ..."
    - "So I did what any engineer would do: ..."
    - "The answer was obvious: ..."
    - "I made a call: ..."
    - "There's only one honest test for this: ..."
  good:
    - "I cloned the repo and read the code."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-empty-rhetoric.md#target (kind 3)"
  notes: "Offender even when the action after the colon is a real fact: keep the fact, drop the staging. Related regex: banned-phrase 'the only question ... is'."

- id: redundant-recap
  name: "Redundant recap / punchy closer"
  kind: sentence-pattern
  description: "A sentence that restates a claim already made earlier in the paragraph, section, or piece, purely as a punchy close. It adds no new number, name, step, reason, or consequence."
  bad:
    - "Tests first, bugs caught."
    - "That's the whole point of writing tests first."
    - "That's the point."
    - "That's the lesson."
    - "That's what X is for."
    - "In other words, ..."
    - "The short version: ..."
    - "Bottom line: ..."
    - "So yes, X works."
    - "The work remains accessible even when the phone connection does not."
  good:
    - "Delete it. A closing line that repeats the paragraph's claim -> delete it."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-empty-rhetoric.md#target (kind 4)"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns ('Repeating a point you already made')"
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#correct-the-habits-the-checker-cannot-settle"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md (item 9)"
    - "alexeygrigorev/stylint/research/alexey-voice/README.md#corrections-worth-retaining"
  notes: "'Cut, do not rephrase' (polish.md). 'Rephrasing an empty conclusion does not give it a purpose' (alexey.md). Also a one-line paragraph that repeats the section's claim, a README bullet restated in the next paragraph, a closing line that repeats the page intro. 'That was the point' openers are caught by evaluative-framing."

- id: abstract-noun-subject
  name: "Abstract noun as subject (judgment pass)"
  kind: sentence-pattern
  description: "A sentence whose subject is an abstraction (feelings, outcomes, processes, qualities, principles, ideas, habits, values, summary nouns, document parts) instead of a person, a tool, or a concrete thing. A covert passive: it hides the actor without using passive grammar."
  bad:
    - "The growth followed."
    - "The hate was hard to sit with."
    - "A few rules keep the code clean."
    - "Two habits make you consistent."
    - "These steps build trust."
    - "The same pattern works in three places."
    - "The honest account taught them something."
    - "Consistency is what grows a LinkedIn account."
    - "This part turns that into a routine."
    - "The outcomes are concrete."
    - "The process blocks on long polling."
    - "The course FAQ made the next requirements clear."
  good:
    - "Subscribers grew 9% that week."
    - "It wasn't easy to deal with all the hate."
    - "People found it useful because a senior engineer admitted a mistake."
    - "To grow your LinkedIn account, you need consistency."
    - "Next, you turn this into a routine."
    - "You stay consistent by keeping two habits."
    - "I now use the same AWS gate in three places."
    - "The bot waits for messages with long polling."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-abstract-subject.md"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#dont-make-an-abstract-noun-the-subject"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules"
    - "alexeygrigorev/stylint/research/alexey-voice/README.md#corrections-worth-retaining"
  notes: "Nouns to scan: growth, impact, success, failure, result, outcome, approach, process, workflow, flow, setup, pattern, principle, idea, lesson, takeaway, insight, strategy, habit, practice, routine, step, rule, experience, struggle, challenge, problem, hurdle, story, account, post, section, part, workshop, README, tutorial, guide. Verb families: state (is/becomes/stays), causation (makes/keeps/drives/forces), sequence (starts/follows/ends), explanation (shows/teaches/proves/reminds), document-action (covers/walks through/introduces), blocking (blocks/waits/hangs). Keep 'process' only in the OS sense. The narrow forms are caught mechanically under stylint:abstract-subject. Prompt added 2026-06-18 (97c9641)."

- id: pointer-sentence
  name: "Pointer sentence ('X makes this visible')"
  kind: sentence-pattern
  description: "A short sentence where an abstraction 'makes this visible', 'makes this clear', 'makes it obvious', 'shows this', or 'exposes this'. It points back at the previous claim with this/it/that and states nothing new."
  bad:
    - "A vague request makes this visible."
    - "A failing test makes it obvious."
    - "This is where/when <noun> shows it."
  good:
    - "When our request is vague, a strong agent doesn't fail. It fills the gaps with its own guesses."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-abstract-subject.md#target"
  notes: "Added 2026-10-07 (dd92d83). Fold the condition into the claim and delete the pointer. Leave alone a show/reveal verb with a concrete new object: 'The trace shows two retries before the timeout.'"

- id: flat-copular-topic-opener
  name: "Flat copular opener with abstract subject"
  kind: sentence-pattern
  description: "A flat copular opener that announces a topic with an abstract noun as the subject. Reads as dull and detached and hides the actor. Openings lean on these more than body sentences."
  bad:
    - "A common question in the onboarding interviews is what to build for a portfolio."
    - "The reason ... is ..."
    - "The problem ... is ..."
    - "The goal ... is ..."
    - "A useful check ... is ..."
    - "The interesting part ... is ..."
    - "The first step ... is ..."
  good:
    - "People often ask me, in the onboarding interviews, what to build for a portfolio."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-abstract-subject.md#target"
  notes: "Added 2026-06-30 (404cfbe, 'add flat copular opener examples and check openings hard'). Check the opening sentence of every page especially hard. Partly mechanised by flat-definition, meta-framing and the 'the/a ... X is' abstract-subject patterns."

- id: noun-phrase-hides-decision
  name: "Concrete noun phrase hides the decision"
  kind: sentence-pattern
  description: "A concrete noun (the frontend, the database, the setup, the prompt, the workshop) acts like it decides, explains, or transforms itself, hiding the person, command, sequence or constraint that actually caused the change."
  bad:
    - "The database starts as SQLite for local work, with zero setup, and becomes Postgres once we move into containers."
    - "We start with the frontend, because the frontend defines what the app does."
    - "The backend turns into the API contract for the frontend."
    - "The prompt becomes the source of truth for the agent."
    - "The setup moves into Docker Compose."
    - "The implementation grows into a reusable library."
    - "Add the few tools the rest of the workshop needs."
    - "The mock exists so the frontend stays usable and demoable on its own."
    - "Two apps at the root would collide."
    - "The app lets you do all of this."
    - "The workshop needs a few more tools."
    - "The root needs to make room for the backend."
    - "The service layer owns the backend choice."
    - "Option 1 is the baseline"
  good:
    - "We use SQLite locally because it needs no setup. In containers, we switch to Postgres."
    - "We start with the frontend because the screens force us to name the game states, API calls, and data the backend must support."
    - "We move the database config into Docker Compose"
    - "We need these tools for the rest of the workshop"
    - "We keep the mock backend so we can play and test the frontend before the real API exists"
    - "You can play both modes, submit a score, open the leaderboard, sign up, and watch the spectate page"
    - "we start from the simplest version"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-noun-phrase-smell.md"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#dont-let-a-noun-phrase-hide-the-decision"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules"
  notes: "Watch verbs: defines, starts, becomes, moves, owns, drives, lets, allows, enables, needs, expects, requires, collides, stays, keeps, turns into, grows into, ends up as, exists so. Leave literal behavior alone: 'The function returns a list', 'Docker Compose starts Postgres'. If a rewrite only says something is 'easier', name why. Added 2026-06-25 (c01a366)."

- id: named-tool-as-role-actor
  name: "Named tool standing in for our choice"
  kind: sentence-pattern
  description: "A named tool, product, library, framework or service is the subject, but the sentence describes the job we gave it in our project, not what the tool does by itself. Stack overviews and 'how we built it' paragraphs hide this most often."
  bad:
    - "Lovable generates the React frontend, FastAPI runs the backend, and SQLAlchemy talks to SQLite or Postgres."
    - "Docker, AWS, and GitHub Actions handle deployment."
    - "| Hosting | <Tool> takes care of it |"
  good:
    - "We generate the React frontend with Lovable, write the backend in FastAPI, and use SQLAlchemy with SQLite or Postgres."
    - "For deployment, we use Docker, AWS, and GitHub Actions."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-noun-phrase-smell.md#named-tools-as-actors"
  notes: "Decision test: role vs runtime; role verbs (handles, takes care of, drives, manages, covers, owns, is responsible for, talks to); anyone test; swap test. Leave runtime behavior alone: 'FastAPI generates live documentation at /docs from the routes.', 'Claude Code reads CLAUDE.md.'. Hidden forms: passive with tool as agent, layer-as-subject ('<layer> runs on <Tool>'), possessives, relative clauses, 'with <Tool> doing <job>'. Labels role / borderline / runtime. A static candidate finder (stylint/candidates.py) lists tool-as-actor sentences for the prompt. Added 2026-10-07 (76fb0f3)."

- id: setting-or-config-as-tool-action
  name: "Configured behavior presented as the tool acting"
  kind: sentence-pattern
  description: "A tool's normal behavior placed in a setting we chose (in CI, on AWS, in production, for our users), or behavior that only exists because of our config, code or infrastructure, is written as if the tool did it on its own."
  bad:
    - "<Tool> proxies <path> to <service>"
    - "its role can read <resources>"
  good:
    - "We configure <Tool> to proxy <path> to <service>"
    - "we let it read <resources>"
    - "In <setting>, we <do the job> with <Tool>."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-noun-phrase-smell.md#named-tools-as-actors"
  notes: "Also: AI coding agents doing project work we prompted ('<Agent> reads <our file> and produces <our artifact>') -> 'We ask <Agent> to <step>'. Built-in mechanisms stay fine ('<Agent> compacts the context when the window fills up')."

- id: contrasted-division-of-labor
  name: "Contrasted division of labor between tools"
  kind: sentence-pattern
  description: "Text contrasts what each tool is responsible for in a design; each clause states a part someone assigned to that tool, even when the verb names its standard function."
  bad:
    - "<Tool A> does X, while <Tool B> does Y"
    - "<Tool A> covers X. <Tool B>, in contrast, does Y"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-noun-phrase-smell.md#named-tools-as-actors"
  notes: "Added 2026-10-07 (d76cae8). Flag every clause in the contrast and name who designed it."

- id: stack-list-without-actor
  name: "Stack list or table with no actor"
  kind: structure
  description: "A list or table that pairs jobs with tools in noun phrases with no lead-in naming who chose."
  bad:
    - "The stack is:"
    - "a table with only `Area | Tool` headers"
  good:
    - "We picked an ordinary stack:"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-noun-phrase-smell.md#what-to-skip"
  notes: "If the lead-in names who chose ('We use:', 'We picked:'), it is fine."

- id: idiom-or-metaphor-for-literal
  name: "Idiom or metaphor where a literal word exists"
  kind: word
  description: "Idioms and metaphors stop readers whose first language may not be English. Replace with literal words."
  bad:
    - "the model is a passenger ... let it drive"
    - "would blow up the token bill"
    - "shortcuts creep in"
    - "had no second move"
    - "a Hetzner box"
    - "grooming"
  good:
    - "the model can't search again ... let the model call search itself"
    - "would cost many tokens"
    - "the agent skips steps"
    - "couldn't try again"
    - "a Hetzner server"
    - "planning"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md#what-to-fix (item 1)"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#write-for-readers-whose-first-language-may-not-be-english"
  notes: "Prompt added 2026-09-25 (a72c1d0), which also banned the idioms the simplify pass kept removing (mirror, cadence, box, under the hood, kick in, bake in, speaks to)."

- id: fancy-word-for-common-word
  name: "Uncommon word where the common one means the same"
  kind: word
  description: "Use the common word when the meaning is the same."
  bad:
    - "conveys"
    - "evaluates"
    - "demands"
    - "mirrors"
    - "synthesizes"
    - "consume"
  good:
    - "says"
    - "checks"
    - "needs"
    - "matches"
    - "writes"
    - "read"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md#what-to-fix (item 3)"
  notes: "Keep precise technical terms such as latency, idempotent, and embedding. Don't swap plain words for 'better' synonyms: simple, works, like stay."

- id: term-used-before-definition
  name: "Term used before it is defined"
  kind: content
  description: "A project-specific or unfamiliar term appears without a definition, or the definition arrives paragraphs later."
  bad:
    - "the trajectory"
    - "hot loading"
  good:
    - "the trajectory (the sequence of tool calls the agent made)"
    - "hot loading (picking up new files without a restart)"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md#what-to-fix (item 4)"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#define-on-first-use"
  notes: "'A definition three paragraphs later doesn't help the reader who stopped at the first use.'"

- id: stacked-appositive-sentence
  name: "Sentence stacking appositive, subordinate clause and result"
  kind: sentence-pattern
  description: "A sentence that stacks an appositive, a subordinate clause, and a result is hard to parse; split it."
  bad:
    - "Both reach the same answer, but the trajectory, the way the agent got there, is different."
  good:
    - "Both reach the same answer. The sequence of tool calls is different."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md#what-to-fix (item 5)"
  notes: "Also item 6: put the point first; if a long condition comes before the main action, flip the sentence."

- id: stacked-noun-compound
  name: "Stacked nouns"
  kind: phrase
  description: "Noun stacks that the reader has to unpack. Turn them into a phrase with a verb."
  bad:
    - "two reusable behavior layers"
    - "a more OpenCode-shaped tool set"
  good:
    - "two reusable ways to add behavior"
    - "a tool set closer to OpenCode"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md#what-to-fix (item 7)"

- id: vague-pointer
  name: "Vague pointer to something several sentences back"
  kind: phrase
  description: "'that path', 'this piece', or 'it' refers to something two or more sentences back. Name the thing."
  bad:
    - "that path"
    - "this piece"
    - "it"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md#what-to-fix (item 10)"

- id: meta-narration
  name: "Meta-narration of the document"
  kind: sentence-pattern
  description: "Sentences that narrate what the document will do next. Headings already tell the reader what is next."
  bad:
    - "Here we make the case for posting"
    - "Next, we cover where to post"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-simplify.md#what-to-fix (item 8)"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
  notes: "Keep a lead-in sentence right before a list or code block (stylint requires one). Mechanised narrowly by banned-phrase 'here we cover (meta)', 'below/above (meta)', 'in this section we will', 'what follows is', 'section self-narration', 'structure signposting', 'built around (framing)' and register 'self-comment'."

- id: shape-or-view-framing
  name: "Shape / view / angle framing"
  kind: phrase
  description: "Framing a thing as a shape, view, perspective or angle instead of describing what is true."
  bad:
    - "the X shape is..."
    - "two views of the same function"
    - "the X perspective"
    - "from a certain angle"
  good:
    - "From outside, X. From inside, Y."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"
  notes: "'shape' and 'angle' are also banned words; 'the shape of' a banned phrase."

- id: vague-action-verb
  name: "Vague verb that gestures at actions ('control', 'takes care of')"
  kind: phrase
  description: "A verb like control or takes care of hides the concrete actions. Name the actions."
  bad:
    - "we control the POST ourselves"
    - "the managed runtime takes care of talking to Lambda for you"
  good:
    - "we send the POST ourselves, set the streaming header on it, and write each chunk as we go"
    - "reads the event off the Runtime API, calls your function with it, sends the return value back as the response"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#write-for-readers-whose-first-language-may-not-be-english"
  notes: "'Ask whether the sentence describes what is happening or gestures at it.'"

- id: oop-metaphor-for-scripts
  name: "OOP encapsulation metaphor for scripts"
  kind: phrase
  description: "Calling a shell script and its helpers public/private. The OOP encapsulation metaphor does not apply."
  bad:
    - "the public-facing command"
    - "the private implementation"
  good:
    - "the entry point you run"
    - "the steps it sequences"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"

- id: vague-evaluative-adjective
  name: "Vague evaluative adjective"
  kind: word
  description: "Vague evaluative words instead of the concrete property."
  bad:
    - "fiddly"
    - "tricky"
    - "nice"
    - "convenient"
    - "clean"
    - "elegant"
    - "slick"
    - "cleaner"
  good:
    - "short"
    - "no extra shell"
    - "one function per job"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#write-for-readers-whose-first-language-may-not-be-english"
  notes: "Regex neighbours: banned words awkward, loose, terse; banned phrases 'the elegance of', 'the simplicity of'."

- id: vague-placeholder-noun
  name: "Vague placeholder where a concrete noun belongs"
  kind: phrase
  description: "'something', 'a way' standing where the concrete thing should be named."
  bad:
    - "you need something to aim at"
    - "something to work with"
    - "a way to do it"
  good:
    - "you need a structure to follow"
    - "a target"
    - "a checklist"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"

- id: open-ended-etc
  name: "'and friends' / 'and so on' / 'etc.'"
  kind: phrase
  description: "Trailing open enumerators instead of naming the category or the items."
  bad:
    - "and friends"
    - "and so on"
    - "etc."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"
  notes: "Name the category or add concrete items. (The long-sentence classifier treats these as intentionally open lists, so it is a judgment call.)"

- id: heavy-noun-phrase-back-reference
  name: "Heavy noun-phrase subject pointing at a previous claim"
  kind: sentence-pattern
  description: "A long noun phrase repeats the previous claim as the subject of a new one."
  bad:
    - "the plain-HTTP contract is also why Lambda runs any language"
  good:
    - "This is why Lambda can run any language"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"

- id: colloquial-metaphorical-verb
  name: "Colloquial or metaphorical verb with a plain alternative"
  kind: word
  description: "Colloquial verbs, jargon verbs and trade idioms that need decoding."
  bad:
    - "chunks land"
    - "load-bearing setting"
    - "hits a URL or endpoint"
    - "steer the model"
    - "mint"
    - "grab"
    - "poke at"
    - "nudge"
    - "trip"
  good:
    - "chunks arrive"
    - "required"
    - "calls / sends a request to"
    - "tell / instruct / control"
    - "create"
    - "copy"
    - "test"
    - "ask"
    - "trigger"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#write-for-readers-whose-first-language-may-not-be-english"
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
  notes: "'land' is a regex rule (banned-phrase 'land (verb)'). Keep 'steer' for a real steering API."

- id: lives-in-for-component
  name: "'lives in' / 'lives at' for a value or component"
  kind: phrase
  description: "Fine for 'the config lives in .env'. For a value or component, say 'is in' or 'runs in'."
  bad:
    - "lives in"
    - "lives at"
  good:
    - "is in"
    - "runs in"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#write-for-readers-whose-first-language-may-not-be-english"

- id: phrasal-verb-with-one-word-equivalent
  name: "Phrasal verb with a one-word equivalent"
  kind: word
  description: "Phrasal verbs readers translating word by word cannot look up."
  bad:
    - "bring up"
    - "tear down"
    - "spin up"
    - "take care of"
  good:
    - "start"
    - "delete"
    - "start / create"
    - "name the actions"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#write-for-readers-whose-first-language-may-not-be-english"
  notes: "Keep 'teardown' as the name of a step. Regex covers 'kick in/off', 'bake in', 'lean on/into', 'lock in', 'reach for', 'point to', 'break down'."

- id: cut-as-noun
  name: "'cut' as a noun"
  kind: word
  description: "'cut' as a noun reads as film/print jargon and the reader has to translate."
  bad:
    - "the first cut of the code"
    - "a clean cut"
  good:
    - "the first version of the code"
    - "the first pass at the Dockerfile"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"
  notes: "The verb form ('cut the sentence') is fine."

- id: nominalized-action
  name: "Nominalized action instead of actor + verb"
  kind: sentence-pattern
  description: "Nominalized actions and abstract subjects when we/you and a plain verb would do. Hides a direct instruction behind a noun phrase."
  bad:
    - "The next two prompts are corrections to fix both before the rest of the work continues"
    - "An additional check is performed"
    - "The approach taken here is to"
    - "participate through question submission mechanisms"
  good:
    - "We need to fix both before we continue"
    - "We also check"
    - "Here we"
    - "Ask in Slack"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#plain-words-over-abstractions"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules"

- id: filler-sometimes-precise
  name: "Words that are often filler but sometimes precise"
  kind: word
  description: "Judgment-only filler candidates."
  bad:
    - "actually"
    - "just"
    - "key"
    - "highlight"
    - "boasts"
    - "underscore"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
  notes: "'boasts a' is a regex banned phrase. In the slop-trigger analysis, dropping 'actually' moved the detector score by -0.004 (noise)."

- id: rule-of-three-rhythm
  name: "'Not X, but Y' / rule-of-three used for rhythm"
  kind: sentence-pattern
  description: "Contrast templates and triplets used for cadence rather than content."
  bad:
    - "Not X, but Y"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
    - "alexeygrigorev/stylint/style-experiment/README.md ('no ... \"not X, but Y\" constructions')"
  notes: "The 'It's not X, it's Y' form is regex-detected (banned-phrase 'negative parallelism'); tri-list covers in announcements by announcement-register 'tri-list-cover'."

- id: abstract-opener-announcing-move
  name: "Abstract opener that announces the next move"
  kind: sentence-pattern
  description: "Abstract openers that announce the next move without adding information. Replace them with the concrete action."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
  notes: "Regex neighbours: 'the goal is', 'the idea is', 'the intent is', 'here is a ...'."

- id: fragment-for-emphasis
  name: "Sentence fragments for rhythm or emphasis"
  kind: sentence-pattern
  description: "Fragments used for rhythm or emphasis. Use a subject and a verb."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
  notes: "Mechanised partially by label-fragment, anaphoric-no, past-tense-fragment and choppy-rhythm. But alexey-draft.md warns not to add casual fragments to simulate humanity."

- id: document-as-actor
  name: "Document or artifact as the subject of an action verb"
  kind: sentence-pattern
  description: "Sentences where a document or artifact is the subject of an action verb. Address the reader instead."
  bad:
    - "This workshop turns theory into practice."
  good:
    - "We turn theory into practice in this workshop."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
  notes: "Narrow forms caught by abstract-subject 'content as actor' and 'folder/file as actor'."

- id: anthropomorphized-tool
  name: "Anthropomorphized tool, product or project"
  kind: sentence-pattern
  description: "Tools, products, projects or frameworks given human acts (ask, answer, want)."
  bad:
    - "FastAPI asks the agent what it needs"
  good:
    - "The agent calls the search tool"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
  notes: "'A project cannot \"ask\" or \"answer\".' Regex covers narrow forms: 'agent decides', 'teaches us (non-human)', 'suffer', 'walk the text'."

- id: editorializing
  name: "Editorializing not in the source"
  kind: register
  description: "No editorializing unless the source said it. State the fact and move on."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#judgment-patterns"
  notes: "Regex covers surprisingly, remarkably, 'the key insight', 'this is where it gets interesting'."

- id: loop-metaphor
  name: "'loop' as a vague metaphor"
  kind: word
  description: "'loop' standing in for a process, workflow, or cycle is a vague metaphor. Keep it for a literal for/while loop, the agent/tool/runtime/event loop, or 'feedback loop'."
  bad:
    - "The full loop has four stages."
    - "This closes the comparison loop."
    - "Look at the whole product loop."
    - "Set up a fast local loop."
  good:
    - "The weekly workflow has four stages."
    - "This completes the comparison."
    - "Look at the whole product lifecycle."
    - "Set up a fast local dev cycle."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#dont-use-loop-as-a-vague-metaphor"
  notes: "Test: point to the literal loop in the code. Regex covers 'close the loop', 'tight loop', 'tight inner loop'."

- id: empty-framing-sentence
  name: "Empty framing sentence"
  kind: sentence-pattern
  description: "Content-free sentences that frame the work without adding information. True but tell the reader nothing they can act on."
  bad:
    - "We start from a finished project."
    - "Everything runs on a laptop."
    - "That is good for testing."
  good:
    - "In the snake-game workshop we built `App.jsx` and `SnakeGame.jsx`, so we already have a working app to extend."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#drop-empty-framing-sentences"
  notes: "'Everything runs on a laptop' form is regex-detected (banned-phrase 'runs on a laptop (filler)', added 2026-06-11, edc67ed)."

- id: the-user-instead-of-you
  name: "'the user' instead of 'you'"
  kind: register
  description: "Address the reader, not 'the user'."
  bad:
    - "the user"
  good:
    - "you"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#address-the-reader-not-the-user"

- id: elegant-variation
  name: "Synonym rotation (elegant variation)"
  kind: word
  description: "Rotating through synonyms for the same thing for variety. Pick one name and stick with it."
  bad:
    - "the tool / the platform / the solution"
    - "An index does not need to become a retrieval layer, search engine and knowledge platform within one paragraph."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#repeat-words-rather-than-swap-synonyms"
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#sound-like-someone-explaining-what-they-did"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md (item 7: 'Remove decorative synonyms')"

- id: trailing-abstract-gerund
  name: "Trailing -ing clause"
  kind: phrase
  description: "Drop trailing abstract gerunds."
  bad:
    - "highlighting its importance"
    - "reflecting the trend"
    - "emphasizing the value"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#trailing--ing-clauses"
  notes: "The leading form is regex-detected by gerund-opener."

- id: gendered-generic-referent
  name: "Gendered generic referent"
  kind: word
  description: "Use person, someone, and they for generic referents."
  good:
    - "person"
    - "someone"
    - "they"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#gender-neutral-language"

- id: disconnected-paragraphs
  name: "Disconnected consecutive paragraphs"
  kind: paragraph-pattern
  description: "Consecutive paragraphs that feel disconnected need a bridge or a restructure. Subsections inside one section should relate to each other."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#bridge-sentences-and-section-flow"

- id: backward-forward-reference
  name: "Backward or forward reference"
  kind: phrase
  description: "If you write a backward or forward reference, move the content."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#place-content-where-it-belongs"
  notes: "Regex covers 'as mentioned above', 'as described earlier', 'the/a ... below', 'as we shall see', 'for reasons that will become clear'."

- id: stranded-modifier
  name: "Modifier stranded far from its target"
  kind: sentence-pattern
  description: "A modifier stranded far from its target reads ambiguously."
  bad:
    - "we published a post about dropping a database in front of everyone"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#keep-modifiers-next-to-what-they-modify"

- id: wordy-verb-construction
  name: "Wordy 'have had ... to' verb construction"
  kind: phrase
  description: "Collapse 'have had... to' forms into the plain past or present."
  bad:
    - "I've had this idea for a long time to X"
    - "I'd already described"
    - "I have been meaning to"
  good:
    - "I wanted to X for a long time"
    - "I already described"
    - "I want to / I planned to"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#wordy-verb-constructions"

- id: idea-buried-in-bullet
  name: "Idea buried in a bullet"
  kind: structure
  description: "Bullets are for scannable parallel items. If one bullet needs a paragraph, pull it out into text."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#dont-bury-an-idea-in-a-bullet"

- id: bulleted-action-chain
  name: "Chain of actions turned into bullets"
  kind: structure
  description: "Bulleting a chain of actions makes the text feel robotic. Parallel-completion test: if one lead-in can't be finished by every item without re-introducing the subject or verb, split into sentences instead."
  bad:
    - "Claude segmented the image, converted each piece to SVG, then assembled the result, which Codex later refined. (as bullets)"
  good:
    - "Five sponsors back the course: MongoDB, Comet, Opik, Unsloth and ZenML. (list OK)"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#list-vs-sentence-split-the-parallel-completion-test"
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#choose-the-structure-from-the-assignment"
  notes: "Partly mechanised in the long-list-likely / long-clause-likely classifier (ACTION_CHAIN_RE). alexey.md: 'Use lists for actual steps, options, commands or parallel facts. Keep the reasoning that connects decisions in paragraphs.'"

- id: overview-body-duplication
  name: "Overview bullet repeated verbatim in the body"
  kind: structure
  description: "If an overview lists bullets and the body expands them, do not repeat the same one-line description in both."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#anti-duplication-when-expanding-an-overview"

- id: need-for-conditional
  name: "'need' for a conditional requirement"
  kind: word
  description: "Use 'need' only for universal requirements. Use 'may need' for conditional ones."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#may-need-vs-need"

- id: emphatic-do
  name: "Emphatic 'do'"
  kind: word
  description: "Drop emphasis do."
  bad:
    - "Or you do start"
  good:
    - "Or you start"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#do-for-verb-emphasis"

- id: invented-facts
  name: "Invented facts, reasons or measurements"
  kind: content
  description: "Facts, rationale, experiences, dialogue, dates, prices, measurements, emotional reactions, links or future plans not in the source. Vague is better than wrong."
  bad:
    - "invented laptop requirements (Luna article 005)"
    - "claims about typing and screen size (Luna 005)"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/polish.md#dont-assume-facts-not-in-the-source"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#source-notes"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#correct-the-habits-the-checker-cannot-settle"
    - "alexeygrigorev/stylint/research/luna-100/README.md#revision-approach"
  notes: "'Do not add measurements or file paths to make a paragraph appear concrete.' 'First person does not give permission to invent autobiography.' 'Don't invent a fact to make a sentence earn its place.' (empty-rhetoric)."

- id: stiff-formal-wording
  name: "Stiff formal wording"
  kind: register
  description: "Stiff, formal wording instead of explaining the work to a colleague."
  bad:
    - "The implementation contains two primary artifacts."
    - "execute (when not the precise API word)"
    - "artifact"
    - "reference implementation"
  good:
    - "The finished app has two main files: `App.jsx` for the page shell and `SnakeGame.jsx` for the game logic."
    - "run / call / do"
    - "finished app / preview / file / tool"
    - "code repo / final code / working version"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#tone-first"
  notes: "Also avoid loose wording: 'The app is split into two bits.' 'reference implementation' is a regex banned phrase."

- id: production-meaning-real
  name: "'production' / 'workflow' used loosely"
  kind: word
  description: "'production' when the sentence only means real, larger, or more complete; 'workflow' in normal text outside Temporal/GitHub Actions/named workflow terms."
  good:
    - "flow"
    - "way of working"
    - "the action"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#tone-first"

- id: internal-process-leak
  name: "Internal process leaking into published text"
  kind: content
  description: "Transcripts, scratch files, /tmp, subagents, source-of-truth rules, missing evidence, notes about how the write-up was produced, or authoring phrases in a published page."
  bad:
    - "in your checkout"
    - "local checkout"
    - "open it in the reference repo"
    - "local source"
    - "source material"
    - "the source folder"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules"
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#content-rules-include-and-leave-out"
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#links"
  notes: "'source material' as an opener is regex-detected (banned-phrase 'scope/source material opener')."

- id: leaked-assignment-instructions
  name: "Assignment instructions leaked into prose"
  kind: content
  description: "Scope exclusions, fact IDs, required-content labels and directions about where to stop, repeated as article prose; negative instructions embedded in a fact turned into unprompted disclaimers."
  bad:
    - "It does not cover deployment permissions, port forwarding or voice transcription."
    - "I wasn't claiming that LSH was the fastest or best method."
  good:
    - "Delete from the article and keep the instruction in the brief."
    - "Keep the supported reason for choosing LSH; omit the disclaimer."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-brief.md"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md"
    - "alexeygrigorev/stylint/research/alexey-voice/README.md#corrections-worth-retaining"
  notes: "Measured on SQLiteSearch holdout: v2 draft had 4 findings and the disclaimer; with the instruction moved out of the fact list, 1 finding and no disclaimer (one resample, not a controlled effect)."

- id: streamy-detail
  name: "Streamy detail with no instructional value"
  kind: content
  description: "Typos, false starts, self-corrections, pauses, and asides explaining what was just said, carried over from a transcript."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules"

- id: missing-why
  name: "Fact without the reason"
  kind: content
  description: "Every design choice, helper, and new section needs the reason, not just the fact. Ground every why in a concrete reader benefit, not abstract virtue."
  good:
    - "We use `AsyncOpenAI` because the model response arrives as a live stream, not as one big finished string."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#voice-rules"

- id: intensity-mismatch
  name: "Intensity or certainty upgraded beyond the source"
  kind: register
  description: "Making the text more excited, certain or successful than the source; replacing source words like 'like', 'works', 'simple' with stronger ones; dropping qualifications like probably, for my use, at first, sometimes, I think."
  bad:
    - "I would probably use this for my project -> This is the right choice for production"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/voice.md#source-notes"
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#sound-like-someone-explaining-what-they-did"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md (item 5)"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-brief.md"
  notes: "'Do not upgrade something that worked for one notebook into the best design for production.' Also preserve numerical bounds: 'six or more' is not 'more than six'."

- id: lost-decision-reasons
  name: "Lost connection between need and decision"
  kind: content
  description: "A summary that keeps only the topic and conclusion, or a tool list, loses the reasons each decision was made."
  bad:
    - "The architecture demanded an integrated retrieval solution"
    - "Those needs explain the field boosting and keyword filtering in minsearch."
  good:
    - "I wanted search inside the notebook"
    - "So the first version already had field boosting and keyword filtering."
    - "Participants had to download the file again whenever I changed it. So I packaged the library and published it on PyPI."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#preserve-the-material-that-makes-the-account-personal"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md (items 1-2)"
    - "alexeygrigorev/stylint/research/alexey-voice/README.md"
  notes: "Research finding: 'The most useful intervention was preserving the author's reasons for decisions before asking a model to write.'"

- id: grand-motive-substitution
  name: "Ordinary motive replaced by architectural virtue"
  kind: content
  description: "Replacing ordinary motives (knowing a tool, avoiding setup for a lesson, a command painful to type) with claims about architectural purity or engineering maturity."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#sound-like-someone-explaining-what-they-did"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"

- id: author-in-third-person
  name: "Author described as 'the author' / 'the researcher'"
  kind: register
  description: "An explanation in Alexey's voice refers to him as the author or the researcher instead of I."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
    - "alexeygrigorev/stylint/research/luna-100/README.md (article 070)"
  notes: "Name-based form regex-detected by third-person."

- id: invented-causal-link
  name: "Invented causal link or chronology"
  kind: content
  description: "Turning two adjacent facts into a new because/so relationship, or implying an order between features that were present together."
  bad:
    - "The draft made warm-up support depend on bodyweight exercise tracking, although the source listed them as separate requirements. (Luna 069)"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md (item 6)"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-brief.md"
    - "alexeygrigorev/stylint/research/luna-100/README.md#revision-approach"

- id: slogan-or-staged-reveal
  name: "Slogans, staged revelations, clever symmetry, lesson labels"
  kind: sentence-pattern
  description: "Polished slogans, invented suspense, exaggerated reactions and lesson labels added to an explanation."
  bad:
    - "From friction to freedom"
    - "The workflow unlocked a new level of flexibility. The real win wasn't the technology. It was freedom from the desk."
    - "The key takeaway"
  good:
    - "I run the agents in tmux sessions on the server. When the phone disconnects, I reconnect and continue the same task."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#correct-the-habits-the-checker-cannot-settle"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md (item 4)"
  notes: "The 'Before' example is labelled a constructed editing example, not an approved quotation."

- id: manufactured-ending
  name: "Manufactured success, lesson or reflection ending"
  kind: structure
  description: "Manufacturing a success story, a concluding lesson, a reflection heading, a future plan or a subscription request to finish a piece. An unsuccessful project can end unsuccessfully."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#choose-the-structure-from-the-assignment"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md (item 8)"

- id: fixed-template-structure
  name: "Fixed article template"
  kind: structure
  description: "Imposing one article shape: four to six headings, fixed word count, mandatory roadmap, reflection section or subscribe line, mandatory anecdote or CTA."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#choose-the-structure-from-the-assignment"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-rewrite.md (item 8)"
    - "alexeygrigorev/stylint/research/alexey-voice/README.md"
  notes: "The synthetic style-experiment corpus (250 drafts) was generated with exactly such a template; research flags it as stress-test material, not positive examples."

- id: broad-ai-introduction
  name: "Broad AI introduction and hype"
  kind: register
  description: "Broad AI introductions, hype, rhetorical questions used as hooks."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
  notes: "'In today's' is a regex banned phrase; rhetorical openers are question-opener."

- id: simulated-humanity
  name: "Casual slang, typos or jokes to simulate humanity"
  kind: register
  description: "Adding casual slang, typos or jokes to make a draft look human."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
  notes: "Measured: casual filler ('ok so basically ... idk thats it lol') around a clean sentence scored 0.42 on voi-slop-detect - it lowers the score but is explicitly not allowed."

- id: uniform-dense-paragraphs
  name: "Whole article of equally dense paragraphs"
  kind: paragraph-pattern
  description: "Packing need, attempt and observation into long, similar blocks. The archive separates these moves into short paragraphs."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#keep-the-rhythm-flexible"
    - "alexeygrigorev/stylint/stylint/style_guide/prompt-alexey-draft.md"
  notes: "Mechanised as stylint:dense-paragraph-run (see that entry). Do not add headings merely to interrupt a run."

- id: rhythmic-repetition-slogan
  name: "Repetition for a memorable line"
  kind: sentence-pattern
  description: "Using repetition to create a memorable line rather than to clarify the subject."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/alexey.md#keep-the-rhythm-flexible"
  notes: "The archive repeats sentences beginning with 'Some' in one intro; 'That observation does not justify adding rhythmic slogans to new drafts.'"

- id: emoji-heading
  name: "Emoji prefix on headings"
  kind: formatting
  description: "No emoji prefixes on headings."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#headings"

- id: numbered-headings
  name: "Numbered headings"
  kind: formatting
  description: "Do not number headings unless a table of contents uses the same numbers."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#headings"

- id: thin-section
  name: "Thin ## section"
  kind: structure
  description: "If a ## section has one code block and two sentences, merge it with a sibling."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#headings"

- id: missing-code-ticks
  name: "Identifiers without code ticks"
  kind: formatting
  description: "Use code ticks around filenames, function names, class names, env vars, module names, and regexes."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#formatting-choices"

- id: imports-grouped-at-top
  name: "Imports grouped in a separate top cell"
  kind: formatting
  description: "Import statements live in the block where the library is first used; import each library once per write-up."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#code-blocks"

- id: definition-and-call-in-one-block
  name: "Definition and first call in one block"
  kind: formatting
  description: "Separate a class or function definition from its first call. Do not hide the call at the bottom of a long definition block."
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#block-splitting"

- id: click-here-link
  name: "Non-descriptive link text"
  kind: formatting
  description: "External links use descriptive text, not 'click here' or 'link'. Do not link into unrelated repos by relative path."
  bad:
    - "click here"
    - "link"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/formatting.md#links"

- id: defensive-example-code
  name: "Defensive coding in examples"
  kind: content
  description: "try/except and speculative validation in teaching examples. Examples show the happy path; let required keys fail loudly."
  bad:
    - "data.get('web', {}).get('results', [])"
  good:
    - "data['web']['results']"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/code-style.md"
  notes: "The chained .get form is regex-detected by chained-get."

- id: pasted-internals
  name: "Pasting a file's internal implementation"
  kind: content
  description: "When documenting a code file, show how to call it and what it returns, link the full file; don't paste pooling math or normalization steps."
  bad:
    - "def encode(self, text): ... (pooling math)"
  good:
    - "vec = embedder.encode(\"a short sentence\")  # (384,)"
  detect: llm-prompt
  source:
    - "alexeygrigorev/stylint/stylint/style_guide/code-style.md#show-usage-not-internals"
~~~

## Coverage

- Total tells: 442.
- Regex/logic-detected (`detect: stylint:<tag>`): 360. Of these, 65 are the rule tags themselves (all 65 in `tags.py`; 6 are umbrellas), 77 banned words, 139 banned phrases, 59 banned phrase patterns (12 emit `abstract-subject`), 6 banned openers, 5 cleft sub-patterns, 9 announcement-register patterns. Within the tags, `passive-voice` needs `--nlp` (nltk), `slop-score` and `slop-trigger` need `--slop` (model, not regex), and `backticks-in-link` is off by default. 184 regex entries have bad examples from tests or explanations.
- Prompt-only (`detect: llm-prompt`): 82, from the style guides and prompts. A further 22 guide passages describe tells that are already regex rules; they were merged into those entries' `source`/`notes` instead of duplicated.
- Not tells, skipped: tool/CLI behaviour (`--workflow`, `--fix`, config), `agents.md` workflow steps, `candidates.py` (a recall-first finder that lists tool-as-actor sentences for the noun-phrase-smell prompt, recorded under `named-tool-as-role-actor`), and `docs/refactoring_plan.md` (code refactor plan). The repo has no `style-guide/` directory; the guides are in `stylint/style_guide/`.
