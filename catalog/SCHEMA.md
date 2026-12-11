# Tell entry format

Each source file in `catalog/sources/` lists AI tells as YAML-like markdown blocks, one per tell:

```yaml
- id: kebab-case-name            # stable id, reused across sources when it is the same tell
  name: Short human name
  kind: word | phrase | sentence-pattern | paragraph-pattern | structure | formatting | register | content
  description: One or two sentences on what it is and why it reads as AI.
  bad:                           # real examples from the source, verbatim where possible
    - "..."
  good:                          # the fix, if the source gives one
    - "..."
  detect: regex | stylint:<tag> | llm-prompt | detector | manual
  pattern: "..."                 # regex or stylint pattern if any
  source:                        # where it comes from: repo, path, commit or date
    - repo/path#anchor
  notes: anything else (scope: posts vs pages, Alexey's own correction id like t77u, date)
```

Keep the source's wording for rules and examples. Do not invent examples. One entry per distinct tell; if a source lists the same tell twice, merge.
