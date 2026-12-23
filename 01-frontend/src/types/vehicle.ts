export type VehicleCategory =
  | "two_wheeler"
  | "three_wheeler"
  | "car"
  | "van"
  | "commercial";

export type VehicleStatus =
  | "available"
  | "in_transit"
  | "charging"
  | "maintenance"
  | "offline";

export interface VehicleTelemetryPoint {
  lat: number;
  lng: number;
  headingDeg: number;
  speedKmh: number;
  isSimulated: boolean;
  updatedAt: string;
}

export interface VehicleMaintenanceRecord {
  id: string;
  date: string;
  type: string;
  notes: string;
  costUsd: number;
  status: "completed" | "scheduled";
}

export interface Vehicle {
  id: string;
  code: string;
  name: string;
  licensePlate: string;
  category: VehicleCategory;
  status: VehicleStatus;
  depotId: string;
  organizationId: string;
  batteryCapacityKwh: number;
  currentSocPct: number;
  targetSocPct: number;
  batteryHealthPct: number;
  efficiencyKwhPerKm: number;
  payloadCapacityKg: number;
  maxChargingPowerKw: number;
  connectorType: "CCS2" | "Type2" | "GB/T" | "Swap/AC";
  assignedOrderId: string | null;
  activeChargingSessionId: string | null;
  etaMinutes: number | null;
  remainingDistanceKm: number | null;
  estimatedEnergyRequiredKwh: number | null;
  energyFeasible: boolean;
  odometerKm: number;
  telemetry: VehicleTelemetryPoint;
  maintenanceHistory: VehicleMaintenanceRecord[];
}
