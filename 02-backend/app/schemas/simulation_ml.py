"""Pydantic schemas for SimPy Simulation/Chaos Mode and ML Inference/Registry."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChaosEventIn(BaseModel):
    trigger_minute: float = Field(ge=0, le=2880)
    event_type: Literal[
        "vehicle_breakdown",
        "charger_failure",
        "rush_orders",
        "power_cap_reduction",
        "traffic_congestion",
        "tariff_change",
    ]
    target_id: str | None = None
    magnitude: float = Field(default=1.0, gt=0, le=100)
    description: str = ""


class SimulationRunRequest(BaseModel):
    depot_id: str
    scenario_name: str = Field(default="Depot Digital Twin Run", min_length=3, max_length=160)
    scenario_type: Literal[
        "baseline",
        "peak_demand",
        "rush_orders",
        "vehicle_breakdown",
        "charger_failure",
        "power_cap_reduction",
        "tariff_change",
        "multi_disruption",
    ] = "baseline"
    duration_hours: int = Field(default=8, ge=1, le=24)
    interval_minutes: int = Field(default=15)
    random_seed: int = Field(default=42, ge=0, le=999999)
    speed_multiplier: float = Field(default=10.0, gt=0, le=100)
    depot_power_cap_kw: float | None = Field(default=None, gt=0, le=50000)
    solar_peak_kw: float = Field(default=40.0, ge=0, le=10000)
    bess_capacity_kwh: float = Field(default=100.0, ge=0, le=50000)
    bess_max_power_kw: float = Field(default=40.0, ge=0, le=10000)
    trigger_reoptimization_on_chaos: bool = True
    chaos_events: list[ChaosEventIn] = Field(default_factory=list)


class MlEnergyPredictRequest(BaseModel):
    distance_km: float = Field(gt=0, le=2000)
    battery_capacity_kwh: float = Field(default=65.0, gt=0, le=1000)
    temperature_c: float = Field(default=25.0, ge=-40, le=65)
    vehicle_age_years: float = Field(default=2.0, ge=0, le=30)
    start_soc_pct: float = Field(default=70.0, ge=0, le=100)
    efficiency_kwh_per_km: float = Field(default=0.35, gt=0, le=5.0)


class MlChargingDurationPredictRequest(BaseModel):
    energy_demand_kwh: float = Field(gt=0, le=1000)
    start_hour: int = Field(default=12, ge=0, le=23)
    start_dayofweek: int = Field(default=2, ge=0, le=6)
    is_dc: bool = False
    charging_type_code: float = 0.0
    charger_power_kw: float = Field(default=11.0, gt=0, le=500)


class MlDeliveryTimePredictRequest(BaseModel):
    distance_km: float = Field(gt=0, le=1000)
    pickup_hour: int = Field(default=10, ge=0, le=23)
    pickup_dayofweek: int = Field(default=2, ge=0, le=6)
    pickup_lat: float = Field(default=43.84, ge=-90, le=90)
    pickup_lng: float = Field(default=126.56, ge=-180, le=180)
    delivery_lat: float = Field(default=43.85, ge=-90, le=90)
    delivery_lng: float = Field(default=126.57, ge=-180, le=180)
