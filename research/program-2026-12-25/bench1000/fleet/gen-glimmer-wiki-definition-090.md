Model: muse-glimmer-1.5
Genre: wiki-definition
Topic: the difference between a fitted model and its training procedure
Prompt: Write a short wiki-style definition article about the difference between a fitted model and its training procedure (120-350 words)

## Fitted model and training procedure

In machine learning and statistics, a training procedure and a fitted model are distinct but closely related concepts. A training procedure describes how a model is learned from data, whereas a fitted model is the result of that learning process.

A training procedure, sometimes called a learning algorithm, specifies a model class or architecture, a loss function, an optimization method such as gradient descent, hyperparameters, initialization, and regularization or data preprocessing. Given a training dataset, it estimates parameters that aim to minimize loss. By itself, however, the procedure is not yet a usable predictor; it must be executed on data.

A fitted model, also called a trained model, is the concrete model obtained after a training procedure has run on a specific dataset. It consists of fixed learned parameter values and any associated structure, such as the splits of a decision tree. Unlike the procedure, a fitted model can directly predict, score, or classify new examples without further training.

For example, the training procedure for linear regression might be ordinary least squares optimized by gradient descent with a chosen learning rate. Applying it to a particular dataset yields one fitted model: a specific coefficient vector and intercept. The same procedure applied to different data, or with a different random initialization, generally yields a different fitted model.

The distinction matters for evaluation and reproducibility. Evaluating a single fitted model measures its performance on a given dataset, whereas methods such as cross-validation evaluate the expected performance of the training procedure across datasets. Reporting only fitted parameters therefore does not fully specify how the model was obtained, and reporting only the procedure does not identify the model that will be deployed.