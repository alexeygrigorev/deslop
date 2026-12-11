# Use cases (Alexey, 2026-12-11)

"My goal is to have something that solves my problem: 1) social media on autopilot that doesn't look like absolute slop, 2) helping me with content on Substack."

The landing page (alexeygrigorev.com/unslop) is a side test of outside interest; these two use cases decide what gets built.

## 1. Social media on autopilot, not slop

Flow today: agents (Orin, Mira) write posts into DataOps promotion units (`alexey-social`, `dtc-social`), Alexey approves, DataOps schedules them in Typefully.

Unslop's place: a check inside that flow, before approval.
- `unslop` service on pgx2 (LAN and tailnet only) with a small CLI for the agents: `unslop check FILE` returns flagged phrases with checked fixes; `unslop fix FILE` applies only fixes that pass all gates (meaning and facts kept, fluent, no markdown, not cosmetic) and leaves good text alone.
- The posting skills (social-content-studio, datatalks-event-promotion) call it before a unit is approved, in place of the bare slop score.
- Prevention: the tells catalog (`catalog/tells.yaml`, incl. humanizer's patterns) goes into the writing prompts.
- Source material: drafting from Alexey's own words (voice notes, transcripts) gives the most natural posts; his English voice transcripts score 0.006-0.024. Light edits beat rewrites in the blind test.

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
