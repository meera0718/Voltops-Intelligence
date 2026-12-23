"""Phase 2 end-to-end backend tests: Auth/RBAC, Org Isolation, Geography, Tariff Approval, OR-Tools, WS."""
from __future__ import annotations

import sys
import uuid
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Charger, Depot, DepotElectricalConfig, Organization  # noqa: E402

client = TestClient(app)


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_full_phase2_auth_rbac_region_tariff_optimization_ws_flow():
    suffix = uuid.uuid4().hex[:8]
    org_code = f"TEST-ORG-{suffix.upper()}"
    admin_email = f"admin-{suffix}@example.com"
    viewer_email = f"viewer-{suffix}@example.com"

    # 1. Unauthenticated access to protected endpoints fails cleanly
    assert client.get("/api/v1/vehicles").status_code == 401
    assert client.post("/api/v1/optimization/run", json={"depot_id": "none"}).status_code == 401

    # 2. Register Admin and Viewer inside isolated test organization
    reg_admin = client.post(
        "/api/v1/auth/register",
        json={
            "email": admin_email,
            "password": "StrongPassword123!",
            "full_name": "Test Admin",
            "role": "admin",
            "organization_code": org_code,
        },
    )
    assert reg_admin.status_code == 201
    admin_tokens = reg_admin.json()
    admin_hdr = _auth_header(admin_tokens["access_token"])
    org_id = admin_tokens["user"]["organization_id"]

    reg_viewer = client.post(
        "/api/v1/auth/register",
        json={
            "email": viewer_email,
            "password": "StrongPassword123!",
            "full_name": "Test Viewer",
            "role": "viewer",
            "organization_code": org_code,
        },
    )
    assert reg_viewer.status_code == 201
    viewer_hdr = _auth_header(reg_viewer.json()["access_token"])

    # Login + /auth/me + /auth/refresh
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": admin_email, "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    me_res = client.get("/api/v1/auth/me", headers=admin_hdr)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == admin_email

    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_res.json()["refresh_token"]},
    )
    assert refresh_res.status_code == 200

    # Create isolated Chennai-region depot & charger in TEST-ORG
    with SessionLocal() as db:
        depot = Depot(
            organization_id=uuid.UUID(org_id),
            code=f"DEPOT-TEST-{suffix.upper()}",
            name="Test Chennai Depot",
            address="Guindy, Chennai",
            city="Chennai",
            region="Tamil Nadu",
            country="IN",
            region_code="IN-TN-CHN",
            latitude=13.0067,
            longitude=80.2206,
            data_origin="PRODUCTION_API",
        )
        db.add(depot)
        db.flush()
        db.add(
            DepotElectricalConfig(
                depot_id=depot.id,
                power_limit_kw=300.0,
                transformer_capacity_kva=360.0,
                effective_from="2025-01-01",
                is_demo_config=False,
            )
        )
        db.add(
            Charger(
                organization_id=uuid.UUID(org_id),
                depot_id=depot.id,
                external_charger_id=f"CHG-{suffix}-1",
                ac_dc_mode="DC",
                max_power_kw=60.0,
                connector_type="CCS2",
                status="available",
                data_origin="PRODUCTION_API",
            )
        )
        db.commit()
        depot_id = str(depot.id)

    try:
        # 3. RBAC check: viewer cannot create vehicles or tariffs
        v_payload = {
            "depot_id": depot_id,
            "code": f"EV-TEST-{suffix}",
            "name": "Test Commercial Van",
            "category": "van",
            "battery_capacity_kwh": 60.0,
            "initial_soc_pct": 45.0,
            "efficiency_kwh_per_km": 0.35,
            "payload_capacity_kg": 1200.0,
            "max_charging_power_kw": 50.0,
        }
        assert client.post("/api/v1/vehicles", json=v_payload, headers=viewer_hdr).status_code == 403

        v_res = client.post("/api/v1/vehicles", json=v_payload, headers=admin_hdr)
        assert v_res.status_code == 201
        vehicle_id = v_res.json()["id"]

        # 4. Geographic consistency check: CN-JL order blocked on IN-TN-CHN depot!
        bad_order = client.post(
            "/api/v1/orders",
            json={
                "depot_id": depot_id,
                "external_order_id": f"ORD-JILIN-{suffix}",
                "city": "Jilin",
                "region_code": "CN-JL",
                "country": "CN",
                "pickup_lat": 43.84,
                "pickup_lng": 126.56,
                "delivery_lat": 43.85,
                "delivery_lng": 126.57,
                "distance_km": 15.0,
                "payload_kg": 200.0,
            },
            headers=admin_hdr,
        )
        assert bad_order.status_code == 400
        assert "GEOGRAPHIC_REGION_MISMATCH" in bad_order.json()["detail"]

        # Compatible IN-TN-CHN order succeeds
        good_order = client.post(
            "/api/v1/orders",
            json={
                "depot_id": depot_id,
                "external_order_id": f"ORD-CHN-{suffix}",
                "city": "Chennai",
                "region_code": "IN-TN-CHN",
                "country": "IN",
                "pickup_lat": 13.01,
                "pickup_lng": 80.22,
                "delivery_lat": 13.06,
                "delivery_lng": 80.26,
                "distance_km": 22.0,
                "payload_kg": 250.0,
            },
            headers=admin_hdr,
        )
        assert good_order.status_code == 201

        # 5. Tariff approval workflow & verified-tariff production guard
        tariff_res = client.post(
            "/api/v1/energy/tariffs",
            json={
                "depot_id": depot_id,
                "code": f"TNERC-TEST-{suffix.upper()}",
                "name": "Test TNERC ToD",
                "consumer_category": "LT-VII Public EV",
                "regulator": "TNERC",
                "source_url": "https://www.tnerc.tn.gov.in/",
                "currency": "INR",
                "unit": "kWh",
                "effective_from": "2025-01-01",
                "periods": [
                    {"name": "Solar", "category": "solar", "start_hour": 0, "end_hour": 12, "energy_rate_per_kwh": 6.5},
                    {"name": "Peak", "category": "peak", "start_hour": 12, "end_hour": 24, "energy_rate_per_kwh": 9.75},
                ],
            },
            headers=admin_hdr,
        )
        assert tariff_res.status_code == 201
        tariff_id = tariff_res.json()["id"]
        assert tariff_res.json()["approval_status"] == "IMPORTED_UNVERIFIED"

        # Optimization must refuse unverified tariff when require_verified_tariff=True
        blocked_opt = client.post(
            "/api/v1/optimization/run",
            json={"depot_id": depot_id, "planning_horizon_hours": 6, "require_verified_tariff": True},
            headers=admin_hdr,
        )
        assert blocked_opt.status_code == 400
        assert "TARIFF_NOT_VERIFIED" in blocked_opt.json()["detail"]

        # Approve tariff as admin -> VERIFIED
        app_res = client.post(
            f"/api/v1/energy/tariffs/{tariff_id}/approve",
            json={"decision": "VERIFIED", "notes": "Checked official order"},
            headers=admin_hdr,
        )
        assert app_res.status_code == 200
        assert app_res.json()["approval_status"] == "VERIFIED"

        # 6. Execute OR-Tools CP-SAT Optimization
        opt_res = client.post(
            "/api/v1/optimization/run",
            json={
                "depot_id": depot_id,
                "name": "Test OR-Tools Run",
                "objective": "minimize_cost",
                "planning_horizon_hours": 6,
                "depot_power_cap_kw": 200.0,
                "require_verified_tariff": True,
            },
            headers=admin_hdr,
        )
        assert opt_res.status_code == 201
        opt_body = opt_res.json()
        assert opt_body["solver_status"] in ("OPTIMAL", "FEASIBLE")
        assert opt_body["feasible"] is True
        assert len(opt_body["assignments"]) == 1
        assert opt_body["assignments"][0]["vehicle_id"] == vehicle_id
        assert len(opt_body["metrics"]) == 2
        assert len(opt_body["explanations"]) >= 2

        val_res = client.post(f"/api/v1/optimization/runs/{opt_body['id']}/validate", headers=admin_hdr)
        assert val_res.status_code == 200
        assert val_res.json()["feasible"] is True

        # Energy provenance double-counting check
        eng_res = client.get("/api/v1/energy/consumption", headers=admin_hdr)
        assert eng_res.status_code == 200
        assert eng_res.json()["double_counting_prevented"] is True

        # 7. WebSocket authentication & tenant isolation
        with client.websocket_connect(
            f"/api/v1/ws/organizations/{org_id}?token={admin_tokens['access_token']}"
        ) as ws:
            msg = ws.receive_json()
            assert msg["event_type"] == "connection_status"
            assert msg["payload"]["connected"] is True
            assert msg["payload"]["live_device_telemetry"] == "DATA_UNAVAILABLE"

        # Logout
        assert (
            client.post(
                "/api/v1/auth/logout",
                json={"refresh_token": refresh_res.json()["refresh_token"]},
                headers=admin_hdr,
            ).status_code
            == 200
        )
    finally:
        # Clean up isolated test organization (cascades test users, depot, vehicles, orders, tariffs, runs)
        with SessionLocal() as db:
            org = db.get(Organization, uuid.UUID(org_id))
            if org is not None:
                db.delete(org)
                db.commit()
