"""Machine Learning Inference, Training & Registry REST endpoints (/api/v1/ml/*)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, get_optional_current_user, require_roles
from app.models import User
from app.schemas.simulation_ml import (
    MlChargingDurationPredictRequest,
    MlDeliveryTimePredictRequest,
    MlEnergyPredictRequest,
)
from app.services import ml_service

router = APIRouter(prefix="/ml", tags=["Machine Learning"])


@router.post("/predict/energy")
def predict_energy(
    payload: MlEnergyPredictRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return ml_service.run_energy_prediction(db, current_user, payload)


@router.post("/predict/charging-duration")
def predict_charging_duration(
    payload: MlChargingDurationPredictRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return ml_service.run_charging_duration_prediction(db, current_user, payload)


@router.post("/predict/delivery-time")
def predict_delivery_time(
    payload: MlDeliveryTimePredictRequest,
    current_user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return ml_service.run_delivery_time_prediction(db, current_user, payload)


@router.get("/models")
def list_models(db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"items": ml_service.list_ml_models(db)}


@router.get("/models/{model_id}")
def get_model(model_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    return ml_service.get_ml_model_detail(db, model_id)


@router.get("/models/{model_id}/metrics")
def get_model_metrics(model_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    detail = ml_service.get_ml_model_detail(db, model_id)
    return {
        "id": detail["id"],
        "model_name": detail["model_name"],
        "version": detail["version"],
        "approval_status": detail["approval_status"],
        "metrics": detail["metrics"],
    }


@router.post("/train", status_code=201)
def trigger_ml_training(
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return ml_service.trigger_training(db, current_user)
