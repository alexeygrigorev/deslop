Model: qwen3.8-max
Genre: technical-docs
Topic: rendering transcripts with chapter anchors in a static oral history site
Prompt: Write a technical documentation section about rendering transcripts with chapter anchors in a static oral history site (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Rendering Transcripts with Chapter Anchors

### Overview

Transcript pages are rendered at build time from Markdown source files paired with a chapter manifest. Each transcript lives in `content/oral-histories/<slug>.md`, and its chapters are declared in that file's front matter:

```yaml
---
title: "Interview with Ruth Okafor"
recorded: 1998-04-12
chapters:
  - id: childhood
    label: "Childhood in Enugu"
    timecode: "00:00:00"
  - id: migration
    label: "Moving to London"
    timecode: "00:14:32"
---
```

### Build pipeline

The static site generator reads the front matter and emits one HTML page per interview. For each chapter entry it generates:

1. An anchor element `<h2 id="{chapter.id}">` wrapping the chapter label, inserted at the position in the body marked by a `[[chapter:{id}]]` placeholder.
2. A sidebar table of contents linking to `#{chapter.id}` for every chapter in order.
3. Optional `data-timecode` attributes on each heading, which the audio player widget uses to seek playback when a chapter link is clicked.

Placeholders that do not match any declared chapter fail the build; declared chapters with no matching placeholder emit a warning. This keeps the manifest and the body synchronized without runtime checks.

### Deep linking

Because chapter IDs are stable and part of the source files, URLs of the form `/oral-histories/ruth-okafor/#migration` survive rebuilds. External citations, including DOIs registered with the library consortium, rely on this stability: chapter IDs must never be renamed casually. When a rename is unavoidable, add a `redirects` entry mapping the old fragment to the new one, and note the change in the interview's changelog section.

### Accessibility notes

Rendered headings use semantic `<h2>` elements in document order, and the sidebar TOC is wrapped in `<nav aria-label="Chapters">`. Timecodes are exposed to screen readers as visible text adjacent to each heading rather than only as data attributes.

### Testing

Run `make build` locally; the build fails on duplicate chapter IDs within a transcript, missing placeholders, or malformed timecodes. Snapshot tests in `tests/render/` compare generated HTML against fixtures committed to the repository.
