export type ChargingSessionStatus = "active" | "scheduled" | "waiting" | "completed" | "interrupted";

export interface ChargingSession {
  id: string;
  depotId: string;
  vehicleId: string;
  chargerId: string;
  status: ChargingSessionStatus;
  scheduleType: "executed" | "proposed";
  startTime: string;
  endTime: string;
  allocatedPowerKw: number;
  apparentPowerKva: number;
  energyDeliveredKwh: number;
  startSocPct: number;
  currentSocPct: number;
  targetSocPct: number;
  estimatedCostUsd: number;
  tariffPeriodName: string;
}
