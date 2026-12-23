from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import (
    Charger,
    ChargingSession,
    DailyEnergyAggregate,
    DeliveryOrder,
    Depot,
    DepotElectricalConfig,
    EnergyTariff,
    HourlyEnergyAggregate,
    TariffPeriod,
    Vehicle,
    VehicleBatteryReading,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _resolve_depot_uuid(db: Session, depot_id: str | None) -> uuid.UUID | None:
    if not depot_id or depot_id == "all":
        return None
    try:
        return uuid.UUID(depot_id)
    except ValueError:
        d = db.scalar(select(Depot).where(Depot.code == depot_id))
        return d.id if d else None


@router.get("/energy/hourly")
def get_hourly_energy_analytics(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Graph A (Depot power demand over 24h in kW vs cap) and Graph B (Hourly charging energy in kWh)."""
    dep_uuid = _resolve_depot_uuid(db, depot_id)
    filters = []
    if dep_uuid:
        filters.append(HourlyEnergyAggregate.depot_id == dep_uuid)
    if start_date:
        filters.append(func.date(HourlyEnergyAggregate.hour_timestamp) >= start_date)
    if end_date:
        filters.append(func.date(HourlyEnergyAggregate.hour_timestamp) <= end_date)

    # Aggregate across the selected date window by hour_of_day (0..23)
    rows = db.execute(
        select(
            HourlyEnergyAggregate.hour_of_day,
            func.coalesce(func.avg(HourlyEnergyAggregate.peak_power_kw), 0.0),
            func.coalesce(func.max(HourlyEnergyAggregate.peak_power_kw), 0.0),
            func.coalesce(func.sum(HourlyEnergyAggregate.total_energy_kwh), 0.0),
            func.coalesce(func.sum(HourlyEnergyAggregate.session_count), 0),
            func.coalesce(func.sum(HourlyEnergyAggregate.total_cost_amount), 0.0),
        )
        .where(*filters)
        .group_by(HourlyEnergyAggregate.hour_of_day)
        .order_by(HourlyEnergyAggregate.hour_of_day)
    ).all()

    by_hour = {int(r[0]): r for r in rows}
    cap_kw = float(
        db.scalar(
            select(func.coalesce(func.sum(DepotElectricalConfig.power_limit_kw), 2500.0)).where(
                *( [DepotElectricalConfig.depot_id == dep_uuid] if dep_uuid else [] )
            )
        )
        or 2500.0
    )

    profile = []
    for h in range(24):
        r = by_hour.get(h)
        profile.append(
            {
                "hour_of_day": h,
                "hour_label": f"{h:02d}:00",
                "avg_demand_kw": round(float(r[1]), 2) if r else 0.0,
                "peak_demand_kw": round(float(r[2]), 2) if r else 0.0,
                "power_cap_kw": round(cap_kw, 2),
                "total_energy_kwh": round(float(r[3]), 2) if r else 0.0,
                "session_intervals": int(r[4]) if r else 0,
                "reconstructed_cost_inr": round(float(r[5]), 2) if r else 0.0,
            }
        )

    return {
        "data_origin": "RECONSTRUCTED_DATA",
        "unit_power": "kW",
        "unit_energy": "kWh",
        "currency": "INR",
        "configured_power_cap_kw": round(cap_kw, 2),
        "hourly_profile": profile,
    }


@router.get("/energy/daily")
def get_daily_energy_analytics(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=90, ge=1, le=400),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dep_uuid = _resolve_depot_uuid(db, depot_id)
    filters = []
    if dep_uuid:
        filters.append(DailyEnergyAggregate.depot_id == dep_uuid)
    if start_date:
        filters.append(DailyEnergyAggregate.aggregate_date >= start_date)
    if end_date:
        filters.append(DailyEnergyAggregate.aggregate_date <= end_date)

    rows = db.execute(
        select(
            DailyEnergyAggregate.aggregate_date,
            func.sum(DailyEnergyAggregate.session_count),
            func.sum(DailyEnergyAggregate.total_energy_kwh),
            func.max(DailyEnergyAggregate.peak_power_kw),
            func.sum(DailyEnergyAggregate.total_cost_amount),
        )
        .where(*filters)
        .group_by(DailyEnergyAggregate.aggregate_date)
        .order_by(DailyEnergyAggregate.aggregate_date.asc())
        .limit(limit)
    ).all()

    return {
        "data_origin": "REAL_HISTORICAL_DATA",
        "cost_origin": "RECONSTRUCTED_DATA",
        "series": [
            {
                "date": r[0].isoformat(),
                "session_count": int(r[1]),
                "total_energy_kwh": round(float(r[2]), 2),
                "peak_power_kw": round(float(r[3]), 2),
                "reconstructed_cost_inr": round(float(r[4]), 2),
            }
            for r in rows
        ],
    }


@router.get("/energy/vehicle-inventory")
def get_vehicle_stored_energy_inventory(
    depot_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Graph C: usable_energy_kwh = battery_capacity_kwh * soc_percent / 100.

    Returns DATA_UNAVAILABLE when battery_capacity_kwh and soc_percent have not been ingested.
    Never substitutes charging transaction counts for vehicle battery energy.
    """
    dep_uuid = _resolve_depot_uuid(db, depot_id)
    q = (
        select(
            Vehicle.code,
            Vehicle.name,
            VehicleBatteryReading.battery_capacity_kwh,
            VehicleBatteryReading.soc_percent,
            VehicleBatteryReading.usable_energy_kwh,
            VehicleBatteryReading.data_origin,
        )
        .join(VehicleBatteryReading, VehicleBatteryReading.vehicle_id == Vehicle.id)
        .where(
            VehicleBatteryReading.battery_capacity_kwh.is_not(None),
            VehicleBatteryReading.soc_percent.is_not(None),
        )
    )
    if dep_uuid:
        q = q.where(Vehicle.depot_id == dep_uuid)

    rows = db.execute(q.limit(50)).all()
    if not rows:
        return {
            "available": False,
            "data_origin": "DATA_UNAVAILABLE",
            "formula": "usable_energy_kwh = battery_capacity_kwh * soc_percent / 100",
            "message": (
                "Vehicle battery capacity and SoC inventory unavailable: supplemental Kaggle EV "
                "Charging Patterns dataset requires Kaggle API authentication and has not been ingested."
            ),
            "items": [],
        }

    return {
        "available": True,
        "data_origin": rows[0][5],
        "formula": "usable_energy_kwh = battery_capacity_kwh * soc_percent / 100",
        "items": [
            {
                "vehicle_code": r[0],
                "vehicle_name": r[1],
                "battery_capacity_kwh": float(r[2]),
                "soc_percent": float(r[3]),
                "usable_energy_kwh": round(float(r[2]) * float(r[3]) / 100.0, 2),
            }
            for r in rows
        ],
    }


@router.get("/charging/sessions")
def get_charging_sessions_analytics(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    charging_type: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    dep_uuid = _resolve_depot_uuid(db, depot_id)
    filters = []
    if dep_uuid:
        filters.append(ChargingSession.depot_id == dep_uuid)
    if start_date:
        filters.append(func.date(ChargingSession.start_time) >= start_date)
    if end_date:
        filters.append(func.date(ChargingSession.start_time) <= end_date)
    if charging_type and charging_type != "all":
        filters.append(ChargingSession.charging_type == charging_type)

    total = db.scalar(select(func.count(ChargingSession.id)).where(*filters)) or 0
    rows = db.execute(
        select(ChargingSession, Charger.external_charger_id, Charger.location_category, Charger.ac_dc_mode)
        .join(Charger, Charger.id == ChargingSession.charger_id)
        .where(*filters)
        .order_by(ChargingSession.start_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "data_origin": "REAL_HISTORICAL_DATA",
        "total": int(total),
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": str(s.id),
                "external_session_id": s.external_session_id,
                "external_user_id": s.external_user_id,
                "charger_code": chg_code,
                "location_category": loc,
                "ac_dc_mode": mode,
                "charging_type": s.charging_type,
                "start_time": s.start_time.isoformat(),
                "end_time": s.end_time.isoformat(),
                "duration_minutes": s.duration_minutes,
                "energy_demand_kwh": s.energy_demand_kwh,
                "avg_power_kw": s.avg_power_kw,
                "status": s.status,
                "data_origin": s.data_origin,
            }
            for s, chg_code, loc, mode in rows
        ],
    }


@router.get("/fleet/status")
def get_fleet_status_analytics(db: Session = Depends(get_db)) -> dict[str, Any]:
    veh_total = db.scalar(select(func.count(Vehicle.id))) or 0
    ord_total = db.scalar(select(func.count(DeliveryOrder.id))) or 0
    return {
        "vehicles_count": veh_total,
        "vehicle_data_origin": "REAL_HISTORICAL_DATA" if veh_total > 0 else "DATA_UNAVAILABLE",
        "delivery_orders_count": ord_total,
        "orders_data_origin": "REAL_HISTORICAL_DATA",
    }


@router.get("/tariffs")
def get_tariffs(db: Session = Depends(get_db)) -> dict[str, Any]:
    tariffs = list(db.scalars(select(EnergyTariff).order_by(EnergyTariff.code)))
    result = []
    for t in tariffs:
        periods = list(db.scalars(select(TariffPeriod).where(TariffPeriod.tariff_id == t.id).order_by(TariffPeriod.start_hour)))
        result.append(
            {
                "id": str(t.id),
                "code": t.code,
                "name": t.name,
                "consumer_category": t.consumer_category,
                "regulator": t.regulator,
                "currency": t.currency,
                "unit": t.unit,
                "effective_from": t.effective_from.isoformat(),
                "source_url": t.source_url,
                "periods": [
                    {
                        "id": str(p.id),
                        "name": p.name,
                        "category": p.category,
                        "start_hour": p.start_hour,
                        "end_hour": p.end_hour,
                        "energy_rate_per_kwh": float(p.energy_rate_per_kwh),
                        "demand_charge_per_kw": float(p.demand_charge_per_kw),
                        "demand_charge_per_kva": float(p.demand_charge_per_kva),
                    }
                    for p in periods
                ],
            }
        )
    return {"data_origin": "REAL_HISTORICAL_DATA", "tariffs": result}
