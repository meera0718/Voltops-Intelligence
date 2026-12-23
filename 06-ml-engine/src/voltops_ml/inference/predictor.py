"""Inference service loading APPROVED models from ml_models with physics fallbacks."""
from __future__ import annotations

import uuid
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
        _log_prediction(
            db, MlPredictionCls, organization_id, rec, "ev_energy", rec.model_name, False, None, inputs, pred, "kWh"
        )
        return {
            "predicted_energy_kwh": round(pred, 3),
            "unit": "kWh",
            "model_name": rec.model_name,
            "model_version": rec.version,
            "algorithm": rec.algorithm,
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
        _log_prediction(
            db, MlPredictionCls, organization_id, rec, "charging_duration", rec.model_name, False, None, inputs, pred, "minutes"
        )
        return {
            "predicted_duration_minutes": round(pred, 2),
            "unit": "minutes",
            "model_name": rec.model_name,
            "model_version": rec.version,
            "algorithm": rec.algorithm,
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
        _log_prediction(
            db, MlPredictionCls, organization_id, rec, "delivery_time", rec.model_name, False, None, inputs, pred, "minutes"
        )
        return {
            "predicted_duration_minutes": round(pred, 2),
            "unit": "minutes",
            "model_name": rec.model_name,
            "model_version": rec.version,
            "algorithm": rec.algorithm,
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
        "is_fallback": True,
        "fallback_reason": reason,
    }
