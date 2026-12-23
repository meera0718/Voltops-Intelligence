import { apiClient, DEMO_MODE_ENABLED } from "./api-client";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import type { ApiEnvelope, Charger, Depot } from "@/types";

export const depotService = {
  async listDepots(organizationId?: string): Promise<ApiEnvelope<Depot[]>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<Depot[]>>("/depots", {
        params: organizationId ? { organization_id: organizationId } : undefined,
      });
      return res.data;
    }
    const all = useDepotStore.getState().depots;
    const filtered = organizationId ? all.filter((d) => d.organizationId === organizationId) : all;
    return {
      data: filtered,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },

  async listChargers(depotId?: string): Promise<ApiEnvelope<Charger[]>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<Charger[]>>("/chargers", {
        params: depotId && depotId !== "all" ? { depot_id: depotId } : undefined,
      });
      return res.data;
    }
    const all = useDashboardStore.getState().chargers;
    const filtered = depotId && depotId !== "all" ? all.filter((c) => c.depotId === depotId) : all;
    return {
      data: filtered,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },
};
