"""FastAPI forecasting service for FleetSense Phase 2."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import holidays
import joblib
import polars as pl
from fastapi import FastAPI, HTTPException, Query

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "models" / "fleetsense_lgbm.joblib"
HISTORY_PATH = PROJECT_ROOT / "models" / "last_168_hours.json"

RELEASE_VERSION = "2.0.0"
FORECAST_HORIZON = 168

FEATURE_COLUMNS = [
    "zone_id",
    "lag_168",
    "hour_of_day",
    "day_of_week",
    "month",
    "is_weekend",
    "is_us_public_holiday",
]

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

if not HISTORY_PATH.exists():
    raise FileNotFoundError(f"History not found: {HISTORY_PATH}")

model = joblib.load(MODEL_PATH)

with HISTORY_PATH.open(encoding="utf-8") as file:
    history_records = json.load(file)

history_lookup = {
    (record["zone_id"], datetime.fromisoformat(record["hour"])): record["demand"]
    for record in history_records
}

AVAILABLE_ZONES = sorted({record["zone_id"] for record in history_records})

LAST_HOUR = max(
    datetime.fromisoformat(record["hour"])
    for record in history_records
)

FORECAST_START = LAST_HOUR + timedelta(hours=1)

us_holidays = holidays.US(years=[FORECAST_START.year])

app = FastAPI(
    title="FleetSense Forecast API",
    description="Seven-day hourly taxi demand forecasting service.",
    version=RELEASE_VERSION,
)


@app.get("/version")
def get_version():
    """Return the API release version."""

    return {"version": RELEASE_VERSION}


@app.get("/forecast")
def get_forecast(
    zone_ids: str = Query(
        ...,
        description="Comma-separated taxi zone IDs, e.g. 1,2,3",
        examples=["1,2,3"],
    ),
):
    """Return 168 hourly demand predictions for each requested zone."""

    try:
        requested_zones = list(
            dict.fromkeys(int(value.strip()) for value in zone_ids.split(","))
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail="Zone IDs must be comma-separated integers.",
        ) from exc

    if not requested_zones:
        raise HTTPException(status_code=422, detail="At least one zone is required.")

    if len(requested_zones) > 3:
        raise HTTPException(status_code=422, detail="Maximum three zones per request.")

    invalid_zones = [
        zone_id for zone_id in requested_zones if zone_id not in AVAILABLE_ZONES
    ]

    if invalid_zones:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown zone IDs: {invalid_zones}",
        )

    future_rows = []

    for zone_id in requested_zones:
        for offset in range(FORECAST_HORIZON):
            future_hour = FORECAST_START + timedelta(hours=offset)
            previous_week_hour = future_hour - timedelta(hours=168)

            lag_value = history_lookup.get((zone_id, previous_week_hour))

            if lag_value is None:
                raise HTTPException(
                    status_code=500,
                    detail=f"Missing historical demand for zone {zone_id}.",
                )

            future_rows.append(
                {
                    "zone_id": zone_id,
                    "hour": future_hour,
                    "lag_168": lag_value,
                    "hour_of_day": future_hour.hour,
                    "day_of_week": future_hour.weekday(),
                    "month": future_hour.month,
                    "is_weekend": future_hour.weekday() >= 5,
                    "is_us_public_holiday": future_hour.date() in us_holidays,
                }
            )

    features = pl.DataFrame(future_rows)

    predictions = model.predict(
        features.select(FEATURE_COLUMNS).to_pandas()
    )

    results = []

    for index, row in enumerate(future_rows):
        results.append(
            {
                "zone_id": row["zone_id"],
                "hour": row["hour"].isoformat(),
                "predicted_demand": max(0.0, float(predictions[index])),
            }
        )

    return {
        "model": "LightGBM",
        "version": RELEASE_VERSION,
        "forecast_start": FORECAST_START.isoformat(),
        "forecast_end": (
            FORECAST_START + timedelta(hours=FORECAST_HORIZON - 1)
        ).isoformat(),
        "horizon_hours": FORECAST_HORIZON,
        "forecasts": results,
    }
