"""Phase 9 Performance Benchmark Suite measuring real API, DB, OR-Tools, SimPy, and ML timings."""
from __future__ import annotations

import json
import sys
import time
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))
sys.path.insert(0, str(REPO_ROOT / "03-optimization-engine" / "src"))
sys.path.insert(0, str(REPO_ROOT / "04-simulation-engine" / "src"))
sys.path.insert(0, str(REPO_ROOT / "06-ml-engine" / "src"))

from app.main import app  # noqa: E402
from voltops_ml.inference.predictor import predict_charging_duration  # noqa: E402
from voltops_optimizer.engine import solve_joint_dispatch_and_charging  # noqa: E402
from voltops_optimizer.models.inputs import ChargerInput, OptimizationRequest, OrderInput, TariffSlotInput, VehicleInput  # noqa: E402
from voltops_simulation import DepotDigitalTwin, SimulationConfig  # noqa: E402
from voltops_simulation.config import SimChargerSpec, SimOrderSpec, SimVehicleSpec  # noqa: E402


def run_benchmarks() -> dict[str, object]:
    client = TestClient(app)
    suffix = uuid.uuid4().hex[:8]
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"bench-{suffix}@example.com",
            "password": f"BenchPass!{suffix}99",
            "full_name": "Benchmark Runner",
            "role": "org_admin",
            "organization_code": f"BENCH-{suffix.upper()}",
        },
    ).json()
    hdr = {"Authorization": f"Bearer {reg['access_token']}"}

    def _measure(fn, runs: int = 3) -> float:
        samples = []
        for _ in range(runs):
            t0 = time.perf_counter()
            fn()
            samples.append((time.perf_counter() - t0) * 1000.0)
        return round(sum(samples) / len(samples), 2)

    health_ms = _measure(lambda: client.get("/api/v1/health"))
    overview_ms = _measure(lambda: client.get("/api/v1/dashboard/overview"))
    adv_analytics_ms = _measure(lambda: client.get("/api/v1/analytics/advanced", headers=hdr))
    financial_ms = _measure(lambda: client.get("/api/v1/analytics/financial-intelligence", headers=hdr))

    opt_req = OptimizationRequest(
        depot_id="bench-depot",
        depot_code="BENCH-DEPOT",
        depot_region_code="IN-TN-CHN",
        depot_power_cap_kw=350.0,
        planning_horizon_hours=8,
        objective="balanced",
        vehicles=[
            VehicleInput(f"v{i}", f"EV-{i}", f"EV {i}", "bench-depot", "IN-TN-CHN", 70.0, 75.0, 0.35, 50.0, True)
            for i in range(6)
        ],
        orders=[
            OrderInput(f"o{i}", f"ORD-{i}", "bench-depot", "IN-TN-CHN", 20.0 + i * 2, 180.0, due_slot=5)
            for i in range(8)
        ],
        chargers=[ChargerInput(f"c{i}", f"EVSE-{i}", 50.0, "DC", None, True) for i in range(3)],
        tariff_slots=[TariffSlotInput(h, h, "Normal", "normal", 8.10) for h in range(8)],
    )
    opt_ms = _measure(lambda: solve_joint_dispatch_and_charging(opt_req), runs=2)

    sim_cfg = SimulationConfig(
        depot_id="bench-depot",
        depot_code="BENCH-DEPOT",
        scenario_name="Benchmark Twin",
        duration_hours=8,
        interval_minutes=15,
        vehicles=[SimVehicleSpec(f"v{i}", f"EV-{i}", 70.0, 80.0, 0.35, 50.0) for i in range(4)],
        chargers=[SimChargerSpec(f"c{i}", f"EVSE-{i}", f"BAY-{i}", 50.0) for i in range(2)],
        orders=[SimOrderSpec(f"o{i}", f"ORD-{i}", 20.0, i * 25.0) for i in range(6)],
    )
    sim_ms = _measure(lambda: DepotDigitalTwin(sim_cfg).run(), runs=2)
    ml_ms = _measure(lambda: predict_charging_duration(energy_demand_kwh=25.0, start_hour=14, is_dc=True), runs=3)

    return {
        "health_endpoint_ms": health_ms,
        "overview_dashboard_ms": overview_ms,
        "advanced_analytics_ms": adv_analytics_ms,
        "financial_intelligence_ms": financial_ms,
        "ortools_cp_sat_8h_ms": opt_ms,
        "simpy_twin_8h_ms": sim_ms,
        "ml_xgboost_inference_ms": ml_ms,
    }


if __name__ == "__main__":
    print(json.dumps(run_benchmarks(), indent=2))
