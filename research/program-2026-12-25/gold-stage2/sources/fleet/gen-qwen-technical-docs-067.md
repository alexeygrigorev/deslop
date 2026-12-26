Model: qwen3.8-max
Genre: technical-docs
Topic: saving image descriptions in static-site front matter for a local photo archive
Prompt: Write a technical documentation section about saving image descriptions in static-site front matter for a local photo archive (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Image descriptions in front matter

Every photo in the archive is a Markdown file with the description stored in YAML front matter. The build reads these fields to generate captions, `alt` attributes, and the index listings — there is no separate database, so the content directory remains the single source of truth.

```yaml
---
title: Harbor at dusk
image: photos/2024-03-12-harbor.jpg
description: >
  Fishing boats moored along the east pier, shot from the seawall
  looking south. Low sun, long shadows across the water.
tags: [harbor, boats, dusk]
---
```

**Field notes**

- `title` — short label used in the gallery grid and page `<title>`. Keep it under ~6 words.
- `image` — path relative to the site root, not to the Markdown file.
- `description` — the substantive caption. Use the folded scalar (`>`) for anything longer than one line. This text is also emitted as the `alt` attribute, so write what a screen-reader user needs to know: subject, place, orientation, notable details. Aim for 1–3 sentences; index cards truncate around 280 characters.
- `tags` — optional, lowercase, used by the tag pages.

Describe content, not mood. "Fog on the ridge trail near mile 4" is useful; "a hauntingly beautiful morning" is not. Don't restate the title inside the description, and don't include the date — it already lives in the filename and front matter metadata.

**Verification**

The gallery template renders `{{ .Params.description }}` as both `<figcaption>` and `alt`. If the field is missing, the build falls back to `title` and logs a warning, so a clean build implies every photo has a description. Since the archive is local, descriptions are also the search interface: `grep -rl "description:.*ridge" content/` finds matching photos faster than any generated index.

When adding a batch of photos, write descriptions at import time. Retrofitting them across a few hundred files is the one task in this workflow that doesn't scale.
