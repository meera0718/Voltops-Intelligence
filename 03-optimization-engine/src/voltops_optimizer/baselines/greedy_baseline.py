"""Deterministic immediate-charging baseline on the exact same workload & constraints."""
from __future__ import annotations

from collections import defaultdict

from voltops_optimizer.models.inputs import OptimizationRequest
from voltops_optimizer.models.outputs import ScenarioMetricOutput
from voltops_optimizer.preprocessing.validator_and_eligibility import (
    effective_depot_power_cap_kw,
    estimate_trip_energy_kwh,
    is_charger_compatible,
    is_vehicle_order_compatible,
)


def compute_immediate_baseline(req: OptimizationRequest) -> ScenarioMetricOutput:
    """First-fit dispatch + immediate t=0 charging under identical constraints."""
    slot_hours = req.interval_minutes / 60.0
    total_slots = max(1, int(req.planning_horizon_hours / slot_hours))
    eff_cap_kw = effective_depot_power_cap_kw(req)
    avail_chargers = [c for c in req.chargers if c.is_available and c.max_power_kw > 0]
    max_chargers = max(1, len(avail_chargers)) if avail_chargers else len(req.vehicles)

    if not req.vehicles or not req.orders:
        return ScenarioMetricOutput(
            scenario_type="baseline",
            operating_cost=0.0,
            energy_cost=0.0,
            peak_demand_kw=0.0,
            peak_apparent_kva=0.0,
            total_energy_kwh=0.0,
            cost_per_delivery=0.0,
            fleet_utilization_pct=0.0,
            delivery_completion_pct=0.0,
            charger_utilization_pct=0.0,
            total_delay_slots=0,
            workload_order_count=len(req.orders),
        )

    slot_by_hour = {s.hour_index: s for s in req.tariff_slots}
    usable_kwh = {
        v.vehicle_id: max(0.0, (v.current_soc_pct - req.min_reserve_soc_pct) / 100.0 * v.battery_capacity_kwh)
        for v in req.vehicles
    }
    energy_needed = {v.vehicle_id: 0.0 for v in req.vehicles}
    assigned_vehicles: set[str] = set()
    served_orders = 0
    total_delay_slots = 0

    v_idx = 0
    for o_idx, order in enumerate(req.orders):
        for _ in range(len(req.vehicles)):
            v = req.vehicles[v_idx % len(req.vehicles)]
            v_idx += 1
            ok, _ = is_vehicle_order_compatible(req, v, order)
            if not ok:
                continue
            req_kwh = estimate_trip_energy_kwh(order, v)
            headroom_kwh = (1.0 - req.min_reserve_soc_pct / 100.0) * v.battery_capacity_kwh
            if energy_needed[v.vehicle_id] + req_kwh <= headroom_kwh:
                energy_needed[v.vehicle_id] += req_kwh
                assigned_vehicles.add(v.vehicle_id)
                served_orders += 1
                if order.due_slot is not None and o_idx > order.due_slot:
                    total_delay_slots += o_idx - order.due_slot
                break

    slot_load_kw: dict[int, float] = defaultdict(float)
    slot_chargers: dict[int, int] = defaultdict(int)
    total_energy = 0.0
    total_energy_cost = 0.0

    for v in req.vehicles:
        deficit_kwh = max(0.0, energy_needed[v.vehicle_id] - usable_kwh[v.vehicle_id])
        remaining_kwh = deficit_kwh
        compat_chargers = [c for c in avail_chargers if is_charger_compatible(v, c)] if avail_chargers else []
        c_cap_kw = max((c.max_power_kw for c in compat_chargers), default=v.max_charging_power_kw)
        for t in range(total_slots):
            if remaining_kwh <= 1e-4:
                break
            if slot_chargers[t] >= max_chargers:
                continue
            headroom_kw = max(0.0, eff_cap_kw - slot_load_kw[t])
            max_kw = min(v.max_charging_power_kw, c_cap_kw, headroom_kw)
            kw = min(max_kw, remaining_kwh / (slot_hours * v.charging_efficiency))
            if kw <= 0.1:
                continue
            kwh_delivered = kw * slot_hours * v.charging_efficiency
            grid_kwh = kw * slot_hours
            slot_load_kw[t] += kw
            slot_chargers[t] += 1
            remaining_kwh -= kwh_delivered
            total_energy += grid_kwh
            hour_idx = int(t * slot_hours)
            rate = slot_by_hour[hour_idx].rate_per_kwh if hour_idx in slot_by_hour else 8.10
            total_energy_cost += grid_kwh * rate

    peak_kw = max(slot_load_kw.values(), default=0.0)
    peak_kva = round(peak_kw / req.power_factor, 2)
    distance_cost = sum(o.distance_km for o in req.orders[:served_orders]) * 2.5
    operating_cost = round(total_energy_cost + distance_cost, 2)
    cost_per_delivery = round(operating_cost / served_orders, 2) if served_orders > 0 else 0.0
    charger_util = round(100.0 * sum(slot_chargers.values()) / max(1, max_chargers * total_slots), 2)

    return ScenarioMetricOutput(
        scenario_type="baseline",
        operating_cost=operating_cost,
        energy_cost=round(total_energy_cost, 2),
        peak_demand_kw=round(peak_kw, 2),
        peak_apparent_kva=peak_kva,
        total_energy_kwh=round(total_energy, 2),
        cost_per_delivery=cost_per_delivery,
        fleet_utilization_pct=round(100.0 * len(assigned_vehicles) / max(1, len(req.vehicles)), 2),
        delivery_completion_pct=round(100.0 * served_orders / max(1, len(req.orders)), 2),
        charger_utilization_pct=min(100.0, charger_util),
        total_delay_slots=total_delay_slots,
        workload_order_count=len(req.orders),
    )
