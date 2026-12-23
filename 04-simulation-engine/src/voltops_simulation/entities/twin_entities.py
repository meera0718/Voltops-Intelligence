"""Digital twin runtime entities (explicitly separating physical bays from charger devices)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SimChargingBay:
    bay_id: str
    charger_id: str
    occupied_by_vehicle_id: str | None = None
    is_operational: bool = True


@dataclass
class SimChargerDevice:
    charger_id: str
    code: str
    bay_id: str
    max_power_kw: float
    efficiency: float = 0.94
    status: str = "available"  # available | active | faulted
    energy_delivered_kwh: float = 0.0


@dataclass
class SimVehicleState:
    vehicle_id: str
    code: str
    battery_capacity_kwh: float
    soc_pct: float
    efficiency_kwh_per_km: float
    max_charging_power_kw: float
    status: str = "available"  # available | in_transit | charging | breakdown
    energy_consumed_kwh: float = 0.0
    orders_completed: int = 0


@dataclass
class SimOrderState:
    order_id: str
    code: str
    distance_km: float
    scheduled_minute: float
    status: str = "pending"  # pending | assigned | completed | delayed | unserved
    assigned_vehicle_id: str | None = None


@dataclass
class SimEnergyAssets:
    solar_peak_kw: float = 0.0
    bess_capacity_kwh: float = 0.0
    bess_soc_kwh: float = 0.0
    bess_max_power_kw: float = 0.0
    tariff_multiplier: float = 1.0
    traffic_energy_multiplier: float = 1.0
    current_depot_power_cap_kw: float = 650.0
    timeline_points: list[dict] = field(default_factory=list)
