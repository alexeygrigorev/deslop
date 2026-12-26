Model: gemini-4-hydrogen-medium
Genre: course-lesson
Topic: understanding p-values without falling into the significance trap
Prompt: Write a short course lesson about understanding p-values without falling into the significance trap

# Lesson 3: What a P-Value Actually Tells You (and What It Doesn't)

Almost everyone who has taken an introductory stats class remembers one rule: *"If p < 0.05, the result is statistically significant."* Unfortunately, that single shortcut has caused more bad business and scientific decisions than almost any other concept in data analysis.

Let's strip away the jargon and look at what a p-value actually means.

## The Core Definition
Imagine you are testing a new checkout button color. Your **null hypothesis** is that the new color makes zero difference to conversion rates.

A **p-value** answers one very specific question: *Assuming the null hypothesis is true (there really is no difference), how surprising would it be to see a gap at least as big as the one in our data, just by random chance?*

If `p = 0.03`, it means that even if the button color did nothing, random noise would still produce a difference this large about 3% of the time.

## Three Common Traps to Avoid
1. **A p-value is not the probability that your idea works:** `p = 0.03` does *not* mean there is a 97% chance the new button is better. It is strictly a statement about the data under the assumption of no effect.
2. **Statistical significance ≠ practical importance:** With 2 million users, a tiny 0.05% lift in click-through rate can easily yield `p < 0.001`. It is "statistically significant," yet completely meaningless to your revenue. Always check the **effect size** and confidence interval.
3. **Never stop early because you peeked:** Checking your A/B test every morning and stopping the moment `p` dips below `0.05` dramatically inflates false positives.

**Check Yourself:** Before running any test, write down both your sample size target and the *minimum effect size* that would actually be worth shipping.
