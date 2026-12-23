import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  backendAnalyticsService,
  type DashboardFilterParams,
} from "@/services/backend-analytics-service";
import { useAuthStore } from "@/stores/auth-store";

export function useBackendOverviewQuery(params?: DashboardFilterParams) {
  return useQuery({
    queryKey: ["backend", "overview", params],
    queryFn: () => backendAnalyticsService.getOverview(params),
    retry: false,
  });
}

export function useBackendFleetOperationsQuery(params?: DashboardFilterParams) {
  return useQuery({
    queryKey: ["backend", "fleet-operations", params],
    queryFn: () => backendAnalyticsService.getFleetOperations(params),
    retry: false,
  });
}

export function useBackendDepotEnergyQuery(params?: DashboardFilterParams) {
  return useQuery({
    queryKey: ["backend", "depot-energy", params],
    queryFn: () => backendAnalyticsService.getDepotEnergy(params),
    retry: false,
  });
}

export function useBackendOptimizationRoiQuery(params?: DashboardFilterParams) {
  return useQuery({
    queryKey: ["backend", "optimization-roi", params],
    queryFn: () => backendAnalyticsService.getOptimizationRoi(params),
    retry: false,
  });
}

export function useBackendHourlyEnergyQuery(params?: DashboardFilterParams) {
  return useQuery({
    queryKey: ["backend", "energy-hourly", params],
    queryFn: () => backendAnalyticsService.getHourlyEnergy(params),
    retry: false,
  });
}

export function useBackendDailyEnergyQuery(params?: DashboardFilterParams) {
  return useQuery({
    queryKey: ["backend", "energy-daily", params],
    queryFn: () => backendAnalyticsService.getDailyEnergy(params),
    retry: false,
  });
}

export function useBackendVehicleInventoryQuery(params?: DashboardFilterParams) {
  return useQuery({
    queryKey: ["backend", "vehicle-inventory", params],
    queryFn: () => backendAnalyticsService.getVehicleInventory(params),
    retry: false,
  });
}

export function useBackendChargingSessionsQuery(params?: DashboardFilterParams) {
  return useQuery({
    queryKey: ["backend", "charging-sessions", params],
    queryFn: () => backendAnalyticsService.getChargingSessions(params),
    retry: false,
  });
}

export function useBackendDatasetsQuery() {
  return useQuery({
    queryKey: ["backend", "datasets"],
    queryFn: () => backendAnalyticsService.getDatasets(),
    retry: false,
  });
}

export function useRefreshAggregatesMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => backendAnalyticsService.refreshAggregates(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["backend"] });
    },
  });
}

export function useBackendDepotsQuery() {
  const hasToken = Boolean(useAuthStore((s) => s.accessToken));
  return useQuery({
    queryKey: ["backend", "depots"],
    queryFn: () => backendAnalyticsService.getDepots(),
    enabled: hasToken,
    retry: false,
  });
}

export function useBackendTariffsQuery() {
  const hasToken = Boolean(useAuthStore((s) => s.accessToken));
  return useQuery({
    queryKey: ["backend", "tariffs"],
    queryFn: () => backendAnalyticsService.getTariffs(),
    enabled: hasToken,
    retry: false,
  });
}

export function useApproveTariffMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      tariffId,
      decision,
      notes,
    }: {
      tariffId: string;
      decision: "VERIFIED" | "REJECTED" | "PENDING_REVIEW" | "EXPIRED";
      notes?: string;
    }) => backendAnalyticsService.approveTariff(tariffId, { decision, notes }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["backend", "tariffs"] });
    },
  });
}

export function useBackendOptimizationRunsQuery(depotId?: string) {
  const hasToken = Boolean(useAuthStore((s) => s.accessToken));
  return useQuery({
    queryKey: ["backend", "optimization", depotId],
    queryFn: () => backendAnalyticsService.getOptimizationRuns(depotId),
    enabled: hasToken,
    retry: false,
  });
}

export function useBackendOptimizationDetailQuery(runId?: string) {
  const hasToken = Boolean(useAuthStore((s) => s.accessToken));
  return useQuery({
    queryKey: ["backend", "optimization", "detail", runId],
    queryFn: () => backendAnalyticsService.getOptimizationRunDetail(runId!),
    enabled: hasToken && Boolean(runId),
    retry: false,
  });
}

export function useRunBackendOptimizationMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: backendAnalyticsService.runOptimization,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["backend", "optimization"] });
      qc.invalidateQueries({ queryKey: ["backend", "optimization-roi"] });
      qc.invalidateQueries({ queryKey: ["backend", "overview"] });
    },
  });
}

export function useBackendSimulationRunsQuery() {
  const hasToken = Boolean(useAuthStore((s) => s.accessToken));
  return useQuery({
    queryKey: ["backend", "simulation"],
    queryFn: () => backendAnalyticsService.getSimulationRuns(),
    enabled: hasToken,
    retry: false,
  });
}

export function useRunBackendSimulationMutation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: backendAnalyticsService.runSimulation,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["backend", "simulation"] });
    },
  });
}

export function useBackendMlModelsQuery() {
  return useQuery({
    queryKey: ["backend", "ml-models"],
    queryFn: () => backendAnalyticsService.getMlModels(),
    retry: false,
  });
}
