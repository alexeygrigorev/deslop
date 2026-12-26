Model: claude-sonnet-5-6
Genre: wiki-definition
Topic: technical debt
Prompt: Write a short wiki-style definition article about technical debt

# Technical Debt

**Technical debt** is a metaphor in software development describing the future cost incurred when a quicker or simpler solution is chosen over a more thorough one. The term was coined by programmer Ward Cunningham, who used it in the early 1990s to explain to stakeholders why code needed to be revisited.

## The metaphor

Like financial debt, technical debt allows something to be obtained sooner. The **principal** is the work required to fix the shortcut. The **interest** is the ongoing extra effort it causes, such as slower development, more defects and harder onboarding.

## Types

Martin Fowler proposed a quadrant that classifies debt along two dimensions:

- **Deliberate vs. inadvertent:** whether the team knew it was taking a shortcut.
- **Prudent vs. reckless:** whether the choice was reasonable given what was known.

## Common causes

- Deadline pressure
- Missing or inadequate tests
- Outdated dependencies
- Changing requirements that the original design did not anticipate
- Insufficient documentation

## Management

Typical practices include tracking debt items in the backlog, reserving a portion of each development cycle for refactoring, and addressing debt in areas of code that change frequently. Not all debt needs to be repaid: a shortcut in code that will soon be deleted may cost little.

## Criticism

Some argue that the term is used too broadly, becoming a label for any code a developer dislikes, which weakens its usefulness in discussions with non-technical colleagues.
