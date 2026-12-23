import { create } from "zustand";
import { DEMO_DEPOTS } from "@/services/demo-data";
import type { Depot } from "@/types";

interface DepotState {
  depots: Depot[];
  selectedDepotId: string; // "all" or depot id
  setSelectedDepotId: (id: string) => void;
  updateDepotPowerLimit: (depotId: string, powerLimitKw: number) => void;
  recalculateDepotLoad: (depotId: string, activeKwDelta: number) => void;
}

export const useDepotStore = create<DepotState>((set) => ({
  depots: DEMO_DEPOTS,
  selectedDepotId: "dep-1",
  setSelectedDepotId: (id) => set({ selectedDepotId: id }),
  updateDepotPowerLimit: (depotId, powerLimitKw) =>
    set((state) => ({
      depots: state.depots.map((d) => (d.id === depotId ? { ...d, powerLimitKw } : d)),
    })),
  recalculateDepotLoad: (depotId, activeKwDelta) =>
    set((state) => ({
      depots: state.depots.map((d) => {
        if (d.id !== depotId) return d;
        const nextKw = Math.max(0, Math.round(d.currentPowerKw + activeKwDelta));
        const nextKva = Number((nextKw / d.powerFactor).toFixed(1));
        return { ...d, currentPowerKw: nextKw, apparentPowerKva: nextKva };
      }),
    })),
}));
