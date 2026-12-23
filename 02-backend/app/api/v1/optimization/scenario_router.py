"""Phase 6 Scenario Planning & Decision Intelligence routes (/api/v1/scenarios/*)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_permissions
from app.models import User
from app.services import scenario_planning_service

router = APIRouter(prefix="/scenarios", tags=["Phase 6: Scenario Planning & Decision Intelligence"])


class ScenarioExecuteRequest(BaseModel):
    depot_id: str | None = None
    scenario_name: str = Field(default="Enterprise Stress Scenario", min_length=2, max_length=160)
    scenario_type: str = "custom_scenario"
    objective: str = "balanced"
    planning_horizon_hours: int = Field(default=8, ge=2, le=24)
    random_seed: int = 42
    delivery_demand_surge_pct: float = Field(default=0.0, ge=0.0, le=300.0)
    depot_power_cap_reduction_pct: float = Field(default=0.0, ge=0.0, le=80.0)
    tariff_multiplier_pct: float = Field(default=0.0, ge=0.0, le=300.0)
    traffic_delay_pct: float = Field(default=0.0, ge=0.0, le=200.0)
    battery_degradation_pct: float = Field(default=0.0, ge=0.0, le=50.0)
    deadline_shift_minutes: int = Field(default=0, ge=-240, le=240)
    reduced_fleet_pct: float = Field(default=0.0, ge=0.0, le=80.0)
    additional_charging_kwh: float = Field(default=0.0, ge=0.0, le=500.0)
    vehicle_breakdown_count: int = Field(default=0, ge=0, le=20)
    charger_failure_count: int = Field(default=0, ge=0, le=20)


@router.post("/execute", status_code=201)
def execute_scenario(
    payload: ScenarioExecuteRequest,
    current_user: User = Depends(require_permissions("optimization:run", "simulation:run")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return scenario_planning_service.execute_scenario(db, current_user, payload.model_dump())


@router.get("/history")
def list_scenarios(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": scenario_planning_service.list_scenario_history(db, current_user.organization_id)}


@router.get("/compare")
def compare_scenarios(
    run_a: str = Query(...),
    run_b: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return scenario_planning_service.compare_scenarios(db, current_user.organization_id, run_a, run_b)
