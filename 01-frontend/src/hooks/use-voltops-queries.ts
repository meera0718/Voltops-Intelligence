import { useQuery } from "@tanstack/react-query";
import { analyticsService } from "@/services/analytics-service";
import { chargingService } from "@/services/charging-service";
import { depotService } from "@/services/depot-service";
import { dispatchService } from "@/services/dispatch-service";
import { energyService } from "@/services/energy-service";
import { fleetService } from "@/services/fleet-service";
import { optimizationService } from "@/services/optimization-service";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";

export function useVehiclesQuery(depotId?: string) {
  const version = useDashboardStore((s) => s.vehicles);
  return useQuery({
    queryKey: ["vehicles", depotId ?? "all", version.length, version.map((v) => `${v.id}:${v.status}:${v.currentSocPct}`).join(",")],
    queryFn: () => fleetService.listVehicles(depotId),
  });
}

export function useOrdersQuery(depotId?: string) {
  const orders = useDashboardStore((s) => s.orders);
  return useQuery({
    queryKey: ["orders", depotId ?? "all", orders.length, orders.map((o) => `${o.id}:${o.status}:${o.assignedVehicleId}`).join(",")],
    queryFn: () => dispatchService.listOrders(depotId),
  });
}

export function useDepotsQuery(organizationId?: string) {
  const depots = useDepotStore((s) => s.depots);
  return useQuery({
    queryKey: ["depots", organizationId ?? "all", depots.map((d) => `${d.id}:${d.currentPowerKw}:${d.powerLimitKw}`).join(",")],
    queryFn: () => depotService.listDepots(organizationId),
  });
}

export function useChargersQuery(depotId?: string) {
  const chargers = useDashboardStore((s) => s.chargers);
  return useQuery({
    queryKey: ["chargers", depotId ?? "all", chargers.map((c) => `${c.id}:${c.status}:${c.currentOutputKw}`).join(",")],
    queryFn: () => depotService.listChargers(depotId),
  });
}

export function useChargingSessionsQuery(depotId?: string) {
  const sessions = useDashboardStore((s) => s.chargingSessions);
  return useQuery({
    queryKey: ["charging-sessions", depotId ?? "all", sessions.length, sessions.map((s) => `${s.id}:${s.status}`).join(",")],
    queryFn: () => chargingService.listSessions(depotId),
  });
}

export function useEnergySummaryQuery(depotId: string) {
  const depots = useDepotStore((s) => s.depots);
  const tariffs = useDashboardStore((s) => s.tariffs);
  return useQuery({
    queryKey: ["energy-summary", depotId, depots.map((d) => `${d.id}:${d.currentPowerKw}:${d.powerLimitKw}`).join(","), tariffs.length],
    queryFn: () => energyService.getConsumptionSummary(depotId),
  });
}

export function useTariffsQuery() {
  const tariffs = useDashboardStore((s) => s.tariffs);
  return useQuery({
    queryKey: ["tariffs", tariffs.length],
    queryFn: () => energyService.listTariffs(),
  });
}

export function useOptimizationRunsQuery(depotId?: string) {
  const runs = useDashboardStore((s) => s.optimizationRuns);
  return useQuery({
    queryKey: ["optimization-runs", depotId ?? "all", runs.length],
    queryFn: () => optimizationService.listRuns(depotId),
  });
}

export function useAnalyticsQuery(depotId: string) {
  return useQuery({
    queryKey: ["analytics", depotId],
    queryFn: () => analyticsService.getAnalytics(depotId),
  });
}
