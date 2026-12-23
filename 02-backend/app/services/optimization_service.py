"""Service bridging PostgreSQL operational data with 03-optimization-engine (OR-Tools CP-SAT)."""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT
from app.dependencies.auth import record_audit_log
from app.models import (
    Charger,
    DeliveryOrder,
    DepotElectricalConfig,
    EnergyTariff,
    MlModel,
    MlPrediction,
    Notification,
    OptimizationAssignment,
    OptimizationChargingSchedule,
    OptimizationExplanation,
    OptimizationMetric,
    OptimizationRun,
    TariffPeriod,
    User,
    Vehicle,
    VehicleBatteryReading,
)
from app.schemas.operations import OptimizationRunCreateRequest
from app.services.operations_service import resolve_depot
from app.websocket.manager import ws_manager

OPT_ENGINE_DIR = str(REPO_ROOT / "03-optimization-engine")
ML_SRC_DIR = str(REPO_ROOT / "06-ml-engine" / "src")
for _p in (OPT_ENGINE_DIR, ML_SRC_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from models.optimization_types import (  # noqa: E402
    ChargerInput,
    OptimizationRequest,
    OrderInput,
    TariffSlotInput,
    VehicleInput,
)
from solvers.cp_sat_optimizer import solve_joint_dispatch_and_charging  # noqa: E402
from voltops_ml.inference.predictor import predict_ev_trip_energy  # noqa: E402


def _select_applicable_tariff(
    db: Session, organization_id: uuid.UUID, tariff_id: str | None, require_verified: bool
) -> EnergyTariff:
    if tariff_id:
        try:
            t_uuid = uuid.UUID(tariff_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid tariff_id") from exc
        tariff = db.scalar(
            select(EnergyTariff).where(
                EnergyTariff.id == t_uuid, EnergyTariff.organization_id == organization_id
            )
        )
        if tariff is None:
            raise HTTPException(status_code=404, detail="Selected tariff not found")
        if require_verified and tariff.approval_status != "VERIFIED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"TARIFF_NOT_VERIFIED: Tariff '{tariff.code}' has status '{tariff.approval_status}'. "
                    "Only VERIFIED tariffs may be used in production financial optimization."
                ),
            )
        return tariff

    q = select(EnergyTariff).where(EnergyTariff.organization_id == organization_id)
    if require_verified:
        q = q.where(EnergyTariff.approval_status == "VERIFIED")
    tariff = db.scalar(q.order_by(EnergyTariff.effective_from.desc()).limit(1))
    if tariff is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "TARIFF_NOT_VERIFIED: No VERIFIED electricity tariff found for this organization. "
                "Verify an imported TNERC tariff in Energy -> Electricity Tariffs before running optimization."
            ),
        )
    return tariff


def _build_tariff_slots(periods: list[TariffPeriod], horizon_hours: int) -> list[TariffSlotInput]:
    slots: list[TariffSlotInput] = []
    for h in range(horizon_hours):
        clock_h = h % 24
        matched: TariffPeriod | None = None
        for p in periods:
            if p.start_hour <= clock_h < p.end_hour:
                matched = p
                break
        if matched is None and periods:
            matched = periods[0]
        slots.append(
            TariffSlotInput(
                hour_index=h,
                clock_hour=clock_h,
                period_name=matched.name if matched else "Standard",
                category=matched.category if matched else "normal",
                rate_per_kwh=float(matched.energy_rate_per_kwh) if matched else 8.10,
            )
        )
    return slots


def execute_optimization_run(
    db: Session, user: User, payload: OptimizationRunCreateRequest
) -> dict[str, Any]:
    depot = resolve_depot(db, user.organization_id, payload.depot_id)
    tariff = _select_applicable_tariff(
        db, user.organization_id, payload.tariff_id, payload.require_verified_tariff
    )
    periods = list(db.scalars(select(TariffPeriod).where(TariffPeriod.tariff_id == tariff.id)))

    cfg = db.scalar(
        select(DepotElectricalConfig)
        .where(DepotElectricalConfig.depot_id == depot.id)
        .order_by(DepotElectricalConfig.effective_from.desc())
        .limit(1)
    )
    cap_kw = float(payload.depot_power_cap_kw or (cfg.power_limit_kw if cfg else 650.0))

    # Load eligible vehicles belonging strictly to this depot & org
    veh_q = select(Vehicle).where(
        Vehicle.organization_id == user.organization_id,
        Vehicle.depot_id == depot.id,
        Vehicle.battery_capacity_kwh.is_not(None),
    )
    if payload.vehicle_ids:
        veh_uuids = [uuid.UUID(vid) for vid in payload.vehicle_ids]
        veh_q = veh_q.where(Vehicle.id.in_(veh_uuids))
    vehicles = list(db.scalars(veh_q.limit(40)))

    veh_inputs: list[VehicleInput] = []
    for v in vehicles:
        if v.current_status in ("maintenance", "unavailable"):
            continue
        latest_bat = db.scalar(
            select(VehicleBatteryReading)
            .where(VehicleBatteryReading.vehicle_id == v.id)
            .order_by(VehicleBatteryReading.recorded_at.desc())
            .limit(1)
        )
        if latest_bat is None or latest_bat.soc_percent is None or not v.battery_capacity_kwh:
            continue
        veh_inputs.append(
            VehicleInput(
                vehicle_id=str(v.id),
                code=v.code,
                name=v.name,
                depot_id=str(depot.id),
                region_code=depot.region_code,
                battery_capacity_kwh=float(v.battery_capacity_kwh),
                current_soc_pct=float(latest_bat.soc_percent),
                efficiency_kwh_per_km=float(v.efficiency_kwh_per_km or 0.35),
                max_charging_power_kw=float(v.max_charging_power_kw or 50.0),
                payload_capacity_kg=float(v.payload_capacity_kg or 1200.0),
                connector_type=v.connector_type,
            )
        )

    # Load geographically compatible orders for this depot (or same region_code)
    ord_q = select(DeliveryOrder).where(
        DeliveryOrder.organization_id == user.organization_id,
        DeliveryOrder.depot_id == depot.id,
        DeliveryOrder.status.in_(["pending", "assigned"]),
    )
    if payload.order_ids:
        ord_uuids = [uuid.UUID(oid) for oid in payload.order_ids]
        ord_q = ord_q.where(DeliveryOrder.id.in_(ord_uuids))
    orders = list(db.scalars(ord_q.limit(60)))

    ord_inputs: list[OrderInput] = []
    for o in orders:
        if depot.region_code and o.region_code and depot.region_code != o.region_code:
            continue
        dist = float(o.distance_km or 12.0)
        ml_est = predict_ev_trip_energy(
            distance_km=dist,
            db=db,
            MlModelCls=MlModel,
            MlPredictionCls=MlPrediction,
            organization_id=user.organization_id,
        )
        ord_inputs.append(
            OrderInput(
                order_id=str(o.id),
                external_order_id=o.external_order_id,
                depot_id=str(o.depot_id) if o.depot_id else None,
                region_code=o.region_code,
                distance_km=dist,
                payload_kg=float(o.payload_kg or 100.0),
                priority_weight=1,
                predicted_energy_kwh=float(ml_est["predicted_energy_kwh"]),
            )
        )

    chargers = list(
        db.scalars(
            select(Charger).where(
                Charger.organization_id == user.organization_id,
                Charger.depot_id == depot.id,
                Charger.status != "faulted",
            )
        )
    )
    chg_inputs = [
        ChargerInput(
            charger_id=str(c.id),
            external_charger_id=c.external_charger_id,
            max_power_kw=float(c.max_power_kw or 50.0),
            ac_dc_mode=c.ac_dc_mode or "DC",
        )
        for c in chargers
    ]

    ws_manager.broadcast_sync(
        str(user.organization_id),
        "optimization_progress",
        {"depot_code": depot.code, "status": "SOLVING", "progress_pct": 25},
    )

    opt_req = OptimizationRequest(
        depot_id=str(depot.id),
        depot_code=depot.code,
        depot_region_code=depot.region_code,
        depot_power_cap_kw=cap_kw,
        planning_horizon_hours=payload.planning_horizon_hours,
        objective=payload.objective,
        vehicles=veh_inputs,
        orders=ord_inputs,
        chargers=chg_inputs,
        tariff_slots=_build_tariff_slots(periods, payload.planning_horizon_hours),
        min_reserve_soc_pct=payload.min_reserve_soc_pct,
    )
    res = solve_joint_dispatch_and_charging(opt_req)

    run_code = f"OPT-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    opt_run = OptimizationRun(
        organization_id=user.organization_id,
        depot_id=depot.id,
        run_code=run_code,
        name=payload.name,
        objective=payload.objective,
        status="completed" if res.feasible else "failed",
        validation_status=f"ORTOOLS_{res.solver_status}",
        feasible=res.feasible,
        depot_power_cap_kw=cap_kw,
        planning_horizon_hours=payload.planning_horizon_hours,
        solve_time_seconds=res.solve_time_seconds,
        data_origin="OPTIMIZATION_OUTPUT",
        solver_status=res.solver_status,
        solver_version=res.solver_version,
        tariff_id=tariff.id,
        input_snapshot_json={
            "depot_code": depot.code,
            "region_code": depot.region_code,
            "vehicles_count": len(veh_inputs),
            "orders_count": len(ord_inputs),
            "chargers_count": len(chg_inputs),
            "tariff_code": tariff.code,
            "tariff_approval_status": tariff.approval_status,
        },
        constraints_json={
            "depot_power_cap_kw": cap_kw,
            "min_reserve_soc_pct": payload.min_reserve_soc_pct,
            "planning_horizon_hours": payload.planning_horizon_hours,
        },
        error_message=res.error_message,
        baseline_cost=Decimal(str(res.baseline_metrics.operating_cost)) if res.baseline_metrics else None,
        optimized_cost=Decimal(str(res.optimized_metrics.operating_cost)) if res.optimized_metrics else None,
    )
    db.add(opt_run)
    db.flush()

    base_time = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    for a in res.assignments:
        db.add(
            OptimizationAssignment(
                optimization_run_id=opt_run.id,
                order_id=uuid.UUID(a.order_id),
                vehicle_id=uuid.UUID(a.vehicle_id),
                estimated_departure=base_time,
                estimated_arrival=base_time + timedelta(hours=1),
                energy_required_kwh=a.energy_required_kwh,
                feasible=a.feasible,
            )
        )

    for s in res.schedules:
        db.add(
            OptimizationChargingSchedule(
                optimization_run_id=opt_run.id,
                vehicle_id=uuid.UUID(s.vehicle_id),
                charger_id=uuid.UUID(s.charger_id) if s.charger_id else None,
                start_time=base_time + timedelta(hours=s.slot_hour),
                end_time=base_time + timedelta(hours=s.slot_hour + 1),
                allocated_power_kw=s.allocated_power_kw,
                target_soc_pct=s.target_soc_pct,
                tariff_category=s.tariff_category,
                schedule_status="proposed",
            )
        )

    for metric in [res.baseline_metrics, res.optimized_metrics]:
        if metric is None:
            continue
        db.add(
            OptimizationMetric(
                optimization_run_id=opt_run.id,
                scenario_type=metric.scenario_type,
                operating_cost=Decimal(str(metric.operating_cost)),
                energy_cost=Decimal(str(metric.energy_cost)),
                peak_demand_kw=metric.peak_demand_kw,
                total_energy_kwh=metric.total_energy_kwh,
                cost_per_delivery=Decimal(str(metric.cost_per_delivery)),
                fleet_utilization_pct=metric.fleet_utilization_pct,
                delivery_completion_pct=metric.delivery_completion_pct,
                charger_utilization_pct=metric.charger_utilization_pct,
                workload_order_count=metric.workload_order_count,
            )
        )

    for exp in res.explanations:
        db.add(
            OptimizationExplanation(
                optimization_run_id=opt_run.id,
                category=exp.category,
                title=exp.title,
                summary=exp.summary,
                entity_ref=exp.entity_ref,
                metrics_detail=exp.metrics_detail,
                severity=exp.severity,
            )
        )

    db.add(
        Notification(
            organization_id=user.organization_id,
            depot_id=depot.id,
            severity="info" if res.feasible else "warning",
            category="optimization",
            title=f"Optimization {run_code}: {res.solver_status}",
            message=res.error_message or f"Solved {len(res.assignments)} assignments in {res.solve_time_seconds}s.",
            link_path=f"/app/optimization/{opt_run.id}",
            data_origin="OPTIMIZATION_OUTPUT",
        )
    )
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="OPTIMIZATION_EXECUTED",
        resource_type="optimization_run",
        resource_id=str(opt_run.id),
        details={"solver_status": res.solver_status, "feasible": res.feasible},
    )
    db.commit()

    ws_manager.broadcast_sync(
        str(user.organization_id),
        "optimization_completed",
        {"run_id": str(opt_run.id), "run_code": run_code, "solver_status": res.solver_status, "feasible": res.feasible},
    )
    return get_optimization_run_detail(db, user.organization_id, str(opt_run.id))


def list_optimization_runs(db: Session, organization_id: uuid.UUID, depot_id: str | None = None) -> list[dict[str, Any]]:
    q = select(OptimizationRun).where(OptimizationRun.organization_id == organization_id)
    if depot_id and depot_id != "all":
        dep = resolve_depot(db, organization_id, depot_id)
        q = q.where(OptimizationRun.depot_id == dep.id)
    runs = list(db.scalars(q.order_by(OptimizationRun.created_at.desc()).limit(50)))
    return [
        {
            "id": str(r.id),
            "run_code": r.run_code,
            "name": r.name,
            "depot_id": str(r.depot_id) if r.depot_id else None,
            "objective": r.objective,
            "status": r.status,
            "solver_status": r.solver_status,
            "solver_version": r.solver_version,
            "validation_status": r.validation_status,
            "feasible": r.feasible,
            "depot_power_cap_kw": r.depot_power_cap_kw,
            "planning_horizon_hours": r.planning_horizon_hours,
            "solve_time_seconds": r.solve_time_seconds,
            "baseline_cost": float(r.baseline_cost) if r.baseline_cost is not None else None,
            "optimized_cost": float(r.optimized_cost) if r.optimized_cost is not None else None,
            "error_message": r.error_message,
            "data_origin": r.data_origin,
            "created_at": r.created_at.isoformat(),
        }
        for r in runs
    ]


def get_optimization_run_detail(db: Session, organization_id: uuid.UUID, run_id: str) -> dict[str, Any]:
    try:
        r_uuid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid optimization run ID") from exc

    run = db.scalar(
        select(OptimizationRun).where(
            OptimizationRun.id == r_uuid, OptimizationRun.organization_id == organization_id
        )
    )
    if run is None:
        raise HTTPException(status_code=404, detail="Optimization run not found")

    assignments = list(
        db.scalars(select(OptimizationAssignment).where(OptimizationAssignment.optimization_run_id == run.id))
    )
    schedules = list(
        db.scalars(
            select(OptimizationChargingSchedule)
            .where(OptimizationChargingSchedule.optimization_run_id == run.id)
            .order_by(OptimizationChargingSchedule.start_time)
        )
    )
    metrics = list(
        db.scalars(select(OptimizationMetric).where(OptimizationMetric.optimization_run_id == run.id))
    )
    explanations = list(
        db.scalars(select(OptimizationExplanation).where(OptimizationExplanation.optimization_run_id == run.id))
    )

    return {
        "id": str(run.id),
        "run_code": run.run_code,
        "name": run.name,
        "depot_id": str(run.depot_id) if run.depot_id else None,
        "objective": run.objective,
        "status": run.status,
        "solver_status": run.solver_status,
        "solver_version": run.solver_version,
        "validation_status": run.validation_status,
        "feasible": run.feasible,
        "depot_power_cap_kw": run.depot_power_cap_kw,
        "planning_horizon_hours": run.planning_horizon_hours,
        "solve_time_seconds": run.solve_time_seconds,
        "baseline_cost": float(run.baseline_cost) if run.baseline_cost is not None else None,
        "optimized_cost": float(run.optimized_cost) if run.optimized_cost is not None else None,
        "input_snapshot": run.input_snapshot_json,
        "constraints": run.constraints_json,
        "error_message": run.error_message,
        "data_origin": run.data_origin,
        "created_at": run.created_at.isoformat(),
        "assignments": [
            {
                "id": str(a.id),
                "order_id": str(a.order_id),
                "vehicle_id": str(a.vehicle_id) if a.vehicle_id else None,
                "energy_required_kwh": a.energy_required_kwh,
                "feasible": a.feasible,
            }
            for a in assignments
        ],
        "charging_schedule": [
            {
                "id": str(s.id),
                "vehicle_id": str(s.vehicle_id) if s.vehicle_id else None,
                "charger_id": str(s.charger_id) if s.charger_id else None,
                "start_time": s.start_time.isoformat(),
                "end_time": s.end_time.isoformat(),
                "allocated_power_kw": s.allocated_power_kw,
                "target_soc_pct": s.target_soc_pct,
                "tariff_category": s.tariff_category,
                "schedule_status": s.schedule_status,
            }
            for s in schedules
        ],
        "metrics": [
            {
                "scenario_type": m.scenario_type,
                "operating_cost": float(m.operating_cost),
                "energy_cost": float(m.energy_cost),
                "peak_demand_kw": m.peak_demand_kw,
                "total_energy_kwh": m.total_energy_kwh,
                "cost_per_delivery": float(m.cost_per_delivery),
                "fleet_utilization_pct": m.fleet_utilization_pct,
                "delivery_completion_pct": m.delivery_completion_pct,
                "charger_utilization_pct": m.charger_utilization_pct,
                "workload_order_count": m.workload_order_count,
            }
            for m in metrics
        ],
        "explanations": [
            {
                "id": str(e.id),
                "category": e.category,
                "title": e.title,
                "summary": e.summary,
                "entity_ref": e.entity_ref,
                "metrics_detail": e.metrics_detail,
                "severity": e.severity,
            }
            for e in explanations
        ],
    }
