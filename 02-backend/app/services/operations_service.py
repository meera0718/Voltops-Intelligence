"""Domain services for Fleet, Orders, Dispatch, Depots, Charging, and Energy/Tariffs."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dependencies.auth import record_audit_log
from app.models import (
    Charger,
    ChargingPowerReading,
    ChargingSession,
    DeliveryOrder,
    DeliveryRoute,
    Depot,
    DepotElectricalConfig,
    EnergyCostRecord,
    EnergyTariff,
    Notification,
    TariffPeriod,
    User,
    Vehicle,
    VehicleAssignment,
    VehicleBatteryReading,
    VehicleStatusHistory,
    VehicleTelemetry,
)
from app.schemas.fleet import (
    DispatchAssignmentCreate,
    OrderCreate,
    OrderUpdate,
    VehicleCreate,
    VehicleUpdate,
)
from app.schemas.operations import TariffApprovalRequest, TariffCreateRequest
from app.websocket.manager import ws_manager


def resolve_depot(db: Session, organization_id: uuid.UUID, depot_ref: str) -> Depot:
    depot: Depot | None = None
    try:
        dep_uuid = uuid.UUID(depot_ref)
        depot = db.scalar(
            select(Depot).where(Depot.id == dep_uuid, Depot.organization_id == organization_id)
        )
    except ValueError:
        depot = db.scalar(
            select(Depot).where(Depot.code == depot_ref, Depot.organization_id == organization_id)
        )
    if depot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Depot '{depot_ref}' not found in your organization.",
        )
    return depot


def assert_region_compatible(depot: Depot, order_region: str | None, order_country: str | None = None) -> None:
    """Enforce strict geographic region separation (never mix e.g. Jilin CN with Chennai IN)."""
    if depot.region_code and order_region and depot.region_code != order_region:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"GEOGRAPHIC_REGION_MISMATCH: Depot {depot.code} operates in region '{depot.region_code}' "
                f"({depot.country or depot.city}), incompatible with region '{order_region}'."
            ),
        )
    if depot.country and order_country and depot.country != order_country:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"GEOGRAPHIC_COUNTRY_MISMATCH: Depot {depot.code} is in '{depot.country}', "
                f"incompatible with '{order_country}'."
            ),
        )


def list_vehicles(
    db: Session,
    organization_id: uuid.UUID,
    depot_id: str | None = None,
    category: str | None = None,
    vehicle_status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    filters = [Vehicle.organization_id == organization_id]
    if depot_id and depot_id != "all":
        dep = resolve_depot(db, organization_id, depot_id)
        filters.append(Vehicle.depot_id == dep.id)
    if category and category != "all":
        filters.append(Vehicle.category == category)
    if vehicle_status and vehicle_status != "all":
        filters.append(Vehicle.current_status == vehicle_status)

    total = db.scalar(select(func.count(Vehicle.id)).where(*filters)) or 0
    rows = list(
        db.scalars(
            select(Vehicle)
            .where(*filters)
            .order_by(Vehicle.created_at.desc(), Vehicle.code.asc())
            .offset(offset)
            .limit(limit)
        )
    )

    items = []
    for v in rows:
        latest_bat = db.scalar(
            select(VehicleBatteryReading)
            .where(VehicleBatteryReading.vehicle_id == v.id)
            .order_by(VehicleBatteryReading.recorded_at.desc())
            .limit(1)
        )
        items.append(
            {
                "id": str(v.id),
                "depot_id": str(v.depot_id) if v.depot_id else None,
                "code": v.code,
                "name": v.name,
                "category": v.category,
                "battery_capacity_kwh": v.battery_capacity_kwh,
                "efficiency_kwh_per_km": v.efficiency_kwh_per_km,
                "payload_capacity_kg": v.payload_capacity_kg,
                "max_charging_power_kw": v.max_charging_power_kw,
                "connector_type": v.connector_type,
                "current_status": v.current_status,
                "source_identifier_type": v.source_identifier_type or "FLEET_CODE",
                "source_record_id": v.source_record_id,
                "data_origin": v.data_origin,
                "latest_soc_percent": latest_bat.soc_percent if latest_bat else None,
                "usable_energy_kwh": latest_bat.usable_energy_kwh if latest_bat else None,
                "last_battery_recorded_at": latest_bat.recorded_at.isoformat() if latest_bat else None,
            }
        )
    return {"total": int(total), "items": items}


def create_vehicle(db: Session, user: User, payload: VehicleCreate) -> dict[str, Any]:
    dep = resolve_depot(db, user.organization_id, payload.depot_id)
    dup = db.scalar(
        select(Vehicle).where(
            Vehicle.organization_id == user.organization_id,
            Vehicle.code == payload.code.strip(),
        )
    )
    if dup is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Vehicle code '{payload.code}' already exists in your organization.",
        )

    veh = Vehicle(
        organization_id=user.organization_id,
        depot_id=dep.id,
        code=payload.code.strip(),
        name=payload.name.strip(),
        category=payload.category,
        battery_capacity_kwh=payload.battery_capacity_kwh,
        efficiency_kwh_per_km=payload.efficiency_kwh_per_km,
        payload_capacity_kg=payload.payload_capacity_kg,
        max_charging_power_kw=payload.max_charging_power_kw,
        connector_type=payload.connector_type,
        current_status=payload.current_status,
        source_identifier_type=payload.source_identifier_type,
        data_origin="PRODUCTION_API",
    )
    db.add(veh)
    db.flush()

    now = datetime.now(timezone.utc)
    usable = round(payload.battery_capacity_kwh * payload.initial_soc_pct / 100.0, 3)
    db.add(
        VehicleBatteryReading(
            organization_id=user.organization_id,
            vehicle_id=veh.id,
            recorded_at=now,
            soc_percent=payload.initial_soc_pct,
            battery_capacity_kwh=payload.battery_capacity_kwh,
            usable_energy_kwh=usable,
            data_origin="PRODUCTION_API",
        )
    )
    db.add(
        VehicleStatusHistory(
            organization_id=user.organization_id,
            vehicle_id=veh.id,
            status=payload.current_status,
            changed_at=now,
            notes="Registered via Fleet API",
            data_origin="PRODUCTION_API",
        )
    )
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="VEHICLE_CREATED",
        resource_type="vehicle",
        resource_id=str(veh.id),
        details={"code": veh.code, "depot_code": dep.code},
    )
    db.commit()
    return {
        "id": str(veh.id),
        "code": veh.code,
        "name": veh.name,
        "depot_id": str(dep.id),
        "category": veh.category,
        "battery_capacity_kwh": veh.battery_capacity_kwh,
        "latest_soc_percent": payload.initial_soc_pct,
        "usable_energy_kwh": usable,
        "current_status": veh.current_status,
        "data_origin": veh.data_origin,
    }


def get_vehicle_detail(db: Session, organization_id: uuid.UUID, vehicle_id: str) -> dict[str, Any]:
    try:
        v_uuid = uuid.UUID(vehicle_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid vehicle ID") from exc

    v = db.scalar(
        select(Vehicle).where(Vehicle.id == v_uuid, Vehicle.organization_id == organization_id)
    )
    if v is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    latest_bat = db.scalar(
        select(VehicleBatteryReading)
        .where(VehicleBatteryReading.vehicle_id == v.id)
        .order_by(VehicleBatteryReading.recorded_at.desc())
        .limit(1)
    )
    return {
        "id": str(v.id),
        "depot_id": str(v.depot_id) if v.depot_id else None,
        "code": v.code,
        "name": v.name,
        "category": v.category,
        "battery_capacity_kwh": v.battery_capacity_kwh,
        "efficiency_kwh_per_km": v.efficiency_kwh_per_km,
        "payload_capacity_kg": v.payload_capacity_kg,
        "max_charging_power_kw": v.max_charging_power_kw,
        "connector_type": v.connector_type,
        "current_status": v.current_status,
        "source_identifier_type": v.source_identifier_type,
        "source_record_id": v.source_record_id,
        "data_origin": v.data_origin,
        "latest_soc_percent": latest_bat.soc_percent if latest_bat else None,
        "usable_energy_kwh": latest_bat.usable_energy_kwh if latest_bat else None,
    }


def update_vehicle(db: Session, user: User, vehicle_id: str, payload: VehicleUpdate) -> dict[str, Any]:
    try:
        v_uuid = uuid.UUID(vehicle_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid vehicle ID") from exc

    v = db.scalar(
        select(Vehicle).where(Vehicle.id == v_uuid, Vehicle.organization_id == user.organization_id)
    )
    if v is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    if payload.depot_id is not None:
        dep = resolve_depot(db, user.organization_id, payload.depot_id)
        v.depot_id = dep.id
    if payload.name is not None:
        v.name = payload.name
    if payload.battery_capacity_kwh is not None:
        v.battery_capacity_kwh = payload.battery_capacity_kwh
    if payload.efficiency_kwh_per_km is not None:
        v.efficiency_kwh_per_km = payload.efficiency_kwh_per_km
    if payload.payload_capacity_kg is not None:
        v.payload_capacity_kg = payload.payload_capacity_kg
    if payload.max_charging_power_kw is not None:
        v.max_charging_power_kw = payload.max_charging_power_kw
    if payload.connector_type is not None:
        v.connector_type = payload.connector_type
    if payload.current_status is not None and payload.current_status != v.current_status:
        v.current_status = payload.current_status
        db.add(
            VehicleStatusHistory(
                organization_id=user.organization_id,
                vehicle_id=v.id,
                status=payload.current_status,
                changed_at=datetime.now(timezone.utc),
                notes="Updated via Fleet API",
                data_origin="PRODUCTION_API",
            )
        )
    if payload.soc_percent is not None and v.battery_capacity_kwh:
        db.add(
            VehicleBatteryReading(
                organization_id=user.organization_id,
                vehicle_id=v.id,
                recorded_at=datetime.now(timezone.utc),
                soc_percent=payload.soc_percent,
                battery_capacity_kwh=v.battery_capacity_kwh,
                usable_energy_kwh=round(v.battery_capacity_kwh * payload.soc_percent / 100.0, 3),
                data_origin="PRODUCTION_API",
            )
        )

    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="VEHICLE_UPDATED",
        resource_type="vehicle",
        resource_id=str(v.id),
    )
    db.commit()
    return get_vehicle_detail(db, user.organization_id, str(v.id))


def get_vehicle_telemetry(db: Session, organization_id: uuid.UUID, vehicle_id: str) -> dict[str, Any]:
    v_detail = get_vehicle_detail(db, organization_id, vehicle_id)
    rows = list(
        db.scalars(
            select(VehicleTelemetry)
            .where(
                VehicleTelemetry.vehicle_id == uuid.UUID(v_detail["id"]),
                VehicleTelemetry.organization_id == organization_id,
            )
            .order_by(VehicleTelemetry.recorded_at.desc())
            .limit(50)
        )
    )
    return {
        "vehicle_id": v_detail["id"],
        "telemetry_status": "LIVE_CONNECTED" if rows else "DATA_UNAVAILABLE",
        "items": [
            {
                "recorded_at": r.recorded_at.isoformat(),
                "latitude": r.latitude,
                "longitude": r.longitude,
                "speed_kmh": r.speed_kmh,
                "heading_deg": r.heading_deg,
                "data_origin": r.data_origin,
            }
            for r in rows
        ],
    }


def get_vehicle_battery(db: Session, organization_id: uuid.UUID, vehicle_id: str) -> dict[str, Any]:
    v_detail = get_vehicle_detail(db, organization_id, vehicle_id)
    rows = list(
        db.scalars(
            select(VehicleBatteryReading)
            .where(
                VehicleBatteryReading.vehicle_id == uuid.UUID(v_detail["id"]),
                VehicleBatteryReading.organization_id == organization_id,
            )
            .order_by(VehicleBatteryReading.recorded_at.desc())
            .limit(50)
        )
    )
    return {
        "vehicle_id": v_detail["id"],
        "formula": "usable_energy_kwh = battery_capacity_kwh * soc_percent / 100",
        "items": [
            {
                "recorded_at": r.recorded_at.isoformat(),
                "soc_percent": r.soc_percent,
                "battery_capacity_kwh": r.battery_capacity_kwh,
                "usable_energy_kwh": r.usable_energy_kwh,
                "temperature_c": r.temperature_c,
                "data_origin": r.data_origin,
            }
            for r in rows
        ],
    }


def list_orders(
    db: Session,
    organization_id: uuid.UUID,
    depot_id: str | None = None,
    region_code: str | None = None,
    order_status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    filters = [DeliveryOrder.organization_id == organization_id]
    if depot_id and depot_id != "all":
        dep = resolve_depot(db, organization_id, depot_id)
        filters.append(DeliveryOrder.depot_id == dep.id)
    if region_code and region_code != "all":
        filters.append(DeliveryOrder.region_code == region_code)
    if order_status and order_status != "all":
        filters.append(DeliveryOrder.status == order_status)

    total = db.scalar(select(func.count(DeliveryOrder.id)).where(*filters)) or 0
    rows = list(
        db.scalars(
            select(DeliveryOrder)
            .where(*filters)
            .order_by(DeliveryOrder.created_at.desc(), DeliveryOrder.delivery_time.desc().nullslast())
            .offset(offset)
            .limit(limit)
        )
    )
    return {
        "total": int(total),
        "items": [
            {
                "id": str(o.id),
                "depot_id": str(o.depot_id) if o.depot_id else None,
                "external_order_id": o.external_order_id,
                "city": o.city,
                "region_code": o.region_code,
                "country": o.country,
                "pickup_lat": o.pickup_lat,
                "pickup_lng": o.pickup_lng,
                "delivery_lat": o.delivery_lat,
                "delivery_lng": o.delivery_lng,
                "distance_km": o.distance_km,
                "payload_kg": o.payload_kg,
                "status": o.status,
                "pickup_time": o.pickup_time.isoformat() if o.pickup_time else None,
                "delivery_time": o.delivery_time.isoformat() if o.delivery_time else None,
                "data_origin": o.data_origin,
            }
            for o in rows
        ],
    }


def create_order(db: Session, user: User, payload: OrderCreate) -> dict[str, Any]:
    dep = resolve_depot(db, user.organization_id, payload.depot_id)
    assert_region_compatible(dep, payload.region_code, payload.country)

    order = DeliveryOrder(
        organization_id=user.organization_id,
        depot_id=dep.id,
        external_order_id=payload.external_order_id.strip(),
        city=payload.city.strip(),
        region_code=payload.region_code.strip(),
        country=payload.country.strip(),
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        pickup_geom=f"SRID=4326;POINT({payload.pickup_lng} {payload.pickup_lat})",
        delivery_lat=payload.delivery_lat,
        delivery_lng=payload.delivery_lng,
        delivery_geom=f"SRID=4326;POINT({payload.delivery_lng} {payload.delivery_lat})",
        window_start=payload.window_start,
        window_end=payload.window_end,
        distance_km=payload.distance_km,
        payload_kg=payload.payload_kg,
        status="pending",
        data_origin="PRODUCTION_API",
    )
    db.add(order)
    db.flush()
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="ORDER_CREATED",
        resource_type="delivery_order",
        resource_id=str(order.id),
        details={"depot_code": dep.code, "region_code": order.region_code},
    )
    db.commit()
    return {
        "id": str(order.id),
        "external_order_id": order.external_order_id,
        "depot_id": str(dep.id),
        "region_code": order.region_code,
        "country": order.country,
        "distance_km": order.distance_km,
        "payload_kg": order.payload_kg,
        "status": order.status,
        "data_origin": order.data_origin,
    }


def get_order_detail(db: Session, organization_id: uuid.UUID, order_id: str) -> dict[str, Any]:
    try:
        o_uuid = uuid.UUID(order_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid order ID") from exc
    o = db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == o_uuid, DeliveryOrder.organization_id == organization_id)
    )
    if o is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return {
        "id": str(o.id),
        "depot_id": str(o.depot_id) if o.depot_id else None,
        "external_order_id": o.external_order_id,
        "city": o.city,
        "region_code": o.region_code,
        "country": o.country,
        "distance_km": o.distance_km,
        "payload_kg": o.payload_kg,
        "status": o.status,
        "data_origin": o.data_origin,
    }


def update_order(db: Session, user: User, order_id: str, payload: OrderUpdate) -> dict[str, Any]:
    try:
        o_uuid = uuid.UUID(order_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid order ID") from exc
    o = db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == o_uuid, DeliveryOrder.organization_id == user.organization_id)
    )
    if o is None:
        raise HTTPException(status_code=404, detail="Order not found")
    if payload.status is not None:
        o.status = payload.status
    if payload.payload_kg is not None:
        o.payload_kg = payload.payload_kg
    if payload.distance_km is not None:
        o.distance_km = payload.distance_km
    db.commit()
    return get_order_detail(db, user.organization_id, str(o.id))


def create_dispatch_assignment(
    db: Session, user: User, payload: DispatchAssignmentCreate
) -> dict[str, Any]:
    order = db.scalar(
        select(DeliveryOrder).where(
            DeliveryOrder.id == uuid.UUID(payload.order_id),
            DeliveryOrder.organization_id == user.organization_id,
        )
    )
    vehicle = db.scalar(
        select(Vehicle).where(
            Vehicle.id == uuid.UUID(payload.vehicle_id),
            Vehicle.organization_id == user.organization_id,
        )
    )
    if not order or not vehicle:
        raise HTTPException(status_code=404, detail="Order or vehicle not found in your organization")

    # Enforce geographic region compatibility between vehicle's depot and order
    if vehicle.depot_id:
        dep = db.get(Depot, vehicle.depot_id)
        if dep:
            assert_region_compatible(dep, order.region_code, order.country)

    # Check payload & battery feasibility
    if order.payload_kg and vehicle.payload_capacity_kg and order.payload_kg > vehicle.payload_capacity_kg:
        raise HTTPException(
            status_code=400,
            detail=f"Payload {order.payload_kg} kg exceeds vehicle capacity {vehicle.payload_capacity_kg} kg.",
        )

    latest_bat = db.scalar(
        select(VehicleBatteryReading)
        .where(VehicleBatteryReading.vehicle_id == vehicle.id)
        .order_by(VehicleBatteryReading.recorded_at.desc())
        .limit(1)
    )
    req_kwh = (order.distance_km or 10.0) * (vehicle.efficiency_kwh_per_km or 0.35)
    if latest_bat and latest_bat.usable_energy_kwh is not None and latest_bat.usable_energy_kwh < req_kwh:
        raise HTTPException(
            status_code=400,
            detail=(
                f"INSUFFICIENT_BATTERY_ENERGY: Vehicle {vehicle.code} has "
                f"{latest_bat.usable_energy_kwh:.2f} kWh usable vs {req_kwh:.2f} kWh required."
            ),
        )

    assign = VehicleAssignment(
        organization_id=user.organization_id,
        order_id=order.id,
        vehicle_id=vehicle.id,
        status="assigned",
        data_origin="PRODUCTION_API",
    )
    order.status = "assigned"
    vehicle.current_status = "in_transit"
    db.add(assign)
    db.flush()

    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="DISPATCH_ASSIGNED",
        resource_type="vehicle_assignment",
        resource_id=str(assign.id),
        details={"order_id": str(order.id), "vehicle_id": str(vehicle.id)},
    )
    db.commit()
    ws_manager.broadcast_sync(
        str(user.organization_id),
        "dispatch_assigned",
        {"assignment_id": str(assign.id), "order_id": str(order.id), "vehicle_id": str(vehicle.id)},
    )
    return {
        "id": str(assign.id),
        "order_id": str(order.id),
        "vehicle_id": str(vehicle.id),
        "status": assign.status,
        "estimated_energy_kwh": round(req_kwh, 2),
        "data_origin": assign.data_origin,
    }


def list_depots(db: Session, organization_id: uuid.UUID) -> list[dict[str, Any]]:
    depots = list(
        db.scalars(select(Depot).where(Depot.organization_id == organization_id).order_by(Depot.code))
    )
    result = []
    for d in depots:
        cfg = db.scalar(
            select(DepotElectricalConfig)
            .where(DepotElectricalConfig.depot_id == d.id)
            .order_by(DepotElectricalConfig.effective_from.desc())
            .limit(1)
        )
        chargers_cnt = db.scalar(select(func.count(Charger.id)).where(Charger.depot_id == d.id)) or 0
        vehicles_cnt = db.scalar(select(func.count(Vehicle.id)).where(Vehicle.depot_id == d.id)) or 0
        orders_cnt = db.scalar(select(func.count(DeliveryOrder.id)).where(DeliveryOrder.depot_id == d.id)) or 0
        routes_cnt = (
            db.scalar(
                select(func.count(DeliveryRoute.id)).where(DeliveryRoute.region_code == d.region_code)
            )
            if d.region_code
            else 0
        )
        result.append(
            {
                "id": str(d.id),
                "code": d.code,
                "name": d.name,
                "address": d.address,
                "city": d.city,
                "region": d.region,
                "region_code": d.region_code,
                "country": d.country,
                "latitude": d.latitude,
                "longitude": d.longitude,
                "data_origin": d.data_origin,
                "power_limit_kw": cfg.power_limit_kw if cfg else 0.0,
                "transformer_capacity_kva": cfg.transformer_capacity_kva if cfg else 0.0,
                "chargers_count": int(chargers_cnt),
                "vehicles_count": int(vehicles_cnt),
                "orders_count": int(orders_cnt),
                "road_segments_count": int(routes_cnt or 0),
            }
        )
    return result


def list_tariffs(db: Session, organization_id: uuid.UUID) -> list[dict[str, Any]]:
    tariffs = list(
        db.scalars(
            select(EnergyTariff)
            .where(EnergyTariff.organization_id == organization_id)
            .order_by(EnergyTariff.code, EnergyTariff.effective_from.desc())
        )
    )
    out = []
    for t in tariffs:
        periods = list(
            db.scalars(
                select(TariffPeriod).where(TariffPeriod.tariff_id == t.id).order_by(TariffPeriod.start_hour)
            )
        )
        out.append(
            {
                "id": str(t.id),
                "code": t.code,
                "name": t.name,
                "consumer_category": t.consumer_category,
                "regulator": t.regulator,
                "source_url": t.source_url,
                "currency": t.currency,
                "unit": t.unit,
                "effective_from": t.effective_from.isoformat(),
                "effective_to": t.effective_to.isoformat() if t.effective_to else None,
                "approval_status": t.approval_status,
                "verified_at": t.verified_at.isoformat() if t.verified_at else None,
                "document_filename": t.document_filename,
                "document_checksum_sha256": t.document_checksum_sha256,
                "verification_notes": t.verification_notes,
                "rejection_reason": t.rejection_reason,
                "data_origin": t.data_origin,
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
    return out


def create_tariff(db: Session, user: User, payload: TariffCreateRequest) -> dict[str, Any]:
    dep_id = resolve_depot(db, user.organization_id, payload.depot_id).id if payload.depot_id else None
    tariff = EnergyTariff(
        organization_id=user.organization_id,
        depot_id=dep_id,
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        consumer_category=payload.consumer_category.strip(),
        regulator=payload.regulator.strip(),
        source_url=payload.source_url.strip(),
        currency=payload.currency,
        unit=payload.unit,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        tax_rate_pct=payload.tax_rate_pct,
        fixed_charge_monthly=payload.fixed_charge_monthly,
        approval_status="IMPORTED_UNVERIFIED",
        document_filename=payload.document_filename,
        document_checksum_sha256=payload.document_checksum_sha256,
        verification_notes=payload.verification_notes,
        data_origin="PRODUCTION_API",
    )
    db.add(tariff)
    db.flush()
    for p in payload.periods:
        db.add(
            TariffPeriod(
                tariff_id=tariff.id,
                name=p.name,
                category=p.category,
                start_hour=p.start_hour,
                end_hour=p.end_hour,
                energy_rate_per_kwh=p.energy_rate_per_kwh,
                demand_charge_per_kw=p.demand_charge_per_kw,
                demand_charge_per_kva=p.demand_charge_per_kva,
            )
        )
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="TARIFF_CREATED",
        resource_type="energy_tariff",
        resource_id=str(tariff.id),
        details={"code": tariff.code, "approval_status": tariff.approval_status},
    )
    db.commit()
    return [t for t in list_tariffs(db, user.organization_id) if t["id"] == str(tariff.id)][0]


def approve_tariff(
    db: Session, user: User, tariff_id: str, payload: TariffApprovalRequest
) -> dict[str, Any]:
    try:
        t_uuid = uuid.UUID(tariff_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Invalid tariff ID") from exc

    tariff = db.scalar(
        select(EnergyTariff).where(
            EnergyTariff.id == t_uuid, EnergyTariff.organization_id == user.organization_id
        )
    )
    if tariff is None:
        raise HTTPException(status_code=404, detail="Tariff not found in your organization")

    tariff.approval_status = payload.decision
    if payload.decision == "VERIFIED":
        tariff.verified_by_user_id = user.id
        tariff.verified_at = datetime.now(timezone.utc)
        tariff.rejection_reason = None
    elif payload.decision == "REJECTED":
        tariff.rejection_reason = payload.rejection_reason or payload.notes or "Rejected by reviewer"
    if payload.notes:
        tariff.verification_notes = payload.notes

    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action=f"TARIFF_{payload.decision}",
        resource_type="energy_tariff",
        resource_id=str(tariff.id),
        details={"code": tariff.code, "notes": payload.notes},
    )
    db.add(
        Notification(
            organization_id=user.organization_id,
            depot_id=tariff.depot_id,
            severity="info" if payload.decision == "VERIFIED" else "warning",
            category="tariff",
            title=f"Tariff {tariff.code} marked {payload.decision}",
            message=f"Verified/reviewed by {user.email}.",
            link_path="/app/energy/tariffs",
            data_origin="PRODUCTION_API",
        )
    )
    db.commit()
    ws_manager.broadcast_sync(
        str(user.organization_id),
        "tariff_updated",
        {"tariff_id": str(tariff.id), "code": tariff.code, "approval_status": tariff.approval_status},
    )
    return [t for t in list_tariffs(db, user.organization_id) if t["id"] == str(tariff.id)][0]
