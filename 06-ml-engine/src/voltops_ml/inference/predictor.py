"""Inference service loading APPROVED models from ml_models with provenance, explainability & physics fallbacks."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from voltops_ml.registry.model_registry import load_model_artifact


def _get_approved_model(db: Session | None, MlModelCls: Any, model_name: str) -> Any | None:
    if db is None or MlModelCls is None:
        return None
    return db.scalar(
        select(MlModelCls)
        .where(MlModelCls.model_name == model_name, MlModelCls.approval_status == "APPROVED")
        .order_by(MlModelCls.trained_at.desc())
        .limit(1)
    )


def _extract_feature_importances(est: Any, feature_names: list[str]) -> list[dict[str, Any]] | None:
    model_obj = getattr(est, "named_steps", {}).get("model", est) if hasattr(est, "named_steps") else est
    importances = getattr(model_obj, "feature_importances_", None)
    if importances is None:
        return None
    pairs = [
        {"feature": name, "importance": round(float(val), 4)}
        for name, val in zip(feature_names, importances)
    ]
    return sorted(pairs, key=lambda x: x["importance"], reverse=True)


def _uncertainty_from_metrics(rec: Any, predicted: float, floor_val: float) -> dict[str, Any] | None:
    if rec is None or not isinstance(rec.metrics_json, dict):
        return None
    mae = rec.metrics_json.get("mae")
    if mae is None:
        return None
    margin = float(mae)
    return {
        "lower": round(max(floor_val, predicted - margin), 3),
        "upper": round(predicted + margin, 3),
        "basis": "holdout_eval_mae",
        "mae": round(margin, 3),
    }


def _log_prediction(
    db: Session | None,
    MlPredictionCls: Any,
    organization_id: uuid.UUID | None,
    model_rec: Any | None,
    prediction_type: str,
    model_name: str,
    is_fallback: bool,
    fallback_reason: str | None,
    input_json: dict[str, Any],
    predicted_value: float,
    unit: str,
    confidence_interval: dict[str, Any] | None = None,
) -> None:
    if db is None or MlPredictionCls is None:
        return
    db.add(
        MlPredictionCls(
            organization_id=organization_id,
            ml_model_id=model_rec.id if model_rec else None,
            prediction_type=prediction_type,
            model_name=model_name,
            is_fallback=is_fallback,
            fallback_reason=fallback_reason,
            input_json=input_json,
            predicted_value=round(predicted_value, 4),
            unit=unit,
            confidence_interval_json=confidence_interval,
        )
    )
    db.flush()


def predict_ev_trip_energy(
    *,
    distance_km: float,
    battery_capacity_kwh: float = 65.0,
    temperature_c: float = 25.0,
    vehicle_age_years: float = 2.0,
    start_soc_pct: float = 70.0,
    efficiency_kwh_per_km: float = 0.35,
    db: Session | None = None,
    MlModelCls: Any = None,
    MlPredictionCls: Any = None,
    organization_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    inputs = {
        "distance_km": distance_km,
        "battery_capacity_kwh": battery_capacity_kwh,
        "temperature_c": temperature_c,
        "vehicle_age_years": vehicle_age_years,
        "start_soc_pct": start_soc_pct,
    }
    rec = _get_approved_model(db, MlModelCls, "ev_energy_predictor")
    if rec is not None:
        est = load_model_artifact(rec.artifact_path)
        pred = float(max(0.5, est.predict(pd.DataFrame([inputs]))[0]))
        ci = _uncertainty_from_metrics(rec, pred, 0.5)
        imp = _extract_feature_importances(est, list(inputs.keys()))
        _log_prediction(
            db, MlPredictionCls, organization_id, rec, "ev_energy", rec.model_name, False, None, inputs, pred, "kWh", ci
        )
        return {
            "predicted_energy_kwh": round(pred, 3),
            "unit": "kWh",
            "model_name": rec.model_name,
            "model_version": rec.version,
            "algorithm": rec.algorithm,
            "validation_status": rec.approval_status,
            "predicted_at": now_iso,
            "input_provenance": inputs,
            "confidence_interval": ci,
            "contributing_features": imp,
            "is_fallback": False,
            "fallback_reason": None,
        }

    physics_kwh = round(max(0.5, distance_km * efficiency_kwh_per_km), 3)
    reason = "No APPROVED ev_energy_predictor model registered; using physics estimate (distance_km * efficiency_kwh_per_km)."
    _log_prediction(
        db, MlPredictionCls, organization_id, None, "ev_energy", "physics_fallback", True, reason, inputs, physics_kwh, "kWh"
    )
    return {
        "predicted_energy_kwh": physics_kwh,
        "unit": "kWh",
        "model_name": "physics_fallback",
        "model_version": "1.0",
        "algorithm": "linear_kinematic_efficiency",
        "validation_status": "REJECTED_MODEL_FALLBACK",
        "predicted_at": now_iso,
        "input_provenance": {**inputs, "efficiency_kwh_per_km": efficiency_kwh_per_km},
        "confidence_interval": None,
        "contributing_features": [
            {"feature": "distance_km", "importance": 1.0},
            {"feature": "efficiency_kwh_per_km", "importance": 1.0},
        ],
        "is_fallback": True,
        "fallback_reason": reason,
    }


def predict_charging_duration(
    *,
    energy_demand_kwh: float,
    start_hour: int = 12,
    start_dayofweek: int = 2,
    is_dc: bool = False,
    charging_type_code: float = 0.0,
    charger_power_kw: float = 11.0,
    db: Session | None = None,
    MlModelCls: Any = None,
    MlPredictionCls: Any = None,
    organization_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    inputs = {
        "energy_demand_kwh": energy_demand_kwh,
        "start_hour": float(start_hour),
        "start_dayofweek": float(start_dayofweek),
        "is_dc": 1.0 if is_dc else 0.0,
        "charging_type_code": charging_type_code,
    }
    rec = _get_approved_model(db, MlModelCls, "charging_duration_predictor")
    if rec is not None:
        est = load_model_artifact(rec.artifact_path)
        pred = float(max(5.0, est.predict(pd.DataFrame([inputs]))[0]))
        ci = _uncertainty_from_metrics(rec, pred, 5.0)
        imp = _extract_feature_importances(est, list(inputs.keys()))
        _log_prediction(
            db, MlPredictionCls, organization_id, rec, "charging_duration", rec.model_name, False, None, inputs, pred, "minutes", ci
        )
        return {
            "predicted_duration_minutes": round(pred, 2),
            "unit": "minutes",
            "model_name": rec.model_name,
            "model_version": rec.version,
            "algorithm": rec.algorithm,
            "validation_status": rec.approval_status,
            "predicted_at": now_iso,
            "input_provenance": inputs,
            "confidence_interval": ci,
            "contributing_features": imp,
            "is_fallback": False,
            "fallback_reason": None,
        }

    eff_kw = max(3.3, 50.0 if is_dc else charger_power_kw)
    fallback_min = round((energy_demand_kwh / (eff_kw * 0.94)) * 60.0, 2)
    reason = "No APPROVED charging_duration_predictor registered; using power-efficiency physics formula."
    _log_prediction(
        db, MlPredictionCls, organization_id, None, "charging_duration", "physics_fallback", True, reason, inputs, fallback_min, "minutes"
    )
    return {
        "predicted_duration_minutes": fallback_min,
        "unit": "minutes",
        "model_name": "physics_fallback",
        "model_version": "1.0",
        "algorithm": "energy_over_effective_power",
        "validation_status": "FALLBACK",
        "predicted_at": now_iso,
        "input_provenance": {**inputs, "charger_power_kw": charger_power_kw},
        "confidence_interval": None,
        "contributing_features": None,
        "is_fallback": True,
        "fallback_reason": reason,
    }


def predict_delivery_time(
    *,
    distance_km: float,
    pickup_hour: int = 10,
    pickup_dayofweek: int = 2,
    pickup_lat: float = 43.84,
    pickup_lng: float = 126.56,
    delivery_lat: float = 43.85,
    delivery_lng: float = 126.57,
    db: Session | None = None,
    MlModelCls: Any = None,
    MlPredictionCls: Any = None,
    organization_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    inputs = {
        "distance_km": distance_km,
        "pickup_hour": float(pickup_hour),
        "pickup_dayofweek": float(pickup_dayofweek),
        "pickup_lat": pickup_lat,
        "pickup_lng": pickup_lng,
        "delivery_lat": delivery_lat,
        "delivery_lng": delivery_lng,
    }
    rec = _get_approved_model(db, MlModelCls, "delivery_time_predictor")
    if rec is not None:
        est = load_model_artifact(rec.artifact_path)
        pred = float(max(5.0, est.predict(pd.DataFrame([inputs]))[0]))
        ci = _uncertainty_from_metrics(rec, pred, 5.0)
        imp = _extract_feature_importances(est, list(inputs.keys()))
        _log_prediction(
            db, MlPredictionCls, organization_id, rec, "delivery_time", rec.model_name, False, None, inputs, pred, "minutes", ci
        )
        return {
            "predicted_duration_minutes": round(pred, 2),
            "unit": "minutes",
            "model_name": rec.model_name,
            "model_version": rec.version,
            "algorithm": rec.algorithm,
            "validation_status": rec.approval_status,
            "predicted_at": now_iso,
            "input_provenance": inputs,
            "confidence_interval": ci,
            "contributing_features": imp,
            "is_fallback": False,
            "fallback_reason": None,
        }

    fallback_min = round(max(10.0, (distance_km / 26.0) * 60.0), 2)
    reason = "No APPROVED delivery_time_predictor registered; using urban average 26 km/h fallback."
    _log_prediction(
        db, MlPredictionCls, organization_id, None, "delivery_time", "statistical_fallback", True, reason, inputs, fallback_min, "minutes"
    )
    return {
        "predicted_duration_minutes": fallback_min,
        "unit": "minutes",
        "model_name": "statistical_fallback",
        "model_version": "1.0",
        "algorithm": "constant_urban_speed_26kmh",
        "validation_status": "FALLBACK",
        "predicted_at": now_iso,
        "input_provenance": inputs,
        "confidence_interval": None,
        "contributing_features": None,
        "is_fallback": True,
        "fallback_reason": reason,
    }


def forecast_hourly_demand_profile(
    *,
    historical_hourly_baseline: list[dict[str, float]] | None = None,
    day_of_week: int = 2,
    db: Session | None = None,
    MlModelCls: Any = None,
) -> dict[str, Any]:
    """Generate 24h depot & charging energy demand forecasts using hourly_demand_forecaster when APPROVED."""
    now_iso = datetime.now(timezone.utc).isoformat()
    rec = _get_approved_model(db, MlModelCls, "hourly_demand_forecaster")
    baseline = historical_hourly_baseline or []
    by_hr = {int(row.get("hour_of_day", -1)): row for row in baseline}

    if rec is not None:
        est = load_model_artifact(rec.artifact_path)
        feature_cols = list(rec.features_json or ["hour_of_day", "day_of_week", "session_count"])
        rows = []
        for h in range(24):
            ref = by_hr.get(h, {})
            row = {
                "hour_of_day": float(h),
                "day_of_week": float(day_of_week),
                "session_count": float(ref.get("session_intervals", 12.0)),
                "avg_power_kw": float(ref.get("avg_demand_kw", 25.0)),
            }
            rows.append({k: row.get(k, 0.0) for k in feature_cols})
        preds = est.predict(pd.DataFrame(rows))
        imp = _extract_feature_importances(est, feature_cols)
        mae = float((rec.metrics_json or {}).get("mae", 0.0))
        series = []
        for h, p in enumerate(preds):
            val = round(float(max(0.0, p)), 2)
            series.append(
                {
                    "hour_of_day": h,
                    "hour_label": f"{h:02d}:00",
                    "predicted_energy_kwh": val,
                    "lower_kwh": round(max(0.0, val - mae), 2),
                    "upper_kwh": round(val + mae, 2),
                }
            )
        return {
            "model_name": rec.model_name,
            "model_version": rec.version,
            "algorithm": rec.algorithm,
            "validation_status": rec.approval_status,
            "predicted_at": now_iso,
            "is_fallback": False,
            "fallback_reason": None,
            "contributing_features": imp,
            "unit": "kWh",
            "hourly_forecast": series,
        }

    # Historical mean fallback if no APPROVED forecaster
    series = []
    for h in range(24):
        ref = by_hr.get(h, {})
        val = round(float(ref.get("total_energy_kwh", 0.0)), 2)
        series.append(
            {
                "hour_of_day": h,
                "hour_label": f"{h:02d}:00",
                "predicted_energy_kwh": val,
                "lower_kwh": val,
                "upper_kwh": val,
            }
        )
    return {
        "model_name": "historical_hourly_baseline",
        "model_version": "1.0",
        "algorithm": "empirical_hourly_mean",
        "validation_status": "FALLBACK",
        "predicted_at": now_iso,
        "is_fallback": True,
        "fallback_reason": "No APPROVED hourly_demand_forecaster found; returning historical baseline.",
        "contributing_features": None,
        "unit": "kWh",
        "hourly_forecast": series,
    }
