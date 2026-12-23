import { create } from "zustand";
import {
  DEMO_CHARGERS,
  DEMO_CHARGING_SESSIONS,
  DEMO_OPTIMIZATION_RUNS,
  DEMO_ORDERS,
  DEMO_TARIFFS,
  DEMO_VEHICLES,
} from "@/services/demo-data";
import { useDepotStore } from "@/stores/depot-store";
import { useNotificationStore } from "@/stores/notification-store";
import type {
  Charger,
  ChargingSession,
  DeliveryOrder,
  OptimizationConfig,
  OptimizationRun,
  TariffPeriod,
  Vehicle,
} from "@/types";

/**
 * Connected operational state adapter (DEMO / SIMULATED mode).
 * Keeps Fleet Operations, Depot Energy & Charging, and Optimization & ROI synchronized.
 */
interface DashboardState {
  vehicles: Vehicle[];
  orders: DeliveryOrder[];
  chargers: Charger[];
  chargingSessions: ChargingSession[];
  tariffs: TariffPeriod[];
  optimizationRuns: OptimizationRun[];
  selectedVehicleId: string | null;
  selectedChargerId: string | null;
  roiViewMode: "optimized" | "baseline";
  setSelectedVehicleId: (id: string | null) => void;
  setSelectedChargerId: (id: string | null) => void;
  setRoiViewMode: (mode: "optimized" | "baseline") => void;
  addVehicle: (vehicle: Omit<Vehicle, "id">) => void;
  updateVehicle: (id: string, patch: Partial<Vehicle>) => void;
  addOrder: (order: Omit<DeliveryOrder, "id" | "createdAt">) => void;
  updateOrder: (id: string, patch: Partial<DeliveryOrder>) => void;
  assignVehicleToOrder: (orderId: string, vehicleId: string) => void;
  startChargingSession: (vehicleId: string, chargerId: string, targetSocPct?: number) => void;
  completeChargingSession: (sessionId: string) => void;
  addTariffPeriod: (tariff: Omit<TariffPeriod, "id">) => void;
  runDemoOptimization: (config: OptimizationConfig) => OptimizationRun;
}

export const useDashboardStore = create<DashboardState>((set, get) => ({
  vehicles: DEMO_VEHICLES,
  orders: DEMO_ORDERS,
  chargers: DEMO_CHARGERS,
  chargingSessions: DEMO_CHARGING_SESSIONS,
  tariffs: DEMO_TARIFFS,
  optimizationRuns: DEMO_OPTIMIZATION_RUNS,
  selectedVehicleId: DEMO_VEHICLES[0].id,
  selectedChargerId: DEMO_CHARGERS[0].id,
  roiViewMode: "optimized",

  setSelectedVehicleId: (selectedVehicleId) => set({ selectedVehicleId }),
  setSelectedChargerId: (selectedChargerId) => set({ selectedChargerId }),
  setRoiViewMode: (roiViewMode) => set({ roiViewMode }),

  addVehicle: (vehicle) =>
    set((state) => ({
      vehicles: [{ ...vehicle, id: `veh-${Date.now()}` }, ...state.vehicles],
    })),

  updateVehicle: (id, patch) =>
    set((state) => ({
      vehicles: state.vehicles.map((v) => (v.id === id ? { ...v, ...patch } : v)),
    })),

  addOrder: (order) =>
    set((state) => ({
      orders: [
        { ...order, id: `ord-${Date.now()}`, createdAt: new Date().toISOString() },
        ...state.orders,
      ],
    })),

  updateOrder: (id, patch) =>
    set((state) => ({
      orders: state.orders.map((o) => (o.id === id ? { ...o, ...patch } : o)),
    })),

  assignVehicleToOrder: (orderId, vehicleId) =>
    set((state) => ({
      orders: state.orders.map((o) =>
        o.id === orderId ? { ...o, assignedVehicleId: vehicleId, status: "assigned" } : o,
      ),
      vehicles: state.vehicles.map((v) =>
        v.id === vehicleId ? { ...v, assignedOrderId: orderId } : v,
      ),
    })),

  startChargingSession: (vehicleId, chargerId, targetSocPct = 85) => {
    const { vehicles, chargers } = get();
    const vehicle = vehicles.find((v) => v.id === vehicleId);
    const charger = chargers.find((c) => c.id === chargerId);
    if (!vehicle || !charger || charger.status !== "available") return;

    const depot = useDepotStore.getState().depots.find((d) => d.id === charger.depotId);
    const headroomKw = depot ? Math.max(15, depot.powerLimitKw - depot.currentPowerKw) : charger.maxPowerKw;
    const allocatedPowerKw = Math.min(charger.maxPowerKw, vehicle.maxChargingPowerKw, headroomKw);
    const apparentPowerKva = Number((allocatedPowerKw / (depot?.powerFactor ?? 0.94)).toFixed(1));
    const sessionId = `ses-${Date.now()}`;
    const now = new Date();
    const end = new Date(now.getTime() + 75 * 60 * 1000);

    const newSession: ChargingSession = {
      id: sessionId,
      depotId: charger.depotId,
      vehicleId: vehicle.id,
      chargerId: charger.id,
      status: "active",
      scheduleType: "executed",
      startTime: now.toISOString(),
      endTime: end.toISOString(),
      allocatedPowerKw,
      apparentPowerKva,
      energyDeliveredKwh: 0,
      startSocPct: vehicle.currentSocPct,
      currentSocPct: vehicle.currentSocPct,
      targetSocPct,
      estimatedCostUsd: Number((((allocatedPowerKw * 1.1) / 10) * 0.23).toFixed(2)),
      tariffPeriodName: "Demo Active Tariff",
    };

    set((state) => ({
      chargingSessions: [newSession, ...state.chargingSessions],
      chargers: state.chargers.map((c) =>
        c.id === charger.id
          ? {
              ...c,
              status: "charging",
              currentOutputKw: allocatedPowerKw,
              apparentOutputKva: apparentPowerKva,
              activeVehicleId: vehicle.id,
              activeSessionId: sessionId,
            }
          : c,
      ),
      vehicles: state.vehicles.map((v) =>
        v.id === vehicle.id
          ? { ...v, status: "charging", activeChargingSessionId: sessionId, targetSocPct }
          : v,
      ),
    }));

    useDepotStore.getState().recalculateDepotLoad(charger.depotId, allocatedPowerKw);
    useNotificationStore.getState().addNotification({
      type: "power_limit_approaching",
      severity: "info",
      title: `Demo Charging Started: ${vehicle.code}`,
      message: `Connected to ${charger.code} at ${allocatedPowerKw} kW (${apparentPowerKva} kVA).`,
      depotId: charger.depotId,
      entityId: sessionId,
      targetRoute: "/app/dashboard/depot-energy",
      isDemo: true,
    });
  },

  completeChargingSession: (sessionId) => {
    const session = get().chargingSessions.find((s) => s.id === sessionId);
    if (!session || session.status !== "active") return;

    const addedKwh = Number((session.allocatedPowerKw * 0.45).toFixed(1));

    set((state) => ({
      chargingSessions: state.chargingSessions.map((s) =>
        s.id === sessionId
          ? {
              ...s,
              status: "completed",
              currentSocPct: s.targetSocPct,
              energyDeliveredKwh: Number((s.energyDeliveredKwh + addedKwh).toFixed(1)),
              endTime: new Date().toISOString(),
            }
          : s,
      ),
      chargers: state.chargers.map((c) =>
        c.id === session.chargerId
          ? {
              ...c,
              status: "available",
              currentOutputKw: 0,
              apparentOutputKva: 0,
              activeVehicleId: null,
              activeSessionId: null,
            }
          : c,
      ),
      vehicles: state.vehicles.map((v) =>
        v.id === session.vehicleId
          ? {
              ...v,
              status: "available",
              currentSocPct: session.targetSocPct,
              activeChargingSessionId: null,
              energyFeasible: true,
            }
          : v,
      ),
    }));

    useDepotStore.getState().recalculateDepotLoad(session.depotId, -session.allocatedPowerKw);
    useNotificationStore.getState().addNotification({
      type: "charging_completed",
      severity: "success",
      title: "Charging Session Completed (Demo)",
      message: `Session ${sessionId} reached target ${session.targetSocPct}% SoC.`,
      depotId: session.depotId,
      entityId: session.vehicleId,
      targetRoute: `/app/fleet/${session.vehicleId}`,
      isDemo: true,
    });
  },

  addTariffPeriod: (tariff) =>
    set((state) => ({
      tariffs: [...state.tariffs, { ...tariff, id: `tar-${Date.now()}` }],
    })),

  runDemoOptimization: (config) => {
    const { vehicles, orders, chargers } = get();
    const depotVehicles = vehicles.filter((v) => v.depotId === config.depotId && v.status !== "maintenance");
    const workloadOrders = orders.filter((o) => config.workloadOrderIds.includes(o.id));
    const availableChargers = chargers.filter(
      (c) => c.depotId === config.depotId && c.status !== "faulted" && c.status !== "offline",
    );

    const feasible = depotVehicles.length > 0 && config.depotPowerCapKw >= 200;
    const runId = `run-${new Date().toISOString().slice(0, 10).replace(/-/g, "")}-${String(
      get().optimizationRuns.length + 1,
    ).padStart(2, "0")}`;

    const proposedAssignments = workloadOrders.map((order, idx) => {
      const assignedVehicle = depotVehicles[idx % Math.max(1, depotVehicles.length)];
      return {
        orderId: order.id,
        orderNumber: order.orderNumber,
        vehicleId: assignedVehicle?.id ?? "unassigned",
        vehicleCode: assignedVehicle?.code ?? "UNASSIGNED",
        estimatedDeparture: "2026-12-22T18:15:00Z",
        estimatedArrival: "2026-12-22T19:30:00Z",
        energyRequiredKwh: order.estimatedEnergyKwh,
        feasible: Boolean(assignedVehicle) && feasible,
      };
    });

    const proposedChargingSlots = depotVehicles.slice(0, 3).map((v, idx) => {
      const chg = availableChargers[idx % Math.max(1, availableChargers.length)];
      return {
        vehicleId: v.id,
        vehicleCode: v.code,
        chargerId: chg?.id ?? "chg-none",
        chargerCode: chg?.code ?? "NONE",
        startTime: `2026-12-22T${22 + (idx % 2)}:00:00Z`,
        endTime: `2026-12-22T${23 + (idx % 2)}:30:00Z`,
        allocatedPowerKw: Math.min(v.maxChargingPowerKw, Math.round(config.depotPowerCapKw * 0.28)),
        targetSocPct: 90,
        tariffCategory: "Off-Peak",
      };
    });

    const totalEnergy = workloadOrders.reduce((acc, o) => acc + o.estimatedEnergyKwh, 120);
    const baselineCost = Number((totalEnergy * 0.26).toFixed(2));
    const costMultiplier =
      config.objective === "minimize_energy_cost"
        ? 0.68
        : config.objective === "minimize_demand_cost"
          ? 0.74
          : 0.71;
    const optimizedCost = Number((baselineCost * costMultiplier).toFixed(2));
    const peakProposedKw = Math.min(config.depotPowerCapKw - 25, Math.round(config.depotPowerCapKw * 0.84));

    const newRun: OptimizationRun = {
      id: runId,
      name: `Demo Run (${config.objective.replace(/_/g, " ")})`,
      createdAt: new Date().toISOString(),
      organizationId: config.organizationId,
      depotId: config.depotId,
      planningHorizonHours: config.planningHorizonHours,
      depotPowerCapKw: config.depotPowerCapKw,
      objective: config.objective,
      status: feasible ? "completed" : "infeasible",
      validationStatus: feasible ? "DEMO_SIMULATED" : "INFEASIBLE",
      feasible,
      solveTimeSeconds: 1.42,
      estimatedEnergyCostUsd: optimizedCost,
      expectedPeakDemandKw: peakProposedKw,
      deliveryCompletionPct: feasible ? 100 : 60,
      proposedAssignments,
      proposedChargingSlots,
      depotLoadForecast: [
        { hourLabel: "16:00", baselineKw: Math.round(config.depotPowerCapKw * 0.95), proposedKw: Math.round(config.depotPowerCapKw * 0.62), capKw: config.depotPowerCapKw },
        { hourLabel: "18:00", baselineKw: Math.round(config.depotPowerCapKw * 1.06), proposedKw: Math.round(config.depotPowerCapKw * 0.54), capKw: config.depotPowerCapKw },
        { hourLabel: "20:00", baselineKw: Math.round(config.depotPowerCapKw * 0.89), proposedKw: Math.round(config.depotPowerCapKw * 0.48), capKw: config.depotPowerCapKw },
        { hourLabel: "22:00", baselineKw: Math.round(config.depotPowerCapKw * 0.48), proposedKw: peakProposedKw, capKw: config.depotPowerCapKw },
        { hourLabel: "00:00", baselineKw: Math.round(config.depotPowerCapKw * 0.34), proposedKw: Math.round(peakProposedKw * 0.88), capKw: config.depotPowerCapKw },
      ],
      explanations: [
        {
          id: `exp-${Date.now()}-1`,
          category: feasible ? "power_cap" : "constraint_violation",
          title: feasible
            ? `Demo Schedule Respected ${config.depotPowerCapKw} kW Cap`
            : `Infeasible Under ${config.depotPowerCapKw} kW Power Cap`,
          summary: feasible
            ? "Simulated frontend adapter shifted high-power slots to off-peak hours without exceeding transformer capacity. Connect FastAPI + OR-Tools for solver verification."
            : "Power cap below 200 kW cannot charge the selected commercial fleet within the planning horizon.",
          entityRef: config.depotId,
          metricsDetail: `Workload: ${workloadOrders.length} orders | Horizon: ${config.planningHorizonHours}h`,
          severity: feasible ? "success" : "violation",
          isDemoGenerated: true,
        },
      ],
      comparison: {
        baselineOperatingCostUsd: Number((baselineCost * 1.24).toFixed(2)),
        optimizedOperatingCostUsd: Number((optimizedCost * 1.22).toFixed(2)),
        baselineEnergyCostUsd: baselineCost,
        optimizedEnergyCostUsd: optimizedCost,
        baselinePeakPowerKw: Math.round(config.depotPowerCapKw * 1.05),
        optimizedPeakPowerKw: peakProposedKw,
        baselineCostPerDeliveryUsd: Number(((baselineCost * 1.24) / Math.max(1, workloadOrders.length)).toFixed(2)),
        optimizedCostPerDeliveryUsd: Number(((optimizedCost * 1.22) / Math.max(1, workloadOrders.length)).toFixed(2)),
        baselineEnergyKwh: Math.round(totalEnergy * 1.08),
        optimizedEnergyKwh: Math.round(totalEnergy),
        baselineFleetUtilizationPct: 67,
        optimizedFleetUtilizationPct: 83,
        baselineDeliveryCompletionPct: 90,
        optimizedDeliveryCompletionPct: feasible ? 100 : 60,
        baselineChargerUtilizationPct: 59,
        optimizedChargerUtilizationPct: 75,
        sharedWorkloadOrderCount: workloadOrders.length,
      },
    };

    set((state) => ({
      optimizationRuns: [newRun, ...state.optimizationRuns],
    }));

    useNotificationStore.getState().addNotification({
      type: feasible ? "optimization_completed" : "optimization_infeasible",
      severity: feasible ? "success" : "critical",
      title: feasible ? `Demo Optimization Complete: ${runId}` : `Optimization Infeasible: ${runId}`,
      message: `Evaluated ${workloadOrders.length} shared workload orders under ${config.depotPowerCapKw} kW cap.`,
      depotId: config.depotId,
      entityId: runId,
      targetRoute: "/app/dashboard/optimization-roi",
      isDemo: true,
    });

    return newRun;
  },
}));
