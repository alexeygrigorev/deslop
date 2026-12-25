Genre: wiki-definition
Topic: Overfitting
Prompt: Write a wiki-style definition article about overfitting in machine learning.

Overfitting is a phenomenon in machine learning in which a model learns the training data too closely, capturing noise and random fluctuations rather than the underlying patterns. As a result, the model performs exceptionally well on the data it was trained on but fails to generalize to new, unseen data.

Overfitting typically occurs when a model is too complex relative to the amount of available training data. For example, a polynomial regression model with a very high degree may pass through nearly every data point in a small dataset, yet produce wildly inaccurate predictions for points outside that dataset. Limited data, noisy measurements, and excessive training can all contribute to the problem.

Several techniques are commonly used to reduce overfitting. Cross-validation helps estimate how a model will perform on unseen data by testing it on multiple subsets of the dataset. Regularization methods, such as L1 and L2 penalties, discourage overly large parameter values. Simpler models, larger training sets, and early stopping during training are also effective strategies.

Understanding overfitting is fundamental to building reliable machine learning systems, because a model's true value lies in its ability to make accurate predictions beyond the data it has already seen.
