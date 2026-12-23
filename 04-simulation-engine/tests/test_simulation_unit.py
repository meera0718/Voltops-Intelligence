"""Unit tests for SimPy Digital Twin, Chaos Mode, determinism, and pause/step/reset."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from voltops_simulation import ChaosEventSpec, DepotDigitalTwin, SimulationConfig
from voltops_simulation.config import SimChargerSpec, SimOrderSpec, SimVehicleSpec


def _make_config(chaos=None) -> SimulationConfig:
    return SimulationConfig(
        depot_id="dep-1",
        depot_code="DEPOT-CHENNAI-01",
        scenario_name="Unit Test Sim",
        scenario_type="chaos" if chaos else "baseline",  # type: ignore[arg-type]
        duration_hours=6,
        interval_minutes=15,
        random_seed=42,
        depot_power_cap_kw=180.0,
        solar_peak_kw=40.0,
        bess_capacity_kwh=100.0,
        bess_max_power_kw=30.0,
        vehicles=[
            SimVehicleSpec("v1", "EV-1", 65.0, 85.0, 0.35, 50.0),
            SimVehicleSpec("v2", "EV-2", 65.0, 70.0, 0.35, 50.0),
        ],
        chargers=[
            SimChargerSpec("c1", "CHG-1", "BAY-1", 50.0),
            SimChargerSpec("c2", "CHG-2", "BAY-2", 50.0),
        ],
        orders=[
            SimOrderSpec("o1", "ORD-1", 25.0, 0.0),
            SimOrderSpec("o2", "ORD-2", 30.0, 15.0),
        ],
        chaos_events=chaos or [],
    )


def test_digital_twin_baseline_deterministic_and_steppable():
    cfg1 = _make_config()
    cfg2 = _make_config()
    res1 = DepotDigitalTwin(cfg1).run()
    res2 = DepotDigitalTwin(cfg2).run()
    assert res1.data_origin == "SIMULATED_DEMO_DATA"
    assert res1.fleet_metrics == res2.fleet_metrics
    assert res1.energy_metrics == res2.energy_metrics
    assert res1.fleet_metrics["orders_completed"] == 2

    # Step & Pause & Reset check
    twin = DepotDigitalTwin(_make_config())
    twin.pause()
    assert twin.status == "PAUSED"
    twin.resume()
    step_res = twin.step(30.0)
    assert len(step_res.timeline) >= 2
    twin.reset()
    assert twin.env.now == 0.0


def test_chaos_disruptions_and_reoptimization_hook():
    triggered = []

    def mock_reopt(vehicles, orders, chargers, cap_kw):
        triggered.append({"cap_kw": cap_kw, "orders": len(orders)})
        return {"status": "REOPTIMIZED", "cap_kw": cap_kw, "orders": len(orders)}

    chaos = [
        ChaosEventSpec(trigger_minute=30.0, event_type="charger_failure", target_id="c1"),
        ChaosEventSpec(trigger_minute=45.0, event_type="power_cap_reduction", magnitude=0.5),
        ChaosEventSpec(trigger_minute=60.0, event_type="rush_orders", magnitude=2.0),
    ]
    res = DepotDigitalTwin(_make_config(chaos=chaos), reoptimizer_fn=mock_reopt).run()
    assert res.reoptimization_triggered is True
    assert len(triggered) == 3
    assert res.charging_metrics["faulted_chargers"] == 1
    assert res.energy_metrics["final_depot_cap_kw"] == 90.0
    assert res.fleet_metrics["orders_total"] == 4
