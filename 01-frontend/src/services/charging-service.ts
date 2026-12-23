import { apiClient, DEMO_MODE_ENABLED } from "./api-client";
import { useDashboardStore } from "@/stores/dashboard-store";
import type { ApiEnvelope, ChargingSession } from "@/types";

export const chargingService = {
  async listSessions(depotId?: string): Promise<ApiEnvelope<ChargingSession[]>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<ChargingSession[]>>("/charging/sessions", {
        params: depotId && depotId !== "all" ? { depot_id: depotId } : undefined,
      });
      return res.data;
    }
    const all = useDashboardStore.getState().chargingSessions;
    const filtered = depotId && depotId !== "all" ? all.filter((s) => s.depotId === depotId) : all;
    return {
      data: filtered,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },
};
