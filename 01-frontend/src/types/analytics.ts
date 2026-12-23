export interface AnalyticsTimePoint {
  dateLabel: string;
  fleetUtilizationPct: number;
  energyConsumptionKwh: number;
  chargerUtilizationPct: number;
  energyCostUsd: number;
  depotPeakPowerKw: number;
  costPerDeliveryUsd: number;
  deliveryCompletionPct: number;
  onTimeDeliveryPct: number;
  baselineCostUsd: number;
  optimizedCostUsd: number;
}

export interface AnalyticsSnapshot {
  depotId: string;
  periodLabel: string;
  isDemoData: boolean;
  series: AnalyticsTimePoint[];
}
