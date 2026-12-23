import { apiClient } from "./api-client";

export interface AdvancedAnalyticsResponse {
  organization_currency: string;
  filters: Record<string, string | null>;
  fleet: {
    total_vehicles: number;
    available_vehicles: number;
    assigned_vehicles: number;
    in_transit_vehicles: number;
    charging_vehicles: number;
    maintenance_vehicles: number;
    active_vehicles: number;
    fleet_utilization_pct: number;
    vehicle_downtime_pct: number;
    average_battery_soc_pct: number | null;
    soc_sample_count: number;
    total_orders: number;
    completed_deliveries: number;
    delivery_completion_rate_pct: number;
    distance_travelled_km: number;
    category_efficiency: Array<{
      category: string;
      vehicle_count: number;
      avg_efficiency_kwh_per_km: number | null;
      avg_battery_capacity_kwh: number | null;
    }>;
    data_origin: string;
  };
  depot_energy: {
    total_grid_energy_kwh: number;
    peak_demand_kw: number;
    average_demand_kw: number;
    configured_power_cap_kw: number;
    available_headroom_kw: number;
    power_utilization_pct: number;
    reconstructed_energy_cost: number;
    currency: string;
    renewable_solar_status: string;
    configured_bess_capacity_kwh: number;
    unit_power: string;
    unit_apparent_power: string;
    unit_energy: string;
    data_origin: string;
    depots: Array<{
      depot_id: string;
      depot_code: string;
      depot_name: string;
      session_count: number;
      charging_energy_kwh: number;
      peak_demand_kw: number;
      average_demand_kw: number;
      apparent_power_kva: number;
      configured_power_cap_kw: number;
      available_headroom_kw: number;
      power_utilization_pct: number;
      reconstructed_energy_cost: number;
    }>;
  };
  charging: {
    total_sessions: number;
    completed_sessions: number;
    waiting_sessions: number;
    interrupted_sessions: number;
    failed_sessions: number;
    avg_charging_duration_minutes: number;
    total_energy_delivered_kwh: number;
    total_chargers: number;
    available_chargers: number;
    charger_utilization_pct: number;
    hourly_demand: Array<{
      hour_of_day: number;
      avg_demand_kw: number;
      peak_demand_kw: number;
      total_energy_kwh: number;
    }>;
    daily_trends: Array<{
      date: string;
      session_count: number;
      total_energy_kwh: number;
      peak_power_kw: number;
      reconstructed_cost: number;
    }>;
  };
  predictive: {
    hourly_depot_demand_forecast: {
      model_name: string;
      model_version: string;
      algorithm: string;
      validation_status: string;
      is_fallback: boolean;
      fallback_reason: string | null;
      hourly_forecast: Array<{
        hour_of_day: number;
        hour_label: string;
        predicted_energy_kwh: number;
        lower_kwh: number;
        upper_kwh: number;
      }>;
    };
    models: Array<{
      id: string;
      model_name: string;
      version: string;
      algorithm: string;
      approval_status: string;
      training_dataset: string;
      metrics: Record<string, number> | null;
      trained_at: string;
    }>;
    recent_predictions: Array<{
      id: string;
      prediction_type: string;
      model_name: string;
      is_fallback: boolean;
      fallback_reason: string | null;
      predicted_value: number;
      unit: string;
      created_at: string;
    }>;
  };
}

export interface FinancialIntelligenceResponse {
  currency: string;
  tariff_governance: {
    verified_tariff_count: number;
    unverified_tariffs_excluded_count: number;
    production_tariffs_active: boolean;
    fixed_monthly_charges: number;
    effective_tax_rate_pct: number;
    tariffs: Array<{
      id: string;
      code: string;
      name: string;
      regulator: string;
      currency: string;
      effective_from: string;
      approval_status: string;
    }>;
  };
  summary: {
    total_energy_kwh: number;
    total_energy_cost: number;
    total_demand_cost: number;
    total_expenditure: number;
    cost_per_kwh: number;
    cost_per_charging_session: number;
    cost_per_vehicle: number | null;
    cost_per_delivery: number | null;
    completed_deliveries: number;
    total_sessions: number;
    data_origin: string;
  };
  tariff_period_breakdown: Array<{
    period_name: string;
    category: string;
    rate_per_kwh: number;
    energy_kwh: number;
    energy_cost: number;
    demand_cost: number;
    total_cost: number;
  }>;
  depot_expenditure: Array<{
    depot_id: string;
    depot_code: string;
    depot_name: string;
    energy_kwh: number;
    energy_cost: number;
    demand_cost: number;
    total_cost: number;
    cost_per_kwh: number;
    cost_per_session: number;
    cost_per_vehicle: number | null;
    cost_per_delivery: number | null;
  }>;
  daily_cost_trends: Array<{ date: string; energy_kwh: number; total_cost: number; peak_power_kw: number }>;
  monthly_cost_trends: Array<{ month: string; energy_kwh: number; total_cost: number; peak_power_kw: number }>;
  roi_analysis: {
    status: "CALCULATED" | "OPTIMIZATION_NOT_YET_RUN";
    latest_comparison: {
      run_id: string;
      run_code: string;
      name: string;
      baseline_energy_cost: number;
      optimized_energy_cost: number;
      savings_amount: number;
      savings_pct: number;
      baseline_peak_kw: number;
      optimized_peak_kw: number;
      peak_reduction_kw: number;
      baseline_cost_per_delivery: number;
      optimized_cost_per_delivery: number;
    } | null;
  };
}

export interface ScenarioExecutePayload {
  depot_id?: string;
  scenario_name: string;
  scenario_type: string;
  objective?: string;
  planning_horizon_hours?: number;
  delivery_demand_surge_pct?: number;
  depot_power_cap_reduction_pct?: number;
  tariff_multiplier_pct?: number;
  traffic_delay_pct?: number;
  battery_degradation_pct?: number;
  deadline_shift_minutes?: number;
  reduced_fleet_pct?: number;
  additional_charging_kwh?: number;
  vehicle_breakdown_count?: number;
  charger_failure_count?: number;
}

export interface ScenarioRunResult {
  scenario_run_id: string;
  run_code: string;
  optimization_run_id: string;
  depot: { id: string; code: string; name: string };
  before_vs_after: {
    baseline_energy_cost: number;
    scenario_energy_cost: number;
    cost_delta: number;
    baseline_peak_kw: number;
    scenario_peak_kw: number;
    peak_delta_kw: number;
    baseline_solver_status: string;
    scenario_solver_status: string;
    orders_assigned_baseline: number;
    orders_assigned_scenario: number;
  };
  simulation_metrics: Record<string, Record<string, number | string>>;
  decision_intelligence: Array<{
    category: string;
    title: string;
    summary: string;
    entity_ref: string;
    metrics_detail: string;
    severity: string;
  }>;
  data_origin: string;
}

export const enterpriseService = {
  async getAdvancedAnalytics(params?: {
    depot_id?: string;
    category?: string;
    status?: string;
    start_date?: string;
    end_date?: string;
  }): Promise<AdvancedAnalyticsResponse> {
    const res = await apiClient.get<AdvancedAnalyticsResponse>("/analytics/advanced", { params });
    return res.data;
  },

  async getFinancialIntelligence(params?: {
    depot_id?: string;
    start_date?: string;
    end_date?: string;
  }): Promise<FinancialIntelligenceResponse> {
    const res = await apiClient.get<FinancialIntelligenceResponse>("/analytics/financial-intelligence", { params });
    return res.data;
  },

  async downloadFinancialCsv(params?: { depot_id?: string }): Promise<string> {
    const res = await apiClient.get<string>("/analytics/financial-intelligence/export", {
      params,
      responseType: "text",
    });
    return res.data;
  },

  async executeScenario(payload: ScenarioExecutePayload): Promise<ScenarioRunResult> {
    const res = await apiClient.post<ScenarioRunResult>("/scenarios/execute", payload);
    return res.data;
  },

  async getScenarioHistory(): Promise<
    Array<{
      id: string;
      run_code: string;
      scenario_name: string;
      scenario_type: string;
      status: string;
      depot_power_cap_kw: number;
      reoptimization_triggered: boolean;
      created_at: string;
      metrics: Record<string, unknown> | null;
    }>
  > {
    const res = await apiClient.get<{ items: Array<{ id: string; run_code: string; scenario_name: string; scenario_type: string; status: string; depot_power_cap_kw: number; reoptimization_triggered: boolean; created_at: string; metrics: Record<string, unknown> | null }> }>("/scenarios/history");
    return res.data.items;
  },

  async getAdminRoles() {
    const res = await apiClient.get<{ items: Array<{ role: string; label: string; permissions: string[] }> }>("/admin/roles");
    return res.data.items;
  },

  async getAdminUsers() {
    const res = await apiClient.get<{ items: Array<{ id: string; email: string; full_name: string; role: string; is_active: boolean; last_login_at: string | null }> }>("/admin/users");
    return res.data.items;
  },

  async createAdminUser(payload: { email: string; password: string; full_name: string; role: string }) {
    const res = await apiClient.post("/admin/users", payload);
    return res.data;
  },

  async updateAdminUser(userId: string, payload: { role?: string; is_active?: boolean }) {
    const res = await apiClient.patch(`/admin/users/${userId}`, payload);
    return res.data;
  },

  async getAdminOrganization() {
    const res = await apiClient.get<{ id: string; code: string; name: string; currency: string; timezone: string; settings: Record<string, unknown> }>("/admin/organization");
    return res.data;
  },

  async updateAdminOrganization(payload: { name?: string; currency?: string; timezone?: string; settings?: Record<string, unknown> }) {
    const res = await apiClient.patch("/admin/organization", payload);
    return res.data;
  },

  async getAuditLogs() {
    const res = await apiClient.get<{ total: number; items: Array<{ id: string; action: string; resource_type: string; resource_id: string | null; details: Record<string, unknown> | null; created_at: string }> }>("/admin/audit-logs");
    return res.data;
  },

  async getSessions() {
    const res = await apiClient.get<{ items: Array<{ id: string; user_email: string; user_role: string; revoked: boolean; expires_at: string; created_at: string }> }>("/admin/sessions");
    return res.data.items;
  },

  async revokeSession(sessionId: string) {
    const res = await apiClient.post(`/admin/sessions/${sessionId}/revoke`);
    return res.data;
  },

  async getSecurityStatus() {
    const res = await apiClient.get<Record<string, unknown>>("/admin/security-status");
    return res.data;
  },

  async generateReport(params: { report_type: string; report_format: "json" | "csv"; depot_id?: string }) {
    const res = await apiClient.get("/reports/generate", {
      params,
      responseType: params.report_format === "csv" ? "text" : "json",
    });
    return res.data;
  },

  async getReportHistory() {
    const res = await apiClient.get<{ items: Array<{ id: string; report_type: string; report_format: string; row_count: number; status: string; created_at: string }> }>("/reports/history");
    return res.data.items;
  },
};
