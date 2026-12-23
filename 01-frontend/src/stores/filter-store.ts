import { create } from "zustand";
import type { VehicleCategory, VehicleStatus } from "@/types";

export type DatePeriod = "today" | "7d" | "30d";

interface FilterState {
  searchQuery: string;
  datePeriod: DatePeriod;
  selectedDate: string;
  startDate: string;
  endDate: string;
  chargingType: string;
  backendDepotCode: string;
  vehicleCategory: VehicleCategory | "all";
  vehicleStatus: VehicleStatus | "all";
  selectedOptimizationRunId: string;
  setSearchQuery: (q: string) => void;
  setDatePeriod: (period: DatePeriod) => void;
  setSelectedDate: (date: string) => void;
  setStartDate: (date: string) => void;
  setEndDate: (date: string) => void;
  setChargingType: (ctype: string) => void;
  setBackendDepotCode: (code: string) => void;
  setVehicleCategory: (category: VehicleCategory | "all") => void;
  setVehicleStatus: (status: VehicleStatus | "all") => void;
  setSelectedOptimizationRunId: (runId: string) => void;
  resetVehicleFilters: () => void;
}

export const useFilterStore = create<FilterState>((set) => ({
  searchQuery: "",
  datePeriod: "today",
  selectedDate: "2026-12-22",
  startDate: "",
  endDate: "",
  chargingType: "all",
  backendDepotCode: "all",
  vehicleCategory: "all",
  vehicleStatus: "all",
  selectedOptimizationRunId: "run-20261222-01",
  setSearchQuery: (searchQuery) => set({ searchQuery }),
  setDatePeriod: (datePeriod) => set({ datePeriod }),
  setSelectedDate: (selectedDate) => set({ selectedDate }),
  setStartDate: (startDate) => set({ startDate }),
  setEndDate: (endDate) => set({ endDate }),
  setChargingType: (chargingType) => set({ chargingType }),
  setBackendDepotCode: (backendDepotCode) => set({ backendDepotCode }),
  setVehicleCategory: (vehicleCategory) => set({ vehicleCategory }),
  setVehicleStatus: (vehicleStatus) => set({ vehicleStatus }),
  setSelectedOptimizationRunId: (selectedOptimizationRunId) => set({ selectedOptimizationRunId }),
  resetVehicleFilters: () =>
    set({ searchQuery: "", vehicleCategory: "all", vehicleStatus: "all" }),
}));
