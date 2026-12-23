"""Configuration and output schemas for the SimPy Digital Twin & Chaos Mode engine."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

ScenarioType = Literal[
    "baseline",
    "peak_demand",
    "rush_orders",
    "vehicle_breakdown",
    "charger_failure",
    "power_cap_reduction",
    "tariff_change",
    "multi_disruption",
]


@dataclass
class ChaosEventSpec:
    trigger_minute: float
    event_type: Literal[
        "vehicle_breakdown",
        "charger_failure",
        "rush_orders",
        "power_cap_reduction",
        "traffic_congestion",
        "tariff_change",
    ]
    target_id: str | None = None
    magnitude: float = 1.0
    description: str = ""


@dataclass
class SimVehicleSpec:
    vehicle_id: str
    code: str
    battery_capacity_kwh: float
    initial_soc_pct: float
    efficiency_kwh_per_km: float = 0.35
    max_charging_power_kw: float = 50.0


@dataclass
class SimChargerSpec:
    charger_id: str
    code: str
    bay_id: str
    max_power_kw: float = 50.0
    efficiency: float = 0.94


@dataclass
class SimOrderSpec:
    order_id: str
    code: str
    distance_km: float
    scheduled_minute: float = 0.0


@dataclass
class SimulationConfig:
    depot_id: str
    depot_code: str
    scenario_name: str
    scenario_type: ScenarioType = "baseline"
    duration_hours: int = 12
    interval_minutes: int = 15
    random_seed: int = 42
    speed_multiplier: float = 10.0
    depot_power_cap_kw: float = 650.0
    solar_peak_kw: float = 0.0
    bess_capacity_kwh: float = 0.0
    bess_max_power_kw: float = 0.0
    vehicles: list[SimVehicleSpec] = field(default_factory=list)
    chargers: list[SimChargerSpec] = field(default_factory=list)
    orders: list[SimOrderSpec] = field(default_factory=list)
    chaos_events: list[ChaosEventSpec] = field(default_factory=list)
    trigger_reoptimization_on_chaos: bool = True
    hourly_rates_inr: dict[int, float] = field(default_factory=dict)


@dataclass
class SimEventLog:
    sim_minute: float
    event_type: str
    severity: Literal["info", "warning", "critical", "success"]
    entity_ref: str
    description: str
    impact_json: dict[str, Any] = field(default_factory=dict)


@dataclass
class SimulationResult:
    scenario_name: str
    scenario_type: str
    status: str
    random_seed: int
    duration_hours: int
    interval_minutes: int
    data_origin: str
    fleet_metrics: dict[str, Any]
    charging_metrics: dict[str, Any]
    energy_metrics: dict[str, Any]
    cost_metrics: dict[str, Any]
    timeline: list[dict[str, Any]]
    events: list[SimEventLog]
    reoptimization_triggered: bool = False
    reoptimization_summary: dict[str, Any] | None = None
