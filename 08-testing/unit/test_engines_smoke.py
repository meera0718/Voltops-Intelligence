"""Smoke unit tests across optimization, simulation, and ML inference packages."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "03-optimization-engine" / "src"))
sys.path.insert(0, str(REPO_ROOT / "04-simulation-engine" / "src"))
sys.path.insert(0, str(REPO_ROOT / "06-ml-engine" / "src"))

from voltops_ml.inference.predictor import predict_ev_trip_energy  # noqa: E402
from voltops_optimizer.engine import solve_joint_dispatch_and_charging  # noqa: E402
from voltops_optimizer.models.inputs import ChargerInput, OptimizationRequest, OrderInput, TariffSlotInput, VehicleInput  # noqa: E402
from voltops_simulation import DepotDigitalTwin, SimulationConfig  # noqa: E402
from voltops_simulation.config import SimChargerSpec, SimOrderSpec, SimVehicleSpec  # noqa: E402


def test_scenario_fixtures_and_smoke() -> None:
    fixtures_dir = REPO_ROOT / "08-testing" / "test_scenarios"
    loaded = [json.loads(p.read_text(encoding="utf-8")) for p in fixtures_dir.glob("*/*.json")]
    assert len(loaded) == 7

    req = OptimizationRequest(
        depot_id="u-dep",
        depot_code="U-DEP",
        depot_region_code="IN-TN-CHN",
        depot_power_cap_kw=250.0,
        planning_horizon_hours=6,
        objective="balanced",
        vehicles=[VehicleInput("v1", "EV-1", "Van 1", "u-dep", "IN-TN-CHN", 70.0, 80.0, 0.35, 50.0, True)],
        orders=[OrderInput("o1", "ORD-1", "u-dep", "IN-TN-CHN", 20.0, 150.0, due_slot=4)],
        chargers=[ChargerInput("c1", "EVSE-1", 50.0, "DC", None, True)],
        tariff_slots=[TariffSlotInput(h, h, "Normal", "normal", 8.0) for h in range(6)],
    )
    opt = solve_joint_dispatch_and_charging(req)
    assert opt.solver_status in ("OPTIMAL", "FEASIBLE")

    twin = DepotDigitalTwin(
        SimulationConfig(
            depot_id="u-dep",
            depot_code="U-DEP",
            scenario_name="Smoke Twin",
            duration_hours=4,
            vehicles=[SimVehicleSpec("v1", "EV-1", 70.0, 80.0, 0.35, 50.0)],
            chargers=[SimChargerSpec("c1", "EVSE-1", "BAY-1", 50.0)],
            orders=[SimOrderSpec("o1", "ORD-1", 20.0, 10.0)],
        )
    ).run()
    assert twin.status == "COMPLETED"

    pred = predict_ev_trip_energy(distance_km=25.0, efficiency_kwh_per_km=0.35)
    assert pred["is_fallback"] is True
