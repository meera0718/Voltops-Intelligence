import { apiClient, DEMO_MODE_ENABLED } from "./api-client";
import { useDashboardStore } from "@/stores/dashboard-store";
import type { ApiEnvelope, DeliveryOrder } from "@/types";

export const dispatchService = {
  async listOrders(depotId?: string): Promise<ApiEnvelope<DeliveryOrder[]>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<DeliveryOrder[]>>("/orders", {
        params: depotId && depotId !== "all" ? { depot_id: depotId } : undefined,
      });
      return res.data;
    }
    const all = useDashboardStore.getState().orders;
    const filtered = depotId && depotId !== "all" ? all.filter((o) => o.depotId === depotId) : all;
    return {
      data: filtered,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },
};
