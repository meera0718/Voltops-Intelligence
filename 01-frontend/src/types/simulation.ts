export type SimulationStatus = "idle" | "running" | "paused" | "completed";

export type DisruptionType =
  | "vehicle_breakdown"
  | "charger_failure"
  | "rush_order"
  | "traffic_increase"
  | "depot_power_cap_drop"
  | "tariff_spike";

export interface SimulationSnapshot {
  id: string;
  name: string;
  depotId: string;
  status: SimulationStatus;
  speedMultiplier: 1 | 2 | 5 | 10;
  simulatedClock: string;
  elapsedMinutes: number;
  activeVehiclesCount: number;
  chargingVehiclesCount: number;
  depotLoadKw: number;
  depotPowerCapKw: number;
  completedDeliveries: number;
  totalDeliveries: number;
  avgFleetSocPct: number;
  isSimulated: true;
}

export interface SimulationHistoryRecord {
  id: string;
  name: string;
  depotId: string;
  createdAt: string;
  durationHours: number;
  disruptionInjected: string | null;
  completionRatePct: number;
  peakDepotLoadKw: number;
  estimatedEnergyCostUsd: number;
  isSimulated: true;
}

export interface ChaosDisruptionResult {
  id: string;
  disruptionType: DisruptionType;
  targetLabel: string;
  injectedAt: string;
  depotId: string;
  originalPlanSummary: {
    assignedOrders: number;
    onTimeRatePct: number;
    estimatedCostUsd: number;
    peakLoadKw: number;
  };
  updatedPlanSummary: {
    assignedOrders: number;
    onTimeRatePct: number;
    estimatedCostUsd: number;
    peakLoadKw: number;
  };
  reassignedVehicles: { orderNumber: string; fromVehicle: string; toVehicle: string; reason: string }[];
  revisedChargingSlots: { vehicleCode: string; chargerCode: string; window: string; powerKw: number }[];
  recoveryTimeMinutes: number;
  additionalCostUsd: number;
  deliveryImpactSummary: string;
  isSimulated: true;
}
