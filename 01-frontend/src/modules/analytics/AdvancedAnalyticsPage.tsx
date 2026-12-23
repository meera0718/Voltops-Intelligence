import React, { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type { EChartsOption } from "echarts";
import { Download } from "lucide-react";
import { ChartCard } from "@/components/charts/ChartCard";
import { DataSourceBadge } from "@/components/common/DataSourceBadge";
import { FilterPanel } from "@/components/common/FilterPanel";
import { MetricCard } from "@/components/common/MetricCard";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Select } from "@/components/ui/Input";
import { useBackendDepotsQuery } from "@/hooks/use-backend-data";
import { enterpriseService } from "@/services/enterprise-service";
import { useAuthStore } from "@/stores/auth-store";
import { exportRowsToCsv, formatCurrency, formatEnergyKwh, formatPercent, formatPowerKw } from "@/utils/formatters";

export const AdvancedAnalyticsPage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [depotId, setDepotId] = useState("all");
  const [category, setCategory] = useState("all");
  const [status, setStatus] = useState("all");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const { data: depotsData } = useBackendDepotsQuery();
  const depots = depotsData?.items ?? [];

  const { data, isLoading, error } = useQuery({
    queryKey: ["backend", "advanced-analytics", depotId, category, status, startDate, endDate],
    queryFn: () =>
      enterpriseService.getAdvancedAnalytics({
        depot_id: depotId === "all" ? undefined : depotId,
        category: category === "all" ? undefined : category,
        status: status === "all" ? undefined : status,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
      }),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const forecastSeries = useMemo(
    () => data?.predictive.hourly_depot_demand_forecast.hourly_forecast ?? [],
    [data],
  );
  const dailyTrends = useMemo(() => data?.charging.daily_trends ?? [], [data]);
  const depotBars = useMemo(() => data?.depot_energy.depots ?? [], [data]);

  const forecastOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 48, right: 20, top: 30, bottom: 28 },
      tooltip: { trigger: "axis" },
      legend: { data: ["Forecast (kWh)", "Upper Bound", "Lower Bound"], top: 0 },
      xAxis: { type: "category", data: forecastSeries.map((f) => f.hour_label) },
      yAxis: { type: "value", name: "kWh" },
      series: [
        { name: "Forecast (kWh)", type: "line", smooth: true, data: forecastSeries.map((f) => f.predicted_energy_kwh), itemStyle: { color: "#174D36" } },
        { name: "Upper Bound", type: "line", smooth: true, lineStyle: { type: "dashed", color: "#78864A" }, data: forecastSeries.map((f) => f.upper_kwh) },
        { name: "Lower Bound", type: "line", smooth: true, lineStyle: { type: "dashed", color: "#A7B27B" }, data: forecastSeries.map((f) => f.lower_kwh) },
      ],
    }),
    [forecastSeries],
  );

  const energyTrendsOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 50, right: 44, top: 30, bottom: 28 },
      tooltip: { trigger: "axis" },
      legend: { data: ["Energy (kWh)", "Peak Demand (kW)"], top: 0 },
      xAxis: { type: "category", data: dailyTrends.map((d) => d.date) },
      yAxis: [{ type: "value", name: "kWh" }, { type: "value", name: "kW" }],
      series: [
        { name: "Energy (kWh)", type: "bar", barMaxWidth: 20, data: dailyTrends.map((d) => d.total_energy_kwh), itemStyle: { color: "#78864A" } },
        { name: "Peak Demand (kW)", type: "line", yAxisIndex: 1, smooth: true, data: dailyTrends.map((d) => d.peak_power_kw), itemStyle: { color: "#174D36" } },
      ],
    }),
    [dailyTrends],
  );

  const depotUtilizationOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 54, right: 20, top: 30, bottom: 28 },
      tooltip: { trigger: "axis" },
      legend: { data: ["Peak Demand (kW)", "Configured Cap (kW)"], top: 0 },
      xAxis: { type: "category", data: depotBars.map((d) => d.depot_code) },
      yAxis: { type: "value", name: "kW" },
      series: [
        { name: "Peak Demand (kW)", type: "bar", barMaxWidth: 28, data: depotBars.map((d) => d.peak_demand_kw), itemStyle: { color: "#78864A" } },
        { name: "Configured Cap (kW)", type: "bar", barMaxWidth: 28, data: depotBars.map((d) => d.configured_power_cap_kw), itemStyle: { color: "#174D36" } },
      ],
    }),
    [depotBars],
  );

  return (
    <div className="space-y-5">
      <PageHeader
        title="Advanced Analytics & Predictive Intelligence"
        description="Canonical fleet efficiency, depot energy kW/kVA headroom, charging analytics, and ML forecasts with validation & fallback governance."
        breadcrumbs={[
          { label: "Analytics", to: "/app/analytics" },
          { label: "Advanced Intelligence" },
        ]}
        badge={accessToken ? "LIVE BACKEND ANALYTICS" : "AUTHENTICATION REQUIRED"}
        actions={
          <Button
            size="sm"
            variant="outline"
            disabled={!depotBars.length}
            onClick={() => exportRowsToCsv("voltops-advanced-analytics.csv", depotBars)}
          >
            <Download className="h-3.5 w-3.5" /> Export Depot CSV
          </Button>
        }
      />

      {!accessToken && (
        <Card className="border-amber-300 bg-[#F7ECDA]">
          <CardContent className="py-3 text-xs text-[#7D5211]">
            Sign in with a VoltOps backend session on <strong>/login</strong> to query live PostgreSQL analytics and run ML demand forecasts.
          </CardContent>
        </Card>
      )}

      {error && (
        <Card className="border-red-300 bg-[#F5E1E1]">
          <CardContent className="py-3 text-xs text-[#7E2424]">
            Failed to load advanced analytics: {(error as Error).message}
          </CardContent>
        </Card>
      )}

      <FilterPanel>
        <Select aria-label="Depot filter" value={depotId} onChange={(e) => setDepotId(e.target.value)} className="w-48">
          <option value="all">All Depots</option>
          {depots.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </Select>
        <Select aria-label="Vehicle category" value={category} onChange={(e) => setCategory(e.target.value)} className="w-40">
          <option value="all">All Categories</option>
          <option value="van">Electric Vans</option>
          <option value="car">Electric Cars</option>
          <option value="two_wheeler">Two-Wheelers</option>
          <option value="truck">Commercial Trucks</option>
        </Select>
        <Select aria-label="Vehicle status" value={status} onChange={(e) => setStatus(e.target.value)} className="w-40">
          <option value="all">All Statuses</option>
          <option value="available">Available</option>
          <option value="charging">Charging</option>
          <option value="in_transit">In Transit</option>
          <option value="maintenance">Maintenance</option>
        </Select>
        <input
          type="date"
          aria-label="Start date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="h-9 rounded-md border border-oat-300 bg-cream-50 px-2.5 text-xs text-forest"
        />
        <input
          type="date"
          aria-label="End date"
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
          className="h-9 rounded-md border border-oat-300 bg-cream-50 px-2.5 text-xs text-forest"
        />
      </FilterPanel>

      {isLoading && <p className="text-xs text-forest-400">Loading canonical database metrics &amp; ML forecasts...</p>}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <MetricCard
              label="Registered Fleet"
              value={String(data.fleet.total_vehicles)}
              secondaryValue={`Util: ${formatPercent(data.fleet.fleet_utilization_pct, 1)} · Maint: ${data.fleet.maintenance_vehicles}`}
            />
            <MetricCard
              label="Average Battery SoC"
              value={data.fleet.average_battery_soc_pct !== null ? formatPercent(data.fleet.average_battery_soc_pct, 1) : "N/A"}
              secondaryValue={`${data.fleet.soc_sample_count} battery samples`}
            />
            <MetricCard
              label="Grid Energy Consumed"
              value={formatEnergyKwh(data.depot_energy.total_grid_energy_kwh)}
              secondaryValue={formatCurrency(data.depot_energy.reconstructed_energy_cost, data.organization_currency)}
            />
            <MetricCard
              label="Depot Peak vs Cap"
              value={formatPowerKw(data.depot_energy.peak_demand_kw)}
              secondaryValue={`Cap ${formatPowerKw(data.depot_energy.configured_power_cap_kw)} · Headroom ${formatPowerKw(data.depot_energy.available_headroom_kw)}`}
            />
            <MetricCard
              label="Charging Sessions"
              value={data.charging.total_sessions.toLocaleString()}
              secondaryValue={`Avg ${data.charging.avg_charging_duration_minutes} min · Charger Util ${formatPercent(data.charging.charger_utilization_pct, 1)}`}
            />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <ChartCard
              title="24-Hour ML Depot Demand Forecast"
              subtitle={`Model: ${data.predictive.hourly_depot_demand_forecast.model_name} (${data.predictive.hourly_depot_demand_forecast.validation_status})`}
              unitLabel="kWh"
              option={forecastOption}
              isEmpty={forecastSeries.length === 0}
              headerRight={
                <StatusBadge
                  label={data.predictive.hourly_depot_demand_forecast.is_fallback ? "FALLBACK" : "APPROVED ML"}
                  tone={data.predictive.hourly_depot_demand_forecast.is_fallback ? "warning" : "success"}
                />
              }
            />
            <ChartCard
              title="Daily Energy & Peak Power Trend"
              subtitle="Canonical aggregated charging demand"
              unitLabel="kWh / kW"
              option={energyTrendsOption}
              isEmpty={dailyTrends.length === 0}
              headerRight={<DataSourceBadge origin={data.depot_energy.data_origin} />}
            />
          </div>

          <ChartCard
            title="Depot Power Peak vs Configured Electrical Limit"
            subtitle="Distinct kW demand vs transformer headroom"
            unitLabel="kW"
            option={depotUtilizationOption}
            isEmpty={depotBars.length === 0}
          />

          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>ML Model Registry &amp; Safety Validation Governance</CardTitle>
              <CardDescription>
                Rejected models remain quarantined on deterministic physics fallbacks and are never silently promoted.
              </CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-oat text-[11px] uppercase text-forest-400">
                  <tr>
                    <th className="py-2 pr-3">Model</th>
                    <th className="py-2 pr-3">Version</th>
                    <th className="py-2 pr-3">Algorithm</th>
                    <th className="py-2 pr-3">Dataset</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2">Holdout Metrics</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-oat">
                  {data.predictive.models.map((m) => (
                    <tr key={m.id}>
                      <td className="py-2.5 pr-3 font-semibold text-forest">{m.model_name}</td>
                      <td className="py-2.5 pr-3 font-mono text-[11px]">{m.version}</td>
                      <td className="py-2.5 pr-3">{m.algorithm}</td>
                      <td className="py-2.5 pr-3">{m.training_dataset}</td>
                      <td className="py-2.5 pr-3">
                        <StatusBadge
                          label={m.approval_status}
                          tone={m.approval_status === "APPROVED" ? "success" : m.approval_status === "REJECTED" ? "danger" : "warning"}
                        />
                      </td>
                      <td className="py-2.5 font-mono text-[11px] text-forest-500">
                        {m.metrics ? JSON.stringify(m.metrics) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
};
