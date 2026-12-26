# Lens 10: inventory of ALL existing deslop/unslop data and prior work

## First step (mandatory)
Read in full: ~/workspace/custom-skills/deslop-pipeline/SKILL.md and
~/workspace/deslop-program/lens3-training.md (what lens 3 already
found about the r2 model). Alexey's instruction (26 Dec 2026): we
already generated a lot of data for this, in the Telegram Writing
Assistant and for Deslop itself; collect what exists in one view
before anyone generates more from zero.

## Task
Find and catalogue every existing dataset and prior artefact that
can serve (a) training our own slop DETECTOR and (b) training the
REWRITER. Search at least:
- The deslop repo (github alexeygrigorev/deslop; clones at
  ~/workspace/deslop-repo on this VM and ~/deslop on hetzner):
  training data behind the r2 model, pair files, generation
  scripts, scored corpora, the research/program-2026-12-25 folder.
- Telegram Writing Assistant: its repo (telegram-writing-assistant;
  find the local clone or use the GitHub repo), and its data on
  hetzner. Alexey recalls GLM-generated data there. Catalogue what
  it is: raw generations, scored texts, pairs, prompts.
- This VM: ~/workspace/deslop-program/ (bench, bench1000, gold
  stages), ~/workspace/content-pipeline bronze (173 TWA summaries
  and any other generated corpora), bots-management
  context/research (deslop and slop related files).
- Hetzner: /home/alexey/deslop-bench1000 (891 fleet texts, already
  known), ~/deslop, and any other deslop/unslop/anslop-named
  directories (search the home dir by name: deslop, unslop,
  anslop, slop).
- PGX boxes: model and dataset directories relevant to deslop
  (~/deslop on pgx2 was ~106 GB; what is in it?).

For every dataset found, record: exact location, file count and
total size, format (fields of one record, quoted header only),
which model or source produced it, whether it carries slop scores
or labels and by which scorer, and a one-line reuse verdict for
detector / rewriter / both / neither (with the reason).

Also catalogue prior WORK that must not be redone: models already
trained (r2 and any others), their training configs and data
recipes if present, existing scorers, existing pair builders.

## Access (card-free only)
Local filesystem on this VM; hetzner and PGX via
ssh -F /home/hatch/.ssh/config <host>; GitHub via the github
connector or git clone of our own repos. No browser, no fetches to
arbitrary domains.

## Deliverable
Report at ~/workspace/deslop-program/lens10-data-inventory.md: one
table of datasets with the fields above, one section on prior work
and what it already proves, and a closing section: what the two
detector sessions and rewriter stage 2 should REUSE instead of
generating, in concrete paths. Append the summary to
~/workspace/deslop-program/STATE.md as the next A-entry.
