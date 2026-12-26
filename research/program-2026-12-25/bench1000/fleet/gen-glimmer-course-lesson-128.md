Model: muse-glimmer-1.5
Genre: course-lesson
Topic: using a deck of cards to model drawing without replacement
Prompt: Write a short course lesson about using a deck of cards to model drawing without replacement (120-350 words)

Lesson: Drawing Without Replacement with a Deck of Cards

Learning Goal: Understand how probabilities change when cards are removed and not returned.

A standard deck has 52 cards: 13 ranks in each of 4 suits. When you draw a card and keep it, the sample space shrinks. That is sampling without replacement, unlike rolling a die again, where each trial is independent.

Example: What is the probability of drawing two aces in a row?

First draw: P(ace) = 4/52 = 1/13.

There are now 51 cards left, with only 3 aces remaining. Second draw: P(ace | first was ace) = 3/51 = 1/17.

Because the second probability depends on the first, we multiply for AND: (4/52) × (3/51) = 12/2652 = 1/221 ≈ 0.0045, or 0.45%.

Contrast this with replacement: If you replaced the first ace, the probability would stay 4/52, and P(two aces) = (1/13)^2 = 1/169 ≈ 0.59%.

How to Model It:
1. Count total cards initially and after each draw.
2. Count favorable cards initially and after each draw.
3. Multiply conditional probabilities for sequential events.
4. Check independence: if counts change, it's without replacement.

Try It: Find the probability of drawing a king then a queen without replacement. First: 4/52. Second: 4/51. Product = 16/2652 = 4/663 ≈ 0.60%.