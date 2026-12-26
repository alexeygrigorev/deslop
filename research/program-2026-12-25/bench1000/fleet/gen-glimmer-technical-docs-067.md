Model: muse-glimmer-1.5
Genre: technical-docs
Topic: defining a confidence interval field for a survey-results API
Prompt: Write a technical documentation section about defining a confidence interval field for a survey-results API (120-350 words)

## `confidence_interval`

The `confidence_interval` field provides the statistical uncertainty around a reported survey estimate. It is returned on all aggregate endpoints that include a point estimate, such as `GET /v1/surveys/{survey_id}/results`.

### Definition

When a client requests results with `?confidence_level=95` (the default), the API computes a two-sided confidence interval for the proportion or mean using the Wilson score interval for proportions and a normal approximation for means. The field is always present when `sample_size >= 30`; otherwise it is returned as `null` and `confidence_interval_status` is set to `"insufficient_sample"`.

### Response Format

```json
{
  "question_id": "q_1024",
  "estimate": 0.642,
  "sample_size": 1240,
  "confidence_level": 95,
  "confidence_interval": {
    "lower": 0.615,
    "upper": 0.668,
    "method": "wilson_score"
  }
}
```

### Fields

- **lower** (`number`): Lower bound of the interval, in the same units as `estimate`.
- **upper** (`number`): Upper bound of the interval, in the same units as `estimate`.
- **method** (`string`): Calculation method used. One of `wilson_score`, `normal_approximation`, or `bootstrap`.

### Notes

Intervals are computed on the weighted population after applying survey weights and design effects. Clients should not treat the point estimate as exact; use `lower` and `upper` for comparisons and significance testing. Requesting a different `confidence_level` (90 or 99) recalculates the interval but does not change `estimate`.