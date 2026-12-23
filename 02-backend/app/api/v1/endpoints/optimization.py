"""OR-Tools CP-SAT Optimization Engine endpoints (/api/v1/optimization/*)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.models import User
from app.schemas.operations import OptimizationRunCreateRequest
from app.services import optimization_service

router = APIRouter(prefix="/optimization", tags=["Optimization Engine"])


@router.post("/run", status_code=201)
def run_optimization(
    payload: OptimizationRunCreateRequest,
    current_user: User = Depends(require_roles("admin", "dispatcher", "energy_manager")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return optimization_service.execute_optimization_run(db, current_user, payload)


@router.get("/runs")
def list_runs(
    depot_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": optimization_service.list_optimization_runs(db, current_user.organization_id, depot_id)}


@router.get("/runs/{run_id}")
def get_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return optimization_service.get_optimization_run_detail(db, current_user.organization_id, run_id)


@router.get("/runs/{run_id}/explanations")
def get_run_explanations(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    detail = optimization_service.get_optimization_run_detail(db, current_user.organization_id, run_id)
    return {"run_id": detail["id"], "solver_status": detail["solver_status"], "items": detail["explanations"]}


@router.post("/runs/{run_id}/validate")
def validate_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    detail = optimization_service.get_optimization_run_detail(db, current_user.organization_id, run_id)
    return {
        "run_id": detail["id"],
        "run_code": detail["run_code"],
        "solver_status": detail["solver_status"],
        "feasible": detail["feasible"],
        "validation_status": detail["validation_status"],
        "constraints": detail["constraints"],
    }
