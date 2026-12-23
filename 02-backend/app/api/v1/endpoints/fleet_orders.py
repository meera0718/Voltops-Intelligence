"""Fleet Vehicles, Delivery Orders, and Dispatch Assignments REST endpoints."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.models import Organization, User, VehicleAssignment
from app.schemas.fleet import (
    DispatchAssignmentCreate,
    OrderCreate,
    OrderUpdate,
    VehicleCreate,
    VehicleUpdate,
)
from app.services import operations_service

router = APIRouter(tags=["Fleet, Orders & Dispatch"])


def _effective_org_id(db: Session, user: User | None) -> uuid.UUID:
    if user is not None:
        return user.organization_id
    org = db.scalar(select(Organization).order_by(Organization.created_at.asc()).limit(1))
    if org is None:
        raise ValueError("No organization found in database.")
    return org.id


@router.get("/vehicles")
def get_vehicles(
    depot_id: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.list_vehicles(
        db,
        current_user.organization_id,
        depot_id=depot_id,
        category=category,
        vehicle_status=status,
        limit=limit,
        offset=offset,
    )


@router.get("/vehicles/{vehicle_id}")
def get_vehicle(
    vehicle_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.get_vehicle_detail(db, current_user.organization_id, vehicle_id)


@router.post("/vehicles", status_code=201)
def create_vehicle(
    payload: VehicleCreate,
    current_user: User = Depends(require_roles("admin", "dispatcher")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.create_vehicle(db, current_user, payload)


@router.patch("/vehicles/{vehicle_id}")
def patch_vehicle(
    vehicle_id: str,
    payload: VehicleUpdate,
    current_user: User = Depends(require_roles("admin", "dispatcher")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.update_vehicle(db, current_user, vehicle_id, payload)


@router.get("/vehicles/{vehicle_id}/telemetry")
def get_vehicle_telemetry(
    vehicle_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.get_vehicle_telemetry(db, current_user.organization_id, vehicle_id)


@router.get("/vehicles/{vehicle_id}/battery")
def get_vehicle_battery(
    vehicle_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.get_vehicle_battery(db, current_user.organization_id, vehicle_id)


@router.get("/orders")
def get_orders(
    depot_id: str | None = Query(default=None),
    region_code: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.list_orders(
        db,
        current_user.organization_id,
        depot_id=depot_id,
        region_code=region_code,
        order_status=status,
        limit=limit,
        offset=offset,
    )


@router.post("/orders", status_code=201)
def create_order(
    payload: OrderCreate,
    current_user: User = Depends(require_roles("admin", "dispatcher")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.create_order(db, current_user, payload)


@router.get("/orders/{order_id}")
def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.get_order_detail(db, current_user.organization_id, order_id)


@router.patch("/orders/{order_id}")
def patch_order(
    order_id: str,
    payload: OrderUpdate,
    current_user: User = Depends(require_roles("admin", "dispatcher")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.update_order(db, current_user, order_id, payload)


@router.get("/dispatch/assignments")
def list_dispatch_assignments(
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = list(
        db.scalars(
            select(VehicleAssignment)
            .where(VehicleAssignment.organization_id == current_user.organization_id)
            .order_by(VehicleAssignment.assigned_at.desc())
            .limit(limit)
        )
    )
    total = db.scalar(
        select(func.count(VehicleAssignment.id)).where(
            VehicleAssignment.organization_id == current_user.organization_id
        )
    ) or 0
    return {
        "total": int(total),
        "items": [
            {
                "id": str(r.id),
                "order_id": str(r.order_id),
                "vehicle_id": str(r.vehicle_id),
                "assigned_at": r.assigned_at.isoformat(),
                "status": r.status,
                "data_origin": r.data_origin,
            }
            for r in rows
        ],
    }


@router.post("/dispatch/assignments", status_code=201)
def create_dispatch_assignment(
    payload: DispatchAssignmentCreate,
    current_user: User = Depends(require_roles("admin", "dispatcher")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.create_dispatch_assignment(db, current_user, payload)
