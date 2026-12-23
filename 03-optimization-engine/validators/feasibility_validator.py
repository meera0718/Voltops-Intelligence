"""Post-solve physical and operational feasibility validator."""
from __future__ import annotations

from collections import defaultdict

from models.optimization_types import (
    AssignmentOutput,
    OptimizationRequest,
    ScheduleOutput,
)


def validate_solution(
    req: OptimizationRequest,
    assignments: list[AssignmentOutput],
    schedules: list[ScheduleOutput],
) -> tuple[bool, list[str]]:
    """Independently verify every depot cap, charger count, and vehicle energy balance constraint."""
    violations: list[str] = []

    # 1. Order uniqueness check
    seen_orders: set[str] = set()
    for a in assignments:
        if a.order_id in seen_orders:
            violations.append(f"Order {a.external_order_id} assigned more than once.")
        seen_orders.add(a.order_id)

    # 2. Depot kW limit and charger concurrency per slot
    slot_load: dict[int, float] = defaultdict(float)
    slot_count: dict[int, int] = defaultdict(int)
    for s in schedules:
        slot_load[s.slot_hour] += s.allocated_power_kw
        if s.allocated_power_kw > 0:
            slot_count[s.slot_hour] += 1

    for h, load_kw in slot_load.items():
        if load_kw > req.depot_power_cap_kw + 1e-3:
            violations.append(
                f"Hour slot {h} aggregate load {load_kw:.2f} kW exceeds depot cap {req.depot_power_cap_kw:.2f} kW."
            )

    if req.chargers:
        for h, cnt in slot_count.items():
            if cnt > len(req.chargers):
                violations.append(
                    f"Hour slot {h} concurrent sessions ({cnt}) exceeds physical chargers ({len(req.chargers)})."
                )

    # 3. Vehicle battery energy balance check
    v_map = {v.vehicle_id: v for v in req.vehicles}
    charged_by_v: dict[str, float] = defaultdict(float)
    for s in schedules:
        charged_by_v[s.vehicle_id] += s.allocated_power_kw  # 1-hour slot -> kWh == kW * 1h

    consumed_by_v: dict[str, float] = defaultdict(float)
    for a in assignments:
        consumed_by_v[a.vehicle_id] += a.energy_required_kwh

    for vid, v in v_map.items():
        init_kwh = v.current_soc_pct / 100.0 * v.battery_capacity_kwh
        reserve_kwh = req.min_reserve_soc_pct / 100.0 * v.battery_capacity_kwh
        end_kwh = init_kwh + charged_by_v[vid] - consumed_by_v[vid]
        if end_kwh < reserve_kwh - 1e-2:
            violations.append(
                f"Vehicle {v.code} ends at {end_kwh:.2f} kWh below reserve {reserve_kwh:.2f} kWh."
            )
        if end_kwh > v.battery_capacity_kwh + 1e-2:
            violations.append(
                f"Vehicle {v.code} ends at {end_kwh:.2f} kWh above pack capacity {v.battery_capacity_kwh:.2f} kWh."
            )

    return len(violations) == 0, violations
