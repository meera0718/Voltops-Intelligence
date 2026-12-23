"""Service connecting PostgreSQL ml_models & 06-ml-engine inference/training."""
from __future__ import annotations

import sys
import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT
from app.models import MlModel, MlPrediction, User
from app.schemas.simulation_ml import (
    MlChargingDurationPredictRequest,
    MlDeliveryTimePredictRequest,
    MlEnergyPredictRequest,
)

ML_SRC = str(REPO_ROOT / "06-ml-engine" / "src")
if ML_SRC not in sys.path:
    sys.path.insert(0, ML_SRC)

from voltops_ml.inference.predictor import (  # noqa: E402
    forecast_hourly_demand_profile,
    predict_charging_duration,
    predict_delivery_time,
    predict_ev_trip_energy,
)
from voltops_ml.training.train_all import train_all_supported_models  # noqa: E402


def list_ml_models(db: Session) -> list[dict[str, Any]]:
    rows = list(db.scalars(select(MlModel).order_by(MlModel.trained_at.desc())))
    return [
        {
            "id": str(m.id),
            "model_name": m.model_name,
            "version": m.version,
            "algorithm": m.algorithm,
            "training_dataset": m.training_dataset,
            "dataset_version": m.dataset_version,
            "target_variable": m.target_variable,
            "features": m.features_json,
            "metrics": m.metrics_json,
            "artifact_path": m.artifact_path,
            "approval_status": m.approval_status,
            "train_rows": m.train_rows,
            "eval_rows": m.eval_rows,
            "trained_at": m.trained_at.isoformat(),
        }
        for m in rows
    ]


def get_ml_model_detail(db: Session, model_id: str) -> dict[str, Any]:
    try:
        m_uuid = uuid.UUID(model_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid model ID") from exc
    m = db.get(MlModel, m_uuid)
    if m is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return {
        "id": str(m.id),
        "model_name": m.model_name,
        "version": m.version,
        "algorithm": m.algorithm,
        "training_dataset": m.training_dataset,
        "dataset_version": m.dataset_version,
        "target_variable": m.target_variable,
        "features": m.features_json,
        "metrics": m.metrics_json,
        "artifact_path": m.artifact_path,
        "approval_status": m.approval_status,
        "train_rows": m.train_rows,
        "eval_rows": m.eval_rows,
        "trained_at": m.trained_at.isoformat(),
    }


def run_energy_prediction(db: Session, user: User | None, payload: MlEnergyPredictRequest) -> dict[str, Any]:
    res = predict_ev_trip_energy(
        distance_km=payload.distance_km,
        battery_capacity_kwh=payload.battery_capacity_kwh,
        temperature_c=payload.temperature_c,
        vehicle_age_years=payload.vehicle_age_years,
        start_soc_pct=payload.start_soc_pct,
        efficiency_kwh_per_km=payload.efficiency_kwh_per_km,
        db=db,
        MlModelCls=MlModel,
        MlPredictionCls=MlPrediction,
        organization_id=user.organization_id if user else None,
    )
    db.commit()
    return res


def run_charging_duration_prediction(
    db: Session, user: User | None, payload: MlChargingDurationPredictRequest
) -> dict[str, Any]:
    res = predict_charging_duration(
        energy_demand_kwh=payload.energy_demand_kwh,
        start_hour=payload.start_hour,
        start_dayofweek=payload.start_dayofweek,
        is_dc=payload.is_dc,
        charging_type_code=payload.charging_type_code,
        charger_power_kw=payload.charger_power_kw,
        db=db,
        MlModelCls=MlModel,
        MlPredictionCls=MlPrediction,
        organization_id=user.organization_id if user else None,
    )
    db.commit()
    return res


def run_delivery_time_prediction(
    db: Session, user: User | None, payload: MlDeliveryTimePredictRequest
) -> dict[str, Any]:
    res = predict_delivery_time(
        distance_km=payload.distance_km,
        pickup_hour=payload.pickup_hour,
        pickup_dayofweek=payload.pickup_dayofweek,
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        delivery_lat=payload.delivery_lat,
        delivery_lng=payload.delivery_lng,
        db=db,
        MlModelCls=MlModel,
        MlPredictionCls=MlPrediction,
        organization_id=user.organization_id if user else None,
    )
    db.commit()
    return res


def trigger_training(db: Session, user: User) -> dict[str, Any]:
    trained = train_all_supported_models(db, MlModel, user.organization_id)
    return {"trained_models": trained}


def run_demand_forecasts(
    db: Session,
    historical_hourly_baseline: list[dict[str, float]] | None = None,
    day_of_week: int = 2,
) -> dict[str, Any]:
    return forecast_hourly_demand_profile(
        historical_hourly_baseline=historical_hourly_baseline,
        day_of_week=day_of_week,
        db=db,
        MlModelCls=MlModel,
    )
