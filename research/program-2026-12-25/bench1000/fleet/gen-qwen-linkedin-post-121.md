Model: qwen3.8-max
Genre: linkedin-post
Topic: how a recycling yard makes its image labels consistent across shifts
Prompt: Write a LinkedIn post about how a recycling yard makes its image labels consistent across shifts (120-350 words). Return only the finished text, without a draft introduction, commentary, or word-count note. Answer directly without using tools.

We sorted 40 tons a day and our data was garbage. Not the material — the labels.

Our recycling yard runs a vision system that classifies what lands on the sorting line: PET, HDPE, cardboard, film, contaminants. The model is only as good as the images we label, and for six months every shift labeled differently.

Day crew called a crushed bottle "contaminated." Night crew called the same bottle "PET." Weekend crew split the difference and invented their own categories. Our label agreement between shifts sat around 70% — which meant the model was learning three different realities.

Here's what fixed it:

1. A written label guide with photos. Not abstract definitions — actual images from our own line, including the ugly edge cases: half-crushed bottles, wet cardboard, black plastic. Each one got a verdict and a reason.

2. Two-label rule for the hard cases. When a labeler is unsure, they mark it "review" instead of guessing. A single senior labeler clears the review queue every morning. Guessing silently is what was killing us.

3. Cross-shift overlap time. Fifteen minutes where the outgoing and incoming labelers look at ten images together. That's where definitions stop drifting.

4. A weekly agreement score. We sample 200 images, have two shifts label them independently, and track the match rate. It went from 70% to 94% in about two months. When it dips, we know exactly which category is fraying and we add photos to the guide.

The part that surprised me: the fix wasn't technical. Nobody needed better software or a fancier model. We needed a shared vocabulary and a process for disagreement.

If your labels drift between teams, your model isn't confused — your organization is. Fix that first, and the accuracy numbers tend to follow.

Anyone else running annotation across shifts? Curious what your agreement scores look like.
