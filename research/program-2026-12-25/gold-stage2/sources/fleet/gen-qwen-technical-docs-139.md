Model: qwen3.8-max
Genre: technical-docs
Topic: sorting sports roster imports by last name while preserving accented characters in Python
Prompt: Write a technical documentation section about sorting sports roster imports by last name while preserving accented characters in Python (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

## Sorting roster imports by last name

Roster imports from CSV files or league-management systems arrive with player names in mixed form, frequently containing accented characters (José Álvarez, Siobhán Ní Bhraonáin, Tomás Müller). Python's default `sorted()` compares strings by Unicode code point, so "Álvarez" lands after every unaccented surname from A–Z, because "Á" (U+00C1) has a higher code point than "Z". The result is surprising grouping in roster listings and printed lineups.

The fix is to sort with a collation-aware key while leaving the stored data untouched: normalization belongs in the sort key, not in the records.

A dependency-free approach builds the key from an NFD decomposition and strips combining marks:

```python
import unicodedata

def surname_key(name: str) -> tuple:
    folded = unicodedata.normalize("NFD", name)
    base = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return (base.casefold(), folded)

roster.sort(key=lambda p: surname_key(p["last_name"]))
```

The first tuple element makes "Álvarez" sort adjacent to "Alvarez" in plain Latin order. The second element — the full decomposed string — is a deterministic tiebreaker for names that become identical once accents are removed ("Sørensen" vs. "Sorensen"). Because the key is computed from the original string, `p["last_name"]` keeps its accents in every output.

For fully locale-correct collation — Swedish, where "Å" sorts after "Z", or German phonebook order, where "ä" equals "ae" — use PyICU:

```python
import icu
collator = icu.Collator.createInstance(icu.Locale("sv_SE"))
roster.sort(key=collator.getSortKey)
```

Avoid `locale.strxfrm` in containerized deployments: unless the OS locale is actually installed, it silently falls back to C collation, reintroducing code-point ordering.

Finally, sort on the surname field only after parsing it out of "Last, First" or "First Last" import formats; if the feed mixes both, normalize to a structured `{"first", "last"}` record before sorting, and never overwrite the accented display name with the de-accented key.
