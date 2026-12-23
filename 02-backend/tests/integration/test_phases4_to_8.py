"""Integration tests covering Phases 4, 5, 6, 7, and 8 backend workflows and multi-tenant isolation."""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Charger, Depot, DepotElectricalConfig, EnergyTariff, TariffPeriod  # noqa: E402

client = TestClient(app)


def _register_org_user(suffix: str, role: str = "org_admin", org_suffix: str | None = None) -> dict:
    o_suf = org_suffix or suffix
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"u-{suffix}@example.com",
            "password": f"VoltOps!{suffix}99",
            "full_name": f"Test User {suffix}",
            "role": role,
            "organization_code": f"TENANT-{o_suf.upper()}",
            "organization_name": f"Tenant {o_suf.upper()} Logistics",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_phases4_to_8_end_to_end_and_multi_tenancy() -> None:
    suf_a = uuid.uuid4().hex[:8]
    suf_b = uuid.uuid4().hex[:8]
    tok_a = _register_org_user(suf_a, role="org_admin")
    tok_b = _register_org_user(suf_b, role="org_admin")
    hdr_a = {"Authorization": f"Bearer {tok_a['access_token']}"}
    hdr_b = {"Authorization": f"Bearer {tok_b['access_token']}"}
    org_a_id = uuid.UUID(tok_a["user"]["organization_id"])

    # Seed Depot + Verified Tariff for Org A
    with SessionLocal() as db:
        depot_a = Depot(
            organization_id=org_a_id,
            code=f"DEP-{suf_a.upper()}",
            name="Org A Central Depot",
            address="Chennai",
            city="Chennai",
            region="Tamil Nadu",
            country="IN",
            region_code="IN-TN-CHN",
            latitude=13.08,
            longitude=80.27,
            data_origin="PRODUCTION_API",
        )
        db.add(depot_a)
        db.flush()
        db.add(
            DepotElectricalConfig(
                depot_id=depot_a.id,
                power_limit_kw=500.0,
                transformer_capacity_kva=600.0,
                power_factor=0.94,
                effective_from="2025-01-01",
                is_demo_config=False,
            )
        )
        db.add(
            Charger(
                organization_id=org_a_id,
                depot_id=depot_a.id,
                external_charger_id=f"EVSE-{suf_a}",
                ac_dc_mode="DC",
                max_power_kw=60.0,
                connector_type="CCS2",
                status="available",
                data_origin="PRODUCTION_API",
            )
        )
        tariff_a = EnergyTariff(
            organization_id=org_a_id,
            depot_id=depot_a.id,
            code=f"TNERC-{suf_a.upper()}",
            name="Verified EV Tariff",
            consumer_category="LT-V Public EV",
            regulator="TNERC",
            source_url="https://www.tnerc.tn.gov.in/",
            currency="USD",
            unit="kWh",
            effective_from="2025-01-01",
            approval_status="VERIFIED",
        )
        db.add(tariff_a)
        db.flush()
        db.add(
            TariffPeriod(
                tariff_id=tariff_a.id,
                name="Standard",
                category="normal",
                start_hour=0,
                end_hour=24,
                energy_rate_per_kwh=0.18,
                demand_charge_per_kw=5.0,
            )
        )
        db.commit()
        depot_a_id = str(depot_a.id)

    # Org A creates a vehicle & checks tenant isolation against Org B
    veh = client.post(
        "/api/v1/vehicles",
        headers=hdr_a,
        json={
            "depot_id": depot_a_id,
            "code": f"VEH-{suf_a}",
            "name": "Org A EV Van",
            "category": "van",
            "battery_capacity_kwh": 75.0,
            "initial_soc_pct": 85.0,
            "efficiency_kwh_per_km": 0.34,
            "max_charging_power_kw": 50.0,
        },
    )
    assert veh.status_code == 201, veh.text
    veh_id = veh.json()["id"]

    # Multi-tenant isolation: Org B CANNOT read Org A's vehicle, depot, scenarios, or users
    assert client.get(f"/api/v1/vehicles/{veh_id}", headers=hdr_b).status_code == 404
    assert client.get(f"/api/v1/depots/{depot_a_id}", headers=hdr_b).status_code == 404

    # Phase 4: Advanced Analytics + Predictive ML Forecasts
    adv = client.get("/api/v1/analytics/advanced", headers=hdr_a)
    assert adv.status_code == 200, adv.text
    adv_json = adv.json()
    assert adv_json["fleet"]["total_vehicles"] >= 1
    assert adv_json["depot_energy"]["unit_power"] == "kW"
    assert adv_json["depot_energy"]["unit_apparent_power"] == "kVA"
    assert len(adv_json["predictive"]["hourly_depot_demand_forecast"]["hourly_forecast"]) == 24

    # Verify REJECTED EV energy predictor stays on physics fallback
    ev_pred = client.post("/api/v1/ml/predict/energy", json={"distance_km": 20.0, "efficiency_kwh_per_km": 0.35})
    assert ev_pred.status_code == 200
    assert ev_pred.json()["is_fallback"] is True
    assert ev_pred.json()["validation_status"] == "REJECTED_MODEL_FALLBACK"

    # Phase 6: Scenario Planning + Decision Intelligence
    scn = client.post(
        "/api/v1/scenarios/execute",
        headers=hdr_a,
        json={
            "depot_id": depot_a_id,
            "scenario_name": "Peak Power Cap Stress Test",
            "scenario_type": "depot_power_cap_reduction",
            "depot_power_cap_reduction_pct": 30.0,
            "tariff_multiplier_pct": 20.0,
            "delivery_demand_surge_pct": 25.0,
        },
    )
    assert scn.status_code == 201, scn.text
    scn_json = scn.json()
    assert scn_json["data_origin"] == "SCENARIO_PLANNING"
    assert "before_vs_after" in scn_json
    assert len(scn_json["decision_intelligence"]) > 0
    assert client.get(f"/api/v1/optimization/runs/{scn_json['optimization_run_id']}", headers=hdr_b).status_code == 404

    # Phase 5: Financial Intelligence + CSV Export + Org Currency
    # Update Org A currency to EUR and verify financial endpoint picks it up dynamically
    org_upd = client.patch("/api/v1/admin/organization", headers=hdr_a, json={"currency": "EUR"})
    assert org_upd.status_code == 200
    assert org_upd.json()["currency"] == "EUR"

    fin = client.get("/api/v1/analytics/financial-intelligence", headers=hdr_a)
    assert fin.status_code == 200, fin.text
    fin_json = fin.json()
    assert fin_json["currency"] == "EUR"
    assert fin_json["roi_analysis"]["status"] == "CALCULATED"

    fin_csv = client.get("/api/v1/analytics/financial-intelligence/export", headers=hdr_a)
    assert fin_csv.status_code == 200
    assert "EUR" in fin_csv.text

    # Phase 7: RBAC, Managed User Creation, Audit Logs & Session Revocation
    roles = client.get("/api/v1/admin/roles", headers=hdr_a)
    assert roles.status_code == 200
    assert any(r["role"] == "fleet_manager" for r in roles.json()["items"])

    new_analyst = client.post(
        "/api/v1/admin/users",
        headers=hdr_a,
        json={
            "email": f"analyst-{suf_a}@example.com",
            "password": "AnalystPassword123!",
            "full_name": "Org A Analyst",
            "role": "analyst",
        },
    )
    assert new_analyst.status_code == 201
    analyst_id = new_analyst.json()["id"]
    # Org B cannot modify Org A's user!
    assert client.patch(f"/api/v1/admin/users/{analyst_id}", headers=hdr_b, json={"role": "org_admin"}).status_code == 404

    # Analyst cannot access admin users list (403 RBAC check)
    analyst_tok = client.post(
        "/api/v1/auth/login",
        json={"email": f"analyst-{suf_a}@example.com", "password": "AnalystPassword123!"},
    ).json()
    assert client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {analyst_tok['access_token']}"}).status_code == 403

    audits = client.get("/api/v1/admin/audit-logs", headers=hdr_a)
    assert audits.status_code == 200
    assert audits.json()["total"] >= 2

    # Phase 8: Reporting + History + Notifications
    rep = client.get("/api/v1/reports/generate?report_type=optimization_comparison&report_format=csv", headers=hdr_a)
    assert rep.status_code == 200
    assert "run_code" in rep.text

    hist = client.get("/api/v1/reports/history", headers=hdr_a)
    assert hist.status_code == 200
    assert len(hist.json()["items"]) >= 1
    assert client.get("/api/v1/reports/history", headers=hdr_b).json()["items"] == []
