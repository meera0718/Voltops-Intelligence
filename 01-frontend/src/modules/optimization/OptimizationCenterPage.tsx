import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import type { EChartsOption } from "echarts";
import { Cpu, Download, Lightbulb, Play, TrendingUp } from "lucide-react";
import { ChartCard } from "@/components/charts/ChartCard";
import { MetricCard } from "@/components/common/MetricCard";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/Input";
import {
  useDepotsQuery,
  useOptimizationRunsQuery,
  useOrdersQuery,
} from "@/hooks/use-voltops-queries";
import {
  useBackendDepotsQuery,
  useBackendOptimizationDetailQuery,
  useBackendOptimizationRunsQuery,
  useRunBackendOptimizationMutation,
} from "@/hooks/use-backend-data";
import { optimizationService } from "@/services/optimization-service";
import { useAuthStore } from "@/stores/auth-store";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import { useOrganizationStore } from "@/stores/organization-store";
import type { OptimizationObjective } from "@/types";
import {
  exportRowsToCsv,
  formatCurrency,
  formatEnergyKwh,
  formatPowerKw,
  formatTime,
} from "@/utils/formatters";

export const OptimizationCenterPage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const { organizations, selectedOrganizationId, setSelectedOrganizationId } =
    useOrganizationStore();
  const { selectedDepotId, setSelectedDepotId } = useDepotStore();
  const { selectedOptimizationRunId, setSelectedOptimizationRunId } = useFilterStore();

  const { data: backendDepotsResp } = useBackendDepotsQuery();
  const { data: backendRunsResp } = useBackendOptimizationRunsQuery();
  const runBackendOpt = useRunBackendOptimizationMutation();
  const backendDepots = backendDepotsResp?.items ?? [];
  const backendRuns = backendRunsResp?.items ?? [];
  const isAuthLive = Boolean(accessToken && backendDepots.length > 0);

  const [backendDepotCode, setBackendDepotCode] = useState("DEPOT-US-PATTERNS");
  const activeBackendRunId =
    selectedOptimizationRunId && backendRuns.some((r) => r.id === selectedOptimizationRunId)
      ? selectedOptimizationRunId
      : backendRuns[0]?.id;
  const { data: backendDetail } = useBackendOptimizationDetailQuery(
    isAuthLive ? activeBackendRunId : undefined,
  );
  const [optError, setOptError] = useState<string | null>(null);

  const { data: depotsResp } = useDepotsQuery(selectedOrganizationId);
  const depots = depotsResp?.data ?? [];
  const activeDepot = depots.find((d) => d.id === selectedDepotId) ?? depots[0];
  const depotId = activeDepot?.id ?? "dep-1";

  const { data: ordersResp } = useOrdersQuery(depotId);
  const { data: runsResp } = useOptimizationRunsQuery(depotId);
  const orders = ordersResp?.data ?? [];
  const runs = runsResp?.data ?? [];

  const [horizonHours, setHorizonHours] = useState(12);
  const [powerCapKw, setPowerCapKw] = useState(activeDepot?.powerLimitKw ?? 650);
  const [objective, setObjective] = useState<OptimizationObjective>("balanced");
  const [includeBaseline, setIncludeBaseline] = useState(true);
  const [selectedOrderIds, setSelectedOrderIds] = useState<string[]>(() =>
    orders.slice(0, 4).map((o) => o.id),
  );
  const [isRunning, setIsRunning] = useState(false);

  const effectiveOrderIds =
    selectedOrderIds.length > 0 ? selectedOrderIds : orders.map((o) => o.id);
  const activeRun = runs.find((r) => r.id === selectedOptimizationRunId) ?? runs[0];

  const handleRunOptimization = async () => {
    setOptError(null);
    if (isAuthLive) {
      setIsRunning(true);
      try {
        const objMap: Record<
          OptimizationObjective,
          "minimize_cost" | "minimize_demand" | "minimize_delay" | "minimize_distance" | "reduce_degradation" | "balanced"
        > = {
          balanced: "balanced",
          minimize_energy_cost: "minimize_cost",
          minimize_demand_cost: "minimize_demand",
          minimize_delivery_delay: "minimize_delay",
          minimize_distance: "minimize_distance",
          reduce_battery_degradation: "reduce_degradation",
        };
        const created = (await runBackendOpt.mutateAsync({
          depot_id: backendDepotCode,
          objective: objMap[objective] ?? "balanced",
          depot_power_cap_kw: powerCapKw,
          planning_horizon_hours: Math.min(24, Math.max(1, horizonHours)),
          require_verified_tariff: true,
        })) as { id: string };
        setSelectedOptimizationRunId(created.id);
      } catch (err) {
        const detail =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
          "Optimization solver call failed.";
        setOptError(detail);
      } finally {
        setIsRunning(false);
      }
      return;
    }

    setIsRunning(true);
    await new Promise((r) => setTimeout(r, 350));
    const resp = await optimizationService.triggerOptimization({
      organizationId: selectedOrganizationId,
      depotId,
      planningHorizonHours: horizonHours,
      depotPowerCapKw: powerCapKw,
      objective,
      includeBaselineComparison: includeBaseline,
      workloadOrderIds: effectiveOrderIds,
    });
    setSelectedOptimizationRunId(resp.data.id);
    setIsRunning(false);
  };

  const forecastOption: EChartsOption = useMemo(() => {
    const forecast = activeRun?.depotLoadForecast ?? [];
    return {
      grid: { left: 46, right: 20, top: 30, bottom: 28 },
      legend: { data: ["Baseline (kW)", "Proposed (kW)", "Cap (kW)"], top: 0 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: forecast.map((f) => f.hourLabel) },
      yAxis: { type: "value", name: "kW" },
      series: [
        { name: "Baseline (kW)", type: "line", smooth: true, data: forecast.map((f) => f.baselineKw) },
        { name: "Proposed (kW)", type: "bar", barMaxWidth: 20, data: forecast.map((f) => f.proposedKw) },
        { name: "Cap (kW)", type: "line", symbol: "none", lineStyle: { type: "dashed" }, data: forecast.map((f) => f.capKw) },
      ],
    };
  }, [activeRun]);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Optimization Center"
        description="Configure joint EV dispatch, charger allocation, and TOU tariff optimization runs. Results are DEMO_SIMULATED until connected to the OR-Tools backend."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Optimization Center" }]}
        badge={activeRun?.validationStatus ?? "DEMO_SIMULATED"}
        actions={
          <>
            {activeRun && (
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  exportRowsToCsv(`optimization-${activeRun.id}.csv`, activeRun.proposedAssignments as unknown as Record<string, unknown>[])
                }
              >
                <Download className="h-3.5 w-3.5" /> Export Plan CSV
              </Button>
            )}
            <Link to="/app/dashboard/optimization-roi">
              <Button variant="outline" size="sm">
                <TrendingUp className="h-3.5 w-3.5" /> ROI Dashboard
              </Button>
            </Link>
          </>
        }
      />

      <div className="grid gap-5 xl:grid-cols-3">
        {/* Configuration Panel */}
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-olive" /> Optimization Configuration
            </CardTitle>
            <CardDescription>
              Consumes shared depot capacity, vehicle SoC, chargers, and delivery workload
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="space-y-1">
              <label className="font-semibold text-forest">Organization</label>
              <Select
                value={selectedOrganizationId}
                onChange={(e) => setSelectedOrganizationId(e.target.value)}
              >
                {organizations.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.name}
                  </option>
                ))}
              </Select>
            </div>

            <div className="space-y-1">
              <label className="font-semibold text-forest">Depot</label>
              {isAuthLive ? (
                <Select
                  value={backendDepotCode}
                  onChange={(e) => setBackendDepotCode(e.target.value)}
                >
                  {backendDepots.map((d) => (
                    <option key={d.id} value={d.code}>
                      {d.name} ({d.region_code ?? d.city})
                    </option>
                  ))}
                </Select>
              ) : (
                <Select value={depotId} onChange={(e) => setSelectedDepotId(e.target.value)}>
                  {depots.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </Select>
              )}
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <div className="space-y-1">
                <label htmlFor="opt-horizon" className="font-semibold text-forest">
                  Horizon (hours)
                </label>
                <Input
                  id="opt-horizon"
                  type="number"
                  min={4}
                  max={48}
                  value={horizonHours}
                  onChange={(e) => setHorizonHours(Number(e.target.value))}
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="opt-cap" className="font-semibold text-forest">
                  Power Cap (kW)
                </label>
                <Input
                  id="opt-cap"
                  type="number"
                  min={50}
                  max={2000}
                  value={powerCapKw}
                  onChange={(e) => setPowerCapKw(Number(e.target.value))}
                />
              </div>
            </div>

            <div className="space-y-1">
              <label htmlFor="opt-obj" className="font-semibold text-forest">
                Optimization Priority
              </label>
              <Select
                id="opt-obj"
                value={objective}
                onChange={(e) => setObjective(e.target.value as OptimizationObjective)}
              >
                <option value="balanced">Balance Multiple Objectives</option>
                <option value="minimize_energy_cost">Minimize Electricity Cost</option>
                <option value="minimize_demand_cost">Minimize Demand Cost</option>
                <option value="minimize_delivery_delay">Minimize Delivery Delay</option>
                <option value="minimize_distance">Minimize Total Distance</option>
                <option value="reduce_battery_degradation">Reduce Battery Degradation</option>
              </Select>
            </div>

            <div className="space-y-1.5">
              <label className="font-semibold text-forest">
                Delivery Workload ({effectiveOrderIds.length} orders)
              </label>
              <div className="max-h-32 space-y-1 overflow-y-auto rounded border border-oat bg-cream p-2">
                {orders.map((o) => {
                  const checked = effectiveOrderIds.includes(o.id);
                  return (
                    <label key={o.id} className="flex items-center gap-2 text-[11px]">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={(e) => {
                          if (e.target.checked) setSelectedOrderIds([...effectiveOrderIds, o.id]);
                          else setSelectedOrderIds(effectiveOrderIds.filter((id) => id !== o.id));
                        }}
                      />
                      <span className="font-semibold">{o.orderNumber}</span>
                      <span className="text-forest-400">({o.distanceKm} km)</span>
                    </label>
                  );
                })}
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs">
              <input
                type="checkbox"
                checked={includeBaseline}
                onChange={(e) => setIncludeBaseline(e.target.checked)}
              />
              <span>Include same-workload baseline comparison</span>
            </label>

            {optError && (
              <div className="rounded border border-danger-200 bg-danger-50 px-3 py-2 text-[11px] font-medium text-danger-700">
                {optError}
              </div>
            )}

            <Button className="w-full" onClick={handleRunOptimization} disabled={isRunning}>
              <Play className="h-3.5 w-3.5" />
              {isRunning
                ? isAuthLive
                  ? "Running OR-Tools CP-SAT..."
                  : "Running Demo Adapter..."
                : isAuthLive
                  ? "Run OR-Tools Optimization"
                  : "Run Optimization (Demo)"}
            </Button>
          </CardContent>
        </Card>

        {/* Results Workspace */}
        <div className="xl:col-span-2 space-y-5">
          {isAuthLive && backendDetail ? (
            <>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <MetricCard
                  label="Solver Status"
                  value={backendDetail.solver_status}
                  secondaryValue={`${backendDetail.run_code} · ${backendDetail.solve_time_seconds}s`}
                  highlight={backendDetail.feasible}
                />
                <MetricCard
                  label="Optimized Cost (INR)"
                  value={
                    backendDetail.optimized_cost != null
                      ? `INR ${backendDetail.optimized_cost.toFixed(2)}`
                      : "Unavailable"
                  }
                  secondaryValue={
                    backendDetail.baseline_cost != null
                      ? `Baseline INR ${backendDetail.baseline_cost.toFixed(2)}`
                      : "No baseline"
                  }
                />
                <MetricCard
                  label="Assigned Orders"
                  value={String(backendDetail.assignments.length)}
                  secondaryValue={`Cap ${backendDetail.depot_power_cap_kw} kW`}
                />
                <MetricCard
                  label="Charging Slots"
                  value={String(backendDetail.charging_schedule.length)}
                  secondaryValue={backendDetail.solver_version ?? "OR-Tools CP-SAT"}
                />
              </div>

              {backendDetail.error_message && (
                <div className="rounded-lg border border-warning-200 bg-warning-50 px-4 py-2.5 text-xs text-warning-700">
                  {backendDetail.error_message}
                </div>
              )}

              <div className="grid gap-4 lg:grid-cols-2">
                <Card className="bg-cream-50">
                  <CardHeader className="flex flex-row items-center justify-between">
                    <div>
                      <CardTitle>Persisted Vehicle-to-Order Assignments</CardTitle>
                      <CardDescription>{backendDetail.validation_status}</CardDescription>
                    </div>
                    <Link to={`/app/optimization/${backendDetail.id}`}>
                      <Button variant="outline" size="sm">
                        <Lightbulb className="h-3.5 w-3.5" /> Explanations
                      </Button>
                    </Link>
                  </CardHeader>
                  <CardContent className="divide-y divide-oat text-xs">
                    {backendDetail.assignments.length === 0 ? (
                      <p className="text-forest-400">No feasible assignments persisted for this run.</p>
                    ) : (
                      backendDetail.assignments.map((a) => (
                        <div key={a.id} className="flex items-center justify-between py-2">
                          <span className="font-mono font-bold text-forest">
                            Order {a.order_id.slice(0, 8)} → EV {(a.vehicle_id ?? "none").slice(0, 8)}
                          </span>
                          <span className="font-semibold">{a.energy_required_kwh.toFixed(2)} kWh</span>
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>

                <Card className="bg-cream-50">
                  <CardHeader>
                    <CardTitle>Persisted ToD Charging Schedule</CardTitle>
                    <CardDescription>Solver-allocated kW slots within depot cap</CardDescription>
                  </CardHeader>
                  <CardContent className="divide-y divide-oat text-xs">
                    {backendDetail.charging_schedule.length === 0 ? (
                      <p className="text-forest-400">No charging slots required or infeasible run.</p>
                    ) : (
                      backendDetail.charging_schedule.slice(0, 10).map((s) => (
                        <div key={s.id} className="flex items-center justify-between py-2">
                          <div>
                            <p className="font-bold text-forest">
                              EV {(s.vehicle_id ?? "").slice(0, 8)} · {s.tariff_category}
                            </p>
                            <p className="text-forest-400">
                              {formatTime(s.start_time)}–{formatTime(s.end_time)}
                            </p>
                          </div>
                          <span className="font-bold tabular-nums">
                            {formatPowerKw(s.allocated_power_kw)} → {s.target_soc_pct}%
                          </span>
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>
              </div>
            </>
          ) : activeRun && (
            <>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <MetricCard
                  label="Feasibility Status"
                  value={activeRun.feasible ? "Feasible (Demo)" : "Infeasible"}
                  secondaryValue={activeRun.validationStatus}
                  highlight={activeRun.feasible}
                />
                <MetricCard
                  label="Est. Energy Cost"
                  value={formatCurrency(activeRun.estimatedEnergyCostUsd)}
                  secondaryValue={`Baseline ${formatCurrency(activeRun.comparison.baselineEnergyCostUsd)}`}
                />
                <MetricCard
                  label="Expected Peak Demand"
                  value={formatPowerKw(activeRun.expectedPeakDemandKw)}
                  secondaryValue={`Cap ${activeRun.depotPowerCapKw} kW`}
                />
                <MetricCard
                  label="Delivery Completion"
                  value={`${activeRun.deliveryCompletionPct}%`}
                  secondaryValue={`Solve time ${activeRun.solveTimeSeconds}s`}
                />
              </div>

              <ChartCard
                title={`Proposed Depot Load Forecast (${activeRun.id})`}
                subtitle="Proposed schedule vs unoptimized baseline (Demo Simulated)"
                unitLabel="kW"
                option={forecastOption}
                height={250}
                headerRight={
                  <Link to={`/app/optimization/${activeRun.id}`}>
                    <Button variant="outline" size="sm">
                      <Lightbulb className="h-3.5 w-3.5" /> Decision Intelligence
                    </Button>
                  </Link>
                }
              />

              <div className="grid gap-4 lg:grid-cols-2">
                <Card className="bg-cream-50">
                  <CardHeader>
                    <CardTitle>Proposed Vehicle-to-Order Assignments</CardTitle>
                    <CardDescription>Not yet executed in dispatch</CardDescription>
                  </CardHeader>
                  <CardContent className="divide-y divide-oat text-xs">
                    {activeRun.proposedAssignments.length === 0 ? (
                      <p className="text-forest-400">No assignments generated in this run.</p>
                    ) : (
                      activeRun.proposedAssignments.map((a) => (
                        <div key={a.orderId} className="flex items-center justify-between py-2">
                          <div>
                            <p className="font-bold text-forest">
                              {a.orderNumber} → {a.vehicleCode}
                            </p>
                            <p className="text-forest-400">
                              Dep {formatTime(a.estimatedDeparture)} ·{" "}
                              {formatEnergyKwh(a.energyRequiredKwh)}
                            </p>
                          </div>
                          <StatusBadge label={a.feasible ? "feasible" : "infeasible"} />
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>

                <Card className="bg-cream-50">
                  <CardHeader>
                    <CardTitle>Proposed Charging Schedule</CardTitle>
                    <CardDescription>Tariff-shifted EVSE slot allocation</CardDescription>
                  </CardHeader>
                  <CardContent className="divide-y divide-oat text-xs">
                    {activeRun.proposedChargingSlots.length === 0 ? (
                      <p className="text-forest-400">No charging slots scheduled in this run.</p>
                    ) : (
                      activeRun.proposedChargingSlots.map((s, idx) => (
                        <div key={`${s.vehicleId}-${idx}`} className="flex items-center justify-between py-2">
                          <div>
                            <p className="font-bold text-forest">
                              {s.vehicleCode} @ {s.chargerCode}
                            </p>
                            <p className="text-forest-400">
                              {formatTime(s.startTime)}–{formatTime(s.endTime)} · {s.tariffCategory}
                            </p>
                          </div>
                          <span className="font-bold tabular-nums">
                            {formatPowerKw(s.allocatedPowerKw)} → {s.targetSocPct}%
                          </span>
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
