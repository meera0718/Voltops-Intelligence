export type OptimizationObjective =
  | "minimize_energy_cost"
  | "minimize_demand_cost"
  | "minimize_delivery_delay"
  | "minimize_distance"
  | "reduce_battery_degradation"
  | "balanced";

export type OptimizationRunStatus = "queued" | "running" | "completed" | "infeasible" | "failed";

export interface OptimizationConfig {
  organizationId: string;
  depotId: string;
  planningHorizonHours: number;
  depotPowerCapKw: number;
  objective: OptimizationObjective;
  includeBaselineComparison: boolean;
  workloadOrderIds: string[];
}

export interface ProposedAssignment {
  orderId: string;
  orderNumber: string;
  vehicleId: string;
  vehicleCode: string;
  estimatedDeparture: string;
  estimatedArrival: string;
  energyRequiredKwh: number;
  feasible: boolean;
}

export interface ProposedChargingSlot {
  vehicleId: string;
  vehicleCode: string;
  chargerId: string;
  chargerCode: string;
  startTime: string;
  endTime: string;
  allocatedPowerKw: number;
  targetSocPct: number;
  tariffCategory: string;
}

export interface DecisionExplanation {
  id: string;
  category:
    | "vehicle_selected"
    | "vehicle_rejected"
    | "charging_window"
    | "charger_allocated"
    | "energy_feasibility"
    | "power_cap"
    | "tariff_cost"
    | "constraint_violation";
  title: string;
  summary: string;
  entityRef: string;
  metricsDetail: string;
  severity: "info" | "success" | "warning" | "violation";
  isDemoGenerated: boolean;
}

export interface OptimizationComparisonMetrics {
  baselineOperatingCostUsd: number;
  optimizedOperatingCostUsd: number;
  baselineEnergyCostUsd: number;
  optimizedEnergyCostUsd: number;
  baselinePeakPowerKw: number;
  optimizedPeakPowerKw: number;
  baselineCostPerDeliveryUsd: number;
  optimizedCostPerDeliveryUsd: number;
  baselineEnergyKwh: number;
  optimizedEnergyKwh: number;
  baselineFleetUtilizationPct: number;
  optimizedFleetUtilizationPct: number;
  baselineDeliveryCompletionPct: number;
  optimizedDeliveryCompletionPct: number;
  baselineChargerUtilizationPct: number;
  optimizedChargerUtilizationPct: number;
  sharedWorkloadOrderCount: number;
}

export interface OptimizationRun {
  id: string;
  name: string;
  createdAt: string;
  organizationId: string;
  depotId: string;
  planningHorizonHours: number;
  depotPowerCapKw: number;
  objective: OptimizationObjective;
  status: OptimizationRunStatus;
  validationStatus: "DEMO_SIMULATED" | "BACKEND_VALIDATED" | "INFEASIBLE";
  feasible: boolean;
  solveTimeSeconds: number;
  estimatedEnergyCostUsd: number;
  expectedPeakDemandKw: number;
  deliveryCompletionPct: number;
  proposedAssignments: ProposedAssignment[];
  proposedChargingSlots: ProposedChargingSlot[];
  depotLoadForecast: { hourLabel: string; baselineKw: number; proposedKw: number; capKw: number }[];
  explanations: DecisionExplanation[];
  comparison: OptimizationComparisonMetrics;
}
