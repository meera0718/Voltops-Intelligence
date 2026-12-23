"""Pydantic schemas for vehicles, delivery orders, and dispatch assignments."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

VehicleCategory = Literal["two_wheeler", "three_wheeler", "car", "van", "truck"]
VehicleStatus = Literal["available", "in_transit", "charging", "maintenance", "unavailable", "historical"]
OrderPriority = Literal["normal", "high", "rush"]


class VehicleCreate(BaseModel):
    depot_id: str
    code: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=255)
    category: VehicleCategory = "van"
    battery_capacity_kwh: float = Field(gt=0, le=1000)
    initial_soc_pct: float = Field(default=80.0, ge=0, le=100)
    efficiency_kwh_per_km: float = Field(default=0.35, gt=0, le=5.0)
    payload_capacity_kg: float = Field(default=1200.0, gt=0, le=50000)
    max_charging_power_kw: float = Field(default=50.0, gt=0, le=500)
    connector_type: str = "CCS2"
    current_status: VehicleStatus = "available"
    source_identifier_type: str = "FLEET_CODE"


class VehicleUpdate(BaseModel):
    depot_id: str | None = None
    name: str | None = Field(default=None, min_length=2, max_length=255)
    battery_capacity_kwh: float | None = Field(default=None, gt=0, le=1000)
    efficiency_kwh_per_km: float | None = Field(default=None, gt=0, le=5.0)
    payload_capacity_kg: float | None = Field(default=None, gt=0, le=50000)
    max_charging_power_kw: float | None = Field(default=None, gt=0, le=500)
    connector_type: str | None = None
    current_status: VehicleStatus | None = None
    soc_percent: float | None = Field(default=None, ge=0, le=100)


class OrderCreate(BaseModel):
    depot_id: str
    external_order_id: str = Field(min_length=2, max_length=120)
    city: str = Field(min_length=2, max_length=120)
    region_code: str = Field(min_length=2, max_length=48)
    country: str = Field(min_length=2, max_length=16)
    pickup_lat: float = Field(ge=-90, le=90)
    pickup_lng: float = Field(ge=-180, le=180)
    delivery_lat: float = Field(ge=-90, le=90)
    delivery_lng: float = Field(ge=-180, le=180)
    distance_km: float = Field(gt=0, le=1000)
    payload_kg: float = Field(default=100.0, ge=0, le=50000)
    window_start: datetime | None = None
    window_end: datetime | None = None


class OrderUpdate(BaseModel):
    status: Literal["pending", "assigned", "in_progress", "completed", "cancelled", "failed"] | None = None
    payload_kg: float | None = Field(default=None, ge=0, le=50000)
    distance_km: float | None = Field(default=None, gt=0, le=1000)


class DispatchAssignmentCreate(BaseModel):
    order_id: str
    vehicle_id: str
