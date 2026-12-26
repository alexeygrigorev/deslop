Model: gemini-4-hydrogen-medium
Genre: technical-docs
Topic: implementing exponential smoothing and seasonal decomposition for retail demand forecasting pipelines
Prompt: Write a technical documentation section about implementing exponential smoothing and seasonal decomposition for retail demand forecasting pipelines

## Seasonal Decomposition and Holt-Winters Forecasting

For retail SKUs with predictable weekly or annual cycles, **Holt-Winters triple exponential smoothing** provides an interpretable, fast baseline forecast before introducing heavier gradient-boosted or deep-learning models.

### 1. Choose Additive vs. Multiplicative Seasonality
- Use **additive** seasonality when seasonal swings remain roughly constant in absolute units across the year (e.g., +40 units every December regardless of baseline growth).
- Use **multiplicative** seasonality when seasonal peaks scale proportionally with overall store volume (e.g., +35% above baseline every December).

### 2. Python Pipeline Example (`statsmodels`)
Ensure your daily or weekly time series has **zero missing timestamps**—fill closed-store days with `0` or forward-fill stockout intervals before fitting:

```python
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

def forecast_sku_demand(series: pd.Series, periods: int = 28) -> pd.Series:
    # Ensure regular daily frequency and handle zero-demand days
    ts = series.asfreq("D").fillna(0.0)

    model = ExponentialSmoothing(
        ts,
        trend="add",
        seasonal="add",
        seasonal_periods=7,  # Weekly retail cycle
        initialization_method="estimated",
    ).fit(optimized=True)

    return model.forecast(periods).clip(lower=0.0)
```

### 3. Backtesting With Rolling Origins
Never evaluate a forecasting model on a single random train/test split. Run **rolling-origin cross-validation** (walk-forward validation) across at least 8 weekly cutoffs and track **Weighted Absolute Percentage Error (WAPE)** rather than MAPE, as MAPE explodes when actual daily unit sales equal zero.
