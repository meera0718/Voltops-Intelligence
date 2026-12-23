"""Workflow validation for OR-Tools CP-SAT dispatch, charger caps, and tariff optimization."""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "03-optimization-engine" / "src"))

from voltops_optimizer.engine import solve_joint_dispatch_and_charging  # noqa: E402
from voltops_optimizer.models.inputs import (  # noqa: E402
    ChargerInput,
    OptimizationRequest,
    OrderInput,
    TariffSlotInput,
    VehicleInput,
)


def test_depot_power_cap_never_exceeded() -> None:
    cap_kw = 120.0
    req = OptimizationRequest(
        depot_id="dep-cap",
        depot_code="DEP-CAP",
        depot_region_code="IN-TN-CHN",
        depot_power_cap_kw=cap_kw,
        planning_horizon_hours=6,
        objective="minimize_cost",
        vehicles=[
            VehicleInput("v1", "EV-1", "Van 1", "dep-cap", "IN-TN-CHN", 80.0, 25.0, 0.35, 80.0, True),
            VehicleInput("v2", "EV-2", "Van 2", "dep-cap", "IN-TN-CHN", 80.0, 25.0, 0.35, 80.0, True),
        ],
        orders=[
            OrderInput("o1", "ORD-1", "dep-cap", "IN-TN-CHN", 45.0, 200.0, due_slot=5),
            OrderInput("o2", "ORD-2", "dep-cap", "IN-TN-CHN", 45.0, 200.0, due_slot=5),
        ],
        chargers=[
            ChargerInput("c1", "CHG-1", 80.0, "DC", None, True),
            ChargerInput("c2", "CHG-2", 80.0, "DC", None, True),
        ],
        tariff_slots=[TariffSlotInput(h, h, "Normal", "normal", 6.0 if h < 3 else 12.0) for h in range(6)],
    )
    res = solve_joint_dispatch_and_charging(req)
    assert res.feasible is True
    assert res.optimized_metrics is not None
    assert res.optimized_metrics.peak_demand_kw <= cap_kw + 1e-6
