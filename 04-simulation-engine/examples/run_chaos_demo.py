"""Executable SimPy Digital Twin & Chaos Mode demonstration script."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from voltops_simulation import ChaosEventSpec, DepotDigitalTwin, SimulationConfig
from voltops_simulation.config import SimChargerSpec, SimOrderSpec, SimVehicleSpec


def main() -> None:
    cfg = SimulationConfig(
        depot_id="dep-chn-01",
        depot_code="DEPOT-CHENNAI-01",
        scenario_name="Chennai Power Cap Drop + Rush Order Chaos",
        scenario_type="multi_disruption",
        duration_hours=8,
        interval_minutes=15,
        random_seed=42,
        depot_power_cap_kw=250.0,
        solar_peak_kw=50.0,
        bess_capacity_kwh=120.0,
        bess_max_power_kw=40.0,
        vehicles=[
            SimVehicleSpec("v1", "EV-VAN-01", 70.0, 82.0),
            SimVehicleSpec("v2", "EV-VAN-02", 70.0, 68.0),
        ],
        chargers=[
            SimChargerSpec("c1", "EVSE-CHN-1", "BAY-1", 50.0),
            SimChargerSpec("c2", "EVSE-CHN-2", "BAY-2", 50.0),
        ],
        orders=[
            SimOrderSpec("o1", "ORD-01", 28.0, 0.0),
            SimOrderSpec("o2", "ORD-02", 35.0, 30.0),
        ],
        chaos_events=[
            ChaosEventSpec(60.0, "power_cap_reduction", magnitude=0.6),
            ChaosEventSpec(120.0, "rush_orders", magnitude=2.0),
        ],
    )
    res = DepotDigitalTwin(cfg).run()
    print(
        json.dumps(
            {
                "data_origin": res.data_origin,
                "status": res.status,
                "fleet_metrics": res.fleet_metrics,
                "charging_metrics": res.charging_metrics,
                "energy_metrics": res.energy_metrics,
                "cost_metrics": res.cost_metrics,
                "events_count": len(res.events),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
