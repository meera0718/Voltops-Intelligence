export interface ChargingBay {
  id: string;
  label: string;
  chargerId: string | null;
  status: "occupied" | "available" | "out_of_service";
  vehicleId: string | null;
}

export interface Depot {
  id: string;
  code: string;
  name: string;
  address: string;
  city: string;
  organizationId: string;
  lat: number;
  lng: number;
  isSimulatedCoordinate: boolean;
  totalBays: number;
  totalChargers: number;
  powerLimitKw: number;
  transformerCapacityKva: number;
  powerFactor: number;
  currentPowerKw: number;
  apparentPowerKva: number;
  todayEnergyKwh: number;
  todayEnergyCostUsd: number;
  bessCapacityKwh: number;
  bessSocPct: number;
  bays: ChargingBay[];
}
