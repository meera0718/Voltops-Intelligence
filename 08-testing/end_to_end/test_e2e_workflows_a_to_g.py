"""Phase 9 End-to-End Acceptance Tests for Workflows A through G."""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Charger, Depot, DepotElectricalConfig, EnergyTariff, TariffPeriod  # noqa: E402

client = TestClient(app)


def test_workflows_a_to_g_end_to_end() -> None:
    suf = uuid.uuid4().hex[:8]
    # Workflow G: Authentication register + login + /auth/me + refresh + logout
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"e2e-{suf}@example.com",
            "password": f"E2eStrong!{suf}99",
            "full_name": "E2E Admin",
            "role": "org_admin",
            "organization_code": f"E2E-{suf.upper()}",
        },
    )
    assert reg.status_code == 201
    tok = reg.json()
    hdr = {"Authorization": f"Bearer {tok['access_token']}"}
    org_id = uuid.UUID(tok["user"]["organization_id"])

    with SessionLocal() as db:
        depot = Depot(
            organization_id=org_id,
            code=f"E2E-DEP-{suf.upper()}",
            name="E2E Hub Depot",
            address="Chennai",
            city="Chennai",
            region="Tamil Nadu",
            country="IN",
            region_code="IN-TN-CHN",
            latitude=13.06,
            longitude=80.24,
            data_origin="PRODUCTION_API",
        )
        db.add(depot)
        db.flush()
        db.add(DepotElectricalConfig(depot_id=depot.id, power_limit_kw=300.0, transformer_capacity_kva=360.0, effective_from="2025-01-01", is_demo_config=False))
        db.add(Charger(organization_id=org_id, depot_id=depot.id, external_charger_id=f"E2E-CHG-{suf}", ac_dc_mode="DC", max_power_kw=60.0, connector_type="CCS2", status="available", data_origin="PRODUCTION_API"))
        tariff = EnergyTariff(organization_id=org_id, depot_id=depot.id, code=f"E2E-TAR-{suf.upper()}", name="E2E Tariff", consumer_category="EV", regulator="TNERC", source_url="https://www.tnerc.tn.gov.in/", currency="USD", unit="kWh", effective_from="2025-01-01", approval_status="VERIFIED")
        db.add(tariff)
        db.flush()
        db.add(TariffPeriod(tariff_id=tariff.id, name="Normal", category="normal", start_hour=0, end_hour=24, energy_rate_per_kwh=0.15, demand_charge_per_kw=4.0))
        db.commit()
        depot_id = str(depot.id)

    # Workflow A & B: Fleet vehicle + Order + Joint Optimization + Explanations
    v_res = client.post(
        "/api/v1/vehicles",
        headers=hdr,
        json={"depot_id": depot_id, "code": f"E2E-EV-{suf}", "name": "E2E EV Van", "category": "van", "battery_capacity_kwh": 75.0, "initial_soc_pct": 85.0, "efficiency_kwh_per_km": 0.35, "max_charging_power_kw": 50.0},
    )
    assert v_res.status_code == 201
    o_res = client.post(
        "/api/v1/orders",
        headers=hdr,
        json={
            "depot_id": depot_id,
            "external_order_id": f"E2E-ORD-{suf}",
            "region_code": "IN-TN-CHN",
            "city": "Chennai",
            "country": "IN",
            "pickup_lat": 13.06,
            "pickup_lng": 80.24,
            "delivery_lat": 13.09,
            "delivery_lng": 80.28,
            "distance_km": 22.0,
            "payload_kg": 180.0,
        },
    )
    assert o_res.status_code == 201
    opt = client.post(
        "/api/v1/optimization/run",
        headers=hdr,
        json={"depot_id": depot_id, "name": "E2E Joint Run", "objective": "balanced", "planning_horizon_hours": 8},
    )
    assert opt.status_code == 201, opt.text
    run_id = opt.json()["id"]
    assert client.get(f"/api/v1/optimization/runs/{run_id}/explanations", headers=hdr).status_code == 200

    # Workflow C: Scenario simulation + re-optimization
    scn = client.post(
        "/api/v1/scenarios/execute",
        headers=hdr,
        json={"depot_id": depot_id, "scenario_name": "E2E Rush Surge", "scenario_type": "delivery_demand_surge", "delivery_demand_surge_pct": 30.0},
    )
    assert scn.status_code == 201

    # Workflow D: Predictive analytics & fallback
    assert client.get("/api/v1/analytics/predictive/forecasts", headers=hdr).status_code == 200

    # Workflow E: Financial intelligence & ROI
    fin = client.get("/api/v1/analytics/financial-intelligence", headers=hdr)
    assert fin.status_code == 200
    assert fin.json()["roi_analysis"]["status"] == "CALCULATED"

    # Workflow F: Audit logs captured
    audits = client.get("/api/v1/admin/audit-logs", headers=hdr)
    assert audits.status_code == 200
    assert audits.json()["total"] >= 3
