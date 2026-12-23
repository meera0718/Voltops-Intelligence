export type ChargerStatus = "available" | "charging" | "reserved" | "faulted" | "offline";

export interface Charger {
  id: string;
  code: string;
  name: string;
  depotId: string;
  bayId: string;
  connectorType: "CCS2" | "Type2" | "GB/T";
  maxPowerKw: number;
  currentOutputKw: number;
  apparentOutputKva: number;
  status: ChargerStatus;
  activeVehicleId: string | null;
  activeSessionId: string | null;
  firmwareVersion: string;
  lastHeartbeatAt: string;
}
