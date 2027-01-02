# Decision Log: M2.1 Feature List & Temporal Windows

**Date:** 2026-12-18  
**Milestone:** Phase 2 (M2.1) — Leakage-Free Feature Engineering  
**Status:** Implemented & Verified via `tests/test_features.py`

## Context
For 7-day (168-hour) hourly demand forecasting from forecast origin $t_0$ to target timestamps $t = t_0 + h$ ($h \in \{1, \dots, 168\}$), any feature referencing timestamps after $t_0$ introduces temporal leakage. All features in `src/features.py` are constrained to historical observations at or before $t_0$ or deterministic calendar/spatial attributes.

## Approved Feature Time Windows

| Feature Name | Category | Exact Time Window / Source | Latest Data Timestamp Used |
|---|---|---|---|
| `lag_168h` | Target Lag | $t - 168	ext{h}$ (exact hour 7 days prior) | $\le t_0$ (for $h \le 168$) |
| `lag_336h` | Target Lag | $t - 336	ext{h}$ (exact hour 14 days prior) | $\le t_0 - 168	ext{h}$ |
| `lag_504h` | Target Lag | $t - 504	ext{h}$ (exact hour 21 days prior) | $\le t_0 - 336	ext{h}$ |
| `lag_672h` | Target Lag | $t - 672	ext{h}$ (exact hour 28 days prior) | $\le t_0 - 504	ext{h}$ |
| `rolling_mean_4w_same_hour` | Rolling Stat | $[t - 672	ext{h}, t - 168	ext{h}]$ (4 prior same-weekday/hour slots) | $\le t_0$ |
| `rolling_std_4w_same_hour` | Rolling Stat | $[t - 672	ext{h}, t - 168	ext{h}]$ (4 prior same-weekday/hour slots) | $\le t_0$ |
| `rolling_mean_7d_zone` | Rolling Stat | $[t - 335	ext{h}, t - 168	ext{h}]$ (168-hour window shifted by 168h) | $\le t_0$ |
| `hour_of_day`, `sin_hour`, `cos_hour` | Calendar | Deterministic at target timestamp $t$ | Deterministic (no target leakage) |
| `day_of_week`, `sin_dow`, `cos_dow` | Calendar | Deterministic at target timestamp $t$ | Deterministic (no target leakage) |
| `is_weekend`, `month` | Calendar | Deterministic at target timestamp $t$ | Deterministic (no target leakage) |
| `is_us_federal_holiday` | Calendar | Deterministic NYC holiday lookup at target date of $t$ | Deterministic (no target leakage) |
| `zone_id`, `borough`, `service_zone` | Spatial Metadata | Static join from `dim_zones` | Static lookup |

## Verification
- Automated unit tests and perturbation-based leakage tests in `tests/test_features.py` confirm zero dependence on observations after forecast origin $t_0$.
