# Lens 4: manual craft and the formatting hypothesis (25 Dec 2026)

Controlled experiment on T1's content (`corpus/t1-c5-reading-list.md`). Every variant keeps the same six articles, the same links and the same math spans; only the presentation and wording change. All five variants were scored in one run with the local scorer (`~/.local/bin/slop-detect`), same conditions.

## Scores

| Variant | Format | Score (local) |
| --- | --- | --- |
| V0 | Baseline: intro + numbered list, parallel item skeletons | 0.960 |
| V1 | Plain prose paragraphs, no list, no bold lead-ins | 0.968 |
| V2 | MLWiki definition-table style (bold linked label, description cell) | 0.872 |
| V3 | Numbered list kept, openings and lengths varied, one concrete detail per item from the article's own lead | 0.980 |
| V4 | Best shot per the deslop checklist: free restructure, concrete formulas, uneven lengths, no generic filler | 0.963 |

Note on the baseline: STATE.md records T1 at 0.983 local; V0 measured 0.960 in this run. The comparisons below use this run's numbers, since all five variants were measured together.

## What each change did

- **V1 (list to prose): nothing.** 0.968 against V0's 0.960. Removing the numbered list and the parallel structure, while keeping the same sentences in the same order, does not move the detector at all. The list format by itself is not what it fires on.
- **V2 (the wiki's own table): the only real drop.** 0.872, down 0.088 from V0 in the same run, and lower than anything else achieved on T1 so far (unslop rewrite v3 reached 0.945 pipeline / 0.958 local; the A1 manual intros ranged 0.555 to 0.983). The table strips out the connective prose ("explains", "covers", "introduces") and leaves noun phrases and formulas, which is the register of the site's older human-written pages.
- **V3 (varied list plus concrete detail): worse.** 0.980. Deliberately varied openings and lengths did not help, and adding a grounded detail per item (the $c_{ij}$ entry formula, the $(1,2,3) \times (4,5)$ outer-product example, the $AA^T$ eigenvectors) pushed the score up, not down. More text also split the file into 2 chunks. Specificity is not a lever here.
- **V4 (checklist best shot): nothing.** 0.963. Uneven paragraph lengths, direct statements, no triads, no filler intro, concrete numbers throughout: flat against the baseline. The checklist fixes what a human reader notices; this detector does not reward them on this text.

## Verdict on the formatting hypothesis: mixed, leaning refuted as the main cause

Alexey's hypothesis was that the detector fires on how the list is formatted, when the formatting is characteristic of AI, rather than on the content. The numbers support only a narrow version of it:

- Format is a real but small lever. One format change, into the site's own definition-table style, bought 0.09. Every other format change (prose, varied list, free restructure) bought nothing.
- Format is not the main driver. If it were, V1 and V4 would have dropped well below V0; they are statistically indistinguishable from it. And the best format result, 0.872, is still nowhere near the 0.20 threshold: after the format is fixed, almost all of the score remains. What remains is the genre itself, short definitional prose about standard textbook material, which this detector scores as AI-written regardless of presentation (the same saturation seen in A2: the window is saturated and single-sentence rewrites do not move it).

Practical consequence for the programme: formatting work on T1 tops out around 0.87. Getting below 0.20 will not come from presentation; it has to come from whatever drives the residual score (detector behaviour on short factual text, a different scorer path, or a model-side fix), or T1 has to be accepted as a false positive and documented as one.

## Files

- `variants/v0-baseline.md`, `variants/v1-prose.md`, `variants/v2-table.md`, `variants/v3-varied-list.md`, `variants/v4-best-shot.md`
