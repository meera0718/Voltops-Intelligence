import React, { useMemo } from "react";
import type { EChartsOption } from "echarts";
import { ChartCard } from "@/components/charts/ChartCard";
import { DateRangePicker } from "@/components/common/DateRangePicker";
import { FilterPanel } from "@/components/common/FilterPanel";
import { PageHeader } from "@/components/common/PageHeader";
import { Select } from "@/components/ui/Input";
import { useAnalyticsQuery, useDepotsQuery } from "@/hooks/use-voltops-queries";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import { useOrganizationStore } from "@/stores/organization-store";

export const AnalyticsPage: React.FC = () => {
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const { selectedDepotId, setSelectedDepotId } = useDepotStore();
  const { selectedDate, setSelectedDate, datePeriod, setDatePeriod } = useFilterStore();

  const { data: depotsResp } = useDepotsQuery(orgId);
  const { data: analyticsResp } = useAnalyticsQuery(selectedDepotId);
  const depots = depotsResp?.data ?? [];
  const series = useMemo(() => analyticsResp?.data.series ?? [], [analyticsResp?.data.series]);
  const dates = useMemo(() => series.map((s) => s.dateLabel), [series]);

  const utilizationOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 46, right: 20, top: 30, bottom: 28 },
      legend: { data: ["Fleet Utilization (%)", "Charger Utilization (%)"], top: 0 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: dates },
      yAxis: { type: "value", name: "%", max: 100 },
      series: [
        { name: "Fleet Utilization (%)", type: "line", smooth: true, data: series.map((s) => s.fleetUtilizationPct) },
        { name: "Charger Utilization (%)", type: "bar", barMaxWidth: 20, data: series.map((s) => s.chargerUtilizationPct) },
      ],
    }),
    [dates, series],
  );

  const energyPeakOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 50, right: 44, top: 30, bottom: 28 },
      legend: { data: ["Energy Consumed (kWh)", "Depot Peak (kW)"], top: 0 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: dates },
      yAxis: [
        { type: "value", name: "kWh" },
        { type: "value", name: "kW" },
      ],
      series: [
        { name: "Energy Consumed (kWh)", type: "bar", barMaxWidth: 22, data: series.map((s) => s.energyConsumptionKwh) },
        { name: "Depot Peak (kW)", type: "line", yAxisIndex: 1, smooth: true, data: series.map((s) => s.depotPeakPowerKw) },
      ],
    }),
    [dates, series],
  );

  const deliveryOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 46, right: 44, top: 30, bottom: 28 },
      legend: { data: ["Completion (%)", "On-Time (%)", "Cost/Delivery ($)"], top: 0 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: dates },
      yAxis: [
        { type: "value", name: "%", min: 75, max: 100 },
        { type: "value", name: "USD" },
      ],
      series: [
        { name: "Completion (%)", type: "line", smooth: true, data: series.map((s) => s.deliveryCompletionPct) },
        { name: "On-Time (%)", type: "line", smooth: true, data: series.map((s) => s.onTimeDeliveryPct) },
        { name: "Cost/Delivery ($)", type: "bar", yAxisIndex: 1, barMaxWidth: 18, data: series.map((s) => s.costPerDeliveryUsd) },
      ],
    }),
    [dates, series],
  );

  const baselineVsOptimizedOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 50, right: 20, top: 30, bottom: 28 },
      legend: { data: ["Baseline Cost ($)", "Optimized Cost ($)"], top: 0 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: dates },
      yAxis: { type: "value", name: "USD" },
      series: [
        { name: "Baseline Cost ($)", type: "bar", barMaxWidth: 20, data: series.map((s) => s.baselineCostUsd) },
        { name: "Optimized Cost ($)", type: "bar", barMaxWidth: 20, data: series.map((s) => s.optimizedCostUsd) },
      ],
    }),
    [dates, series],
  );

  return (
    <div className="space-y-5">
      <PageHeader
        title="Enterprise Analytics"
        description="Fleet utilization, charging efficiency, energy cost trends, delivery KPIs, and baseline comparisons."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Analytics" }]}
        badge="DEMO ANALYTICS"
      />

      <FilterPanel>
        <Select
          aria-label="Analytics depot filter"
          value={selectedDepotId}
          onChange={(e) => setSelectedDepotId(e.target.value)}
          className="w-52 text-xs"
        >
          <option value="all">All Depots</option>
          {depots.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </Select>
        <DateRangePicker
          date={selectedDate}
          onDateChange={setSelectedDate}
          period={datePeriod}
          onPeriodChange={setDatePeriod}
        />
      </FilterPanel>

      <div className="grid gap-5 lg:grid-cols-2">
        <ChartCard
          title="Fleet & Charger Utilization"
          unitLabel="%"
          option={utilizationOption}
        />
        <ChartCard
          title="Vehicle Energy Consumption & Depot Peak Power"
          unitLabel="kWh / kW"
          option={energyPeakOption}
        />
        <ChartCard
          title="Delivery Completion, On-Time Rate & Cost per Delivery"
          unitLabel="% / USD"
          option={deliveryOption}
        />
        <ChartCard
          title="Baseline vs Optimized Energy Cost Trend"
          subtitle="Demo simulated workload comparison"
          unitLabel="USD"
          option={baselineVsOptimizedOption}
        />
      </div>
    </div>
  );
};
