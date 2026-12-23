"""Backend API & PostgreSQL aggregation tests for VoltOps Intelligence."""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
    assert resp.json()["database"] == "connected"


def test_overview_uses_canonical_database_records():
    resp = client.get("/api/v1/dashboard/overview")
    assert resp.status_code == 200
    data = resp.json()
    kpis = data["kpis"]
    assert kpis["total_charging_sessions"] == 72105
    assert kpis["total_chargers"] == 2115
    assert kpis["total_delivery_orders"] > 30000
    assert kpis["total_energy_kwh"] > 0
    assert kpis["reconstructed_energy_cost"] > 0
    assert kpis["vehicle_data_origin"] == "REAL_HISTORICAL_DATA"
    assert kpis["total_vehicles"] == 1288
    assert kpis["live_telemetry_status"] == "DATA_UNAVAILABLE"

    # IEEE network depot must NEVER report IEEE charging UserIDs as fleet vehicles
    ieee_ov = client.get("/api/v1/dashboard/overview", params={"depot_id": "DEPOT-IEEE-HIST"})
    assert ieee_ov.status_code == 200
    assert ieee_ov.json()["kpis"]["total_vehicles"] == 0
    assert ieee_ov.json()["kpis"]["vehicle_data_origin"] == "DATA_UNAVAILABLE"


def test_date_and_depot_filters_change_hourly_analytics():
    all_resp = client.get("/api/v1/analytics/energy/hourly")
    assert all_resp.status_code == 200
    all_data = all_resp.json()
    assert len(all_data["hourly_profile"]) == 24
    all_kwh = sum(h["total_energy_kwh"] for h in all_data["hourly_profile"])

    filtered_resp = client.get(
        "/api/v1/analytics/energy/hourly",
        params={"start_date": "2022-09-01", "end_date": "2022-09-15"},
    )
    assert filtered_resp.status_code == 200
    filtered_kwh = sum(h["total_energy_kwh"] for h in filtered_resp.json()["hourly_profile"])
    assert 0 < filtered_kwh < all_kwh

    empty_depot_resp = client.get(
        "/api/v1/analytics/energy/hourly",
        params={"depot_id": "DEPOT-JILIN-LADE"},
    )
    assert empty_depot_resp.status_code == 200
    empty_kwh = sum(h["total_energy_kwh"] for h in empty_depot_resp.json()["hourly_profile"])
    assert empty_kwh == 0


def test_vehicle_inventory_does_not_fabricate_from_user_counts():
    # IEEE historical charging depot has 0 fleet vehicles -> must stay DATA_UNAVAILABLE
    ieee_resp = client.get("/api/v1/analytics/energy/vehicle-inventory", params={"depot_id": "DEPOT-IEEE-HIST"})
    assert ieee_resp.status_code == 200
    ieee_body = ieee_resp.json()
    assert ieee_body["available"] is False
    assert ieee_body["data_origin"] == "DATA_UNAVAILABLE"
    assert ieee_body["items"] == []

    # US EV patterns depot has real ingested capacity + SoC profiles
    us_resp = client.get("/api/v1/analytics/energy/vehicle-inventory", params={"depot_id": "DEPOT-US-PATTERNS"})
    assert us_resp.status_code == 200
    us_body = us_resp.json()
    assert us_body["available"] is True
    assert us_body["data_origin"] == "REAL_HISTORICAL_DATA"
    assert len(us_body["items"]) > 0
    first = us_body["items"][0]
    assert round(first["battery_capacity_kwh"] * first["soc_percent"] / 100.0, 2) == first["usable_energy_kwh"]


def test_optimization_roi_honestly_reports_unavailable_before_solver_run():
    resp = client.get("/api/v1/dashboard/optimization-roi")
    assert resp.status_code == 200
    body = resp.json()
    assert body["optimization_available"] is False
    assert "Optimization results not yet available" in body["status_message"]
    assert body["historical_baseline"]["charging_sessions_count"] > 70000


def test_fleet_operations_and_depot_energy_dashboards():
    fleet_resp = client.get("/api/v1/dashboard/fleet-operations")
    assert fleet_resp.status_code == 200
    fleet_body = fleet_resp.json()
    assert len(fleet_body["vehicles"]) > 0
    assert fleet_body["delivery_summary"]["total_orders"] == 30460
    assert fleet_body["road_segments_count"] > 0

    depot_resp = client.get("/api/v1/dashboard/depot-energy")
    assert depot_resp.status_code == 200
    depot_body = depot_resp.json()
    assert depot_body["chargers_summary"]["total_chargers"] == 2115
    assert len(depot_body["duration_distribution"]) == 5
    assert len(depot_body["cost_by_tariff_period"]) > 0

    filtered_depot = client.get(
        "/api/v1/dashboard/depot-energy",
        params={"start_date": "2022-09-01", "end_date": "2022-09-15"},
    )
    assert filtered_depot.status_code == 200
    filtered_kwh = sum(b["total_energy_kwh"] for b in filtered_depot.json()["duration_distribution"])
    full_kwh = sum(b["total_energy_kwh"] for b in depot_body["duration_distribution"])
    assert 0 < filtered_kwh < full_kwh


def test_datasets_provenance_endpoint():
    resp = client.get("/api/v1/datasets")
    assert resp.status_code == 200
    slugs = {d["slug"] for d in resp.json()["datasets"]}
    assert {
        "ieee_ev_charging",
        "delivery_logistics",
        "osm_geography",
        "tnerc_tariffs",
        "ev_charging_patterns",
    }.issubset(slugs)
