# Decision: Demand Forecast Model Selection

## Date
2027-01-02

## Context
FleetSense evaluated three demand forecasting models for 52 eligible zones:

- Seasonal Naive
- Statsmodels Holt-Winters
- LightGBM

The evaluation period was November 1, 2024 to January 1, 2025.

## Model Comparison

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| LightGBM | 13.61 | 22.93 | 15.55% |
| Seasonal Naive | 24.84 | 47.03 | 28.37% |
| Statsmodels | 672.89 | 5122.20 | 768.69% |

## Decision
LightGBM is selected as the preferred demand forecasting model based on its lower MAE, RMSE, and WAPE compared with the Seasonal Naive baseline.

LightGBM also achieved the lowest MAE across all evaluated hour bands:

- Night: 7.37
- Morning: 11.55
- Afternoon: 15.51
- Evening: 20.02

## Model Configuration

- n_estimators: 300
- learning_rate: 0.05
- num_leaves: 31
- random_state: 42
- Data version: forecasting_data_2024_v1
- Training rows: 371,852
- Test rows: 76,128
- Zones: 52

## MLflow Tracking

- Experiment: FleetSense-Demand-Forecasting
- Run name: LightGBM-Forecast
- Run ID: 9ff172b3338b49aaa999bb56b76b6778
- Model artifact: lightgbm-demand-forecast

## Evaluation Note
The LightGBM evaluation uses rolling one-step-ahead predictions with actual previous-hour demand available for lag features. The Statsmodels evaluation forecasts the full test horizon from pre-test data. Therefore, the comparison is not fully like-for-like and should be interpreted with this limitation.

## Outcome
LightGBM is selected as the current preferred model for FleetSense demand forecasting. A consistent evaluation strategy should be used in future comparisons.