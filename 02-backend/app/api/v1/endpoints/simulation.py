"""Simulation & Chaos Mode REST endpoints (/api/v1/simulation/*)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.models import User
from app.schemas.simulation_ml import SimulationRunRequest
from app.services import simulation_service

router = APIRouter(prefix="/simulation", tags=["Digital Twin & Chaos Simulation"])


@router.post("/run", status_code=201)
def run_simulation(
    payload: SimulationRunRequest,
    current_user: User = Depends(require_roles("admin", "dispatcher", "energy_manager", "analyst")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return simulation_service.execute_simulation_run(db, current_user, payload)


@router.get("/runs")
def list_simulations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": simulation_service.list_simulation_runs(db, current_user.organization_id)}


@router.get("/runs/{run_id}")
def get_simulation(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return simulation_service.get_simulation_run_detail(db, current_user.organization_id, run_id)


@router.post("/runs/{run_id}/pause")
def pause_simulation(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return simulation_service.update_simulation_control_state(db, current_user.organization_id, run_id, "PAUSED")


@router.post("/runs/{run_id}/resume")
def resume_simulation(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return simulation_service.update_simulation_control_state(db, current_user.organization_id, run_id, "RUNNING")


@router.post("/runs/{run_id}/reset")
def reset_simulation(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return simulation_service.update_simulation_control_state(db, current_user.organization_id, run_id, "RESET")
