"""Independent post-solve constraint & energy balance validator."""
from __future__ import annotations

from collections import defaultdict

from voltops_optimizer.models.inputs import OptimizationRequest
from voltops_optimizer.models.outputs import AssignmentOutput, ScheduleOutput
from voltops_optimizer.preprocessing.validator_and_eligibility import effective_depot_power_cap_kw


def validate_solution(
    req: OptimizationRequest,
    assignments: list[AssignmentOutput],
    schedules: list[ScheduleOutput],
) -> tuple[bool, list[str]]:
    violations: list[str] = []
    eff_cap_kw = effective_depot_power_cap_kw(req)
    slot_hours = req.interval_minutes / 60.0

    seen_orders: set[str] = set()
    for a in assignments:
        if a.order_id in seen_orders:
            violations.append(f"Duplicate assignment for order {a.external_order_id}.")
        seen_orders.add(a.order_id)

    slot_load_kw: dict[int, float] = defaultdict(float)
    slot_charger_usage: dict[tuple[int, str], int] = defaultdict(int)
    slot_count: dict[int, int] = defaultdict(int)

    for s in schedules:
        slot_load_kw[s.slot_hour] += s.allocated_power_kw
        if s.allocated_power_kw > 0:
            slot_count[s.slot_hour] += 1
            if s.charger_id:
                slot_charger_usage[(s.slot_hour, s.charger_id)] += 1

    for t, load_kw in slot_load_kw.items():
        if load_kw > eff_cap_kw + 1e-2:
            violations.append(
                f"Slot {t} aggregate load {load_kw:.2f} kW exceeds effective depot limit {eff_cap_kw:.2f} kW."
            )

    for (t, cid), cnt in slot_charger_usage.items():
        if cnt > 1:
            violations.append(f"Charger {cid} has {cnt} overlapping sessions in slot {t}.")

    avail_chargers = [c for c in req.chargers if c.is_available and c.max_power_kw > 0]
    if avail_chargers:
        for t, cnt in slot_count.items():
            if cnt > len(avail_chargers):
                violations.append(f"Slot {t} concurrency ({cnt}) exceeds {len(avail_chargers)} available chargers.")

    v_map = {v.vehicle_id: v for v in req.vehicles}
    charged_kwh: dict[str, float] = defaultdict(float)
    for s in schedules:
        v = v_map.get(s.vehicle_id)
        eff = v.charging_efficiency if v else 0.94
        charged_kwh[s.vehicle_id] += s.allocated_power_kw * slot_hours * eff

    consumed_kwh: dict[str, float] = defaultdict(float)
    for a in assignments:
        consumed_kwh[a.vehicle_id] += a.energy_required_kwh

    for vid, v in v_map.items():
        init_kwh = v.current_soc_pct / 100.0 * v.battery_capacity_kwh
        reserve_kwh = req.min_reserve_soc_pct / 100.0 * v.battery_capacity_kwh
        end_kwh = init_kwh + charged_kwh[vid] - consumed_kwh[vid]
        if end_kwh < reserve_kwh - 0.15:
            violations.append(
                f"Vehicle {v.code} ends at {end_kwh:.2f} kWh below reserve {reserve_kwh:.2f} kWh."
            )
        if end_kwh > v.battery_capacity_kwh + 0.15:
            violations.append(
                f"Vehicle {v.code} exceeds battery pack capacity ({end_kwh:.2f} > {v.battery_capacity_kwh:.2f} kWh)."
            )

    return len(violations) == 0, violations
