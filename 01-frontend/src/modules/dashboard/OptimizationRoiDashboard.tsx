import React, { useMemo } from "react";
import { Link } from "react-router-dom";
import type { EChartsOption } from "echarts";
import {
  Cpu,
  DollarSign,
  Download,
  Lightbulb,
  Package,
  TrendingDown,
  Zap,
} from "lucide-react";
import { ChartCard } from "@/components/charts/ChartCard";
import { DataSourceBadge } from "@/components/common/DataSourceBadge";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Select } from "@/components/ui/Input";
import { TabsBar } from "@/components/ui/Tabs";
import { useBackendOptimizationRoiQuery } from "@/hooks/use-backend-data";
import { useDepotsQuery, useOptimizationRunsQuery } from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import { useOrganizationStore } from "@/stores/organization-store";
import {
  exportRowsToCsv,
  formatCurrency,
  formatEnergyKwh,
  formatPercent,
  formatPowerKw,
} from "@/utils/formatters";

export const OptimizationRoiDashboard: React.FC = () => {
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const { selectedDepotId, setSelectedDepotId } = useDepotStore();
  const {
    selectedOptimizationRunId,
    setSelectedOptimizationRunId,
    backendDepotCode,
    setBackendDepotCode,
  } = useFilterStore();
  const { roiViewMode, setRoiViewMode } = useDashboardStore();

  const { data: dbRoi } = useBackendOptimizationRoiQuery({ depot_id: backendDepotCode });
  const { data: depotsResp } = useDepotsQuery(orgId);
  const { data: runsResp } = useOptimizationRunsQuery(selectedDepotId);

  const isBackendLive = Boolean(dbRoi);
  const depots = depotsResp?.data ?? [];
  const runs = runsResp?.data ?? [];
  const activeRun = runs.find((r) => r.id === selectedOptimizationRunId) ?? runs[0];
  const dbBaseline = dbRoi?.latest_metrics?.find((m) => m.scenario_type === "baseline");
  const dbOptimized = dbRoi?.latest_metrics?.find((m) => m.scenario_type === "optimized");

  const comp = useMemo(() => {
    if (isBackendLive && dbRoi?.optimization_available && dbBaseline && dbOptimized) {
      return {
        sharedWorkloadOrderCount: dbOptimized.workload_order_count,
        baselineOperatingCostUsd: dbBaseline.operating_cost,
        optimizedOperatingCostUsd: dbOptimized.operating_cost,
        baselineEnergyCostUsd: dbBaseline.energy_cost,
        optimizedEnergyCostUsd: dbOptimized.energy_cost,
        baselineCostPerDeliveryUsd: dbBaseline.cost_per_delivery,
        optimizedCostPerDeliveryUsd: dbOptimized.cost_per_delivery,
        baselinePeakPowerKw: dbBaseline.peak_demand_kw,
        optimizedPeakPowerKw: dbOptimized.peak_demand_kw,
        baselineEnergyKwh: dbBaseline.total_energy_kwh,
        optimizedEnergyKwh: dbOptimized.total_energy_kwh,
        baselineFleetUtilizationPct: dbBaseline.fleet_utilization_pct,
        optimizedFleetUtilizationPct: dbOptimized.fleet_utilization_pct,
        baselineDeliveryCompletionPct: dbBaseline.delivery_completion_pct,
        optimizedDeliveryCompletionPct: dbOptimized.delivery_completion_pct,
        baselineChargerUtilizationPct: dbBaseline.charger_utilization_pct,
        optimizedChargerUtilizationPct: dbOptimized.charger_utilization_pct,
      };
    }
    return isBackendLive ? undefined : activeRun?.comparison;
  }, [isBackendLive, dbRoi?.optimization_available, dbBaseline, dbOptimized, activeRun?.comparison]);

  const costDelta = comp ? comp.baselineOperatingCostUsd - comp.optimizedOperatingCostUsd : 0;
  const peakDelta = comp ? comp.baselinePeakPowerKw - comp.optimizedPeakPowerKw : 0;

  const comparisonBarOption: EChartsOption = useMemo(() => {
    if (!comp) return {};
    return {
      grid: { left: 50, right: 20, top: 30, bottom: 32 },
      legend: { data: ["Baseline Workload", "Optimized Plan"], top: 0, textStyle: { fontSize: 11 } },
      tooltip: { trigger: "axis" },
      xAxis: {
        type: "category",
        data: ["Operating Cost ($)", "Energy Cost ($)", "Peak Demand (kW)"],
        axisLabel: { fontSize: 11 },
      },
      yAxis: { type: "value", axisLabel: { fontSize: 10 } },
      series: [
        {
          name: "Baseline Workload",
          type: "bar",
          barMaxWidth: 28,
          data: [comp.baselineOperatingCostUsd, comp.baselineEnergyCostUsd, comp.baselinePeakPowerKw],
        },
        {
          name: "Optimized Plan",
          type: "bar",
          barMaxWidth: 28,
          data: [comp.optimizedOperatingCostUsd, comp.optimizedEnergyCostUsd, comp.optimizedPeakPowerKw],
        },
      ],
    };
  }, [comp]);

  const utilizationOption: EChartsOption = useMemo(() => {
    if (!comp) return {};
    return {
      grid: { left: 50, right: 20, top: 30, bottom: 32 },
      legend: { data: ["Baseline (%)", "Optimized (%)"], top: 0, textStyle: { fontSize: 11 } },
      tooltip: { trigger: "axis" },
      xAxis: {
        type: "category",
        data: ["Fleet Utilization", "Delivery Completion", "Charger Utilization"],
        axisLabel: { fontSize: 11 },
      },
      yAxis: { type: "value", max: 100, name: "%", axisLabel: { fontSize: 10 } },
      series: [
        {
          name: "Baseline (%)",
          type: "bar",
          barMaxWidth: 28,
          data: [
            comp.baselineFleetUtilizationPct,
            comp.baselineDeliveryCompletionPct,
            comp.baselineChargerUtilizationPct,
          ],
        },
        {
          name: "Optimized (%)",
          type: "bar",
          barMaxWidth: 28,
          data: [
            comp.optimizedFleetUtilizationPct,
            comp.optimizedDeliveryCompletionPct,
            comp.optimizedChargerUtilizationPct,
          ],
        },
      ],
    };
  }, [comp]);

  const handleExportRoi = () => {
    if (!activeRun || !comp) return;
    exportRowsToCsv(`voltops-roi-${activeRun.id}.csv`, [
      {
        runId: activeRun.id,
        validationStatus: activeRun.validationStatus,
        sharedWorkloadOrders: comp.sharedWorkloadOrderCount,
        baselineOperatingCostUsd: comp.baselineOperatingCostUsd,
        optimizedOperatingCostUsd: comp.optimizedOperatingCostUsd,
        baselineEnergyCostUsd: comp.baselineEnergyCostUsd,
        optimizedEnergyCostUsd: comp.optimizedEnergyCostUsd,
        baselinePeakPowerKw: comp.baselinePeakPowerKw,
        optimizedPeakPowerKw: comp.optimizedPeakPowerKw,
      },
    ]);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Optimization & ROI Intelligence"
        description={
          isBackendLive
            ? "Connected to PostgreSQL optimization_runs and historical baseline metrics. Claimed savings are withheld until a real solver run is calculated."
            : "Workload-matched comparison between unoptimized baseline dispatch/charging and OR-Tools optimization runs."
        }
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Optimization & ROI" }]}
        badge={
          isBackendLive
            ? dbRoi?.optimization_available
              ? "BACKEND_VALIDATED"
              : "DATA_UNAVAILABLE"
            : activeRun?.validationStatus ?? "DEMO_SIMULATED"
        }
        actions={
          <>
            {isBackendLive ? (
              <Select
                aria-label="Filter canonical depot"
                value={backendDepotCode}
                onChange={(e) => setBackendDepotCode(e.target.value)}
                className="w-56 text-xs"
              >
                <option value="all">All Canonical Depots</option>
                <option value="DEPOT-IEEE-HIST">IEEE Historical Charging Network</option>
                <option value="DEPOT-CHENNAI-01">Chennai Guindy EV Depot</option>
                <option value="DEPOT-JILIN-LADE">LaDe Jilin Delivery Region</option>
                <option value="DEPOT-US-PATTERNS">US Multi-City EV Patterns</option>
              </Select>
            ) : (
              <>
                <Select
                  aria-label="Filter optimization depot"
                  value={selectedDepotId}
                  onChange={(e) => setSelectedDepotId(e.target.value)}
                  className="w-44 text-xs"
                >
                  <option value="all">All Depots</option>
                  {depots.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </Select>
                <Select
                  aria-label="Select optimization run"
                  value={activeRun?.id ?? ""}
                  onChange={(e) => setSelectedOptimizationRunId(e.target.value)}
                  className="w-56 text-xs"
                >
                  {runs.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.id} — {r.name}
                    </option>
                  ))}
                </Select>
                <Button variant="outline" size="sm" onClick={handleExportRoi}>
                  <Download className="h-3.5 w-3.5" /> Export CSV
                </Button>
              </>
            )}
            <Link to="/app/optimization">
              <Button size="sm">
                <Cpu className="h-3.5 w-3.5" /> Optimization Center
              </Button>
            </Link>
          </>
        }
      />

      {isBackendLive && dbRoi && !dbRoi.optimization_available ? (
        <>
          <Card className="border-[#E3B7B7] bg-[#F5E1E1]/50">
            <CardHeader>
              <div className="flex items-center justify-between gap-2">
                <CardTitle>Optimization Results Not Yet Available</CardTitle>
                <DataSourceBadge origin="DATA_UNAVAILABLE" />
              </div>
              <CardDescription>{dbRoi.status_message}</CardDescription>
            </CardHeader>
            <CardContent className="text-xs text-[#7E2424]">
              Historical charging and delivery datasets establish the baseline below, but no OR-Tools
              solver run has been persisted in `optimization_runs`. No savings percentages are invented.
            </CardContent>
          </Card>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <StatCard
              title="Baseline Sessions"
              value={dbRoi.historical_baseline.charging_sessions_count.toLocaleString()}
              subtitle="REAL HISTORICAL DATA"
              icon={Cpu}
            />
            <StatCard
              title="Baseline Energy (kWh)"
              value={formatEnergyKwh(dbRoi.historical_baseline.total_energy_kwh)}
              subtitle="REAL HISTORICAL DATA"
              icon={Zap}
            />
            <StatCard
              title="Baseline Cost (INR)"
              value={`₹${dbRoi.historical_baseline.reconstructed_energy_cost_inr.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`}
              subtitle="RECONSTRUCTED (TNERC)"
              icon={DollarSign}
            />
            <StatCard
              title="Peak Hourly Demand"
              value={formatPowerKw(dbRoi.historical_baseline.peak_hourly_demand_kw)}
              subtitle="RECONSTRUCTED"
              icon={Zap}
            />
            <StatCard
              title="Historical Orders"
              value={dbRoi.historical_baseline.historical_delivery_orders.toLocaleString()}
              subtitle="Cainiao-AI LaDe"
              icon={Package}
            />
          </div>
        </>
      ) : (
        /* Demo / Validated Run View */
        <>
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-oat bg-cream-50 px-4 py-3 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge label={activeRun?.feasible ? "feasible" : "infeasible"} />
              <span className="font-semibold text-forest">
                Shared Workload: {comp?.sharedWorkloadOrderCount ?? 0} orders evaluated under identical
                constraints ({activeRun?.depotPowerCapKw ?? 0} kW depot cap).
              </span>
            </div>
            <TabsBar
              value={roiViewMode}
              onValueChange={(v) => setRoiViewMode(v as "optimized" | "baseline")}
              tabs={[
                { value: "optimized", label: "Optimized View" },
                { value: "baseline", label: "Baseline View" },
              ]}
            />
          </div>

          {comp && (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              <StatCard
                title={roiViewMode === "optimized" ? "Optimized Operating Cost" : "Baseline Operating Cost"}
                value={formatCurrency(
                  roiViewMode === "optimized" ? comp.optimizedOperatingCostUsd : comp.baselineOperatingCostUsd,
                )}
                trend={`Demo delta: ${formatCurrency(costDelta)}`}
                trendTone="positive"
                icon={DollarSign}
              />
              <StatCard
                title={roiViewMode === "optimized" ? "Optimized Energy Cost" : "Baseline Energy Cost"}
                value={formatCurrency(
                  roiViewMode === "optimized" ? comp.optimizedEnergyCostUsd : comp.baselineEnergyCostUsd,
                )}
                subtitle={`Baseline ${formatCurrency(comp.baselineEnergyCostUsd)}`}
                icon={DollarSign}
              />
              <StatCard
                title="Cost Per Delivery"
                value={formatCurrency(
                  roiViewMode === "optimized" ? comp.optimizedCostPerDeliveryUsd : comp.baselineCostPerDeliveryUsd,
                )}
                subtitle={`Baseline ${formatCurrency(comp.baselineCostPerDeliveryUsd)}`}
                icon={TrendingDown}
              />
              <StatCard
                title="Depot Peak Power"
                value={formatPowerKw(
                  roiViewMode === "optimized" ? comp.optimizedPeakPowerKw : comp.baselinePeakPowerKw,
                )}
                trend={`-${formatPowerKw(peakDelta)} peak reduction`}
                trendTone="positive"
                icon={Zap}
              />
              <StatCard
                title="Energy Consumption"
                value={formatEnergyKwh(
                  roiViewMode === "optimized" ? comp.optimizedEnergyKwh : comp.baselineEnergyKwh,
                )}
                subtitle={`Completion ${formatPercent(
                  roiViewMode === "optimized"
                    ? comp.optimizedDeliveryCompletionPct
                    : comp.baselineDeliveryCompletionPct,
                )}`}
                icon={Cpu}
              />
            </div>
          )}

          <div className="grid gap-5 lg:grid-cols-2">
            <ChartCard
              title="Baseline vs Optimized Cost & Peak Demand"
              subtitle="Same-workload operational cost, energy cost, and peak kW (Demo Simulated)"
              unitLabel="USD / kW"
              option={comparisonBarOption}
            />
            <ChartCard
              title="Operational Utilization Comparison"
              subtitle="Fleet, delivery completion, and charger utilization rates"
              unitLabel="%"
              option={utilizationOption}
            />
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            <Card className="bg-cream-50">
              <CardHeader>
                <CardTitle>Optimization Run History</CardTitle>
                <CardDescription>Select a run above or inspect full solver artifacts</CardDescription>
              </CardHeader>
              <CardContent className="divide-y divide-oat">
                {runs.map((run) => (
                  <div key={run.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs">
                    <div>
                      <p className="font-bold text-forest">{run.name}</p>
                      <p className="text-[11px] text-forest-400">
                        {run.id} · Cap {run.depotPowerCapKw} kW · {run.solveTimeSeconds}s
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge label={run.validationStatus} />
                      <Link to={`/app/optimization/${run.id}`}>
                        <Button variant="outline" size="sm">
                          Inspect Run
                        </Button>
                      </Link>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card className="bg-cream-50">
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Lightbulb className="h-4 w-4 text-olive" /> Decision Intelligence Highlights
                  </CardTitle>
                  <CardDescription>Demo explanation cards for {activeRun?.id}</CardDescription>
                </div>
                {activeRun && (
                  <Link to={`/app/optimization/${activeRun.id}`}>
                    <Button variant="outline" size="sm">
                      Full Explanations
                    </Button>
                  </Link>
                )}
              </CardHeader>
              <CardContent className="space-y-2.5">
                {(activeRun?.explanations ?? []).slice(0, 3).map((exp) => (
                  <div key={exp.id} className="rounded-md border border-oat bg-cream p-3 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-forest">{exp.title}</span>
                      <StatusBadge label={exp.severity} />
                    </div>
                    <p className="mt-1 text-forest-500">{exp.summary}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
};
