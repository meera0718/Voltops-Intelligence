import { apiClient, DEMO_MODE_ENABLED } from "./api-client";
import { buildDemoAnalytics } from "./demo-data";
import type { AnalyticsSnapshot, ApiEnvelope } from "@/types";

export const analyticsService = {
  async getAnalytics(depotId: string): Promise<ApiEnvelope<AnalyticsSnapshot>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<AnalyticsSnapshot>>("/analytics", {
        params: { depot_id: depotId },
      });
      return res.data;
    }
    return {
      data: buildDemoAnalytics(depotId),
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },
};
