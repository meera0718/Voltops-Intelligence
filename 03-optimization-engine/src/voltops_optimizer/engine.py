"""OR-Tools CP-SAT joint EV dispatch, charger allocation, SoC trajectory, and tariff optimizer."""
from __future__ import annotations

import time
from collections import defaultdict

import ortools
from ortools.sat.python import cp_model

from voltops_optimizer.baselines.greedy_baseline import compute_immediate_baseline
from voltops_optimizer.config import ObjectiveWeights
from voltops_optimizer.explanations.decision_explainer import build_explanation_cards
from voltops_optimizer.models.inputs import OptimizationRequest
from voltops_optimizer.models.outputs import (
    AssignmentOutput,
    ObjectiveBreakdown,
    OptimizationResult,
    ScenarioMetricOutput,
    ScheduleOutput,
    SolverStatus,
)
from voltops_optimizer.preprocessing.validator_and_eligibility import (
    effective_depot_power_cap_kw,
    estimate_trip_energy_kwh,
    is_charger_compatible,
    is_vehicle_order_compatible,
    validate_optimization_request,
)
from voltops_optimizer.validation.solution_validator import validate_solution


def _map_status(raw_status: int) -> SolverStatus:
    if raw_status == cp_model.OPTIMAL:
        return "OPTIMAL"
    if raw_status == cp_model.FEASIBLE:
        return "FEASIBLE"
    if raw_status == cp_model.INFEASIBLE:
        return "INFEASIBLE"
    return "UNKNOWN"


def solve_joint_dispatch_and_charging(req: OptimizationRequest) -> OptimizationResult:
    t0 = time.perf_counter()
    solver_version = f"ortools-cp-sat-{ortools.__version__}"

    req_issues = validate_optimization_request(req)
    if req_issues:
        return OptimizationResult(
            solver_status="ERROR",
            feasible=False,
            solve_time_seconds=round(time.perf_counter() - t0, 4),
            solver_version=solver_version,
            error_message="; ".join(req_issues),
        )

    if not req.vehicles or not req.orders:
        reason = "No eligible EVs available." if not req.vehicles else "No compatible delivery orders available."
        return OptimizationResult(
            solver_status="INFEASIBLE",
            feasible=False,
            solve_time_seconds=round(time.perf_counter() - t0, 4),
            solver_version=solver_version,
            error_message=reason,
            explanations=build_explanation_cards(req, "INFEASIBLE", [], [], None, None, None, [], [reason]),
        )

    baseline = compute_immediate_baseline(req)
    model = cp_model.CpModel()
    weights = ObjectiveWeights.for_mode(req.objective)

    slot_hours = req.interval_minutes / 60.0
    total_slots = max(1, int(req.planning_horizon_hours / slot_hours))
    eff_cap_kw = int(effective_depot_power_cap_kw(req))
    avail_chargers = [c for c in req.chargers if c.is_available and c.max_power_kw > 0]
    num_v, num_o, num_c = len(req.vehicles), len(req.orders), len(avail_chargers)

    SCALE = 10  # 0.1 kWh integer resolution
    slot_map = {s.hour_index: s for s in req.tariff_slots}

    # 1. Decision Variables: x[v, o], start[o], delay[o]
    x: dict[tuple[int, int], cp_model.IntVar] = {}
    order_served: list[cp_model.IntVar] = []
    start_vars: list[cp_model.IntVar] = []
    delay_vars: list[cp_model.IntVar] = []
    order_energy_dkwh: list[dict[int, int]] = [{} for _ in range(num_o)]
    rejected_notes: list[str] = []

    for o_idx, order in enumerate(req.orders):
        served = model.NewBoolVar(f"served_{o_idx}")
        start_v = model.NewIntVar(min(total_slots - 1, order.earliest_start_slot), total_slots - 1, f"start_{o_idx}")
        due = order.due_slot if order.due_slot is not None else total_slots - 1
        delay_v = model.NewIntVar(0, total_slots, f"delay_{o_idx}")
        model.Add(delay_v >= start_v - due).OnlyEnforceIf(served)
        model.Add(delay_v == 0).OnlyEnforceIf(served.Not())

        order_served.append(served)
        start_vars.append(start_v)
        delay_vars.append(delay_v)

        eligible_vars = []
        for v_idx, veh in enumerate(req.vehicles):
            ok, reason = is_vehicle_order_compatible(req, veh, order)
            if not ok:
                if reason and len(rejected_notes) < 8:
                    rejected_notes.append(f"{order.external_order_id}/{veh.code}: {reason}")
                continue
            req_kwh = estimate_trip_energy_kwh(order, veh)
            var = model.NewBoolVar(f"x_{v_idx}_{o_idx}")
            x[(v_idx, o_idx)] = var
            eligible_vars.append(var)
            order_energy_dkwh[o_idx][v_idx] = max(1, int(round(req_kwh * SCALE)))

        if eligible_vars:
            model.Add(sum(eligible_vars) == served)
        else:
            model.Add(served == 0)

    if any(bool(order_energy_dkwh[o_idx]) for o_idx in range(num_o)):
        model.Add(sum(order_served) >= 1)

    # 2. Charging Variables: p[v, t], z[v, c, t] (explicit charger occupancy when physical chargers exist)
    p: dict[tuple[int, int], cp_model.IntVar] = {}
    z: dict[tuple[int, int, int], cp_model.IntVar] = {}
    is_charging: dict[tuple[int, int], cp_model.IntVar] = {}

    for v_idx, veh in enumerate(req.vehicles):
        vmax = max(0, int(veh.max_charging_power_kw))
        for t in range(total_slots):
            p_var = model.NewIntVar(0, vmax, f"p_{v_idx}_{t}")
            b_var = model.NewBoolVar(f"chg_{v_idx}_{t}")
            p[(v_idx, t)] = p_var
            is_charging[(v_idx, t)] = b_var

            if num_c > 0:
                compat_c_vars = []
                max_c_powers = []
                for c_idx, chg in enumerate(avail_chargers):
                    if is_charger_compatible(veh, chg):
                        zc = model.NewBoolVar(f"z_{v_idx}_{c_idx}_{t}")
                        z[(v_idx, c_idx, t)] = zc
                        compat_c_vars.append(zc)
                        max_c_powers.append(int(min(vmax, chg.max_power_kw)))
                if compat_c_vars:
                    model.Add(sum(compat_c_vars) == b_var)
                    model.Add(p_var <= sum(z[(v_idx, c_idx, t)] * int(min(vmax, avail_chargers[c_idx].max_power_kw)) for c_idx in range(num_c) if (v_idx, c_idx, t) in z))
                    model.Add(p_var >= b_var)
                else:
                    model.Add(b_var == 0)
                    model.Add(p_var == 0)
            else:
                model.Add(p_var <= vmax * b_var)
                model.Add(p_var >= b_var)

    # Non-overlapping charger occupancy sum_v z[v, c, t] <= 1
    for c_idx in range(num_c):
        for t in range(total_slots):
            terms = [z[(v_idx, c_idx, t)] for v_idx in range(num_v) if (v_idx, c_idx, t) in z]
            if terms:
                model.Add(sum(terms) <= 1)

    # 3. Depot Aggregate Power Cap (kW & kVA-limited) per interval t
    peak_kw_var = model.NewIntVar(0, max(0, eff_cap_kw), "peak_kw")
    for t in range(total_slots):
        slot_sum = sum(p[(v_idx, t)] for v_idx in range(num_v))
        model.Add(slot_sum <= eff_cap_kw)
        model.Add(slot_sum <= peak_kw_var)

    # 4. Explicit SoC / Energy Trajectory Variables soc[v, t] (deci-kWh)
    soc_dkwh: dict[tuple[int, int], cp_model.IntVar] = {}
    for v_idx, veh in enumerate(req.vehicles):
        init_dkwh = int(round((veh.current_soc_pct / 100.0) * veh.battery_capacity_kwh * SCALE))
        cap_dkwh = int(round(veh.battery_capacity_kwh * SCALE))
        reserve_dkwh = int(round((req.min_reserve_soc_pct / 100.0) * veh.battery_capacity_kwh * SCALE))
        consumed_total = sum(
            x[(v_idx, o_idx)] * order_energy_dkwh[o_idx][v_idx]
            for o_idx in range(num_o)
            if (v_idx, o_idx) in x
        )

        prev = model.NewIntVar(init_dkwh, init_dkwh, f"soc_init_{v_idx}")
        soc_dkwh[(v_idx, -1)] = prev
        for t in range(total_slots):
            cur = model.NewIntVar(0, cap_dkwh, f"soc_{v_idx}_{t}")
            # Linear charge gain in interval t: p[v,t] * slot_hours * eff * SCALE (integer coeff)
            gain_factor = max(1, int(round(slot_hours * veh.charging_efficiency * SCALE)))
            model.Add(cur == prev + p[(v_idx, t)] * gain_factor)
            soc_dkwh[(v_idx, t)] = cur
            prev = cur

        # End-of-horizon net balance above reserve
        model.Add(prev - consumed_total >= reserve_dkwh)

    # 5. Multi-Objective Function
    energy_cost_terms = []
    distance_terms = []
    delay_terms = []
    unserved_terms = []
    degradation_terms = []

    for o_idx, order in enumerate(req.orders):
        unserved_terms.append((1 - order_served[o_idx]) * weights.unserved_order_penalty * order.priority_weight)
        delay_terms.append(delay_vars[o_idx] * weights.delay_penalty_weight * order.priority_weight)
        for v_idx in range(num_v):
            if (v_idx, o_idx) in x:
                distance_terms.append(x[(v_idx, o_idx)] * int(round(order.distance_km * weights.distance_weight)))

    for t in range(total_slots):
        hour_idx = int(t * slot_hours)
        slot_info = slot_map.get(hour_idx)
        rate = slot_info.rate_per_kwh if slot_info else 8.10
        rate_scaled = int(round(rate * slot_hours * weights.energy_cost_weight))
        for v_idx in range(num_v):
            energy_cost_terms.append(p[(v_idx, t)] * rate_scaled)
            # High-power (>30 kW) degradation proxy
            if req.vehicles[v_idx].max_charging_power_kw > 30:
                degradation_terms.append(is_charging[(v_idx, t)] * weights.degradation_high_power_weight)

    demand_term = peak_kw_var * weights.demand_charge_weight * 10
    model.Minimize(
        sum(energy_cost_terms)
        + demand_term
        + sum(distance_terms)
        + sum(delay_terms)
        + sum(unserved_terms)
        + sum(degradation_terms)
    )

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = req.max_solve_seconds
    raw_status = solver.Solve(model)
    elapsed = round(time.perf_counter() - t0, 4)
    status = _map_status(raw_status)

    if status not in ("OPTIMAL", "FEASIBLE"):
        return OptimizationResult(
            solver_status=status,
            feasible=False,
            solve_time_seconds=elapsed,
            solver_version=solver_version,
            error_message=f"OR-Tools CP-SAT finished with status {status} (no feasible schedule).",
            baseline_metrics=baseline,
            explanations=build_explanation_cards(
                req, status, [], [], baseline, None, None, rejected_notes, [f"Status {status}"]
            ),
        )

    assignments: list[AssignmentOutput] = []
    for o_idx, order in enumerate(req.orders):
        for v_idx, veh in enumerate(req.vehicles):
            var = x.get((v_idx, o_idx))
            if var is not None and solver.Value(var) == 1:
                assignments.append(
                    AssignmentOutput(
                        order_id=order.order_id,
                        external_order_id=order.external_order_id,
                        vehicle_id=veh.vehicle_id,
                        vehicle_code=veh.code,
                        energy_required_kwh=round(order_energy_dkwh[o_idx][v_idx] / SCALE, 2),
                        start_slot=int(solver.Value(start_vars[o_idx])),
                        delay_slots=int(solver.Value(delay_vars[o_idx])),
                        feasible=True,
                    )
                )

    schedules: list[ScheduleOutput] = []
    slot_load: dict[int, float] = defaultdict(float)
    cum_kwh = {v_idx: (v.current_soc_pct / 100.0) * v.battery_capacity_kwh for v_idx, v in enumerate(req.vehicles)}

    for t in range(total_slots):
        hour_idx = int(t * slot_hours)
        slot_info = slot_map.get(hour_idx)
        rate = slot_info.rate_per_kwh if slot_info else 8.10
        cat = slot_info.category if slot_info else "normal"
        for v_idx, veh in enumerate(req.vehicles):
            kw = float(solver.Value(p[(v_idx, t)]))
            if kw > 0:
                c_id = None
                for c_idx in range(num_c):
                    zvar = z.get((v_idx, c_idx, t))
                    if zvar is not None and solver.Value(zvar) == 1:
                        c_id = avail_chargers[c_idx].charger_id
                        break
                slot_load[t] += kw
                grid_kwh = kw * slot_hours
                cum_kwh[v_idx] = min(veh.battery_capacity_kwh, cum_kwh[v_idx] + grid_kwh * veh.charging_efficiency)
                target_soc = round(100.0 * cum_kwh[v_idx] / max(0.1, veh.battery_capacity_kwh), 1)
                schedules.append(
                    ScheduleOutput(
                        vehicle_id=veh.vehicle_id,
                        vehicle_code=veh.code,
                        charger_id=c_id,
                        slot_hour=t,
                        allocated_power_kw=kw,
                        target_soc_pct=min(100.0, target_soc),
                        tariff_category=cat,
                        energy_cost_inr=round(grid_kwh * rate, 2),
                    )
                )

    is_valid, violations = validate_solution(req, assignments, schedules)
    if not is_valid:
        return OptimizationResult(
            solver_status="INFEASIBLE",
            feasible=False,
            solve_time_seconds=elapsed,
            solver_version=solver_version,
            error_message="; ".join(violations),
            baseline_metrics=baseline,
            explanations=build_explanation_cards(
                req, "INFEASIBLE", assignments, schedules, baseline, None, None, rejected_notes, violations
            ),
        )

    opt_energy_kwh = round(sum(s.allocated_power_kw * slot_hours for s in schedules), 2)
    opt_energy_cost = round(sum(s.energy_cost_inr for s in schedules), 2)
    served_count = len(assignments)
    served_order_ids = {a.order_id for a in assignments}
    dist_cost = round(sum(o.distance_km for o in req.orders if o.order_id in served_order_ids) * 2.5, 2)
    opt_operating_cost = round(opt_energy_cost + dist_cost, 2)
    opt_peak_kw = round(max(slot_load.values(), default=0.0), 2)
    opt_peak_kva = round(opt_peak_kw / req.power_factor, 2)
    used_vehicles = len({a.vehicle_id for a in assignments})
    total_delay_slots = sum(a.delay_slots for a in assignments)
    demand_charge_est = round(opt_peak_kw * (slot_map[0].demand_charge_per_kw if 0 in slot_map else 0.0), 2)

    breakdown = ObjectiveBreakdown(
        energy_cost_inr=opt_energy_cost,
        demand_charge_inr=demand_charge_est,
        delivery_delay_cost=float(total_delay_slots * weights.delay_penalty_weight),
        distance_cost=dist_cost,
        degradation_proxy_cost=float(len(schedules) * weights.degradation_high_power_weight),
        unserved_penalty=float((num_o - served_count) * weights.unserved_order_penalty),
        total_weighted_score=round(solver.ObjectiveValue(), 2),
    )

    max_ch_slots = max(1, (num_c if num_c > 0 else num_v) * total_slots)
    optimized = ScenarioMetricOutput(
        scenario_type="optimized",
        operating_cost=opt_operating_cost,
        energy_cost=opt_energy_cost,
        peak_demand_kw=opt_peak_kw,
        peak_apparent_kva=opt_peak_kva,
        total_energy_kwh=opt_energy_kwh,
        cost_per_delivery=round(opt_operating_cost / served_count, 2) if served_count > 0 else 0.0,
        fleet_utilization_pct=round(100.0 * used_vehicles / max(1, num_v), 2),
        delivery_completion_pct=round(100.0 * served_count / max(1, num_o), 2),
        charger_utilization_pct=round(100.0 * len(schedules) / max_ch_slots, 2),
        total_delay_slots=total_delay_slots,
        workload_order_count=num_o,
    )

    explanations = build_explanation_cards(
        req, status, assignments, schedules, baseline, optimized, breakdown, rejected_notes, []
    )
    return OptimizationResult(
        solver_status=status,
        feasible=True,
        solve_time_seconds=elapsed,
        solver_version=solver_version,
        assignments=assignments,
        schedules=schedules,
        baseline_metrics=baseline,
        optimized_metrics=optimized,
        objective_breakdown=breakdown,
        explanations=explanations,
    )
