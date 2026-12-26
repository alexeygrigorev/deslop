Model: qwen3.8-max
Genre: linkedin-post
Topic: using missing shelf labels to audit a library inventory classifier
Prompt: Write a LinkedIn post about using missing shelf labels to audit a library inventory classifier. Return only the finished text. Start with its title or first sentence, and stop at its final line. (120-350 words)

The best audit of our library inventory classifier came from the shelves where the labels had fallen off.

We run a model that predicts where an item belongs during inventory scans — RFID reads plus catalog metadata in, call-number range and shelf location out. On paper it looked excellent: 96% accuracy against a held-out set of scans.

Then a librarian mentioned that labels had peeled off an entire aisle over the summer. I re-scored the model on just those shelves. Accuracy didn't dip. It collapsed to barely better than guessing.

That gap told us something we couldn't see any other way. The model hadn't learned the structure of the call numbers as deeply as we thought. It had learned that a scan at a given physical position almost always maps to a given label, and it was quietly leaning on position as a proxy. Where labels were intact, the shortcut worked. Where they weren't, there was nothing underneath it.

Missing labels turned out to be a natural ablation study — the exact feature removed, at random, under production conditions, for free.

So we changed how we audit:

1. We stratify evaluation by label condition, not just by collection or branch.
2. We retrained with position features downweighted and metadata features that survive a bare shelf.
3. We now track label integrity as a data-quality metric alongside scan coverage.

The retrained model scored a few points lower on the clean test set and far higher on the bare-shelf one. We took that trade without hesitation.

The broader lesson: the places where your data is broken are not noise to be filtered out. They're diagnostics. A missing label, a null field, an unreadable barcode — each one is an experiment telling you what your model actually learned versus what it memorized from convenient correlations.

Before your next model review, go find your bare shelves.
