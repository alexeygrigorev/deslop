Model: gemini-4-hydrogen-medium
Genre: email-newsletter
Topic: why evaluation datasets age faster than production prompts
Prompt: Write a newsletter email about why evaluation datasets age faster than production prompts

**Subject:** Your eval set from January is probably lying to you

Hi everyone,

Teams spend weeks curating a clean 200-example evaluation suite before launching an LLM feature, wire it into CI, and then barely touch it for the next six months.

The problem is that **evaluation datasets age faster than production prompts**.

Your users don't sit still. Once a feature ships, people immediately start using it in ways your product team never imagined during prototyping:
- They paste messy multi-page PDFs instead of neat three-sentence queries.
- They switch languages mid-prompt or use internal company jargon.
- Seasonal shifts (tax season, holiday returns, back-to-school) introduce completely new failure modes.

Meanwhile, your static January eval suite still gives you a comforting 94% green checkmark every time you tweak a system prompt. You end up optimizing for yesterday's traffic while real users hit silent regressions today.

### A Simple Habit to Keep Evals Honest
Once every two weeks, pull 25 random production traces—specifically filtering for low user ratings, retries, or long latency—and add 5 to 10 of the trickiest ones straight into your golden eval set. Retire a few stale synthetic examples at the same time so the suite stays fast and focused.

Your evals shouldn't be a museum of launch day. Treat them like a living log of how your users actually break things.

See you next week,
Elena
