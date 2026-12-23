"""Generate audit-grade decision explanations strictly from solver outputs."""
from __future__ import annotations

from collections import Counter

from models.optimization_types import (
    AssignmentOutput,
    ExplanationCard,
    OptimizationRequest,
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
                    f"with {len(req.vehicles)} vehicles, {len(req.orders)} orders, and "
                    f"{req.depot_power_cap_kw:.1f} kW power cap."
                ),
                entity_ref=req.depot_code,
                metrics_detail="; ".join(violations) if violations else "Check vehicle energy reserves, power cap, or charger capacity.",
                severity="critical" if solver_status in ("INFEASIBLE", "ERROR") else "warning",
            )
        )
        return cards

    cards.append(
        ExplanationCard(
            category="assignment",
            title=f"Dispatched {len(assignments)}/{len(req.orders)} Orders via OR-Tools CP-SAT",
            summary=(
                f"Solver status {solver_status}: allocated {len({a.vehicle_id for a in assignments})} "
                f"compatible EVs in region {req.depot_region_code or 'N/A'} while keeping every vehicle "
                f"above {req.min_reserve_soc_pct:.0f}% reserve SoC."
            ),
            entity_ref=req.depot_code,
            metrics_detail=f"Completion: {optimized.delivery_completion_pct:.1f}% | Fleet Util: {optimized.fleet_utilization_pct:.1f}%",
            severity="success",
        )
    )

    if schedules:
        cat_counts = Counter(s.tariff_category for s in schedules)
        top_cat, top_slots = cat_counts.most_common(1)[0]
        cards.append(
            ExplanationCard(
                category="tariff",
                title=f"Tariff-Aware Charging Shift ({top_cat} Priority)",
                summary=(
                    f"Scheduled {len(schedules)} vehicle-hour charging slots totaling "
                    f"{optimized.total_energy_kwh:.1f} kWh; {top_slots} slots placed in {top_cat} windows."
                ),
                entity_ref=req.depot_code,
                metrics_detail=(
                    f"Optimized Energy Cost: {optimized.energy_cost:.2f} | "
                    f"Peak Demand: {optimized.peak_demand_kw:.1f} kW vs {req.depot_power_cap_kw:.1f} kW cap"
                ),
                severity="info",
            )
        )

    if baseline is not None:
        cost_delta = baseline.operating_cost - optimized.operating_cost
        peak_delta = baseline.peak_demand_kw - optimized.peak_demand_kw
        cards.append(
            ExplanationCard(
                category="power_cap",
                title="Same-Workload Baseline vs Optimized Comparison",
                summary=(
                    f"Evaluated on {len(req.orders)} orders under identical {req.depot_power_cap_kw:.1f} kW cap: "
                    f"cost delta {cost_delta:+.2f}, peak demand delta {peak_delta:+.1f} kW."
                ),
                entity_ref=req.depot_code,
                metrics_detail=(
                    f"Baseline={baseline.operating_cost:.2f} ({baseline.peak_demand_kw:.1f} kW) vs "
                    f"Optimized={optimized.operating_cost:.2f} ({optimized.peak_demand_kw:.1f} kW)"
                ),
                severity="success" if cost_delta >= 0 else "info",
            )
        )

    return cards
