export interface TariffPeriod {
  id: string;
  name: string;
  category: "Off-Peak" | "Mid-Peak" | "On-Peak" | "Super-Peak";
  startHour: number;
  endHour: number;
  ratePerKwh: number;
  demandChargePerKw: number;
  currency: string;
  unit: "kWh";
  effectiveFrom: string;
  effectiveTo: string;
}

export interface DepotLoadPoint {
  timestamp: string;
  hourLabel: string;
  activePowerKw: number;
  apparentPowerKva: number;
  powerCapKw: number;
  energyKwh: number;
  costUsd: number;
  tariffCategory: TariffPeriod["category"];
}

export interface EnergyConsumptionSummary {
  depotId: string;
  date: string;
  currentLoadKw: number;
  apparentLoadKva: number;
  powerCapKw: number;
  peakDemandKw: number;
  peakDemandKva: number;
  totalEnergyKwh: number;
  totalCostUsd: number;
  activeTariffPeriod: TariffPeriod;
  loadProfile: DepotLoadPoint[];
}
