import { apiClient, DEMO_MODE_ENABLED } from "./api-client";
import { buildDemoLoadProfile } from "./demo-data";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import type { ApiEnvelope, EnergyConsumptionSummary, TariffPeriod } from "@/types";

export const energyService = {
  async getConsumptionSummary(depotId: string): Promise<ApiEnvelope<EnergyConsumptionSummary>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<EnergyConsumptionSummary>>("/energy/consumption", {
        params: { depot_id: depotId },
      });
      return res.data;
    }
    const depots = useDepotStore.getState().depots;
    const depot = depots.find((d) => d.id === depotId) ?? depots[0];
    const tariffs = useDashboardStore.getState().tariffs;
    const profile = buildDemoLoadProfile(depot);
    const peakKw = Math.max(...profile.map((p) => p.activePowerKw), depot.currentPowerKw);
    const peakKva = Number((peakKw / depot.powerFactor).toFixed(1));
    return {
      data: {
        depotId: depot.id,
        date: "2026-12-22",
        currentLoadKw: depot.currentPowerKw,
        apparentLoadKva: depot.apparentPowerKva,
        powerCapKw: depot.powerLimitKw,
        peakDemandKw: peakKw,
        peakDemandKva: peakKva,
        totalEnergyKwh: depot.todayEnergyKwh,
        totalCostUsd: depot.todayEnergyCostUsd,
        activeTariffPeriod: tariffs[2] ?? tariffs[0],
        loadProfile: profile,
      },
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },

  async listTariffs(): Promise<ApiEnvelope<TariffPeriod[]>> {
    if (!DEMO_MODE_ENABLED) {
      const res = await apiClient.get<ApiEnvelope<TariffPeriod[]>>("/energy/tariffs");
      return res.data;
    }
    return {
      data: useDashboardStore.getState().tariffs,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },
};
