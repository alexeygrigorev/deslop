# Use cases (Alexey, 2026-12-11)

**Core requirement (Alexey, 2026-12-12):** "I want a model that turns a paragraph of AI slop into normal text without losing information there." The main tool is a paragraph rewriter: same content, same information, normal human prose out. It does not turn articles into posts or change the format. `unslop write` (notes to post) is secondary.


"My goal is to have something that solves my problem: 1) social media on autopilot that doesn't look like absolute slop, 2) helping me with content on Substack."

The Unslop landing page (standalone, not part of alexeygrigorev.com) is a side test of outside interest; these two use cases decide what gets built.

## 1. Social media on autopilot, not slop

Flow today: agents (Orin, Mira) write posts into DataOps promotion units (`alexey-social`, `dtc-social`), Alexey approves, DataOps schedules them in Typefully.

Unslop's place: a check inside that flow, before approval.
- `unslop` service on pgx2 (LAN and tailnet only) with a small CLI for the agents: `unslop check FILE` returns flagged phrases with checked fixes; `unslop fix FILE` applies only fixes that pass all gates (meaning and facts kept, fluent, no markdown, not cosmetic) and leaves good text alone.
- The posting skills (social-content-studio, datatalks-event-promotion) call it before a unit is approved, in place of the bare slop score.
- Prevention: the tells catalog (`catalog/tells.yaml`, incl. ideas from humanizer in our own words) goes into the writing prompts.
- Source material: Alexey's notes and transcripts say what to write. The voice target is his own written prose from before AI drafting (pre-2023 blog posts, early DTC posts), not transcripts: transcripts are speech and score low for that reason (Alexey, 2026-12-11). Light edits beat rewrites in the blind test.

## 2. Substack content

Flow today: telegram-writing-assistant turns notes into article drafts; Alexey edits and publishes on aishippingblog.com.

Unslop's place: a review aid, not an auto-rewriter.
- Run the windowed highlighter on each draft (paragraph windows; long texts need it).
- Show flagged phrases and proposed fixes per paragraph (the review tool's long-text view).
- Alexey accepts, edits or rejects each fix; his decisions go to `data_gold/comments.jsonl` and train it further.

## Order of work

1. Finish the fixer repair (whole-sentence edits, fluency and meaning gates) and confirm on a blind test that it at least does not make text worse than Claude + humanizer.
2. `unslop` service and CLI on pgx2.
3. Wire into the social flow (agents call it before approval).
4. Wire into the writing assistant (highlights and fixes on drafts).

## How we measure success (Alexey, 2026-12-11: "the goal to achieve 0.2 is a proxy")

The slop score below 0.2 is a proxy, not the goal. It can be lowered by flat, transactional or even broken text. Success is:
1. Alexey's verdicts: share of agent-written posts he approves without rewriting; his good/bad marks on fixes in the review tool.
2. Blind judgement: output reads more natural than the original and at least as good as Claude + humanizer, with meaning and facts intact.
3. The detector score as a guardrail: it must not go up; a low score is a sanity check, never the target.

## The solution can be a combination (Alexey, 2026-12-11)

"If our solution at the end is a combination of multiple things it's fine as long as it solves my problem." Aim for the cheapest combination that gets posts approved without rewriting:
1. Source: Alexey's notes and transcripts for content; his pre-2023 written prose for voice.
2. Prevention: writing prompts carry the catalog rules (incl. ideas from humanizer, in our own words).
3. Check: stylint rules + highlighter flag what slipped through; fixes only where they pass the meaning and fluency gates.
4. Review: Alexey approves or marks; marks feed the rules and the checker.
A custom model is used only where it beats Claude + humanizer on a blind test or Alexey's marks.

## The highlighter is part of the process (Alexey, 2026-12-11)

"I want to use the highlighter as a part of the process." Every unslop flow is highlight-driven: highlight -> fix only the highlighted phrases -> re-highlight, until nothing is highlighted or there is no gain (max 3 rounds). No blind full rewrites. `write` drafts from the source and then enters the same loop. Fully AI-written texts saturate the document score, so highlights use local (per-sentence/window) scores plus calibrated tells. The highlights of each round stay visible to the writer.

## House style is enforced, not only AI tells (Alexey, 2026-12-11)

"Yes they fire on human prose but I don't want to have them in my writing." The Simple Wikipedia calibration only decides what is labelled an AI tell. House-style rules (no em/en dashes or double hyphens, no semicolons, use contractions) are enforced on every unslop output regardless.

## Comma style (decided 2026-12-12; Alexey: "you decide")

Light commas, like Alexey's pre-2023 writing: keep commas where leaving them out confuses the reader or breaks grammar (lists, long joined clauses, non-restrictive clauses, long introductory clauses); drop optional ones after short openers ("Sometimes", "Currently", "So"). No comma splices. The detector reacts mostly to commas (findings.md), so this is also what brings clean drafts under 0.2 without breaking grammar.
