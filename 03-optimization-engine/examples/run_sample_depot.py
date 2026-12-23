"""Executable example running VoltOps OR-Tools CP-SAT on a Chennai EV depot scenario."""
from __future__ import annotations

import json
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


def main() -> None:
    req = OptimizationRequest(
        depot_id="dep-chn-01",
        depot_code="DEPOT-CHENNAI-01",
        depot_region_code="IN-TN-CHN",
        depot_power_cap_kw=250.0,
        transformer_capacity_kva=320.0,
        planning_horizon_hours=8,
        interval_minutes=60,
        objective="minimize_cost",
        vehicles=[
            VehicleInput("v1", "EV-VAN-01", "Tata Ace EV 1", "dep-chn-01", "IN-TN-CHN", 65.0, 35.0, 0.35, 40.0, 1000.0, "CCS2"),
            VehicleInput("v2", "EV-VAN-02", "Switch EiV 2", "dep-chn-01", "IN-TN-CHN", 80.0, 50.0, 0.40, 50.0, 1500.0, "CCS2"),
        ],
        orders=[
            OrderInput("o1", "CHN-ORD-101", "dep-chn-01", "IN-TN-CHN", 45.0, 400.0, 1, due_slot=4),
            OrderInput("o2", "CHN-ORD-102", "dep-chn-01", "IN-TN-CHN", 55.0, 500.0, 2, due_slot=6),
        ],
        chargers=[
            ChargerInput("c1", "EVSE-CHN-DC1", 60.0, "DC", "CCS2", True),
            ChargerInput("c2", "EVSE-CHN-DC2", 60.0, "DC", "CCS2", True),
        ],
        tariff_slots=[
            TariffSlotInput(h, h, "Peak" if h < 3 else "Solar", "peak" if h < 3 else "solar", 9.75 if h < 3 else 6.50, 180.0)
            for h in range(8)
        ],
    )
    res = solve_joint_dispatch_and_charging(req)
    print(
        json.dumps(
            {
                "solver_status": res.solver_status,
                "feasible": res.feasible,
                "solve_time_seconds": res.solve_time_seconds,
                "baseline_cost_inr": res.baseline_metrics.operating_cost if res.baseline_metrics else None,
                "optimized_cost_inr": res.optimized_metrics.operating_cost if res.optimized_metrics else None,
                "peak_demand_kw": res.optimized_metrics.peak_demand_kw if res.optimized_metrics else None,
                "assignments": len(res.assignments),
                "charging_slots": len(res.schedules),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
