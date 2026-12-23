"""Unit tests for ML feature engineering, PSI drift detection, serialization, and fallbacks."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from voltops_ml.evaluation.metrics import compute_psi_drift, compute_regression_metrics
from voltops_ml.features.feature_builders import (
    build_charging_duration_features,
    build_hourly_demand_features,
)
from voltops_ml.inference.predictor import (
    predict_charging_duration,
    predict_delivery_time,
    predict_ev_trip_energy,
)


def test_feature_builders_and_regression_metrics():
    ses = pd.DataFrame(
        {
            "start_time": ["2022-09-01T10:00:00Z", "2022-09-01T18:30:00Z"],
            "energy_demand_kwh": [12.5, 42.0],
            "ac_dc_mode": ["AC", "DC"],
            "charging_type": ["0", "1"],
        }
    )
    X, cols = build_charging_duration_features(ses)
    assert list(X.columns) == cols
    assert X.iloc[1]["is_dc"] == 1.0
    assert X.isna().sum().sum() == 0

    metrics = compute_regression_metrics(np.array([10.0, 20.0, 30.0]), np.array([11.0, 19.0, 29.0]))
    assert metrics["mae"] == 1.0
    assert metrics["r2"] > 0.9

    psi = compute_psi_drift(np.linspace(0, 10, 50), np.linspace(0, 10, 50))
    assert psi < 0.05


def test_hourly_lag_builder_prevents_future_leakage():
    hours = pd.date_range("2022-09-01", periods=30, freq="h", tz="UTC")
    df = pd.DataFrame(
        {
            "hour_timestamp": hours,
            "hour_of_day": [h.hour for h in hours],
            "total_energy_kwh": np.arange(30, dtype=float) * 2.0,
            "session_count": [5] * 30,
        }
    )
    X, y, cols = build_hourly_demand_features(df)
    assert len(X) == 6  # First 24 rows dropped for lag_24h warmup
    assert X.iloc[0]["lag_1h"] == y.iloc[0] - 2.0
    assert X.iloc[0]["lag_24h"] == 0.0


def test_physics_fallbacks_when_no_approved_registry_model():
    e_pred = predict_ev_trip_energy(distance_km=40.0, efficiency_kwh_per_km=0.35)
    assert e_pred["is_fallback"] is True
    assert e_pred["predicted_energy_kwh"] == 14.0

    c_pred = predict_charging_duration(energy_demand_kwh=47.0, is_dc=True)
    assert c_pred["is_fallback"] is True
    assert c_pred["predicted_duration_minutes"] == 60.0

    d_pred = predict_delivery_time(distance_km=13.0)
    assert d_pred["is_fallback"] is True
    assert d_pred["predicted_duration_minutes"] == 30.0
