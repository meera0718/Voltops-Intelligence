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
import { formatCurrency, formatEnergyKwh, formatPowerKw } from "@/utils/formatters";

export const FinancialIntelligencePage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [depotId, setDepotId] = useState("all");

  const { data: depotsData } = useBackendDepotsQuery();
  const depots = depotsData?.items ?? [];

  const { data, isLoading, error } = useQuery({
    queryKey: ["backend", "financial-intelligence", depotId],
    queryFn: () =>
      enterpriseService.getFinancialIntelligence({
        depot_id: depotId === "all" ? undefined : depotId,
      }),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const handleExportCsv = async () => {
    const csv = await enterpriseService.downloadFinancialCsv({
      depot_id: depotId === "all" ? undefined : depotId,
    });
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "voltops-financial-intelligence.csv";
    link.click();
    URL.revokeObjectURL(url);
  };

  const currency = data?.currency ?? "INR";
  const dailyCosts = useMemo(() => data?.daily_cost_trends ?? [], [data]);
  const tariffPeriods = useMemo(() => data?.tariff_period_breakdown ?? [], [data]);
  const roi = data?.roi_analysis.latest_comparison;

  const costTrendOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 56, right: 20, top: 30, bottom: 28 },
      tooltip: { trigger: "axis" },
      legend: { data: [`Expenditure (${currency})`], top: 0 },
      xAxis: { type: "category", data: dailyCosts.map((d) => d.date) },
      yAxis: { type: "value", name: currency },
      series: [
        {
          name: `Expenditure (${currency})`,
          type: "line",
          smooth: true,
          areaStyle: { color: "rgba(120, 134, 74, 0.22)" },
          data: dailyCosts.map((d) => d.total_cost),
          itemStyle: { color: "#174D36" },
        },
      ],
    }),
    [dailyCosts, currency],
  );

  const tariffOption: EChartsOption = useMemo(
    () => ({
      grid: { left: 54, right: 20, top: 30, bottom: 28 },
      tooltip: { trigger: "axis" },
      legend: { data: ["Energy Charge", "Demand Charge"], top: 0 },
      xAxis: { type: "category", data: tariffPeriods.map((t) => t.period_name) },
      yAxis: { type: "value", name: currency },
      series: [
        { name: "Energy Charge", type: "bar", stack: "cost", barMaxWidth: 28, data: tariffPeriods.map((t) => t.energy_cost), itemStyle: { color: "#174D36" } },
        { name: "Demand Charge", type: "bar", stack: "cost", barMaxWidth: 28, data: tariffPeriods.map((t) => t.demand_cost), itemStyle: { color: "#78864A" } },
      ],
    }),
    [tariffPeriods, currency],
  );

  return (
    <div className="space-y-5">
      <PageHeader
        title="Financial Intelligence & ROI"
        description="Effective-dated verified electricity tariffs, unit economics per kWh/session/delivery, and audited baseline-vs-optimized savings."
        breadcrumbs={[
          { label: "Analytics", to: "/app/analytics" },
          { label: "Financial Intelligence" },
        ]}
        badge={currency}
        actions={
          <Button size="sm" onClick={handleExportCsv} disabled={!data}>
            <Download className="h-3.5 w-3.5" /> Download Financial Report
          </Button>
        }
      />

      {!accessToken && (
        <Card className="border-amber-300 bg-[#F7ECDA]">
          <CardContent className="py-3 text-xs text-[#7D5211]">
            Sign in with an enterprise session on <strong>/login</strong> to access organization-scoped tariff intelligence and ROI comparisons.
          </CardContent>
        </Card>
      )}

      {error && (
        <Card className="border-red-300 bg-[#F5E1E1]">
          <CardContent className="py-3 text-xs text-[#7E2424]">
            Financial intelligence query failed: {(error as Error).message}
          </CardContent>
        </Card>
      )}

      <FilterPanel>
        <Select aria-label="Depot filter" value={depotId} onChange={(e) => setDepotId(e.target.value)} className="w-56">
          <option value="all">All Depots (Organization Rollup)</option>
          {depots.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </Select>
      </FilterPanel>

      {isLoading && <p className="text-xs text-forest-400">Calculating unit economics &amp; verified tariff schedules...</p>}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <MetricCard
              label="Total Expenditure"
              value={formatCurrency(data.summary.total_expenditure, currency)}
              secondaryValue={`${formatEnergyKwh(data.summary.total_energy_kwh)} · ${data.tariff_governance.verified_tariff_count} verified tariff(s)`}
            />
            <MetricCard
              label="Blended Rate / kWh"
              value={formatCurrency(data.summary.cost_per_kwh, currency)}
              secondaryValue={`Tax ${data.tariff_governance.effective_tax_rate_pct}% · Fixed ${formatCurrency(data.tariff_governance.fixed_monthly_charges, currency)}`}
            />
            <MetricCard
              label="Cost / Charging Session"
              value={formatCurrency(data.summary.cost_per_charging_session, currency)}
              secondaryValue={`${data.summary.total_sessions.toLocaleString()} sessions`}
            />
            <MetricCard
              label="Cost / Delivery"
              value={data.summary.cost_per_delivery !== null ? formatCurrency(data.summary.cost_per_delivery, currency) : "N/A"}
              secondaryValue={`${data.summary.completed_deliveries.toLocaleString()} completed`}
            />
            <MetricCard
              highlight={Boolean(roi && roi.savings_amount > 0)}
              label="Verified Optimization Savings"
              value={roi ? `${formatCurrency(roi.savings_amount, currency)} (${roi.savings_pct}%)` : "Not Yet Run"}
              secondaryValue={roi ? `Peak reduction ${formatPowerKw(roi.peak_reduction_kw)}` : "Run optimization first"}
            />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <ChartCard
              title="Daily Energy Expenditure Trend"
              subtitle="Calculated strictly against verified effective-dated tariffs"
              unitLabel={currency}
              option={costTrendOption}
              isEmpty={dailyCosts.length === 0}
              headerRight={<DataSourceBadge origin={data.summary.data_origin} />}
            />
            <ChartCard
              title="Time-of-Day Tariff Period Breakdown"
              subtitle="Energy vs demand charges across verified periods"
              unitLabel={currency}
              option={tariffOption}
              isEmpty={tariffPeriods.length === 0}
              headerRight={
                <StatusBadge
                  label={`${data.tariff_governance.unverified_tariffs_excluded_count} unverified excluded`}
                  tone={data.tariff_governance.unverified_tariffs_excluded_count > 0 ? "warning" : "success"}
                />
              }
            />
          </div>

          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Depot Expenditure &amp; Unit Economics</CardTitle>
              <CardDescription>Organization currency ({currency}) with zero hardcoded unit conversions.</CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-oat text-[11px] uppercase text-forest-400">
                  <tr>
                    <th className="py-2 pr-3">Depot</th>
                    <th className="py-2 pr-3">Energy (kWh)</th>
                    <th className="py-2 pr-3">Energy Cost</th>
                    <th className="py-2 pr-3">Demand Cost</th>
                    <th className="py-2 pr-3">Total Cost</th>
                    <th className="py-2 pr-3">Cost / kWh</th>
                    <th className="py-2 pr-3">Cost / Session</th>
                    <th className="py-2">Cost / Delivery</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-oat">
                  {data.depot_expenditure.map((d) => (
                    <tr key={d.depot_id}>
                      <td className="py-2.5 pr-3 font-semibold text-forest">{d.depot_name}</td>
                      <td className="py-2.5 pr-3 tabular-nums">{d.energy_kwh.toLocaleString()}</td>
                      <td className="py-2.5 pr-3 tabular-nums">{formatCurrency(d.energy_cost, currency)}</td>
                      <td className="py-2.5 pr-3 tabular-nums">{formatCurrency(d.demand_cost, currency)}</td>
                      <td className="py-2.5 pr-3 font-bold tabular-nums">{formatCurrency(d.total_cost, currency)}</td>
                      <td className="py-2.5 pr-3 tabular-nums">{formatCurrency(d.cost_per_kwh, currency)}</td>
                      <td className="py-2.5 pr-3 tabular-nums">{formatCurrency(d.cost_per_session, currency)}</td>
                      <td className="py-2.5 tabular-nums">{d.cost_per_delivery !== null ? formatCurrency(d.cost_per_delivery, currency) : "N/A"}</td>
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
