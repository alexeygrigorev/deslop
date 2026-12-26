Model: gemini-4-hydrogen-medium
Genre: wiki-definition
Topic: precision and recall
Prompt: Write a short wiki-style definition article about precision and recall

# Precision and Recall

**Precision** and **recall** are fundamental evaluation metrics used in information retrieval, statistics, and binary classification (including machine learning) to measure the accuracy of a model or search system when identifying relevant items. Because overall accuracy can be misleading on imbalanced datasets, precision and recall are usually reported together.

## Definitions
In a classification task with positive and negative outcomes, predictions fall into four categories: **True Positives (TP)**, **False Positives (FP)**, **True Negatives (TN)**, and **False Negatives (FN)**.

- **Precision** (also called *positive predictive value*) measures the proportion of predicted positives that are actually correct:
  $$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}}$$
  High precision means the system produces very few false alarms.

- **Recall** (also called *sensitivity* or *true positive rate*) measures the proportion of actual positives that the system successfully found:
  $$\text{Recall} = \frac{\text{TP}}{\text{TP} + \text{FN}}$$
  High recall means the system misses very few real cases.

## The Precision-Recall Trade-off
Adjusting a classifier's decision threshold typically improves one metric at the expense of the other. For example, a medical cancer-screening test prioritizes **high recall** so dangerous cases are rarely missed, accepting more false positives that follow-up tests can clear. Conversely, a spam filter or fraud-blocking rule often prioritizes **high precision** so legitimate emails or customer payments are not mistakenly blocked.

## Combined Metrics
The **F1 score** summarizes both metrics as their harmonic mean:
$$F_1 = 2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$$
