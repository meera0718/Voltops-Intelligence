"""Input validation, vehicle-order-charger eligibility, and energy estimation."""
from __future__ import annotations

from voltops_optimizer.models.inputs import ChargerInput, OptimizationRequest, OrderInput, VehicleInput


def validate_optimization_request(req: OptimizationRequest) -> list[str]:
    issues: list[str] = []
    if req.depot_power_cap_kw <= 0:
        issues.append("depot_power_cap_kw must be positive.")
    if req.planning_horizon_hours <= 0:
        issues.append("planning_horizon_hours must be positive.")
    if req.interval_minutes not in (15, 30, 60):
        issues.append("interval_minutes must be 15, 30, or 60.")
    if not (0.5 <= req.power_factor <= 1.0):
        issues.append("power_factor must be in [0.5, 1.0].")
    return issues


def effective_depot_power_cap_kw(req: OptimizationRequest) -> float:
    """Enforce both active kW limit and kVA * power_factor transformer limit."""
    if req.transformer_capacity_kva and req.transformer_capacity_kva > 0:
        kva_limited_kw = req.transformer_capacity_kva * req.power_factor
        return min(req.depot_power_cap_kw, kva_limited_kw)
    return req.depot_power_cap_kw


def estimate_trip_energy_kwh(order: OrderInput, vehicle: VehicleInput) -> float:
    if order.predicted_energy_kwh is not None and order.predicted_energy_kwh > 0:
        return round(order.predicted_energy_kwh, 3)
    return round(max(0.5, order.distance_km * vehicle.efficiency_kwh_per_km), 3)


def is_vehicle_order_compatible(
    req: OptimizationRequest, vehicle: VehicleInput, order: OrderInput
) -> tuple[bool, str | None]:
    if not vehicle.is_available:
        return False, f"Vehicle {vehicle.code} unavailable"
    if req.depot_region_code and order.region_code and req.depot_region_code != order.region_code:
        return False, f"Region mismatch ({order.region_code} != {req.depot_region_code})"
    if order.payload_kg > vehicle.payload_capacity_kg:
        return False, f"Payload {order.payload_kg} kg exceeds {vehicle.payload_capacity_kg} kg"
    req_kwh = estimate_trip_energy_kwh(order, vehicle)
    max_usable = vehicle.battery_capacity_kwh * (1.0 - req.min_reserve_soc_pct / 100.0)
    if req_kwh > max_usable:
        return False, f"Trip energy {req_kwh:.2f} kWh exceeds pack headroom {max_usable:.2f} kWh"
    return True, None


def is_charger_compatible(vehicle: VehicleInput, charger: ChargerInput) -> bool:
    if not charger.is_available or charger.max_power_kw <= 0:
        return False
    if vehicle.connector_type and charger.connector_type:
        v_conn = vehicle.connector_type.lower().replace(" ", "")
        c_conn = charger.connector_type.lower().replace(" ", "")
        if v_conn != c_conn and "unknown" not in c_conn and "osm" not in c_conn:
            return False
    return True
