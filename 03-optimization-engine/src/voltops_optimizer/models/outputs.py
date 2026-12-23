"""Typed output contracts for the VoltOps OR-Tools CP-SAT optimization engine."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

SolverStatus = Literal["OPTIMAL", "FEASIBLE", "INFEASIBLE", "TIME_LIMIT", "UNKNOWN", "ERROR"]


@dataclass
class AssignmentOutput:
    order_id: str
    external_order_id: str
    vehicle_id: str
    vehicle_code: str
    energy_required_kwh: float
    start_slot: int = 0
    delay_slots: int = 0
    feasible: bool = True


@dataclass
class ScheduleOutput:
    vehicle_id: str
    vehicle_code: str
    charger_id: str | None
    slot_hour: int
    allocated_power_kw: float
    target_soc_pct: float
    tariff_category: str
    energy_cost_inr: float


@dataclass
class ObjectiveBreakdown:
    energy_cost_inr: float
    demand_charge_inr: float
    delivery_delay_cost: float
    distance_cost: float
    degradation_proxy_cost: float
    unserved_penalty: float
    total_weighted_score: float


@dataclass
class ScenarioMetricOutput:
    scenario_type: Literal["baseline", "optimized"]
    operating_cost: float
    energy_cost: float
    peak_demand_kw: float
    peak_apparent_kva: float
    total_energy_kwh: float
    cost_per_delivery: float
    fleet_utilization_pct: float
    delivery_completion_pct: float
    charger_utilization_pct: float
    total_delay_slots: int
    workload_order_count: int


@dataclass
class ExplanationCard:
    category: str
    title: str
    summary: str
    entity_ref: str
    metrics_detail: str
    severity: Literal["info", "success", "warning", "critical"]


@dataclass
class OptimizationResult:
    solver_status: SolverStatus
    feasible: bool
    solve_time_seconds: float
    solver_version: str
    error_message: str | None = None
    assignments: list[AssignmentOutput] = field(default_factory=list)
    schedules: list[ScheduleOutput] = field(default_factory=list)
    baseline_metrics: ScenarioMetricOutput | None = None
    optimized_metrics: ScenarioMetricOutput | None = None
    objective_breakdown: ObjectiveBreakdown | None = None
    explanations: list[ExplanationCard] = field(default_factory=list)
