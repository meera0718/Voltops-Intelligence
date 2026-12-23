"""Deterministic immediate-charging baseline on the exact same workload & constraints."""
from __future__ import annotations

from collections import defaultdict

from models.optimization_types import OptimizationRequest, ScenarioMetricOutput


def compute_immediate_baseline(req: OptimizationRequest) -> ScenarioMetricOutput:
    """Compute an unoptimized first-fit dispatch + immediate t=0 charging baseline."""
    if not req.vehicles or not req.orders:
        return ScenarioMetricOutput(
            scenario_type="baseline",
            operating_cost=0.0,
            energy_cost=0.0,
            peak_demand_kw=0.0,
            total_energy_kwh=0.0,
            cost_per_delivery=0.0,
            fleet_utilization_pct=0.0,
            delivery_completion_pct=0.0,
            charger_utilization_pct=0.0,
            workload_order_count=len(req.orders),
        )

    slot_by_hour = {s.hour_index: s for s in req.tariff_slots}
    horizon = max(1, req.planning_horizon_hours)
    max_chargers = max(1, len(req.chargers)) if req.chargers else len(req.vehicles)

    # Track remaining usable kWh above reserve for each vehicle
    usable_kwh = {
        v.vehicle_id: max(0.0, (v.current_soc_pct - req.min_reserve_soc_pct) / 100.0 * v.battery_capacity_kwh)
        for v in req.vehicles
    }
    energy_needed = {v.vehicle_id: 0.0 for v in req.vehicles}
    assigned_vehicles: set[str] = set()
    served_orders = 0

    # Round-robin greedy order assignment using same physical payload & energy capacity
    v_idx = 0
    for order in req.orders:
        placed = False
        for _ in range(len(req.vehicles)):
            v = req.vehicles[v_idx % len(req.vehicles)]
            v_idx += 1
            req_kwh = max(0.5, order.distance_km * v.efficiency_kwh_per_km)
            headroom_kwh = (1.0 - req.min_reserve_soc_pct / 100.0) * v.battery_capacity_kwh
            if order.payload_kg <= v.payload_capacity_kg and energy_needed[v.vehicle_id] + req_kwh <= headroom_kwh:
                energy_needed[v.vehicle_id] += req_kwh
                assigned_vehicles.add(v.vehicle_id)
                served_orders += 1
                placed = True
                break
        if not placed:
            continue

    # Immediate charging starting at t=0 within depot power cap & charger concurrency
    slot_load_kw: dict[int, float] = defaultdict(float)
    slot_chargers: dict[int, int] = defaultdict(int)
    total_energy = 0.0
    total_energy_cost = 0.0

    for v in req.vehicles:
        deficit = max(0.0, energy_needed[v.vehicle_id] - usable_kwh[v.vehicle_id])
        remaining = deficit
        for h in range(horizon):
            if remaining <= 1e-4:
                break
            if slot_chargers[h] >= max_chargers:
                continue
            headroom_kw = max(0.0, req.depot_power_cap_kw - slot_load_kw[h])
            kw = min(v.max_charging_power_kw, headroom_kw, remaining)
            if kw <= 0.1:
                continue
            slot_load_kw[h] += kw
            slot_chargers[h] += 1
            remaining -= kw
            total_energy += kw
            rate = slot_by_hour[h].rate_per_kwh if h in slot_by_hour else 8.10
            total_energy_cost += kw * rate

    peak_kw = max(slot_load_kw.values(), default=0.0)
    # Approximate demand charge proxy only if tariff contains demand component; here keep direct energy + distance op cost
    distance_cost = sum(o.distance_km for o in req.orders[:served_orders]) * 2.5
    operating_cost = round(total_energy_cost + distance_cost, 2)
    cost_per_delivery = round(operating_cost / served_orders, 2) if served_orders > 0 else 0.0
    active_charger_slots = sum(slot_chargers.values())
    charger_util = round(100.0 * active_charger_slots / max(1, max_chargers * horizon), 2)

    return ScenarioMetricOutput(
        scenario_type="baseline",
        operating_cost=operating_cost,
        energy_cost=round(total_energy_cost, 2),
        peak_demand_kw=round(peak_kw, 2),
        total_energy_kwh=round(total_energy, 2),
        cost_per_delivery=cost_per_delivery,
        fleet_utilization_pct=round(100.0 * len(assigned_vehicles) / max(1, len(req.vehicles)), 2),
        delivery_completion_pct=round(100.0 * served_orders / max(1, len(req.orders)), 2),
        charger_utilization_pct=min(100.0, charger_util),
        workload_order_count=len(req.orders),
    )
