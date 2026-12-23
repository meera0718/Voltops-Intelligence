import { apiClient, DEMO_MODE_ENABLED } from "./api-client";
import { useDashboardStore } from "@/stores/dashboard-store";
import type { ApiEnvelope, Vehicle } from "@/types";

export const fleetService = {
  async listVehicles(depotId?: string): Promise<ApiEnvelope<Vehicle[]>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<Vehicle[]>>("/vehicles", {
        params: depotId && depotId !== "all" ? { depot_id: depotId } : undefined,
      });
      return res.data;
    }
    const all = useDashboardStore.getState().vehicles;
    const filtered = depotId && depotId !== "all" ? all.filter((v) => v.depotId === depotId) : all;
    return {
      data: filtered,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
      notice: "Demo fleet inventory & simulated telemetry.",
    };
  },

  async getVehicleById(vehicleId: string): Promise<ApiEnvelope<Vehicle | null>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<Vehicle>>(`/vehicles/${vehicleId}`);
      return res.data;
    }
    const vehicle = useDashboardStore.getState().vehicles.find((v) => v.id === vehicleId) ?? null;
    return {
      data: vehicle,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },
};
