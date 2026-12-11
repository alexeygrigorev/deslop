# Positioning

## Goal

Help creators produce more natural content. Not bypass detectors. (Alexey, 2026-12-11.)

A creator writes with AI help, then deslop shows them which phrases make the text read as AI-written and how to fix each one, in their own voice, without losing facts or making the writing worse. The detector score is a measuring stick for "reads as AI", not the goal.

## Decision (Alexey, 2026-12-11)

The space is crowded (150+ humanizers, free agent skills, Grammarly, open models). Plan: use deslop internally first (Alexey's content pipeline, writing assistant, agents), and test outside interest with a standalone landing page for Unslop (not part of alexeygrigorev.com, Alexey 2026-12-11; hosting decided after he sees it). Build more only if people show interest. Expensive training rounds pause until the highlighter wins a blind test against Claude + humanizer.

## Main feature: the highlighter

The highlighter is the main feature (Alexey, 2026-12-11). It marks the giveaway phrases (whole phrases, clauses or sentences), and for each one offers a fix that was checked to lower the "reads as AI" signal while keeping the meaning. The writer decides. See [highlighter.md](highlighter.md).

The rewrite model is secondary: it proposes fixes and can apply them in bulk, but every change is shown and reversible.

## Stance

- We never optimize for passing a specific detector, and we do not market "undetectable" output.
- No watermark removal.
- No student or "bypass Turnitin" marketing; academic evasion is out of scope.
- An edit that only lowers a score (drops a period, adds a typo, flattens the text) is a bad edit. Quality and facts come first (see [findings.md](findings.md): the detector rewards flat template text).
- Commercial detectors may be used only as a second opinion in our own evaluation, never as a target in the product.

## Humanizer and other tools (Alexey, 2026-12-11)

We don't copy humanizer (or any tool): we incorporate ideas in our own words with a reference to the source, and compare against the real tool as an external baseline. No verbatim prompt text or examples from it in our code, catalog or product.

## Who it is for

From the market research ([market.md](market.md)), in order of fit with this stance:
1. Developer-creators and technical newsletter writers (Alexey's own audience; reachable; care about voice and readability; today use free skills).
2. LinkedIn creators and founders (reach and reader trust; LinkedIn's "seems like AI slop" button).
3. Substack writers (readers scan posts with Pangram).
4. Freelance and content writers whose clients reject AI-sounding drafts (care about quality, not only detectors).
5. Non-native English professional writers told their writing sounds robotic.

Not for: students evading detectors; bulk SEO.

## What makes it different

Nothing on the market (humanizers, detectors, free de-AI skills) combines: (a) showing which phrase gives the text away, (b) a fix checked to keep facts and not make the sentence worse, (c) moving toward the author's own voice. Humanizers chase the detector score and are widely reported to make writing worse; free skills remove tics without adding voice.
