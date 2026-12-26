Task: manual craft and the formatting hypothesis for the deslop programme.
Access routes (only these): local files (~/workspace/deslop-program, ~/workspace/mlwiki-c5, ~/workspace/deslop-repo) and the local scorer ~/.local/bin/slop-detect. No web fetches, no browser, no ssh needed.
Read ~/workspace/deslop-program/STATE.md and the marketing deslop checklist at ~/workspace/bots-management-repo/.agents/skills/marketing/references/deslop.md.
Alexey's hypothesis to TEST (not to assume): the detector may be firing on how the list is formatted, when the formatting is characteristic of AI, not on the content. Controlled experiment on T1's content (corpus/t1-c5-reading-list.md; the six articles' own leads are in ~/workspace/mlwiki-c5/index.php/ for grounding):
- V0: the current text (baseline 0.983 local).
- V1: the same content as plain prose paragraphs, no numbered list, no bold lead-ins.
- V2: the same content in MLWiki's own definition-table style (like the table at the top of index.php/Matrix_Multiplication.md).
- V3: the numbered list kept, but sentence openings and lengths deliberately varied, and one concrete detail per item taken from that article's own lead.
- V4: your best shot using the deslop checklist: restructure freely, keep every fact, link and math span.
Save each variant in ~/workspace/deslop-program/variants/, score each with slop-detect, and write ~/workspace/deslop-program/lens4-craft.md: the scores, what each change did, and your verdict on the formatting hypothesis (supported, refuted, or mixed, with the numbers).
Report back: the file path, the best variant and its score, and the verdict on the hypothesis.
