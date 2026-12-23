"""Simulation workflow tests validating disruption injection across Chaos scenarios."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "04-simulation-engine" / "src"))

from voltops_simulation import ChaosEventSpec, DepotDigitalTwin, SimulationConfig  # noqa: E402
from voltops_simulation.config import SimChargerSpec, SimOrderSpec, SimVehicleSpec  # noqa: E402


def test_simulation_runs_fixture_disruption() -> None:
    fixture = json.loads(
        (REPO_ROOT / "08-testing" / "test_scenarios" / "depot_power_limit" / "scenario.json").read_text(encoding="utf-8")
    )
    assert fixture["scenario_type"] == "depot_power_limit"

    cfg = SimulationConfig(
        depot_id="dep-sim",
        depot_code="DEP-SIM",
        scenario_name="Power Cap Test",
        scenario_type="power_cap_reduction",
        duration_hours=6,
        interval_minutes=15,
        depot_power_cap_kw=300.0,
        vehicles=[SimVehicleSpec("v1", "EV-1", 70.0, 80.0, 0.35, 50.0)],
        chargers=[SimChargerSpec("c1", "EVSE-1", "BAY-1", 50.0)],
        orders=[SimOrderSpec("o1", "ORD-1", 20.0, 15.0)],
        chaos_events=[
            ChaosEventSpec(trigger_minute=45.0, event_type="power_cap_reduction", magnitude=0.6, description="Reduce cap to 60% (180 kW)"),
        ],
    )
    res = DepotDigitalTwin(cfg).run()
    assert res.status == "COMPLETED"
    assert any(ev.event_type == "chaos_power_cap_reduction" for ev in res.events)
