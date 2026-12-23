"""Service connecting PostgreSQL operational state, SimPy Digital Twin, and OR-Tools re-optimization."""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT
from app.dependencies.auth import record_audit_log
from app.models import (
    Charger,
    DeliveryOrder,
    DepotElectricalConfig,
    Notification,
    SimulationEvent,
    SimulationRun,
    User,
    Vehicle,
    VehicleBatteryReading,
)
from app.schemas.simulation_ml import SimulationRunRequest
from app.services.operations_service import resolve_depot
from app.websocket.manager import ws_manager

SIM_SRC = str(REPO_ROOT / "04-simulation-engine" / "src")
OPT_SRC = str(REPO_ROOT / "03-optimization-engine" / "src")
for _p in (SIM_SRC, OPT_SRC):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from voltops_optimizer.engine import solve_joint_dispatch_and_charging  # noqa: E402
from voltops_optimizer.models.inputs import (  # noqa: E402
    ChargerInput,
    OptimizationRequest,
    OrderInput,
    TariffSlotInput,
    VehicleInput,
)
from voltops_simulation import ChaosEventSpec, DepotDigitalTwin, SimulationConfig  # noqa: E402
from voltops_simulation.config import SimChargerSpec, SimOrderSpec, SimVehicleSpec  # noqa: E402


def execute_simulation_run(db: Session, user: User, payload: SimulationRunRequest) -> dict[str, Any]:
    depot = resolve_depot(db, user.organization_id, payload.depot_id)
    cfg_row = db.scalar(
        select(DepotElectricalConfig)
        .where(DepotElectricalConfig.depot_id == depot.id)
        .order_by(DepotElectricalConfig.effective_from.desc())
        .limit(1)
    )
    cap_kw = float(payload.depot_power_cap_kw or (cfg_row.power_limit_kw if cfg_row else 650.0))

    db_vehicles = list(
        db.scalars(
            select(Vehicle)
            .where(Vehicle.organization_id == user.organization_id, Vehicle.depot_id == depot.id)
            .limit(20)
        )
    )
    sim_vehicles: list[SimVehicleSpec] = []
    for v in db_vehicles:
        bat = db.scalar(
            select(VehicleBatteryReading)
            .where(VehicleBatteryReading.vehicle_id == v.id)
            .order_by(VehicleBatteryReading.recorded_at.desc())
            .limit(1)
        )
        sim_vehicles.append(
            SimVehicleSpec(
                vehicle_id=str(v.id),
                code=v.code,
                battery_capacity_kwh=float(v.battery_capacity_kwh or 65.0),
                initial_soc_pct=float(bat.soc_percent if bat and bat.soc_percent is not None else 75.0),
                efficiency_kwh_per_km=float(v.efficiency_kwh_per_km or 0.35),
                max_charging_power_kw=float(v.max_charging_power_kw or 50.0),
            )
        )
    # If depot has no physical vehicle rows (e.g. Chennai demo depot), instantiate clearly-labeled SIMULATED twin fleet
    used_simulated_fleet = False
    if not sim_vehicles:
        used_simulated_fleet = True
        sim_vehicles = [
            SimVehicleSpec("sim-ev-1", "SIM-EV-VAN-01", 70.0, 82.0, 0.35, 50.0),
            SimVehicleSpec("sim-ev-2", "SIM-EV-VAN-02", 70.0, 68.0, 0.35, 50.0),
        ]

    db_chargers = list(
        db.scalars(
            select(Charger).where(Charger.organization_id == user.organization_id, Charger.depot_id == depot.id).limit(20)
        )
    )
    sim_chargers = [
        SimChargerSpec(str(c.id), c.external_charger_id, f"BAY-{idx+1}", float(c.max_power_kw or 50.0))
        for idx, c in enumerate(db_chargers)
    ] or [
        SimChargerSpec("sim-chg-1", "SIM-EVSE-1", "SIM-BAY-1", 50.0),
        SimChargerSpec("sim-chg-2", "SIM-EVSE-2", "SIM-BAY-2", 50.0),
    ]

    db_orders = list(
        db.scalars(
            select(DeliveryOrder)
            .where(DeliveryOrder.organization_id == user.organization_id, DeliveryOrder.depot_id == depot.id)
            .limit(20)
        )
    )
    sim_orders = [
        SimOrderSpec(str(o.id), o.external_order_id, float(o.distance_km or 18.0), float(idx * 20))
        for idx, o in enumerate(db_orders)
    ] or [
        SimOrderSpec("sim-ord-1", "SIM-ORD-01", 22.0, 0.0),
        SimOrderSpec("sim-ord-2", "SIM-ORD-02", 28.0, 30.0),
        SimOrderSpec("sim-ord-3", "SIM-ORD-03", 19.0, 60.0),
    ]

    def _reopt_callback(cur_vehicles, cur_orders, cur_chargers, cur_cap_kw: float) -> dict[str, Any]:
        opt_req = OptimizationRequest(
            depot_id=str(depot.id),
            depot_code=depot.code,
            depot_region_code=depot.region_code,
            depot_power_cap_kw=cur_cap_kw,
            planning_horizon_hours=6,
            objective="balanced",
            vehicles=[
                VehicleInput(
                    v.vehicle_id,
                    v.code,
                    v.code,
                    str(depot.id),
                    depot.region_code,
                    v.battery_capacity_kwh,
                    v.soc_pct,
                    v.efficiency_kwh_per_km,
                    v.max_charging_power_kw,
                    is_available=(v.status != "breakdown"),
                )
                for v in cur_vehicles
            ],
            orders=[
                OrderInput(o.order_id, o.code, str(depot.id), depot.region_code, o.distance_km, 200.0)
                for o in cur_orders
                if o.status in ("pending", "unserved")
            ][:20],
            chargers=[
                ChargerInput(c.charger_id, c.code, c.max_power_kw, "DC", None, c.status != "faulted")
                for c in cur_chargers
            ],
            tariff_slots=[TariffSlotInput(h, h, "Normal", "normal", 8.10) for h in range(6)],
        )
        res = solve_joint_dispatch_and_charging(opt_req)
        return {
            "solver_status": res.solver_status,
            "feasible": res.feasible,
            "reassigned_orders": len(res.assignments),
            "scheduled_slots": len(res.schedules),
        }

    sim_cfg = SimulationConfig(
        depot_id=str(depot.id),
        depot_code=depot.code,
        scenario_name=payload.scenario_name,
        scenario_type=payload.scenario_type,
        duration_hours=payload.duration_hours,
        interval_minutes=payload.interval_minutes,
        random_seed=payload.random_seed,
        speed_multiplier=payload.speed_multiplier,
        depot_power_cap_kw=cap_kw,
        solar_peak_kw=payload.solar_peak_kw,
        bess_capacity_kwh=payload.bess_capacity_kwh,
        bess_max_power_kw=payload.bess_max_power_kw,
        vehicles=sim_vehicles,
        chargers=sim_chargers,
        orders=sim_orders,
        chaos_events=[
            ChaosEventSpec(
                trigger_minute=ce.trigger_minute,
                event_type=ce.event_type,
                target_id=ce.target_id,
                magnitude=ce.magnitude,
                description=ce.description,
            )
            for ce in payload.chaos_events
        ],
        trigger_reoptimization_on_chaos=payload.trigger_reoptimization_on_chaos,
    )

    sim_res = DepotDigitalTwin(sim_cfg, reoptimizer_fn=_reopt_callback).run()
    run_code = f"SIM-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    sim_run = SimulationRun(
        organization_id=user.organization_id,
        depot_id=depot.id,
        run_code=run_code,
        scenario_name=payload.scenario_name,
        scenario_type=payload.scenario_type,
        status=sim_res.status,
        speed_multiplier=payload.speed_multiplier,
        duration_hours=payload.duration_hours,
        interval_minutes=payload.interval_minutes,
        random_seed=payload.random_seed,
        depot_power_cap_kw=cap_kw,
        config_json={"used_simulated_fallback_entities": used_simulated_fleet, "chaos_events_count": len(payload.chaos_events)},
        metrics_json={
            "fleet_metrics": sim_res.fleet_metrics,
            "charging_metrics": sim_res.charging_metrics,
            "energy_metrics": sim_res.energy_metrics,
            "cost_metrics": sim_res.cost_metrics,
            "reoptimization_summary": sim_res.reoptimization_summary,
            "timeline": sim_res.timeline[:48],
        },
        reoptimization_triggered=sim_res.reoptimization_triggered,
        data_origin="SIMULATED_DEMO_DATA",
        completed_at=datetime.now(timezone.utc),
    )
    db.add(sim_run)
    db.flush()

    for ev in sim_res.events[:200]:
        db.add(
            SimulationEvent(
                simulation_run_id=sim_run.id,
                sim_minute=ev.sim_minute,
                event_type=ev.event_type,
                severity=ev.severity,
                entity_ref=ev.entity_ref,
                description=ev.description,
                impact_json=ev.impact_json,
            )
        )

    db.add(
        Notification(
            organization_id=user.organization_id,
            depot_id=depot.id,
            severity="warning" if sim_res.reoptimization_triggered else "info",
            category="simulation",
            title=f"Simulation {run_code} ({payload.scenario_type}) finished",
            message=f"Completed {sim_res.fleet_metrics['orders_completed']}/{sim_res.fleet_metrics['orders_total']} simulated orders.",
            link_path="/app/simulation/history",
            data_origin="SIMULATED_DEMO_DATA",
        )
    )
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="SIMULATION_EXECUTED",
        resource_type="simulation_run",
        resource_id=str(sim_run.id),
        details={"scenario_type": payload.scenario_type, "seed": payload.random_seed},
    )
    db.commit()
    ws_manager.broadcast_sync(
        str(user.organization_id),
        "simulation_completed",
        {"run_id": str(sim_run.id), "run_code": run_code, "status": sim_run.status},
    )
    return get_simulation_run_detail(db, user.organization_id, str(sim_run.id))


def list_simulation_runs(db: Session, organization_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = list(
        db.scalars(
            select(SimulationRun)
            .where(SimulationRun.organization_id == organization_id)
            .order_by(SimulationRun.created_at.desc())
            .limit(50)
        )
    )
    return [
        {
            "id": str(r.id),
            "run_code": r.run_code,
            "scenario_name": r.scenario_name,
            "scenario_type": r.scenario_type,
            "status": r.status,
            "duration_hours": r.duration_hours,
            "interval_minutes": r.interval_minutes,
            "random_seed": r.random_seed,
            "depot_power_cap_kw": r.depot_power_cap_kw,
            "reoptimization_triggered": r.reoptimization_triggered,
            "data_origin": r.data_origin,
            "metrics": r.metrics_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


def get_simulation_run_detail(db: Session, organization_id: uuid.UUID, run_id: str) -> dict[str, Any]:
    try:
        r_uuid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid simulation run ID") from exc
    run = db.scalar(
        select(SimulationRun).where(
            SimulationRun.id == r_uuid, SimulationRun.organization_id == organization_id
        )
    )
    if run is None:
        raise HTTPException(status_code=404, detail="Simulation run not found")
    events = list(
        db.scalars(
            select(SimulationEvent)
            .where(SimulationEvent.simulation_run_id == run.id)
            .order_by(SimulationEvent.sim_minute.asc())
        )
    )
    return {
        "id": str(run.id),
        "run_code": run.run_code,
        "scenario_name": run.scenario_name,
        "scenario_type": run.scenario_type,
        "status": run.status,
        "duration_hours": run.duration_hours,
        "interval_minutes": run.interval_minutes,
        "random_seed": run.random_seed,
        "depot_power_cap_kw": run.depot_power_cap_kw,
        "reoptimization_triggered": run.reoptimization_triggered,
        "data_origin": run.data_origin,
        "metrics": run.metrics_json,
        "events": [
            {
                "id": str(e.id),
                "sim_minute": e.sim_minute,
                "event_type": e.event_type,
                "severity": e.severity,
                "entity_ref": e.entity_ref,
                "description": e.description,
                "impact": e.impact_json,
            }
            for e in events
        ],
        "created_at": run.created_at.isoformat(),
    }


def update_simulation_control_state(
    db: Session, organization_id: uuid.UUID, run_id: str, target_status: str
) -> dict[str, Any]:
    run = db.scalar(
        select(SimulationRun).where(
            SimulationRun.id == uuid.UUID(run_id), SimulationRun.organization_id == organization_id
        )
    )
    if run is None:
        raise HTTPException(status_code=404, detail="Simulation run not found")
    run.status = target_status
    db.commit()
    return {"id": str(run.id), "run_code": run.run_code, "status": run.status}
