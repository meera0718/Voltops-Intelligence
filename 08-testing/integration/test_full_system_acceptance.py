"""End-to-end Phase 3 System Acceptance Tests across Data, ML, Optimization, Simulation & APIs."""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Charger, Depot, DepotElectricalConfig, Organization  # noqa: E402

client = TestClient(app)


def test_ml_registry_inference_and_physics_fallback():
    models_res = client.get("/api/v1/ml/models")
    assert models_res.status_code == 200
    items = models_res.json()["items"]
    by_name = {m["model_name"]: m for m in items}
    assert "charging_duration_predictor" in by_name
    assert "hourly_demand_forecaster" in by_name
    assert by_name["charging_duration_predictor"]["approval_status"] == "APPROVED"
    assert by_name["hourly_demand_forecaster"]["approval_status"] == "APPROVED"

    # Charging duration uses real APPROVED XGBRegressor
    chg_pred = client.post(
        "/api/v1/ml/predict/charging-duration",
        json={"energy_demand_kwh": 22.0, "start_hour": 14, "is_dc": False},
    )
    assert chg_pred.status_code == 200
    assert chg_pred.json()["is_fallback"] is False
    assert chg_pred.json()["predicted_duration_minutes"] > 0

    # EV energy falls back transparently when ev_energy_predictor is REJECTED on R2 threshold
    eng_pred = client.post(
        "/api/v1/ml/predict/energy",
        json={"distance_km": 30.0, "efficiency_kwh_per_km": 0.4},
    )
    assert eng_pred.status_code == 200
    assert eng_pred.json()["is_fallback"] is True
    assert eng_pred.json()["predicted_energy_kwh"] == 12.0


def test_end_to_end_optimization_simulation_chaos_persistence():
    suffix = uuid.uuid4().hex[:8]
    org_code = f"ACC-ORG-{suffix.upper()}"
    email = f"acc-{suffix}@example.com"

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Acceptance Runner",
            "role": "admin",
            "organization_code": org_code,
        },
    )
    assert reg.status_code == 201
    tokens = reg.json()
    hdr = {"Authorization": f"Bearer {tokens['access_token']}"}
    org_id = tokens["user"]["organization_id"]

    with SessionLocal() as db:
        depot = Depot(
            organization_id=uuid.UUID(org_id),
            code=f"DEPOT-ACC-{suffix.upper()}",
            name="Acceptance Depot",
            address="Chennai",
            city="Chennai",
            region="Tamil Nadu",
            country="IN",
            region_code="IN-TN-CHN",
            latitude=13.01,
            longitude=80.22,
            data_origin="PRODUCTION_API",
        )
        db.add(depot)
        db.flush()
        db.add(
            DepotElectricalConfig(
                depot_id=depot.id,
                power_limit_kw=240.0,
                transformer_capacity_kva=300.0,
                effective_from="2025-01-01",
                is_demo_config=False,
            )
        )
        db.add(
            Charger(
                organization_id=uuid.UUID(org_id),
                depot_id=depot.id,
                external_charger_id=f"ACC-CHG-{suffix}",
                ac_dc_mode="DC",
                max_power_kw=50.0,
                connector_type="CCS2",
                status="available",
                data_origin="PRODUCTION_API",
            )
        )
        db.commit()
        depot_id = str(depot.id)

    try:
        assert (
            client.post(
                "/api/v1/vehicles",
                json={
                    "depot_id": depot_id,
                    "code": f"ACC-EV-{suffix}",
                    "name": "Acceptance Van",
                    "category": "van",
                    "battery_capacity_kwh": 70.0,
                    "initial_soc_pct": 80.0,
                    "efficiency_kwh_per_km": 0.35,
                    "max_charging_power_kw": 50.0,
                },
                headers=hdr,
            ).status_code
            == 201
        )
        assert (
            client.post(
                "/api/v1/orders",
                json={
                    "depot_id": depot_id,
                    "external_order_id": f"ACC-ORD-{suffix}",
                    "city": "Chennai",
                    "region_code": "IN-TN-CHN",
                    "country": "IN",
                    "pickup_lat": 13.01,
                    "pickup_lng": 80.22,
                    "delivery_lat": 13.05,
                    "delivery_lng": 80.25,
                    "distance_km": 25.0,
                    "payload_kg": 300.0,
                },
                headers=hdr,
            ).status_code
            == 201
        )

        # Create & verify tariff
        t_res = client.post(
            "/api/v1/energy/tariffs",
            json={
                "depot_id": depot_id,
                "code": f"TNERC-ACC-{suffix.upper()}",
                "name": "Acceptance Tariff",
                "consumer_category": "LT-VII",
                "regulator": "TNERC",
                "source_url": "https://www.tnerc.tn.gov.in/",
                "effective_from": "2025-01-01",
                "periods": [{"name": "Solar", "category": "solar", "start_hour": 0, "end_hour": 24, "energy_rate_per_kwh": 6.5}],
            },
            headers=hdr,
        )
        assert t_res.status_code == 201
        client.post(
            f"/api/v1/energy/tariffs/{t_res.json()['id']}/approve",
            json={"decision": "VERIFIED"},
            headers=hdr,
        )

        # Run OR-Tools CP-SAT optimization (ML trip energy integrated)
        opt_res = client.post(
            "/api/v1/optimization/run",
            json={"depot_id": depot_id, "planning_horizon_hours": 6},
            headers=hdr,
        )
        assert opt_res.status_code == 201
        assert opt_res.json()["feasible"] is True

        # Run SimPy Digital Twin + Chaos Mode disruption + automatic OR-Tools re-optimization
        sim_res = client.post(
            "/api/v1/simulation/run",
            json={
                "depot_id": depot_id,
                "scenario_name": "Acceptance Chaos Twin",
                "scenario_type": "multi_disruption",
                "duration_hours": 4,
                "interval_minutes": 15,
                "random_seed": 42,
                "trigger_reoptimization_on_chaos": True,
                "chaos_events": [
                    {"trigger_minute": 30, "event_type": "power_cap_reduction", "magnitude": 0.5},
                    {"trigger_minute": 45, "event_type": "rush_orders", "magnitude": 1},
                ],
            },
            headers=hdr,
        )
        assert sim_res.status_code == 201
        sim_body = sim_res.json()
        assert sim_body["data_origin"] == "SIMULATED_DEMO_DATA"
        assert sim_body["reoptimization_triggered"] is True
        assert sim_body["metrics"]["energy_metrics"]["final_depot_cap_kw"] == 120.0
        assert len(sim_body["events"]) >= 2

        # Pause/Resume/Reset API controls
        sim_id = sim_body["id"]
        assert client.post(f"/api/v1/simulation/runs/{sim_id}/pause", headers=hdr).json()["status"] == "PAUSED"
        assert client.post(f"/api/v1/simulation/runs/{sim_id}/resume", headers=hdr).json()["status"] == "RUNNING"
        assert client.post(f"/api/v1/simulation/runs/{sim_id}/reset", headers=hdr).json()["status"] == "RESET"
    finally:
        with SessionLocal() as db:
            org = db.get(Organization, uuid.UUID(org_id))
            if org is not None:
                db.delete(org)
                db.commit()
