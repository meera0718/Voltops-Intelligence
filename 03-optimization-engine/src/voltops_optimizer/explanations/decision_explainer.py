"""Audit-grade solver explainability card generator."""
from __future__ import annotations

from collections import Counter

from voltops_optimizer.models.inputs import OptimizationRequest
from voltops_optimizer.models.outputs import (
    AssignmentOutput,
    ExplanationCard,
    ObjectiveBreakdown,
    ScenarioMetricOutput,
    ScheduleOutput,
    SolverStatus,
)


def build_explanation_cards(
    req: OptimizationRequest,
    solver_status: SolverStatus,
    assignments: list[AssignmentOutput],
    schedules: list[ScheduleOutput],
    baseline: ScenarioMetricOutput | None,
    optimized: ScenarioMetricOutput | None,
    breakdown: ObjectiveBreakdown | None,
    rejected_notes: list[str],
    violations: list[str],
) -> list[ExplanationCard]:
    cards: list[ExplanationCard] = []

    if solver_status in ("INFEASIBLE", "ERROR", "UNKNOWN") or not optimized:
        cards.append(
            ExplanationCard(
                category="feasibility",
                title=f"Optimization Run {solver_status}",
                summary=(
                    f"Solver returned status {solver_status} for depot {req.depot_code} "
                    f"({len(req.vehicles)} EVs, {len(req.orders)} orders, cap {req.depot_power_cap_kw:.1f} kW)."
                ),
                entity_ref=req.depot_code,
                metrics_detail="; ".join(violations or rejected_notes) or "Check battery reserves, charger power, or depot kW cap.",
                severity="critical" if solver_status in ("INFEASIBLE", "ERROR") else "warning",
            )
        )
        return cards

    used_v = {a.vehicle_id for a in assignments}
    idle_v = [v.code for v in req.vehicles if v.vehicle_id not in used_v][:3]
    cards.append(
        ExplanationCard(
            category="assignment",
            title=f"Selected {len(used_v)}/{len(req.vehicles)} EVs for {len(assignments)}/{len(req.orders)} Orders",
            summary=(
                f"OR-Tools CP-SAT ({solver_status}) assigned {len(assignments)} orders to {len(used_v)} eligible EVs "
                f"in region {req.depot_region_code or 'N/A'}. Unselected EVs: {', '.join(idle_v) if idle_v else 'None'}. "
                + (f"Ineligible pairs excluded: {rejected_notes[0]}" if rejected_notes else "All pairs passed eligibility checks.")
            ),
            entity_ref=req.depot_code,
            metrics_detail=(
                f"Completion: {optimized.delivery_completion_pct:.1f}% | "
                f"Fleet Util: {optimized.fleet_utilization_pct:.1f}% | Delay slots: {optimized.total_delay_slots}"
            ),
            severity="success",
        )
    )

    if schedules:
        cat_counts = Counter(s.tariff_category for s in schedules)
        top_cat, top_slots = cat_counts.most_common(1)[0]
        avg_dep_soc = round(sum(s.target_soc_pct for s in schedules) / len(schedules), 1)
        cards.append(
            ExplanationCard(
                category="tariff",
                title=f"Charging & SoC Schedule ({top_cat} Priority, Avg Target {avg_dep_soc}%)",
                summary=(
                    f"Scheduled {len(schedules)} charger-interval slots totaling {optimized.total_energy_kwh:.1f} kWh "
                    f"across {req.interval_minutes}-minute intervals; {top_slots} slots allocated in {top_cat} periods."
                ),
                entity_ref=req.depot_code,
                metrics_detail=(
                    f"Peak Active: {optimized.peak_demand_kw:.1f} kW ({optimized.peak_apparent_kva:.1f} kVA @ PF {req.power_factor:.2f}) | "
                    f"Energy Cost: {optimized.energy_cost:.2f} INR"
                ),
                severity="info",
            )
        )

    if breakdown is not None and baseline is not None:
        cost_delta = baseline.operating_cost - optimized.operating_cost
        peak_delta = baseline.peak_demand_kw - optimized.peak_demand_kw
        cards.append(
            ExplanationCard(
                category="power_cap",
                title="Workload-Matched Baseline vs Optimized Comparison & Objective Breakdown",
                summary=(
                    f"Same {len(req.orders)}-order workload: cost delta {cost_delta:+.2f} INR, "
                    f"peak demand delta {peak_delta:+.1f} kW. Objective breakdown — Energy: {breakdown.energy_cost_inr:.2f}, "
                    f"Demand: {breakdown.demand_charge_inr:.2f}, Distance: {breakdown.distance_cost:.2f}, Delay: {breakdown.delivery_delay_cost:.2f}."
                ),
                entity_ref=req.depot_code,
                metrics_detail=(
                    f"Baseline={baseline.operating_cost:.2f} INR ({baseline.peak_demand_kw:.1f} kW) vs "
                    f"Optimized={optimized.operating_cost:.2f} INR ({optimized.peak_demand_kw:.1f} kW)"
                ),
                severity="success" if cost_delta >= 0 else "info",
            )
        )

    return cards
