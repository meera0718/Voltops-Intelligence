from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import (
    Charger,
    ChargingSession,
    DailyEnergyAggregate,
    Dataset,
    DeliveryOrder,
    DeliveryRoute,
    Depot,
    DepotElectricalConfig,
    EnergyCostRecord,
    EnergyTariff,
    HourlyEnergyAggregate,
    OptimizationMetric,
    OptimizationRun,
    Organization,
    TariffPeriod,
    Vehicle,
    VehicleBatteryReading,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _resolve_depot_uuid(db: Session, depot_id: str | None) -> uuid.UUID | None:
    if not depot_id or depot_id == "all":
        return None
    try:
        return uuid.UUID(depot_id)
    except ValueError:
        d = db.scalar(select(Depot).where(Depot.code == depot_id))
        return d.id if d else None


@router.get("/overview")
def get_overview_dashboard(
    organization_id: str | None = Query(default=None),
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dep_uuid = _resolve_depot_uuid(db, depot_id)
    org = db.scalar(select(Organization).limit(1))

    # Canonical charging KPIs from charging_sessions
    ses_filters = []
    if dep_uuid:
        ses_filters.append(ChargingSession.depot_id == dep_uuid)
    if start_date:
        ses_filters.append(func.date(ChargingSession.start_time) >= start_date)
    if end_date:
        ses_filters.append(func.date(ChargingSession.start_time) <= end_date)

    session_stats = db.execute(
        select(
            func.count(ChargingSession.id),
            func.coalesce(func.sum(ChargingSession.energy_demand_kwh), 0.0),
            func.coalesce(func.avg(ChargingSession.duration_minutes), 0.0),
            func.min(ChargingSession.start_time),
            func.max(ChargingSession.end_time),
        ).where(*ses_filters)
    ).one()

    charger_count = db.scalar(
        select(func.count(Charger.id)).where(
            *( [Charger.depot_id == dep_uuid] if dep_uuid else [] )
        )
    ) or 0

    # Reconstructed cost total from energy_cost_records
    cost_filters = []
    if dep_uuid:
        cost_filters.append(EnergyCostRecord.depot_id == dep_uuid)
    if start_date:
        cost_filters.append(func.date(EnergyCostRecord.billing_hour) >= start_date)
    if end_date:
        cost_filters.append(func.date(EnergyCostRecord.billing_hour) <= end_date)
    total_reconstructed_cost = float(
        db.scalar(select(func.coalesce(func.sum(EnergyCostRecord.total_cost_amount), 0)).where(*cost_filters)) or 0.0
    )

    # Delivery orders count from real LaDe dataset
    ord_filters = []
    if dep_uuid:
        ord_filters.append(DeliveryOrder.depot_id == dep_uuid)
    total_orders = db.scalar(select(func.count(DeliveryOrder.id)).where(*ord_filters)) or 0
    completed_orders = db.scalar(
        select(func.count(DeliveryOrder.id)).where(*ord_filters, DeliveryOrder.status == "completed")
    ) or 0
    pending_orders = db.scalar(
        select(func.count(DeliveryOrder.id)).where(*ord_filters, DeliveryOrder.status.in_(["pending", "assigned"]))
    ) or 0

    # Vehicle inventory count (never derived from charging UserIDs!)
    veh_filters = [Vehicle.depot_id == dep_uuid] if dep_uuid else []
    total_vehicles = db.scalar(select(func.count(Vehicle.id)).where(*veh_filters)) or 0

    # Depot power cap
    cap_kw = float(
        db.scalar(
            select(func.coalesce(func.sum(DepotElectricalConfig.power_limit_kw), 0.0)).where(
                *( [DepotElectricalConfig.depot_id == dep_uuid] if dep_uuid else [] )
            )
        )
        or 0.0
    )

    # Peak hourly demand from hourly_energy_aggregates
    hr_filters = []
    if dep_uuid:
        hr_filters.append(HourlyEnergyAggregate.depot_id == dep_uuid)
    if start_date:
        hr_filters.append(func.date(HourlyEnergyAggregate.hour_timestamp) >= start_date)
    if end_date:
        hr_filters.append(func.date(HourlyEnergyAggregate.hour_timestamp) <= end_date)
    peak_power_kw = float(
        db.scalar(select(func.coalesce(func.max(HourlyEnergyAggregate.peak_power_kw), 0.0)).where(*hr_filters))
        or 0.0
    )

    latest_opt = db.scalar(select(OptimizationRun).order_by(OptimizationRun.created_at.desc()).limit(1))
    datasets = list(db.scalars(select(Dataset).order_by(Dataset.slug)))

    return {
        "organization": {
            "id": str(org.id) if org else None,
            "name": org.name if org else "VoltOps Operations",
            "currency": org.currency if org else "INR",
            "is_demo_config": org.is_demo_config if org else True,
        },
        "data_origin": "REAL_HISTORICAL_DATA",
        "historical_period": {
            "min_start_time": session_stats[3].isoformat() if session_stats[3] else None,
            "max_end_time": session_stats[4].isoformat() if session_stats[4] else None,
        },
        "kpis": {
            "total_vehicles": total_vehicles,
            "vehicle_data_origin": "REAL_HISTORICAL_DATA" if total_vehicles > 0 else "DATA_UNAVAILABLE",
            "vehicle_notice": (
                "Includes historical US Charging Patterns user/EV battery profiles separated under DEPOT-US-PATTERNS."
                if total_vehicles > 0
                else "No real fleet vehicle registry ingested for the selected depot/region (IEEE UserIDs are charging users, not fleet vehicles)."
            ),
            "total_chargers": charger_count,
            "total_charging_sessions": int(session_stats[0] or 0),
            "active_charging_sessions": 0,  # Historical dataset has no live OCPP stream
            "live_telemetry_status": "DATA_UNAVAILABLE",
            "total_energy_kwh": round(float(session_stats[1] or 0.0), 2),
            "avg_session_duration_min": round(float(session_stats[2] or 0.0), 2),
            "peak_hourly_load_kw": round(peak_power_kw, 2),
            "configured_power_cap_kw": round(cap_kw, 2),
            "reconstructed_energy_cost": round(total_reconstructed_cost, 2),
            "currency": "INR",
            "cost_data_origin": "RECONSTRUCTED_DATA",
            "total_delivery_orders": total_orders,
            "completed_deliveries": completed_orders,
            "pending_deliveries": pending_orders,
            "latest_optimization_run": (
                {
                    "id": str(latest_opt.id),
                    "run_code": latest_opt.run_code,
                    "name": latest_opt.name,
                    "validation_status": latest_opt.validation_status,
                }
                if latest_opt
                else None
            ),
        },
        "provenance_datasets": [
            {
                "slug": d.slug,
                "name": d.name,
                "publisher": d.publisher,
                "license": d.license,
                "publication_period": d.publication_period,
                "source_url": d.source_url,
            }
            for d in datasets
        ],
    }


@router.get("/fleet-operations")
def get_fleet_operations_dashboard(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dep_uuid = _resolve_depot_uuid(db, depot_id)
    depots = list(db.scalars(select(Depot).order_by(Depot.code)))

    veh_q = select(Vehicle)
    if dep_uuid:
        veh_q = veh_q.where(Vehicle.depot_id == dep_uuid)
    vehicles = list(db.scalars(veh_q.limit(limit)))

    ord_filters = []
    if dep_uuid:
        ord_filters.append(DeliveryOrder.depot_id == dep_uuid)
    if start_date:
        ord_filters.append(func.date(DeliveryOrder.delivery_time) >= start_date)
    if end_date:
        ord_filters.append(func.date(DeliveryOrder.delivery_time) <= end_date)

    order_summary = db.execute(
        select(
            func.count(DeliveryOrder.id),
            func.coalesce(func.avg(DeliveryOrder.distance_km), 0.0),
            func.coalesce(func.avg(DeliveryOrder.duration_minutes), 0.0),
            func.min(DeliveryOrder.pickup_time),
            func.max(DeliveryOrder.delivery_time),
        ).where(*ord_filters)
    ).one()

    recent_orders = list(
        db.scalars(
            select(DeliveryOrder)
            .where(*ord_filters)
            .order_by(DeliveryOrder.delivery_time.desc().nullslast())
            .limit(limit)
        )
    )

    routes = list(db.scalars(select(DeliveryRoute).limit(100)))

    return {
        "data_origin": "REAL_HISTORICAL_DATA",
        "live_gps_status": "DATA_UNAVAILABLE",
        "live_gps_notice": (
            "Real-time vehicle telematics and vehicle-to-order assignments are not connected. "
            "Showing historical LaDe delivery coordinates and OSM road geometry."
        ),
        "depots": [
            {
                "id": str(d.id),
                "code": d.code,
                "name": d.name,
                "city": d.city,
                "latitude": d.latitude,
                "longitude": d.longitude,
                "data_origin": d.data_origin,
            }
            for d in depots
        ],
        "vehicles": [
            {
                "id": str(v.id),
                "depot_id": str(v.depot_id) if v.depot_id else None,
                "code": v.code,
                "name": v.name,
                "category": v.category,
                "battery_capacity_kwh": v.battery_capacity_kwh,
                "status": v.current_status,
                "source_identifier_type": v.source_identifier_type,
                "data_origin": v.data_origin,
                "latest_soc_percent": (
                    bat.soc_percent
                    if (
                        bat := db.scalar(
                            select(VehicleBatteryReading)
                            .where(VehicleBatteryReading.vehicle_id == v.id)
                            .order_by(VehicleBatteryReading.recorded_at.desc())
                            .limit(1)
                        )
                    )
                    else None
                ),
                "usable_energy_kwh": bat.usable_energy_kwh if bat else None,
            }
            for v in vehicles
        ],
        "delivery_summary": {
            "total_orders": int(order_summary[0] or 0),
            "avg_distance_km": round(float(order_summary[1] or 0.0), 3),
            "avg_duration_minutes": round(float(order_summary[2] or 0.0), 2),
            "min_pickup_time": order_summary[3].isoformat() if order_summary[3] else None,
            "max_delivery_time": order_summary[4].isoformat() if order_summary[4] else None,
            "payload_field_available": False,
        },
        "orders": [
            {
                "id": str(o.id),
                "external_order_id": o.external_order_id,
                "city": o.city,
                "region_code": o.region_code,
                "pickup_lat": o.pickup_lat,
                "pickup_lng": o.pickup_lng,
                "delivery_lat": o.delivery_lat,
                "delivery_lng": o.delivery_lng,
                "pickup_time": o.pickup_time.isoformat() if o.pickup_time else None,
                "delivery_time": o.delivery_time.isoformat() if o.delivery_time else None,
                "duration_minutes": o.duration_minutes,
                "distance_km": o.distance_km,
                "payload_kg": o.payload_kg,
                "status": o.status,
                "data_origin": o.data_origin,
            }
            for o in recent_orders
        ],
        "road_segments_count": len(routes),
    }


@router.get("/depot-energy")
def get_depot_energy_dashboard(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    charging_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dep_uuid = _resolve_depot_uuid(db, depot_id)
    depots = list(db.scalars(select(Depot).order_by(Depot.code)))

    ses_filters = []
    if dep_uuid:
        ses_filters.append(ChargingSession.depot_id == dep_uuid)
    if start_date:
        ses_filters.append(func.date(ChargingSession.start_time) >= start_date)
    if end_date:
        ses_filters.append(func.date(ChargingSession.start_time) <= end_date)
    if charging_type and charging_type != "all":
        ses_filters.append(ChargingSession.charging_type == charging_type)

    # 1. Charger utilization & energy by charging_type (from real charging_sessions)
    by_type_rows = db.execute(
        select(
            ChargingSession.charging_type,
            func.count(ChargingSession.id),
            func.coalesce(func.sum(ChargingSession.energy_demand_kwh), 0.0),
            func.coalesce(func.avg(ChargingSession.duration_minutes), 0.0),
            func.coalesce(func.avg(ChargingSession.avg_power_kw), 0.0),
        )
        .where(*ses_filters)
        .group_by(ChargingSession.charging_type)
    ).all()

    # 2. Utilization by charger location_category
    by_location_rows = db.execute(
        select(
            Charger.location_category,
            func.count(func.distinct(Charger.id)),
            func.count(ChargingSession.id),
            func.coalesce(func.sum(ChargingSession.energy_demand_kwh), 0.0),
        )
        .join(ChargingSession, ChargingSession.charger_id == Charger.id)
        .where(*ses_filters)
        .group_by(Charger.location_category)
        .order_by(func.sum(ChargingSession.energy_demand_kwh).desc())
        .limit(14)
    ).all()

    # 3. Duration distribution buckets (minutes)
    bucket_expr = case(
        (ChargingSession.duration_minutes < 30, "< 30 min"),
        (ChargingSession.duration_minutes < 60, "30-60 min"),
        (ChargingSession.duration_minutes < 180, "1-3 hrs"),
        (ChargingSession.duration_minutes < 360, "3-6 hrs"),
        else_="6+ hrs",
    )
    dur_buckets = db.execute(
        select(
            bucket_expr.label("bucket"),
            func.count(ChargingSession.id),
            func.coalesce(func.sum(ChargingSession.energy_demand_kwh), 0.0),
        )
        .where(*ses_filters)
        .group_by(bucket_expr)
        .order_by(func.min(ChargingSession.duration_minutes))
    ).all()

    # 4. Reconstructed cost by TNERC tariff period
    cost_by_period = db.execute(
        select(
            TariffPeriod.name,
            TariffPeriod.category,
            TariffPeriod.energy_rate_per_kwh,
            func.coalesce(func.sum(EnergyCostRecord.energy_kwh), 0.0),
            func.coalesce(func.sum(EnergyCostRecord.total_cost_amount), 0.0),
        )
        .join(EnergyCostRecord, EnergyCostRecord.tariff_period_id == TariffPeriod.id)
        .where(
            *( [EnergyCostRecord.depot_id == dep_uuid] if dep_uuid else [] ),
            *( [func.date(EnergyCostRecord.billing_hour) >= start_date] if start_date else [] ),
            *( [func.date(EnergyCostRecord.billing_hour) <= end_date] if end_date else [] ),
        )
        .group_by(TariffPeriod.name, TariffPeriod.category, TariffPeriod.energy_rate_per_kwh)
        .order_by(func.sum(EnergyCostRecord.energy_kwh).desc())
    ).all()

    # 5. Configured depot electrical cap (kW & kVA)
    cap_row = db.execute(
        select(
            func.coalesce(func.sum(DepotElectricalConfig.power_limit_kw), 2500.0),
            func.coalesce(func.sum(DepotElectricalConfig.transformer_capacity_kva), 3000.0),
        ).where(*( [DepotElectricalConfig.depot_id == dep_uuid] if dep_uuid else [] ))
    ).one()

    total_chargers = db.scalar(
        select(func.count(Charger.id)).where(*( [Charger.depot_id == dep_uuid] if dep_uuid else [] ))
    ) or 0

    return {
        "data_origin": "REAL_HISTORICAL_DATA",
        "cost_and_interval_origin": "RECONSTRUCTED_DATA",
        "electrical_config": {
            "configured_power_cap_kw": round(float(cap_row[0]), 2),
            "transformer_capacity_kva": round(float(cap_row[1]), 2),
            "is_demo_config": True,
        },
        "chargers_summary": {
            "total_chargers": total_chargers,
            "ac_chargers": db.scalar(
                select(func.count(Charger.id)).where(
                    *( [Charger.depot_id == dep_uuid] if dep_uuid else [] ),
                    Charger.ac_dc_mode == "AC",
                )
            ) or 0,
            "dc_chargers": db.scalar(
                select(func.count(Charger.id)).where(
                    *( [Charger.depot_id == dep_uuid] if dep_uuid else [] ),
                    Charger.ac_dc_mode == "DC",
                )
            ) or 0,
        },
        "energy_by_charging_type": [
            {
                "charging_type": row[0] or "Unknown",
                "session_count": int(row[1]),
                "total_energy_kwh": round(float(row[2]), 2),
                "avg_duration_minutes": round(float(row[3]), 2),
                "avg_power_kw": round(float(row[4]), 2),
                "data_origin": "REAL_HISTORICAL_DATA",
            }
            for row in by_type_rows
        ],
        "charger_utilization_by_location": [
            {
                "location_category": row[0] or "unknown",
                "charger_count": int(row[1]),
                "session_count": int(row[2]),
                "total_energy_kwh": round(float(row[3]), 2),
                "data_origin": "REAL_HISTORICAL_DATA",
            }
            for row in by_location_rows
        ],
        "duration_distribution": [
            {
                "bucket": row[0],
                "session_count": int(row[1]),
                "total_energy_kwh": round(float(row[2] or 0.0), 2),
            }
            for row in dur_buckets
        ],
        "cost_by_tariff_period": [
            {
                "period_name": row[0],
                "category": row[1],
                "rate_per_kwh": float(row[2]),
                "energy_kwh": round(float(row[3]), 2),
                "total_cost_inr": round(float(row[4]), 2),
                "data_origin": "RECONSTRUCTED_DATA",
            }
            for row in cost_by_period
        ],
        "depots": [
            {"id": str(d.id), "code": d.code, "name": d.name, "data_origin": d.data_origin}
            for d in depots
        ],
    }


@router.get("/optimization-roi")
def get_optimization_roi_dashboard(
    depot_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dep_uuid = _resolve_depot_uuid(db, depot_id)
    runs = list(
        db.scalars(
            select(OptimizationRun)
            .where(*( [OptimizationRun.depot_id == dep_uuid] if dep_uuid else [] ))
            .order_by(OptimizationRun.created_at.desc())
        )
    )

    # Historical baseline metrics directly from canonical tables
    ses_filters = [ChargingSession.depot_id == dep_uuid] if dep_uuid else []
    hist_sessions = db.execute(
        select(
            func.count(ChargingSession.id),
            func.coalesce(func.sum(ChargingSession.energy_demand_kwh), 0.0),
        ).where(*ses_filters)
    ).one()

    hist_cost = float(
        db.scalar(
            select(func.coalesce(func.sum(EnergyCostRecord.total_cost_amount), 0)).where(
                *( [EnergyCostRecord.depot_id == dep_uuid] if dep_uuid else [] )
            )
        )
        or 0.0
    )
    hist_peak_kw = float(
        db.scalar(
            select(func.coalesce(func.max(HourlyEnergyAggregate.peak_power_kw), 0.0)).where(
                *( [HourlyEnergyAggregate.depot_id == dep_uuid] if dep_uuid else [] )
            )
        )
        or 0.0
    )
    total_orders = db.scalar(select(func.count(DeliveryOrder.id))) or 0

    if not runs:
        return {
            "optimization_available": False,
            "status_message": "Optimization results not yet available. Historical baseline analytics are shown without invented savings.",
            "data_origin": "REAL_HISTORICAL_DATA",
            "historical_baseline": {
                "charging_sessions_count": int(hist_sessions[0] or 0),
                "total_energy_kwh": round(float(hist_sessions[1] or 0.0), 2),
                "reconstructed_energy_cost_inr": round(hist_cost, 2),
                "peak_hourly_demand_kw": round(hist_peak_kw, 2),
                "historical_delivery_orders": total_orders,
                "cost_origin": "RECONSTRUCTED_DATA",
            },
            "runs": [],
        }

    latest = runs[0]
    metrics = list(db.scalars(select(OptimizationMetric).where(OptimizationMetric.optimization_run_id == latest.id)))
    feasible_runs = [r for r in runs if r.feasible]
    return {
        "optimization_available": len(feasible_runs) > 0,
        "status_message": (
            f"Latest solver run {latest.run_code} finished with status {latest.solver_status}."
            if latest.feasible
            else f"Latest solver run {latest.run_code} was {latest.solver_status} (no validated savings claimed)."
        ),
        "data_origin": latest.data_origin,
        "historical_baseline": {
            "charging_sessions_count": int(hist_sessions[0] or 0),
            "total_energy_kwh": round(float(hist_sessions[1] or 0.0), 2),
            "reconstructed_energy_cost_inr": round(hist_cost, 2),
            "peak_hourly_demand_kw": round(hist_peak_kw, 2),
            "historical_delivery_orders": total_orders,
        },
        "runs": [
            {
                "id": str(r.id),
                "run_code": r.run_code,
                "name": r.name,
                "solver_status": r.solver_status,
                "validation_status": r.validation_status,
                "feasible": r.feasible,
                "depot_power_cap_kw": r.depot_power_cap_kw,
                "baseline_cost": float(r.baseline_cost) if r.baseline_cost is not None else None,
                "optimized_cost": float(r.optimized_cost) if r.optimized_cost is not None else None,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ],
        "latest_metrics": [
            {
                "scenario_type": m.scenario_type,
                "operating_cost": float(m.operating_cost),
                "energy_cost": float(m.energy_cost),
                "peak_demand_kw": m.peak_demand_kw,
                "total_energy_kwh": m.total_energy_kwh,
                "cost_per_delivery": float(m.cost_per_delivery),
                "fleet_utilization_pct": m.fleet_utilization_pct,
                "delivery_completion_pct": m.delivery_completion_pct,
                "charger_utilization_pct": m.charger_utilization_pct,
                "workload_order_count": m.workload_order_count,
            }
            for m in metrics
        ],
    }
