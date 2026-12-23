import { apiClient } from "./api-client";

export interface DashboardFilterParams {
  depot_id?: string;
  start_date?: string;
  end_date?: string;
  charging_type?: string;
  page?: number;
  page_size?: number;
}

export interface OverviewApiResponse {
  organization: {
    id: string | null;
    name: string;
    currency: string;
    is_demo_config: boolean;
  };
  data_origin: string;
  historical_period: {
    min_start_time: string | null;
    max_end_time: string | null;
  };
  kpis: {
    total_vehicles: number;
    vehicle_data_origin: string;
    vehicle_notice: string | null;
    total_chargers: number;
    total_charging_sessions: number;
    active_charging_sessions: number;
    live_telemetry_status: string;
    total_energy_kwh: number;
    avg_session_duration_min: number;
    peak_hourly_load_kw: number;
    configured_power_cap_kw: number;
    reconstructed_energy_cost: number;
    currency: string;
    cost_data_origin: string;
    total_delivery_orders: number;
    completed_deliveries: number;
    pending_deliveries: number;
    latest_optimization_run: {
      id: string;
      run_code: string;
      name: string;
      validation_status: string;
    } | null;
  };
  provenance_datasets: {
    slug: string;
    name: string;
    publisher: string;
    license: string;
    publication_period: string;
    source_url: string;
  }[];
}

export interface HourlyEnergyApiResponse {
  data_origin: string;
  unit_power: string;
  unit_energy: string;
  currency: string;
  configured_power_cap_kw: number;
  hourly_profile: {
    hour_of_day: number;
    hour_label: string;
    avg_demand_kw: number;
    peak_demand_kw: number;
    power_cap_kw: number;
    total_energy_kwh: number;
    session_intervals: number;
    reconstructed_cost_inr: number;
  }[];
}

export interface DailyEnergyApiResponse {
  data_origin: string;
  cost_origin: string;
  series: {
    date: string;
    session_count: number;
    total_energy_kwh: number;
    peak_power_kw: number;
    reconstructed_cost_inr: number;
  }[];
}

export interface VehicleInventoryApiResponse {
  available: boolean;
  data_origin: string;
  formula: string;
  message?: string;
  items: {
    vehicle_code: string;
    vehicle_name: string;
    battery_capacity_kwh: number;
    soc_percent: number;
    usable_energy_kwh: number;
  }[];
}

export interface DepotEnergyApiResponse {
  data_origin: string;
  cost_and_interval_origin: string;
  electrical_config: {
    configured_power_cap_kw: number;
    transformer_capacity_kva: number;
    is_demo_config: boolean;
  };
  chargers_summary: {
    total_chargers: number;
    ac_chargers: number;
    dc_chargers: number;
  };
  energy_by_charging_type: {
    charging_type: string;
    session_count: number;
    total_energy_kwh: number;
    avg_duration_minutes: number;
    avg_power_kw: number;
    data_origin: string;
  }[];
  charger_utilization_by_location: {
    location_category: string;
    charger_count: number;
    session_count: number;
    total_energy_kwh: number;
    data_origin: string;
  }[];
  duration_distribution: {
    bucket: string;
    session_count: number;
    total_energy_kwh: number;
  }[];
  cost_by_tariff_period: {
    period_name: string;
    category: string;
    rate_per_kwh: number;
    energy_kwh: number;
    total_cost_inr: number;
    data_origin: string;
  }[];
  depots: { id: string; code: string; name: string; data_origin: string }[];
}

export interface FleetOperationsApiResponse {
  data_origin: string;
  live_gps_status: string;
  live_gps_notice: string;
  depots: {
    id: string;
    code: string;
    name: string;
    city: string;
    latitude: number;
    longitude: number;
    data_origin: string;
  }[];
  vehicles: {
    id: string;
    code: string;
    name: string;
    category: string;
    battery_capacity_kwh: number | null;
    status: string;
    data_origin: string;
  }[];
  delivery_summary: {
    total_orders: number;
    avg_distance_km: number;
    avg_duration_minutes: number;
    min_pickup_time: string | null;
    max_delivery_time: string | null;
    payload_field_available: boolean;
  };
  orders: {
    id: string;
    external_order_id: string;
    city: string | null;
    region_code: string | null;
    pickup_lat: number | null;
    pickup_lng: number | null;
    delivery_lat: number | null;
    delivery_lng: number | null;
    pickup_time: string | null;
    delivery_time: string | null;
    duration_minutes: number | null;
    distance_km: number | null;
    payload_kg: number | null;
    status: string;
    data_origin: string;
  }[];
  road_segments_count: number;
}

export interface OptimizationRoiApiResponse {
  optimization_available: boolean;
  status_message: string;
  data_origin: string;
  historical_baseline: {
    charging_sessions_count: number;
    total_energy_kwh: number;
    reconstructed_energy_cost_inr: number;
    peak_hourly_demand_kw: number;
    historical_delivery_orders: number;
    cost_origin?: string;
  };
  runs: {
    id: string;
    run_code: string;
    name: string;
    solver_status?: string;
    validation_status: string;
    feasible: boolean;
    depot_power_cap_kw: number;
    baseline_cost?: number | null;
    optimized_cost?: number | null;
    created_at?: string;
  }[];
  latest_metrics?: {
    scenario_type: string;
    operating_cost: number;
    energy_cost: number;
    peak_demand_kw: number;
    total_energy_kwh: number;
    cost_per_delivery: number;
    fleet_utilization_pct: number;
    delivery_completion_pct: number;
    charger_utilization_pct: number;
    workload_order_count: number;
  }[];
}

export interface ChargingSessionsPageResponse {
  data_origin: string;
  total: number;
  page: number;
  page_size: number;
  items: {
    id: string;
    external_session_id: string;
    external_user_id: string | null;
    charger_code: string;
    location_category: string | null;
    ac_dc_mode: string | null;
    charging_type: string | null;
    start_time: string;
    end_time: string;
    duration_minutes: number;
    energy_demand_kwh: number;
    avg_power_kw: number | null;
    status: string;
    data_origin: string;
  }[];
}

function cleanParams(params?: DashboardFilterParams) {
  if (!params) return undefined;
  const out: Record<string, string | number> = {};
  if (params.depot_id && params.depot_id !== "all") out.depot_id = params.depot_id;
  if (params.start_date) out.start_date = params.start_date;
  if (params.end_date) out.end_date = params.end_date;
  if (params.charging_type && params.charging_type !== "all") out.charging_type = params.charging_type;
  if (params.page) out.page = params.page;
  if (params.page_size) out.page_size = params.page_size;
  return out;
}

export const backendAnalyticsService = {
  async getOverview(params?: DashboardFilterParams): Promise<OverviewApiResponse> {
    const res = await apiClient.get<OverviewApiResponse>("/dashboard/overview", {
      params: cleanParams(params),
    });
    return res.data;
  },

  async getFleetOperations(params?: DashboardFilterParams): Promise<FleetOperationsApiResponse> {
    const res = await apiClient.get<FleetOperationsApiResponse>("/dashboard/fleet-operations", {
      params: cleanParams(params),
    });
    return res.data;
  },

  async getDepotEnergy(params?: DashboardFilterParams): Promise<DepotEnergyApiResponse> {
    const res = await apiClient.get<DepotEnergyApiResponse>("/dashboard/depot-energy", {
      params: cleanParams(params),
    });
    return res.data;
  },

  async getOptimizationRoi(params?: DashboardFilterParams): Promise<OptimizationRoiApiResponse> {
    const res = await apiClient.get<OptimizationRoiApiResponse>("/dashboard/optimization-roi", {
      params: cleanParams(params),
    });
    return res.data;
  },

  async getHourlyEnergy(params?: DashboardFilterParams): Promise<HourlyEnergyApiResponse> {
    const res = await apiClient.get<HourlyEnergyApiResponse>("/analytics/energy/hourly", {
      params: cleanParams(params),
    });
    return res.data;
  },

  async getDailyEnergy(params?: DashboardFilterParams): Promise<DailyEnergyApiResponse> {
    const res = await apiClient.get<DailyEnergyApiResponse>("/analytics/energy/daily", {
      params: cleanParams(params),
    });
    return res.data;
  },

  async getVehicleInventory(params?: DashboardFilterParams): Promise<VehicleInventoryApiResponse> {
    const res = await apiClient.get<VehicleInventoryApiResponse>("/analytics/energy/vehicle-inventory", {
      params: cleanParams(params),
    });
    return res.data;
  },

  async getChargingSessions(params?: DashboardFilterParams): Promise<ChargingSessionsPageResponse> {
    const res = await apiClient.get<ChargingSessionsPageResponse>("/analytics/charging/sessions", {
      params: cleanParams(params),
    });
    return res.data;
  },

  async getDatasets() {
    const res = await apiClient.get<{
      datasets: {
        id: string;
        slug: string;
        name: string;
        publisher: string;
        source_url: string;
        license: string;
        publication_period: string;
        latest_run: {
          status: string;
          original_row_count: number;
          accepted_row_count: number;
          rejected_row_count: number;
        } | null;
      }[];
    }>("/datasets");
    return res.data;
  },

  async refreshAggregates() {
    const res = await apiClient.post("/datasets/ingest", null, {
      params: { refresh_aggregates_only: true },
    });
    return res.data;
  },

  async getDepots() {
    const res = await apiClient.get<{
      items: {
        id: string;
        code: string;
        name: string;
        city: string;
        region: string;
        region_code: string | null;
        country: string | null;
        power_limit_kw: number;
        transformer_capacity_kva: number;
        chargers_count: number;
        vehicles_count: number;
        orders_count: number;
        road_segments_count: number;
        data_origin: string;
      }[];
    }>("/depots");
    return res.data;
  },

  async getTariffs() {
    const res = await apiClient.get<{
      items: {
        id: string;
        code: string;
        name: string;
        consumer_category: string;
        regulator: string;
        source_url: string;
        currency: string;
        unit: string;
        effective_from: string;
        effective_to: string | null;
        approval_status: "IMPORTED_UNVERIFIED" | "PENDING_REVIEW" | "VERIFIED" | "REJECTED" | "EXPIRED";
        verified_at: string | null;
        document_filename: string | null;
        document_checksum_sha256: string | null;
        verification_notes: string | null;
        rejection_reason: string | null;
        data_origin: string;
        periods: {
          id: string;
          name: string;
          category: string;
          start_hour: number;
          end_hour: number;
          energy_rate_per_kwh: number;
          demand_charge_per_kw: number;
          demand_charge_per_kva: number;
        }[];
      }[];
    }>("/energy/tariffs");
    return res.data;
  },

  async approveTariff(
    tariffId: string,
    payload: { decision: "VERIFIED" | "REJECTED" | "PENDING_REVIEW" | "EXPIRED"; notes?: string; rejection_reason?: string },
  ) {
    const res = await apiClient.post(`/energy/tariffs/${tariffId}/approve`, payload);
    return res.data;
  },

  async getOptimizationRuns(depotId?: string) {
    const res = await apiClient.get<{
      items: {
        id: string;
        run_code: string;
        name: string;
        depot_id: string | null;
        objective: string;
        status: string;
        solver_status: "OPTIMAL" | "FEASIBLE" | "INFEASIBLE" | "TIME_LIMIT" | "UNKNOWN" | "ERROR";
        solver_version: string | null;
        validation_status: string;
        feasible: boolean;
        depot_power_cap_kw: number;
        planning_horizon_hours: number;
        solve_time_seconds: number;
        baseline_cost: number | null;
        optimized_cost: number | null;
        error_message: string | null;
        data_origin: string;
        created_at: string;
      }[];
    }>("/optimization/runs", { params: depotId && depotId !== "all" ? { depot_id: depotId } : undefined });
    return res.data;
  },

  async getOptimizationRunDetail(runId: string) {
    const res = await apiClient.get<{
      id: string;
      run_code: string;
      name: string;
      depot_id: string | null;
      objective: string;
      status: string;
      solver_status: string;
      solver_version: string | null;
      validation_status: string;
      feasible: boolean;
      depot_power_cap_kw: number;
      planning_horizon_hours: number;
      solve_time_seconds: number;
      baseline_cost: number | null;
      optimized_cost: number | null;
      error_message: string | null;
      assignments: { id: string; order_id: string; vehicle_id: string | null; energy_required_kwh: number; feasible: boolean }[];
      charging_schedule: { id: string; vehicle_id: string | null; charger_id: string | null; start_time: string; end_time: string; allocated_power_kw: number; target_soc_pct: number; tariff_category: string; schedule_status: string }[];
      metrics: { scenario_type: string; operating_cost: number; energy_cost: number; peak_demand_kw: number; total_energy_kwh: number; cost_per_delivery: number; fleet_utilization_pct: number; delivery_completion_pct: number; charger_utilization_pct: number; workload_order_count: number }[];
      explanations: { id: string; category: string; title: string; summary: string; entity_ref: string; metrics_detail: string; severity: string }[];
    }>(`/optimization/runs/${runId}`);
    return res.data;
  },

  async runOptimization(payload: {
    depot_id: string;
    name?: string;
    objective: "minimize_cost" | "minimize_demand" | "minimize_delay" | "minimize_distance" | "reduce_degradation" | "balanced";
    depot_power_cap_kw?: number;
    planning_horizon_hours: number;
    require_verified_tariff?: boolean;
  }) {
    const res = await apiClient.post("/optimization/run", payload);
    return res.data;
  },

  async runSimulation(payload: {
    depot_id: string;
    scenario_name: string;
    scenario_type: "baseline" | "peak_demand" | "rush_orders" | "vehicle_breakdown" | "charger_failure" | "power_cap_reduction" | "tariff_change" | "multi_disruption";
    duration_hours: number;
    interval_minutes?: number;
    random_seed?: number;
    speed_multiplier?: number;
    depot_power_cap_kw?: number;
    trigger_reoptimization_on_chaos?: boolean;
    chaos_events?: {
      trigger_minute: number;
      event_type: "vehicle_breakdown" | "charger_failure" | "rush_orders" | "power_cap_reduction" | "traffic_congestion" | "tariff_change";
      target_id?: string;
      magnitude?: number;
      description?: string;
    }[];
  }) {
    const res = await apiClient.post("/simulation/run", payload);
    return res.data;
  },

  async getSimulationRuns() {
    const res = await apiClient.get<{
      items: {
        id: string;
        run_code: string;
        scenario_name: string;
        scenario_type: string;
        status: string;
        duration_hours: number;
        random_seed: number;
        depot_power_cap_kw: number;
        reoptimization_triggered: boolean;
        data_origin: string;
        metrics: {
          fleet_metrics: Record<string, number>;
          charging_metrics: Record<string, number>;
          energy_metrics: Record<string, number>;
          cost_metrics: Record<string, number | string>;
          reoptimization_summary?: Record<string, unknown> | null;
        } | null;
        created_at: string;
      }[];
    }>("/simulation/runs");
    return res.data;
  },

  async getMlModels() {
    const res = await apiClient.get<{
      items: {
        id: string;
        model_name: string;
        version: string;
        algorithm: string;
        training_dataset: string;
        approval_status: string;
        metrics: Record<string, number | boolean>;
        train_rows: number;
        eval_rows: number;
      }[];
    }>("/ml/models");
    return res.data;
  },
};
