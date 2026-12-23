"""Typed input contracts for the VoltOps OR-Tools CP-SAT optimization engine."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ObjectiveMode = Literal[
    "minimize_cost",
    "minimize_demand",
    "minimize_delay",
    "minimize_distance",
    "reduce_degradation",
    "balanced",
]


@dataclass
class VehicleInput:
    vehicle_id: str
    code: str
    name: str
    depot_id: str
    region_code: str | None
    battery_capacity_kwh: float
    current_soc_pct: float
    efficiency_kwh_per_km: float
    max_charging_power_kw: float
    payload_capacity_kg: float = 1000.0
    connector_type: str | None = None
    vehicle_type: str = "van"
    is_available: bool = True
    charging_efficiency: float = 0.94


@dataclass
class OrderInput:
    order_id: str
    external_order_id: str
    depot_id: str | None
    region_code: str | None
    distance_km: float
    payload_kg: float = 0.0
    priority_weight: int = 1
    earliest_start_slot: int = 0
    due_slot: int | None = None
    service_slots: int = 1
    predicted_energy_kwh: float | None = None


@dataclass
class ChargerInput:
    charger_id: str
    external_charger_id: str
    max_power_kw: float
    ac_dc_mode: str = "DC"
    connector_type: str | None = None
    is_available: bool = True


@dataclass
class TariffSlotInput:
    hour_index: int
    clock_hour: int
    period_name: str
    category: str
    rate_per_kwh: float
    demand_charge_per_kw: float = 0.0


@dataclass
class OptimizationRequest:
    depot_id: str
    depot_code: str
    depot_region_code: str | None
    depot_power_cap_kw: float
    planning_horizon_hours: int
    objective: ObjectiveMode
    vehicles: list[VehicleInput]
    orders: list[OrderInput]
    chargers: list[ChargerInput]
    tariff_slots: list[TariffSlotInput]
    interval_minutes: int = 60
    transformer_capacity_kva: float | None = None
    power_factor: float = 0.94
    min_reserve_soc_pct: float = 15.0
    min_departure_soc_pct: float = 20.0
    max_solve_seconds: float = 10.0
