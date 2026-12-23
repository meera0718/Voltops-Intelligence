"""Depots, Charging, Energy Consumption, Tariff Verification & Notifications REST endpoints."""
from __future__ import annotations

import hashlib
import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.analytics_routes import (
    get_daily_energy_analytics,
    get_hourly_energy_analytics,
    get_vehicle_stored_energy_inventory,
)
from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_roles
from app.models import (
    Charger,
    ChargingPowerReading,
    ChargingSession,
    DepotElectricalConfig,
    EnergyCostRecord,
    EnergyTariff,
    Notification,
    OptimizationChargingSchedule,
    User,
)
from app.schemas.operations import TariffApprovalRequest, TariffCreateRequest
from app.services import operations_service

router = APIRouter(tags=["Depots, Charging & Energy"])


@router.get("/depots")
def list_depots(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": operations_service.list_depots(db, current_user.organization_id)}


@router.get("/depots/{depot_id}")
def get_depot(
    depot_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dep = operations_service.resolve_depot(db, current_user.organization_id, depot_id)
    cfg = db.scalar(
        select(DepotElectricalConfig)
        .where(DepotElectricalConfig.depot_id == dep.id)
        .order_by(DepotElectricalConfig.effective_from.desc())
        .limit(1)
    )
    return {
        "id": str(dep.id),
        "code": dep.code,
        "name": dep.name,
        "address": dep.address,
        "city": dep.city,
        "region": dep.region,
        "region_code": dep.region_code,
        "country": dep.country,
        "latitude": dep.latitude,
        "longitude": dep.longitude,
        "data_origin": dep.data_origin,
        "power_limit_kw": cfg.power_limit_kw if cfg else 0.0,
        "transformer_capacity_kva": cfg.transformer_capacity_kva if cfg else 0.0,
    }


@router.get("/depots/{depot_id}/chargers")
def get_depot_chargers(
    depot_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dep = operations_service.resolve_depot(db, current_user.organization_id, depot_id)
    total = db.scalar(select(func.count(Charger.id)).where(Charger.depot_id == dep.id)) or 0
    rows = list(
        db.scalars(
            select(Charger)
            .where(Charger.depot_id == dep.id)
            .order_by(Charger.external_charger_id)
            .offset(offset)
            .limit(limit)
        )
    )
    return {
        "total": int(total),
        "items": [
            {
                "id": str(c.id),
                "external_charger_id": c.external_charger_id,
                "charger_company": c.charger_company,
                "location_category": c.location_category,
                "charger_type": c.charger_type,
                "ac_dc_mode": c.ac_dc_mode,
                "max_power_kw": c.max_power_kw,
                "connector_type": c.connector_type,
                "status": c.status,
                "data_origin": c.data_origin,
            }
            for c in rows
        ],
    }


@router.get("/charging/sessions")
def list_charging_sessions(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    filters = [ChargingSession.organization_id == current_user.organization_id]
    if depot_id and depot_id != "all":
        dep = operations_service.resolve_depot(db, current_user.organization_id, depot_id)
        filters.append(ChargingSession.depot_id == dep.id)
    if start_date:
        filters.append(func.date(ChargingSession.start_time) >= start_date)
    if end_date:
        filters.append(func.date(ChargingSession.start_time) <= end_date)

    total = db.scalar(select(func.count(ChargingSession.id)).where(*filters)) or 0
    rows = list(
        db.scalars(
            select(ChargingSession)
            .where(*filters)
            .order_by(ChargingSession.start_time.desc())
            .offset(offset)
            .limit(limit)
        )
    )
    return {
        "total": int(total),
        "measurement_note": "Session totals carry measurement_category=SESSION_REPORTED; interval power readings carry RECONSTRUCTED.",
        "items": [
            {
                "id": str(s.id),
                "external_session_id": s.external_session_id,
                "depot_id": str(s.depot_id) if s.depot_id else None,
                "charger_id": str(s.charger_id),
                "start_time": s.start_time.isoformat(),
                "end_time": s.end_time.isoformat(),
                "duration_minutes": s.duration_minutes,
                "energy_demand_kwh": s.energy_demand_kwh,
                "avg_power_kw": s.avg_power_kw,
                "charging_type": s.charging_type,
                "status": s.status,
                "measurement_category": s.measurement_category,
                "data_origin": s.data_origin,
            }
            for s in rows
        ],
    }


@router.get("/charging/sessions/{session_id}")
def get_charging_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        s_uuid = uuid.UUID(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid session ID") from exc

    s = db.scalar(
        select(ChargingSession).where(
            ChargingSession.id == s_uuid,
            ChargingSession.organization_id == current_user.organization_id,
        )
    )
    if s is None:
        raise HTTPException(status_code=404, detail="Charging session not found")

    readings = list(
        db.scalars(
            select(ChargingPowerReading)
            .where(ChargingPowerReading.session_id == s.id)
            .order_by(ChargingPowerReading.reading_time)
        )
    )
    return {
        "id": str(s.id),
        "external_session_id": s.external_session_id,
        "start_time": s.start_time.isoformat(),
        "end_time": s.end_time.isoformat(),
        "duration_minutes": s.duration_minutes,
        "energy_demand_kwh": s.energy_demand_kwh,
        "avg_power_kw": s.avg_power_kw,
        "measurement_category": s.measurement_category,
        "data_origin": s.data_origin,
        "power_intervals": [
            {
                "reading_time": r.reading_time.isoformat(),
                "power_kw": r.power_kw,
                "energy_interval_kwh": r.energy_interval_kwh,
                "measurement_category": r.measurement_category,
                "calculation_method": r.calculation_method,
            }
            for r in readings
        ],
    }


@router.get("/charging/schedule")
def get_charging_schedule(
    depot_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = list(
        db.scalars(
            select(OptimizationChargingSchedule)
            .order_by(OptimizationChargingSchedule.start_time.desc())
            .limit(100)
        )
    )
    return {
        "items": [
            {
                "id": str(r.id),
                "optimization_run_id": str(r.optimization_run_id),
                "vehicle_id": str(r.vehicle_id) if r.vehicle_id else None,
                "charger_id": str(r.charger_id) if r.charger_id else None,
                "start_time": r.start_time.isoformat(),
                "end_time": r.end_time.isoformat(),
                "allocated_power_kw": r.allocated_power_kw,
                "target_soc_pct": r.target_soc_pct,
                "tariff_category": r.tariff_category,
                "schedule_status": r.schedule_status,
            }
            for r in rows
        ]
    }


@router.get("/charging/power")
def get_charging_power(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_hourly_energy_analytics(depot_id=depot_id, start_date=start_date, end_date=end_date, db=db)


@router.get("/energy/consumption")
def get_energy_consumption(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Summary explicitly preventing double-counting between SESSION_REPORTED totals and RECONSTRUCTED intervals."""
    filters = [ChargingSession.organization_id == current_user.organization_id]
    if depot_id and depot_id != "all":
        dep = operations_service.resolve_depot(db, current_user.organization_id, depot_id)
        filters.append(ChargingSession.depot_id == dep.id)
    if start_date:
        filters.append(func.date(ChargingSession.start_time) >= start_date)
    if end_date:
        filters.append(func.date(ChargingSession.start_time) <= end_date)

    ses_row = db.execute(
        select(
            func.count(ChargingSession.id),
            func.coalesce(func.sum(ChargingSession.energy_demand_kwh), 0.0),
        ).where(*filters)
    ).one()
    cost_sum = db.scalar(
        select(func.coalesce(func.sum(EnergyCostRecord.total_cost_amount), 0.0)).where(
            EnergyCostRecord.organization_id == current_user.organization_id
        )
    )
    return {
        "session_reported_energy_kwh": round(float(ses_row[1]), 2),
        "session_count": int(ses_row[0]),
        "measurement_category": "SESSION_REPORTED",
        "reconstructed_cost_inr": round(float(cost_sum or 0.0), 2),
        "cost_measurement_category": "RECONSTRUCTED",
        "double_counting_prevented": True,
    }


@router.get("/energy/consumption/hourly")
def energy_hourly(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_hourly_energy_analytics(depot_id=depot_id, start_date=start_date, end_date=end_date, db=db)


@router.get("/energy/consumption/daily")
def energy_daily(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=90, ge=1, le=400),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_daily_energy_analytics(
        depot_id=depot_id, start_date=start_date, end_date=end_date, limit=limit, db=db
    )


@router.get("/energy/vehicle-inventory")
def energy_vehicle_inventory(
    depot_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_vehicle_stored_energy_inventory(depot_id=depot_id, db=db)


@router.get("/energy/tariffs")
def list_energy_tariffs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": operations_service.list_tariffs(db, current_user.organization_id)}


@router.post("/energy/tariffs", status_code=201)
def create_energy_tariff(
    payload: TariffCreateRequest,
    current_user: User = Depends(require_roles("admin", "energy_manager")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.create_tariff(db, current_user, payload)


@router.post("/energy/tariffs/{tariff_id}/document")
async def upload_tariff_document(
    tariff_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("admin", "energy_manager")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Attach official PDF/CSV tariff order document checksum and mark PENDING_REVIEW."""
    tariff = db.scalar(
        select(EnergyTariff).where(
            EnergyTariff.id == uuid.UUID(tariff_id),
            EnergyTariff.organization_id == current_user.organization_id,
        )
    )
    if tariff is None:
        raise HTTPException(status_code=404, detail="Tariff not found")
    content = await file.read()
    checksum = hashlib.sha256(content).hexdigest()
    tariff.document_filename = file.filename
    tariff.document_checksum_sha256 = checksum
    if tariff.approval_status == "IMPORTED_UNVERIFIED":
        tariff.approval_status = "PENDING_REVIEW"
    db.commit()
    return {
        "tariff_id": str(tariff.id),
        "document_filename": file.filename,
        "document_checksum_sha256": checksum,
        "approval_status": tariff.approval_status,
    }


@router.post("/energy/tariffs/{tariff_id}/approve")
def approve_energy_tariff(
    tariff_id: str,
    payload: TariffApprovalRequest,
    current_user: User = Depends(require_roles("admin", "energy_manager")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return operations_service.approve_tariff(db, current_user, tariff_id, payload)


@router.get("/notifications")
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = select(Notification).where(Notification.organization_id == current_user.organization_id)
    if unread_only:
        q = q.where(Notification.is_read.is_(False))
    rows = list(db.scalars(q.order_by(Notification.created_at.desc()).limit(limit)))
    return {
        "items": [
            {
                "id": str(n.id),
                "severity": n.severity,
                "category": n.category,
                "title": n.title,
                "message": n.message,
                "link_path": n.link_path,
                "is_read": n.is_read,
                "data_origin": n.data_origin,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ]
    }


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    n = db.scalar(
        select(Notification).where(
            Notification.id == uuid.UUID(notification_id),
            Notification.organization_id == current_user.organization_id,
        )
    )
    if n is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"id": str(n.id), "is_read": True}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = list(
        db.scalars(
            select(Notification).where(
                Notification.organization_id == current_user.organization_id,
                Notification.is_read.is_(False),
            )
        )
    )
    for row in rows:
        row.is_read = True
    db.commit()
    return {"marked_read": len(rows)}
