Genre: wiki-definition
Topic: Gradient descent
Prompt: Write a wiki-style definition article about gradient descent.

Gradient descent is an iterative optimization algorithm used to minimize a function by adjusting its parameters in the direction of the steepest descent, as defined by the negative of the gradient. It is one of the most widely used algorithms in machine learning and forms the backbone of training for many models, including linear regression, logistic regression, and neural networks.

The algorithm begins with an initial set of parameter values. At each iteration, it computes the gradient of the loss function with respect to each parameter, which indicates the direction of the fastest increase in error. The parameters are then updated by taking a step in the opposite direction, scaled by a factor known as the learning rate. This process is repeated until the algorithm converges to a minimum or until a predefined number of iterations has been reached.

The learning rate is a critical hyperparameter. If it is too small, the algorithm may take an excessively long time to converge. If it is too large, the algorithm may overshoot the minimum and fail to converge at all. Several variants of gradient descent exist, including batch gradient descent, stochastic gradient descent, and mini-batch gradient descent, each offering different trade-offs between computational efficiency and stability.

In practice, gradient descent is valued for its simplicity, scalability, and effectiveness across a broad range of problems, making it a foundational concept in modern data science.
