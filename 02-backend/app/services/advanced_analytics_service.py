"""Phase 4 service for Fleet, Depot Energy, Charging & Predictive Analytics."""
from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.repositories.analytics_repository import AnalyticsRepository
from app.services import ml_service


def get_advanced_analytics(
    db: Session,
    organization_id: uuid.UUID,
    *,
    depot_id: str | None = None,
    category: str | None = None,
    status: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    repo = AnalyticsRepository(db)
    org = repo.get_organization(organization_id)
    currency = org.currency if org else "INR"
    depot = repo.resolve_depot(organization_id, depot_id)
    depot_uuid = depot.id if depot else None

    status_rows = repo.fleet_status_breakdown(
        organization_id, depot_uuid=depot_uuid, category=category, status=status
    )
    by_status = {str(s): int(c) for s, c in status_rows}
    total_vehicles = sum(by_status.values())
    available = by_status.get("available", 0)
    in_transit = by_status.get("in_transit", 0)
    charging = by_status.get("charging", 0)
    maintenance = by_status.get("maintenance", 0)
    assigned = repo.assigned_vehicle_count(organization_id)
    active_vehicles = available + in_transit + charging + assigned
    fleet_util_pct = round(((in_transit + charging) / total_vehicles) * 100.0, 2) if total_vehicles > 0 else 0.0
    downtime_pct = round((maintenance / total_vehicles) * 100.0, 2) if total_vehicles > 0 else 0.0
    avg_soc, soc_readings = repo.average_battery_soc(organization_id, depot_uuid=depot_uuid)

    cat_rows = repo.fleet_category_efficiency(
        organization_id, depot_uuid=depot_uuid, category=category, status=status
    )
    category_efficiency = [
        {
            "category": r[0],
            "vehicle_count": int(r[1]),
            "avg_efficiency_kwh_per_km": round(float(r[2]), 4) if r[2] is not None else None,
            "avg_battery_capacity_kwh": round(float(r[3]), 2) if r[3] is not None else None,
        }
        for r in cat_rows
    ]

    total_orders, completed_orders, total_distance_km = repo.delivery_stats(
        organization_id, depot_uuid=depot_uuid, start_date=start_date, end_date=end_date
    )
    completion_rate_pct = round((completed_orders / total_orders) * 100.0, 2) if total_orders > 0 else 0.0

    depot_energy = repo.depot_energy_breakdown(
        organization_id, depot_uuid=depot_uuid, start_date=start_date, end_date=end_date
    )
    total_grid_kwh = round(sum(d["charging_energy_kwh"] for d in depot_energy), 2)
    peak_kw = round(max((d["peak_demand_kw"] for d in depot_energy), default=0.0), 2)
    avg_kw = round(sum(d["average_demand_kw"] for d in depot_energy) / max(1, len(depot_energy)), 2) if depot_energy else 0.0
    total_cap_kw = round(sum(d["configured_power_cap_kw"] for d in depot_energy), 2)
    total_cost = round(sum(d["reconstructed_energy_cost"] for d in depot_energy), 2)
    total_bess_kwh = round(sum(d["bess_capacity_kwh"] for d in depot_energy), 2)

    session_statuses = repo.charging_status_counts(
        organization_id, depot_uuid=depot_uuid, start_date=start_date, end_date=end_date
    )
    total_sessions = sum(session_statuses.values())
    charger_statuses = repo.charger_availability_counts(organization_id, depot_uuid=depot_uuid)
    total_chargers = sum(charger_statuses.values())
    active_or_hist_chargers = (
        charger_statuses.get("available", 0)
        + charger_statuses.get("charging", 0)
        + charger_statuses.get("historical", 0)
    )

    hourly_profile = repo.hourly_profile(
        organization_id, depot_uuid=depot_uuid, start_date=start_date, end_date=end_date
    )
    daily_series = repo.daily_series(
        organization_id, depot_uuid=depot_uuid, start_date=start_date, end_date=end_date
    )

    demand_forecast = ml_service.run_demand_forecasts(db, historical_hourly_baseline=hourly_profile)
    models, recent_preds = repo.recent_ml_models_and_predictions(organization_id)

    avg_dur = (
        round(
            sum(d["avg_duration_minutes"] * d["session_count"] for d in depot_energy) / max(1, total_sessions),
            2,
        )
        if total_sessions > 0
        else 0.0
    )

    return {
        "organization_currency": currency,
        "filters": {
            "depot_id": str(depot.id) if depot else "all",
            "category": category or "all",
            "status": status or "all",
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
        },
        "fleet": {
            "total_vehicles": total_vehicles,
            "available_vehicles": available,
            "assigned_vehicles": assigned,
            "in_transit_vehicles": in_transit,
            "charging_vehicles": charging,
            "maintenance_vehicles": maintenance,
            "active_vehicles": active_vehicles,
            "fleet_utilization_pct": fleet_util_pct,
            "vehicle_downtime_pct": downtime_pct,
            "average_battery_soc_pct": avg_soc,
            "soc_sample_count": soc_readings,
            "total_orders": total_orders,
            "completed_deliveries": completed_orders,
            "delivery_completion_rate_pct": completion_rate_pct,
            "distance_travelled_km": round(total_distance_km, 2),
            "category_efficiency": category_efficiency,
            "data_origin": "REAL_HISTORICAL_DATA" if total_vehicles > 0 else "DATA_UNAVAILABLE",
        },
        "depot_energy": {
            "total_grid_energy_kwh": total_grid_kwh,
            "peak_demand_kw": peak_kw,
            "average_demand_kw": avg_kw,
            "configured_power_cap_kw": total_cap_kw,
            "available_headroom_kw": round(max(0.0, total_cap_kw - peak_kw), 2),
            "power_utilization_pct": round(min(100.0, (avg_kw / total_cap_kw) * 100.0), 2) if total_cap_kw > 0 else 0.0,
            "reconstructed_energy_cost": total_cost,
            "currency": currency,
            "renewable_solar_status": "DATA_UNAVAILABLE",
            "configured_bess_capacity_kwh": total_bess_kwh,
            "depots": depot_energy,
            "unit_power": "kW",
            "unit_apparent_power": "kVA",
            "unit_energy": "kWh",
            "data_origin": "RECONSTRUCTED_DATA",
        },
        "charging": {
            "total_sessions": total_sessions,
            "completed_sessions": session_statuses.get("completed", 0),
            "waiting_sessions": session_statuses.get("waiting", 0),
            "interrupted_sessions": session_statuses.get("interrupted", 0),
            "failed_sessions": session_statuses.get("failed", 0),
            "avg_charging_duration_minutes": avg_dur,
            "total_energy_delivered_kwh": total_grid_kwh,
            "assumed_charging_efficiency": 0.94,
            "total_chargers": total_chargers,
            "available_chargers": active_or_hist_chargers,
            "charger_utilization_pct": round(min(100.0, (total_sessions / max(1, total_chargers * 36.0)) * 100.0), 2)
            if total_chargers > 0
            else 0.0,
            "hourly_demand": hourly_profile,
            "daily_trends": daily_series,
            "data_origin": "SESSION_REPORTED",
        },
        "predictive": {
            "hourly_depot_demand_forecast": demand_forecast,
            "models": [
                {
                    "id": str(m.id),
                    "model_name": m.model_name,
                    "version": m.version,
                    "algorithm": m.algorithm,
                    "approval_status": m.approval_status,
                    "metrics": m.metrics_json,
                    "training_dataset": m.training_dataset,
                    "trained_at": m.trained_at.isoformat(),
                }
                for m in models
            ],
            "recent_predictions": [
                {
                    "id": str(p.id),
                    "prediction_type": p.prediction_type,
                    "model_name": p.model_name,
                    "is_fallback": p.is_fallback,
                    "fallback_reason": p.fallback_reason,
                    "predicted_value": p.predicted_value,
                    "unit": p.unit,
                    "confidence_interval": p.confidence_interval_json,
                    "created_at": p.created_at.isoformat(),
                }
                for p in recent_preds
            ],
        },
    }
