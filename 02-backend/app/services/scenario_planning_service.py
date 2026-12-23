"""Phase 6 Scenario Planning & Solver-Derived Decision Intelligence Service."""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone
from decimal import Decimal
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
    EnergyTariff,
    Notification,
    OptimizationExplanation,
    OptimizationMetric,
    OptimizationRun,
    SimulationEvent,
    SimulationRun,
    TariffPeriod,
    User,
    Vehicle,
    VehicleBatteryReading,
)
from app.services.operations_service import resolve_depot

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


def _build_baseline_inputs(db: Session, user: User, depot_id: str | None) -> dict[str, Any]:
    depot = resolve_depot(db, user.organization_id, depot_id)
    cfg = db.scalar(
        select(DepotElectricalConfig)
        .where(DepotElectricalConfig.depot_id == depot.id)
        .order_by(DepotElectricalConfig.effective_from.desc())
        .limit(1)
    )
    cap_kw = float(cfg.power_limit_kw if cfg else 650.0)

    tariff = db.scalar(
        select(EnergyTariff)
        .where(
            EnergyTariff.organization_id == user.organization_id,
            EnergyTariff.approval_status == "VERIFIED",
        )
        .order_by(EnergyTariff.effective_from.desc())
        .limit(1)
    )
    periods = list(db.scalars(select(TariffPeriod).where(TariffPeriod.tariff_id == tariff.id))) if tariff else []
    base_rate = float(periods[0].energy_rate_per_kwh) if periods else 8.10

    db_vehicles = list(
        db.scalars(
            select(Vehicle)
            .where(Vehicle.organization_id == user.organization_id, Vehicle.depot_id == depot.id)
            .limit(12)
        )
    )
    vehicles: list[VehicleInput] = []
    for v in db_vehicles:
        bat = db.scalar(
            select(VehicleBatteryReading)
            .where(VehicleBatteryReading.vehicle_id == v.id)
            .order_by(VehicleBatteryReading.recorded_at.desc())
            .limit(1)
        )
        vehicles.append(
            VehicleInput(
                vehicle_id=str(v.id),
                code=v.code,
                name=v.name,
                depot_id=str(depot.id),
                region_code=depot.region_code,
                battery_capacity_kwh=float(v.battery_capacity_kwh or 68.0),
                current_soc_pct=float(bat.soc_percent if bat and bat.soc_percent is not None else 76.0),
                efficiency_kwh_per_km=float(v.efficiency_kwh_per_km or 0.35),
                max_charging_power_kw=float(v.max_charging_power_kw or 50.0),
                is_available=(v.current_status not in ("maintenance", "unavailable")),
            )
        )
    if not vehicles:
        vehicles = [
            VehicleInput("scn-ev-1", "SCN-EV-VAN-01", "Scenario Van 01", str(depot.id), depot.region_code, 72.0, 82.0, 0.34, 50.0, True),
            VehicleInput("scn-ev-2", "SCN-EV-VAN-02", "Scenario Van 02", str(depot.id), depot.region_code, 72.0, 74.0, 0.36, 50.0, True),
            VehicleInput("scn-ev-3", "SCN-EV-TRK-03", "Scenario Truck 03", str(depot.id), depot.region_code, 110.0, 70.0, 0.48, 80.0, True),
        ]

    db_chargers = list(
        db.scalars(
            select(Charger).where(Charger.organization_id == user.organization_id, Charger.depot_id == depot.id).limit(8)
        )
    )
    chargers = [
        ChargerInput(str(c.id), c.external_charger_id, float(c.max_power_kw or 50.0), c.ac_dc_mode or "DC", None, True)
        for c in db_chargers
    ] or [
        ChargerInput("scn-chg-1", "SCN-EVSE-01", 60.0, "DC", None, True),
        ChargerInput("scn-chg-2", "SCN-EVSE-02", 60.0, "DC", None, True),
    ]

    db_orders = list(
        db.scalars(
            select(DeliveryOrder)
            .where(DeliveryOrder.organization_id == user.organization_id, DeliveryOrder.depot_id == depot.id)
            .limit(8)
        )
    )
    orders = [
        OrderInput(
            str(o.id),
            o.external_order_id,
            str(depot.id),
            depot.region_code,
            float(o.distance_km or 22.0),
            float(o.payload_kg or 180.0),
            due_slot=min(10, 4 + idx),
        )
        for idx, o in enumerate(db_orders)
    ] or [
        OrderInput("scn-ord-1", "SCN-ORD-101", str(depot.id), depot.region_code, 24.0, 220.0, due_slot=5),
        OrderInput("scn-ord-2", "SCN-ORD-102", str(depot.id), depot.region_code, 31.0, 260.0, due_slot=6),
        OrderInput("scn-ord-3", "SCN-ORD-103", str(depot.id), depot.region_code, 18.0, 140.0, due_slot=7),
        OrderInput("scn-ord-4", "SCN-ORD-104", str(depot.id), depot.region_code, 27.0, 200.0, due_slot=8),
    ]

    return {
        "depot": depot,
        "power_cap_kw": cap_kw,
        "tariff": tariff,
        "periods": periods,
        "base_rate": base_rate,
        "vehicles": vehicles,
        "chargers": chargers,
        "orders": orders,
    }


def execute_scenario(db: Session, user: User, payload: dict[str, Any]) -> dict[str, Any]:
    """Execute a non-destructive Scenario Plan: baseline -> scenario modifications -> SimPy -> OR-Tools."""
    base = _build_baseline_inputs(db, user, payload.get("depot_id"))
    depot = base["depot"]
    horizon_h = int(payload.get("planning_horizon_hours", 8))

    def _tariff_slots(mult: float = 1.0) -> list[TariffSlotInput]:
        slots: list[TariffSlotInput] = []
        periods = base["periods"]
        for h in range(horizon_h):
            rate = base["base_rate"]
            name = "Normal"
            cat = "normal"
            for p in periods:
                if p.start_hour <= (h % 24) < p.end_hour:
                    rate = float(p.energy_rate_per_kwh)
                    name = p.name
                    cat = p.category
                    break
            slots.append(TariffSlotInput(h, h % 24, name, cat, round(rate * mult, 4)))
        return slots

    baseline_req = OptimizationRequest(
        depot_id=str(depot.id),
        depot_code=depot.code,
        depot_region_code=depot.region_code,
        depot_power_cap_kw=base["power_cap_kw"],
        planning_horizon_hours=horizon_h,
        objective="balanced",
        vehicles=base["vehicles"],
        orders=base["orders"],
        chargers=base["chargers"],
        tariff_slots=_tariff_slots(1.0),
    )
    baseline_opt = solve_joint_dispatch_and_charging(baseline_req)

    # Apply scenario perturbations without mutating any live DB models
    cap_red_pct = float(payload.get("depot_power_cap_reduction_pct", 0.0))
    tariff_inc_pct = float(payload.get("tariff_multiplier_pct", 0.0))
    traffic_pct = float(payload.get("traffic_delay_pct", 0.0))
    deg_pct = float(payload.get("battery_degradation_pct", 0.0))
    surge_pct = float(payload.get("delivery_demand_surge_pct", 0.0))
    deadline_shift_min = int(payload.get("deadline_shift_minutes", 0))
    reduced_fleet_pct = float(payload.get("reduced_fleet_pct", 0.0))
    breakdown_cnt = int(payload.get("vehicle_breakdown_count", 0))
    charger_fail_cnt = int(payload.get("charger_failure_count", 0))
    extra_chg_kwh = float(payload.get("additional_charging_kwh", 0.0))

    mod_vehicles: list[VehicleInput] = []
    disable_n = max(breakdown_cnt, int(len(base["vehicles"]) * reduced_fleet_pct / 100.0))
    for idx, v in enumerate(base["vehicles"]):
        is_avail = v.is_available and idx >= disable_n
        adj_cap = max(10.0, v.battery_capacity_kwh * (1.0 - deg_pct / 100.0))
        adj_soc = max(15.0, v.current_soc_pct - (extra_chg_kwh / max(1.0, adj_cap)) * 20.0)
        mod_vehicles.append(
            VehicleInput(
                vehicle_id=v.vehicle_id,
                code=v.code,
                name=v.name,
                depot_id=v.depot_id,
                region_code=v.region_code,
                battery_capacity_kwh=round(adj_cap, 2),
                current_soc_pct=round(adj_soc, 2),
                efficiency_kwh_per_km=round(v.efficiency_kwh_per_km * (1.0 + traffic_pct / 200.0), 3),
                max_charging_power_kw=v.max_charging_power_kw,
                is_available=is_avail,
            )
        )

    mod_chargers = [
        ChargerInput(
            c.charger_id,
            c.external_charger_id,
            c.max_power_kw,
            c.ac_dc_mode,
            c.connector_type,
            is_available=(c.is_available and idx >= charger_fail_cnt),
        )
        for idx, c in enumerate(base["chargers"])
    ]

    mod_orders = list(base["orders"])
    extra_orders = max(0, int(round(len(mod_orders) * (surge_pct / 100.0))))
    for e_idx in range(extra_orders):
        src = mod_orders[e_idx % len(mod_orders)]
        mod_orders.append(
            OrderInput(
                f"surge-{e_idx+1}",
                f"{src.external_order_id}-SURGE-{e_idx+1}",
                src.depot_id,
                src.region_code,
                src.distance_km,
                src.payload_kg,
                due_slot=max(1, (src.due_slot or 6) + round(deadline_shift_min / 60.0)),
            )
        )

    adj_cap_kw = max(50.0, base["power_cap_kw"] * (1.0 - cap_red_pct / 100.0))
    scenario_req = OptimizationRequest(
        depot_id=str(depot.id),
        depot_code=depot.code,
        depot_region_code=depot.region_code,
        depot_power_cap_kw=round(adj_cap_kw, 2),
        planning_horizon_hours=horizon_h,
        objective=str(payload.get("objective", "balanced")),
        vehicles=mod_vehicles,
        orders=mod_orders,
        chargers=mod_chargers,
        tariff_slots=_tariff_slots(1.0 + tariff_inc_pct / 100.0),
    )

    # Execute SimPy Digital Twin for operational timeline
    chaos_events: list[ChaosEventSpec] = []
    if breakdown_cnt > 0:
        chaos_events.append(ChaosEventSpec(trigger_minute=35.0, event_type="vehicle_breakdown", magnitude=float(breakdown_cnt), description="Scenario vehicle breakdown"))
    if charger_fail_cnt > 0:
        chaos_events.append(ChaosEventSpec(trigger_minute=50.0, event_type="charger_failure", magnitude=float(charger_fail_cnt), description="Scenario charger failure"))
    if cap_red_pct > 0:
        chaos_events.append(ChaosEventSpec(trigger_minute=60.0, event_type="power_cap_reduction", magnitude=round(max(0.2, 1.0 - cap_red_pct / 100.0), 2), description="Scenario depot power cap reduction"))
    if surge_pct > 0:
        chaos_events.append(ChaosEventSpec(trigger_minute=25.0, event_type="rush_orders", magnitude=float(max(1, extra_orders)), description="Scenario delivery demand surge"))
    if tariff_inc_pct > 0:
        chaos_events.append(ChaosEventSpec(trigger_minute=40.0, event_type="tariff_change", magnitude=round(1.0 + tariff_inc_pct / 100.0, 2), description="Scenario tariff spike"))
    if traffic_pct > 0:
        chaos_events.append(ChaosEventSpec(trigger_minute=30.0, event_type="traffic_congestion", magnitude=1.0 + traffic_pct / 100.0, description="Scenario traffic congestion"))

    sim_cfg = SimulationConfig(
        depot_id=str(depot.id),
        depot_code=depot.code,
        scenario_name=str(payload.get("scenario_name", "Scenario Analysis")),
        scenario_type=str(payload.get("scenario_type", "custom_scenario")),
        duration_hours=horizon_h,
        interval_minutes=15,
        random_seed=int(payload.get("random_seed", 42)),
        depot_power_cap_kw=round(adj_cap_kw, 2),
        vehicles=[
            SimVehicleSpec(v.vehicle_id, v.code, v.battery_capacity_kwh, v.current_soc_pct, v.efficiency_kwh_per_km, v.max_charging_power_kw)
            for v in mod_vehicles if v.is_available
        ] or [SimVehicleSpec("sim-fallback", "SIM-EV-01", 65.0, 75.0, 0.35, 50.0)],
        chargers=[
            SimChargerSpec(c.charger_id, c.external_charger_id, f"BAY-{i+1}", c.max_power_kw)
            for i, c in enumerate(mod_chargers) if c.is_available
        ] or [SimChargerSpec("sim-chg-fb", "SIM-EVSE-01", "BAY-1", 50.0)],
        orders=[SimOrderSpec(o.order_id, o.external_order_id, o.distance_km, float(i * 15)) for i, o in enumerate(mod_orders)],
        chaos_events=chaos_events,
    )
    sim_result = DepotDigitalTwin(sim_cfg).run()
    scenario_opt = solve_joint_dispatch_and_charging(scenario_req)

    b_cost = float(baseline_opt.optimized_metrics.energy_cost) if baseline_opt.optimized_metrics else 0.0
    s_cost = float(scenario_opt.optimized_metrics.energy_cost) if scenario_opt.optimized_metrics else 0.0
    b_peak = float(baseline_opt.optimized_metrics.peak_demand_kw) if baseline_opt.optimized_metrics else 0.0
    s_peak = float(scenario_opt.optimized_metrics.peak_demand_kw) if scenario_opt.optimized_metrics else 0.0

    # Persist ScenarioRun (SimulationRun) + OptimizationRun + Explanations + AuditLog
    opt_run = OptimizationRun(
        organization_id=user.organization_id,
        depot_id=depot.id,
        run_code=f"SCN-OPT-{uuid.uuid4().hex[:8].upper()}",
        name=f"Scenario Re-Opt: {payload.get('scenario_name', 'Scenario')}",
        objective=scenario_req.objective,
        status="completed" if scenario_opt.feasible else "failed",
        validation_status=scenario_opt.solver_status,
        feasible=scenario_opt.feasible,
        depot_power_cap_kw=round(adj_cap_kw, 2),
        planning_horizon_hours=horizon_h,
        solve_time_seconds=scenario_opt.solve_time_seconds,
        data_origin="SCENARIO_PLANNING",
        solver_status=scenario_opt.solver_status,
        solver_version=scenario_opt.solver_version,
        tariff_id=base["tariff"].id if base["tariff"] else None,
        input_snapshot_json={
            "scenario_parameters": payload,
            "baseline_vehicle_count": len(base["vehicles"]),
            "scenario_vehicle_count": sum(1 for v in mod_vehicles if v.is_available),
            "scenario_order_count": len(mod_orders),
        },
        constraints_json={
            "depot_power_cap_kw": round(adj_cap_kw, 2),
            "feasible": scenario_opt.feasible,
            "objective_breakdown": scenario_opt.objective_breakdown.__dict__ if scenario_opt.objective_breakdown else None,
        },
        error_message=scenario_opt.error_message,
        baseline_cost=Decimal(str(round(b_cost, 2))),
        optimized_cost=Decimal(str(round(s_cost, 2))),
    )
    db.add(opt_run)
    db.flush()

    for label, m in (("baseline", baseline_opt.optimized_metrics), ("optimized", scenario_opt.optimized_metrics)):
        if m is not None:
            db.add(
                OptimizationMetric(
                    optimization_run_id=opt_run.id,
                    scenario_type=label,
                    operating_cost=Decimal(str(m.operating_cost)),
                    energy_cost=Decimal(str(m.energy_cost)),
                    peak_demand_kw=m.peak_demand_kw,
                    total_energy_kwh=m.total_energy_kwh,
                    cost_per_delivery=Decimal(str(m.cost_per_delivery)),
                    fleet_utilization_pct=m.fleet_utilization_pct,
                    delivery_completion_pct=m.delivery_completion_pct,
                    charger_utilization_pct=m.charger_utilization_pct,
                    workload_order_count=m.workload_order_count,
                )
            )

    explanations_out: list[dict[str, Any]] = []
    for exp in scenario_opt.explanations:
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
        explanations_out.append(
            {
                "category": exp.category,
                "title": exp.title,
                "summary": exp.summary,
                "entity_ref": exp.entity_ref,
                "metrics_detail": exp.metrics_detail,
                "severity": exp.severity,
            }
        )

    sim_metrics_payload = {
        "fleet": sim_result.fleet_metrics,
        "charging": sim_result.charging_metrics,
        "energy": sim_result.energy_metrics,
        "cost": sim_result.cost_metrics,
    }
    sim_row = SimulationRun(
        organization_id=user.organization_id,
        depot_id=depot.id,
        optimization_run_id=opt_run.id,
        run_code=f"SCN-{uuid.uuid4().hex[:8].upper()}",
        scenario_name=str(payload.get("scenario_name", "Enterprise Scenario")),
        scenario_type=str(payload.get("scenario_type", "custom_scenario")),
        status=sim_result.status,
        speed_multiplier=10.0,
        duration_hours=horizon_h,
        interval_minutes=15,
        random_seed=int(payload.get("random_seed", 42)),
        depot_power_cap_kw=round(adj_cap_kw, 2),
        config_json=payload,
        metrics_json={
            "simulation": sim_metrics_payload,
            "before_vs_after": {
                "baseline_energy_cost": round(b_cost, 2),
                "scenario_energy_cost": round(s_cost, 2),
                "cost_delta": round(s_cost - b_cost, 2),
                "baseline_peak_kw": round(b_peak, 2),
                "scenario_peak_kw": round(s_peak, 2),
                "peak_delta_kw": round(s_peak - b_peak, 2),
                "baseline_solver_status": baseline_opt.solver_status,
                "scenario_solver_status": scenario_opt.solver_status,
                "orders_assigned_baseline": len(baseline_opt.assignments),
                "orders_assigned_scenario": len(scenario_opt.assignments),
            },
        },
        reoptimization_triggered=True,
        reoptimized_run_id=opt_run.id,
        data_origin="SCENARIO_PLANNING",
        completed_at=datetime.now(timezone.utc),
    )
    db.add(sim_row)
    db.flush()

    for ev in sim_result.events[:80]:
        db.add(
            SimulationEvent(
                simulation_run_id=sim_row.id,
                sim_minute=ev.sim_minute,
                event_type=ev.event_type,
                severity=ev.severity,
                entity_ref=ev.entity_ref,
                description=ev.description,
                impact_json=ev.impact_json,
            )
        )

    if not scenario_opt.feasible or chaos_events:
        db.add(
            Notification(
                organization_id=user.organization_id,
                depot_id=depot.id,
                severity="warning" if scenario_opt.feasible else "critical",
                category="scenario_planning",
                title=f"Scenario Executed: {sim_row.scenario_name}",
                message=(
                    f"Solver status: {scenario_opt.solver_status}; "
                    f"cost delta {round(s_cost - b_cost, 2)}; {len(chaos_events)} disruption trigger(s)."
                ),
                link_path="/app/optimization/scenario-planning",
                is_read=False,
                data_origin="SCENARIO_PLANNING",
            )
        )

    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="SCENARIO_EXECUTED",
        resource_type="simulation_run",
        resource_id=str(sim_row.id),
        details={"scenario_type": sim_row.scenario_type, "solver_status": scenario_opt.solver_status},
    )
    db.commit()

    return {
        "scenario_run_id": str(sim_row.id),
        "run_code": sim_row.run_code,
        "optimization_run_id": str(opt_run.id),
        "depot": {"id": str(depot.id), "code": depot.code, "name": depot.name},
        "before_vs_after": sim_row.metrics_json["before_vs_after"],
        "simulation_metrics": sim_metrics_payload,
        "decision_intelligence": explanations_out,
        "assignments": [a.__dict__ for a in scenario_opt.assignments],
        "charging_schedules": [s.__dict__ for s in scenario_opt.schedules],
        "events": [e.__dict__ for e in sim_result.events[:30]],
        "data_origin": "SCENARIO_PLANNING",
    }


def list_scenario_history(db: Session, organization_id: uuid.UUID) -> list[dict[str, Any]]:
    rows = list(
        db.scalars(
            select(SimulationRun)
            .where(SimulationRun.organization_id == organization_id)
            .order_by(SimulationRun.created_at.desc())
            .limit(40)
        )
    )
    return [
        {
            "id": str(r.id),
            "run_code": r.run_code,
            "scenario_name": r.scenario_name,
            "scenario_type": r.scenario_type,
            "status": r.status,
            "depot_power_cap_kw": r.depot_power_cap_kw,
            "reoptimization_triggered": r.reoptimization_triggered,
            "reoptimized_run_id": str(r.reoptimized_run_id) if r.reoptimized_run_id else None,
            "metrics": r.metrics_json,
            "data_origin": r.data_origin,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


def compare_scenarios(db: Session, organization_id: uuid.UUID, run_a_id: str, run_b_id: str) -> dict[str, Any]:
    try:
        id_a, id_b = uuid.UUID(run_a_id), uuid.UUID(run_b_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid scenario run ID format") from exc
    run_a = db.scalar(select(SimulationRun).where(SimulationRun.id == id_a, SimulationRun.organization_id == organization_id))
    run_b = db.scalar(select(SimulationRun).where(SimulationRun.id == id_b, SimulationRun.organization_id == organization_id))
    if run_a is None or run_b is None:
        raise HTTPException(status_code=404, detail="One or both scenario runs not found for this organization")
    return {
        "scenario_a": {"id": str(run_a.id), "run_code": run_a.run_code, "name": run_a.scenario_name, "metrics": run_a.metrics_json},
        "scenario_b": {"id": str(run_b.id), "run_code": run_b.run_code, "name": run_b.scenario_name, "metrics": run_b.metrics_json},
    }
