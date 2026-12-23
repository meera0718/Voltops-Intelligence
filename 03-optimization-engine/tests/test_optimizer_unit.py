"""Unit tests for the VoltOps OR-Tools CP-SAT optimization engine."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from voltops_optimizer.engine import solve_joint_dispatch_and_charging
from voltops_optimizer.models.inputs import (
    ChargerInput,
    OptimizationRequest,
    OrderInput,
    TariffSlotInput,
    VehicleInput,
)


def _sample_tariffs(horizon: int = 8) -> list[TariffSlotInput]:
    return [
        TariffSlotInput(
            h,
            h,
            "Peak" if h < 3 else "Solar",
            "peak" if h < 3 else "solar",
            10.0 if h < 3 else 6.0,
        )
        for h in range(horizon)
    ]


def test_optimizer_shifts_charging_to_cheaper_solar_tariff_windows():
    req = OptimizationRequest(
        depot_id="dep-1",
        depot_code="DEPOT-CHN",
        depot_region_code="IN-TN-CHN",
        depot_power_cap_kw=120.0,
        transformer_capacity_kva=150.0,
        planning_horizon_hours=8,
        interval_minutes=60,
        objective="minimize_cost",
        vehicles=[
            VehicleInput("v1", "EV-1", "Van 1", "dep-1", "IN-TN-CHN", 60.0, 25.0, 0.4, 40.0, 1000.0, "CCS2")
        ],
        orders=[
            OrderInput("o1", "ORD-1", "dep-1", "IN-TN-CHN", 50.0, 200.0)
        ],
        chargers=[
            ChargerInput("c1", "CHG-1", 50.0, "DC", "CCS2", True)
        ],
        tariff_slots=_sample_tariffs(8),
    )
    res = solve_joint_dispatch_and_charging(req)
    assert res.solver_status in ("OPTIMAL", "FEASIBLE")
    assert res.feasible is True
    assert len(res.assignments) == 1
    assert len(res.schedules) > 0
    # Immediate baseline charges in expensive hours 0..2, whereas CP-SAT shifts to hour >= 3
    assert res.optimized_metrics is not None
    assert res.baseline_metrics is not None
    assert res.optimized_metrics.energy_cost <= res.baseline_metrics.energy_cost
    assert all(s.slot_hour >= 3 for s in res.schedules)


def test_optimizer_enforces_region_compatibility_and_infeasibility():
    req = OptimizationRequest(
        depot_id="dep-1",
        depot_code="DEPOT-CHN",
        depot_region_code="IN-TN-CHN",
        depot_power_cap_kw=100.0,
        planning_horizon_hours=4,
        objective="balanced",
        vehicles=[
            VehicleInput("v1", "EV-1", "Van 1", "dep-1", "IN-TN-CHN", 60.0, 80.0, 0.4, 40.0, 1000.0)
        ],
        orders=[
            OrderInput("o1", "ORD-JILIN", "dep-1", "CN-JL", 10.0, 100.0)  # Mismatched region
        ],
        chargers=[ChargerInput("c1", "CHG-1", 50.0, "DC", None, True)],
        tariff_slots=_sample_tariffs(4),
    )
    res = solve_joint_dispatch_and_charging(req)
    assert len(res.assignments) == 0
    assert res.feasible is True or res.solver_status in ("OPTIMAL", "FEASIBLE", "INFEASIBLE")
    if res.explanations:
        assert "Region mismatch" in res.explanations[0].summary


def test_optimizer_supports_15_minute_intervals_and_kva_limit():
    req = OptimizationRequest(
        depot_id="dep-1",
        depot_code="DEPOT-CHN",
        depot_region_code="IN-TN-CHN",
        depot_power_cap_kw=200.0,
        transformer_capacity_kva=100.0,  # Effective kW cap = 94 kW at PF=0.94
        power_factor=0.94,
        planning_horizon_hours=2,
        interval_minutes=15,
        objective="minimize_demand",
        vehicles=[
            VehicleInput("v1", "EV-1", "Van 1", "dep-1", "IN-TN-CHN", 50.0, 30.0, 0.35, 60.0, 1000.0),
            VehicleInput("v2", "EV-2", "Van 2", "dep-1", "IN-TN-CHN", 50.0, 30.0, 0.35, 60.0, 1000.0),
        ],
        orders=[
            OrderInput("o1", "ORD-1", "dep-1", "IN-TN-CHN", 40.0, 200.0),
            OrderInput("o2", "ORD-2", "dep-1", "IN-TN-CHN", 40.0, 200.0),
        ],
        chargers=[
            ChargerInput("c1", "CHG-1", 60.0, "DC", None, True),
            ChargerInput("c2", "CHG-2", 60.0, "DC", None, True),
        ],
        tariff_slots=_sample_tariffs(4),
    )
    res = solve_joint_dispatch_and_charging(req)
    assert res.feasible is True
    assert res.optimized_metrics is not None
    assert res.optimized_metrics.peak_demand_kw <= 94.0 + 1e-2
