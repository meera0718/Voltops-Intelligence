"""Phase 8 Enterprise Reporting & CSV Export Service with Persistent Report History."""
from __future__ import annotations

import csv
import io
import uuid
from datetime import date
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies.auth import record_audit_log
from app.models import (
    ChargingSession,
    DeliveryOrder,
    Depot,
    MlModel,
    OptimizationRun,
    ReportHistory,
    SimulationRun,
    User,
    Vehicle,
)
from app.repositories.admin_repository import AdminRepository
from app.services.financial_service import get_financial_intelligence
from app.services.operations_service import resolve_depot

SUPPORTED_REPORT_TYPES = {
    "fleet_performance",
    "delivery_performance",
    "energy_consumption",
    "charging_sessions",
    "depot_utilization",
    "tariff_financial",
    "optimization_comparison",
    "simulation_summary",
    "predictive_model_performance",
}


def generate_report(
    db: Session,
    current_user: User,
    *,
    report_type: str,
    report_format: str = "json",
    depot_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    if report_type not in SUPPORTED_REPORT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported report_type '{report_type}'. Supported: {sorted(SUPPORTED_REPORT_TYPES)}",
        )

    depot_uuid = (
        resolve_depot(db, current_user.organization_id, depot_id).id
        if depot_id and depot_id != "all"
        else None
    )
    rows: list[dict[str, Any]] = []

    if report_type == "fleet_performance":
        q = select(Vehicle).where(Vehicle.organization_id == current_user.organization_id)
        if depot_uuid:
            q = q.where(Vehicle.depot_id == depot_uuid)
        for v in db.scalars(q.order_by(Vehicle.code).limit(500)):
            rows.append(
                {
                    "vehicle_code": v.code,
                    "name": v.name,
                    "category": v.category,
                    "status": v.current_status,
                    "battery_capacity_kwh": v.battery_capacity_kwh,
                    "efficiency_kwh_per_km": v.efficiency_kwh_per_km,
                    "data_origin": v.data_origin,
                }
            )
    elif report_type == "delivery_performance":
        q = select(DeliveryOrder).where(DeliveryOrder.organization_id == current_user.organization_id)
        if depot_uuid:
            q = q.where(DeliveryOrder.depot_id == depot_uuid)
        for o in db.scalars(q.order_by(DeliveryOrder.created_at.desc()).limit(500)):
            rows.append(
                {
                    "order_id": o.external_order_id,
                    "city": o.city,
                    "region_code": o.region_code,
                    "distance_km": o.distance_km,
                    "duration_minutes": o.duration_minutes,
                    "status": o.status,
                    "data_origin": o.data_origin,
                }
            )
    elif report_type in ("energy_consumption", "depot_utilization", "tariff_financial"):
        fin = get_financial_intelligence(
            db, current_user.organization_id, depot_id=depot_id, start_date=start_date, end_date=end_date
        )
        rows = fin["depot_expenditure"]
    elif report_type == "charging_sessions":
        q = select(ChargingSession).where(ChargingSession.organization_id == current_user.organization_id)
        if depot_uuid:
            q = q.where(ChargingSession.depot_id == depot_uuid)
        for s in db.scalars(q.order_by(ChargingSession.start_time.desc()).limit(500)):
            rows.append(
                {
                    "session_id": s.external_session_id,
                    "start_time": s.start_time.isoformat(),
                    "end_time": s.end_time.isoformat(),
                    "duration_minutes": s.duration_minutes,
                    "energy_demand_kwh": s.energy_demand_kwh,
                    "avg_power_kw": s.avg_power_kw,
                    "charging_type": s.charging_type,
                    "measurement_category": s.measurement_category,
                }
            )
    elif report_type == "optimization_comparison":
        q = select(OptimizationRun).where(OptimizationRun.organization_id == current_user.organization_id)
        if depot_uuid:
            q = q.where(OptimizationRun.depot_id == depot_uuid)
        for r in db.scalars(q.order_by(OptimizationRun.created_at.desc()).limit(100)):
            rows.append(
                {
                    "run_code": r.run_code,
                    "name": r.name,
                    "solver_status": r.solver_status,
                    "feasible": r.feasible,
                    "depot_power_cap_kw": r.depot_power_cap_kw,
                    "baseline_cost": float(r.baseline_cost) if r.baseline_cost is not None else None,
                    "optimized_cost": float(r.optimized_cost) if r.optimized_cost is not None else None,
                    "solve_time_seconds": r.solve_time_seconds,
                    "created_at": r.created_at.isoformat(),
                }
            )
    elif report_type == "simulation_summary":
        q = select(SimulationRun).where(SimulationRun.organization_id == current_user.organization_id)
        if depot_uuid:
            q = q.where(SimulationRun.depot_id == depot_uuid)
        for r in db.scalars(q.order_by(SimulationRun.created_at.desc()).limit(100)):
            rows.append(
                {
                    "run_code": r.run_code,
                    "scenario_name": r.scenario_name,
                    "scenario_type": r.scenario_type,
                    "status": r.status,
                    "depot_power_cap_kw": r.depot_power_cap_kw,
                    "reoptimization_triggered": r.reoptimization_triggered,
                    "data_origin": r.data_origin,
                    "created_at": r.created_at.isoformat(),
                }
            )
    elif report_type == "predictive_model_performance":
        for m in db.scalars(select(MlModel).order_by(MlModel.trained_at.desc())):
            rows.append(
                {
                    "model_name": m.model_name,
                    "version": m.version,
                    "algorithm": m.algorithm,
                    "approval_status": m.approval_status,
                    "training_dataset": m.training_dataset,
                    "train_rows": m.train_rows,
                    "eval_rows": m.eval_rows,
                    "metrics": m.metrics_json,
                }
            )

    hist = ReportHistory(
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        report_type=report_type,
        report_format=report_format,
        filters_json={"depot_id": depot_id or "all"},
        row_count=len(rows),
        status="GENERATED",
    )
    db.add(hist)
    record_audit_log(
        db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="REPORT_EXPORTED",
        resource_type="report_history",
        resource_id=str(hist.id),
        details={"report_type": report_type, "format": report_format, "row_count": len(rows)},
    )
    db.commit()

    csv_text = ""
    if report_format == "csv" and rows:
        buf = io.StringIO()
        headers = list(rows[0].keys())
        writer = csv.DictWriter(buf, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
        csv_text = buf.getvalue()

    return {
        "report_id": str(hist.id),
        "report_type": report_type,
        "format": report_format,
        "row_count": len(rows),
        "rows": rows,
        "csv": csv_text if report_format == "csv" else None,
        "generated_at": hist.created_at.isoformat(),
    }


def list_report_history(db: Session, organization_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = AdminRepository(db).list_report_history(organization_id)
    return [
        {
            "id": str(r.id),
            "report_type": r.report_type,
            "report_format": r.report_format,
            "filters": r.filters_json,
            "row_count": r.row_count,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
