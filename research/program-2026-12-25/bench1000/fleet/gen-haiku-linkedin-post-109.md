Model: claude-haiku-5-5
Genre: linkedin-post
Topic: using a confusion matrix to review labels on municipal tree photos
Prompt: Write a LinkedIn post about using a confusion matrix to review labels on municipal tree photos (120-350 words) Return only the finished text, with no draft introduction, word-count note, or commentary.

Most of the labels on our municipal tree photos looked fine when we spot-checked them. Then we built a confusion matrix, and the picture changed.

We had a classifier sorting street-tree photos into species and health categories: healthy, stressed, and dead. Accuracy looked respectable. But accuracy hides where the mistakes actually land, so we pulled the confusion matrix and read it row by row.

The biggest cell was not a model failure. It was "stressed" photos labeled "healthy." Crews had been labeling from distant shots, where thinning canopy is easy to miss. Once we saw that pattern, we reviewed the source photos and found that roughly a third of the "healthy" labels in one neighborhood batch were questionable.

A few lessons from the exercise:

- **Read the off-diagonal cells first.** The errors show you where your labels, not just your model, need work.
- **Look for systematic confusion.** One consistent mix-up usually points to a guideline problem, such as unclear criteria for "stressed."
- **Check photo conditions.** Distance, angle, and season affected labels more than we expected.
- **Re-label a sample, then measure again.** Agreement between two reviewers is a useful check on your ground truth.

Municipal data often gets treated as authoritative because it comes from an official process. But a tree inventory is only as reliable as its labels, and those labels are made by people under time pressure with imperfect photos.

If you maintain a labeled image dataset, try a confusion matrix before you trust your next accuracy number. The mistakes you find may matter more than the score.

What does your label review process look like?
