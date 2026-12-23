"""Scalability benchmark across fleet sizes for OR-Tools CP-SAT."""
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


def run_benchmark() -> list[dict]:
    results = []
    for n_ev in (4, 10, 20):
        n_orders = n_ev * 2
        vehicles = [
            VehicleInput(
                f"v{i}",
                f"EV-{i:02d}",
                f"Fleet EV {i}",
                "dep-bench",
                "IN-TN-CHN",
                70.0,
                30.0,
                0.35,
                40.0,
                1200.0,
                "CCS2",
            )
            for i in range(n_ev)
        ]
        orders = [
            OrderInput(f"o{j}", f"ORD-{j:03d}", "dep-bench", "IN-TN-CHN", 25.0 + (j % 4) * 10.0, 300.0, 1)
            for j in range(n_orders)
        ]
        chargers = [ChargerInput(f"c{k}", f"CHG-{k:02d}", 50.0, "DC", "CCS2", True) for k in range(max(2, n_ev // 2))]
        tariffs = [TariffSlotInput(h, h, "Normal", "normal", 6.50 if 9 <= h < 16 else 8.10) for h in range(12)]
        res = solve_joint_dispatch_and_charging(
            OptimizationRequest(
                depot_id="dep-bench",
                depot_code="DEPOT-BENCH",
                depot_region_code="IN-TN-CHN",
                depot_power_cap_kw=n_ev * 25.0,
                planning_horizon_hours=12,
                objective="balanced",
                vehicles=vehicles,
                orders=orders,
                chargers=chargers,
                tariff_slots=tariffs,
            )
        )
        results.append(
            {
                "vehicles": n_ev,
                "orders": n_orders,
                "status": res.solver_status,
                "feasible": res.feasible,
                "solve_time_s": res.solve_time_seconds,
                "assignments": len(res.assignments),
            }
        )
    return results


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
