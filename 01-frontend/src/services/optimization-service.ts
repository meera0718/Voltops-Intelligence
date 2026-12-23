import { apiClient, DEMO_MODE_ENABLED } from "./api-client";
import { useDashboardStore } from "@/stores/dashboard-store";
import type { ApiEnvelope, OptimizationConfig, OptimizationRun } from "@/types";

export const optimizationService = {
  async listRuns(depotId?: string): Promise<ApiEnvelope<OptimizationRun[]>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<OptimizationRun[]>>("/optimization", {
        params: depotId && depotId !== "all" ? { depot_id: depotId } : undefined,
      });
      return res.data;
    }
    const all = useDashboardStore.getState().optimizationRuns;
    const filtered = depotId && depotId !== "all" ? all.filter((r) => r.depotId === depotId) : all;
    return {
      data: filtered,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },

  async getRunById(runId: string): Promise<ApiEnvelope<OptimizationRun | null>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<OptimizationRun>>(`/optimization/${runId}`);
      return res.data;
    }
    const run = useDashboardStore.getState().optimizationRuns.find((r) => r.id === runId) ?? null;
    return {
      data: run,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },

  async triggerOptimization(config: OptimizationConfig): Promise<ApiEnvelope<OptimizationRun>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.post<ApiEnvelope<OptimizationRun>>("/optimization", config);
      return res.data;
    }
    const run = useDashboardStore.getState().runDemoOptimization(config);
    return {
      data: run,
      origin: "SIMULATED",
      timestamp: new Date().toISOString(),
      notice: "Produced by frontend demo adapter. Not validated by OR-Tools backend.",
    };
  },
};
