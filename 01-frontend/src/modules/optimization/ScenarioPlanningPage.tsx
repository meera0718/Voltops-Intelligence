import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Play, ShieldAlert } from "lucide-react";
import { MetricCard } from "@/components/common/MetricCard";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/Input";
import { FormField } from "@/components/forms/FormField";
import { useBackendDepotsQuery } from "@/hooks/use-backend-data";
import { enterpriseService, type ScenarioExecutePayload, type ScenarioRunResult } from "@/services/enterprise-service";
import { useAuthStore } from "@/stores/auth-store";
import { formatDateTime, formatPowerKw } from "@/utils/formatters";

const SCENARIO_PRESETS = [
  { value: "delivery_demand_surge", label: "Sudden Delivery Demand Surge" },
  { value: "vehicle_breakdown", label: "Vehicle Breakdown" },
  { value: "charger_failure", label: "Charger Failure" },
  { value: "depot_power_cap_reduction", label: "Depot Power-Cap Reduction" },
  { value: "tariff_increase", label: "Electricity Tariff Increase" },
  { value: "traffic_congestion", label: "Traffic Congestion Delay" },
  { value: "battery_degradation", label: "Battery Capacity Degradation" },
  { value: "deadline_shift", label: "Delivery Deadline Tightening" },
  { value: "reduced_fleet", label: "Reduced Fleet Availability" },
  { value: "additional_charging_demand", label: "Additional Unplanned Charging Demand" },
];

export const ScenarioPlanningPage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const queryClient = useQueryClient();
  const { data: depotsData } = useBackendDepotsQuery();
  const depots = depotsData?.items ?? [];

  const [form, setForm] = useState<ScenarioExecutePayload>({
    depot_id: "",
    scenario_name: "Depot Power Cap & Demand Surge Drill",
    scenario_type: "depot_power_cap_reduction",
    planning_horizon_hours: 8,
    depot_power_cap_reduction_pct: 25,
    delivery_demand_surge_pct: 20,
    tariff_multiplier_pct: 15,
    traffic_delay_pct: 10,
    battery_degradation_pct: 5,
    deadline_shift_minutes: 0,
    reduced_fleet_pct: 0,
    additional_charging_kwh: 0,
    vehicle_breakdown_count: 1,
    charger_failure_count: 1,
  });

  const [latestResult, setLatestResult] = useState<ScenarioRunResult | null>(null);

  const { data: history = [] } = useQuery({
    queryKey: ["backend", "scenario-history"],
    queryFn: () => enterpriseService.getScenarioHistory(),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const executeMutation = useMutation({
    mutationFn: () =>
      enterpriseService.executeScenario({
        ...form,
        depot_id: form.depot_id || depots[0]?.id || undefined,
      }),
    onSuccess: (res) => {
      setLatestResult(res);
      void queryClient.invalidateQueries({ queryKey: ["backend", "scenario-history"] });
    },
  });

  return (
    <div className="space-y-5">
      <PageHeader
        title="Advanced Scenario Planning & Decision Intelligence"
        description="Stress-test disruptions via non-destructive SimPy digital-twin simulation paired with OR-Tools CP-SAT re-optimization and solver-derived explanations."
        breadcrumbs={[
          { label: "Optimization", to: "/app/optimization" },
          { label: "Scenario Planning" },
        ]}
        badge="SIMPY + OR-TOOLS"
      />

      {!accessToken && (
        <Card className="border-amber-300 bg-[#F7ECDA]">
          <CardContent className="py-3 text-xs text-[#7D5211]">
            Sign in on <strong>/login</strong> to execute live scenarios against the FastAPI simulation and OR-Tools engine.
          </CardContent>
        </Card>
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="bg-cream-50 lg:col-span-5">
          <CardHeader>
            <CardTitle>Scenario Builder</CardTitle>
            <CardDescription>Live operational records are never mutated during scenario execution.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <FormField label="Scenario Name">
              <Input value={form.scenario_name} onChange={(e) => setForm({ ...form, scenario_name: e.target.value })} />
            </FormField>
            <div className="grid gap-3 sm:grid-cols-2">
              <FormField label="Disruption Type">
                <Select value={form.scenario_type} onChange={(e) => setForm({ ...form, scenario_type: e.target.value })}>
                  {SCENARIO_PRESETS.map((p) => (
                    <option key={p.value} value={p.value}>
                      {p.label}
                    </option>
                  ))}
                </Select>
              </FormField>
              <FormField label="Target Depot">
                <Select value={form.depot_id} onChange={(e) => setForm({ ...form, depot_id: e.target.value })}>
                  <option value="">Primary Depot</option>
                  {depots.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </Select>
              </FormField>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <FormField label="Power Cap Reduction (%)">
                <Input
                  type="number"
                  value={form.depot_power_cap_reduction_pct}
                  onChange={(e) => setForm({ ...form, depot_power_cap_reduction_pct: Number(e.target.value) })}
                />
              </FormField>
              <FormField label="Demand Surge (%)">
                <Input
                  type="number"
                  value={form.delivery_demand_surge_pct}
                  onChange={(e) => setForm({ ...form, delivery_demand_surge_pct: Number(e.target.value) })}
                />
              </FormField>
              <FormField label="Tariff Multiplier (+%)">
                <Input
                  type="number"
                  value={form.tariff_multiplier_pct}
                  onChange={(e) => setForm({ ...form, tariff_multiplier_pct: Number(e.target.value) })}
                />
              </FormField>
              <FormField label="Traffic Delay (+%)">
                <Input
                  type="number"
                  value={form.traffic_delay_pct}
                  onChange={(e) => setForm({ ...form, traffic_delay_pct: Number(e.target.value) })}
                />
              </FormField>
              <FormField label="Vehicle Breakdowns">
                <Input
                  type="number"
                  value={form.vehicle_breakdown_count}
                  onChange={(e) => setForm({ ...form, vehicle_breakdown_count: Number(e.target.value) })}
                />
              </FormField>
              <FormField label="Charger Failures">
                <Input
                  type="number"
                  value={form.charger_failure_count}
                  onChange={(e) => setForm({ ...form, charger_failure_count: Number(e.target.value) })}
                />
              </FormField>
            </div>
            <Button
              className="w-full"
              disabled={!accessToken || executeMutation.isPending}
              onClick={() => executeMutation.mutate()}
            >
              <Play className="h-3.5 w-3.5" />
              {executeMutation.isPending ? "Running Simulation + OR-Tools..." : "Execute Scenario & Re-Optimize"}
            </Button>
            {executeMutation.error && (
              <p className="text-xs text-[#7E2424]">{(executeMutation.error as Error).message}</p>
            )}
          </CardContent>
        </Card>

        <div className="space-y-4 lg:col-span-7">
          {latestResult && (
            <>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <MetricCard
                  label="Solver Status"
                  value={latestResult.before_vs_after.scenario_solver_status}
                  secondaryValue={`Baseline: ${latestResult.before_vs_after.baseline_solver_status}`}
                />
                <MetricCard
                  label="Energy Cost Delta"
                  value={`${latestResult.before_vs_after.cost_delta >= 0 ? "+" : ""}${latestResult.before_vs_after.cost_delta}`}
                  secondaryValue={`${latestResult.before_vs_after.baseline_energy_cost} -> ${latestResult.before_vs_after.scenario_energy_cost}`}
                />
                <MetricCard
                  label="Peak Demand Shift"
                  value={formatPowerKw(latestResult.before_vs_after.scenario_peak_kw)}
                  secondaryValue={`Delta ${latestResult.before_vs_after.peak_delta_kw} kW`}
                />
                <MetricCard
                  label="Orders Assigned"
                  value={`${latestResult.before_vs_after.orders_assigned_scenario}`}
                  secondaryValue={`Baseline ${latestResult.before_vs_after.orders_assigned_baseline}`}
                />
              </div>

              <Card className="bg-cream-50">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <ShieldAlert className="h-4 w-4 text-olive" />
                    Solver-Derived Decision Intelligence
                  </CardTitle>
                  <CardDescription>
                    Explanations extracted strictly from OR-Tools variables, constraints, and rejected alternatives.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2.5">
                  {latestResult.decision_intelligence.map((exp, idx) => (
                    <div key={`${exp.entity_ref}-${idx}`} className="rounded-lg border border-oat bg-cream p-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-bold text-forest">{exp.title}</span>
                        <StatusBadge
                          label={exp.category}
                          tone={exp.severity === "critical" ? "danger" : exp.severity === "warning" ? "warning" : "info"}
                        />
                      </div>
                      <p className="mt-1 text-xs text-forest-500">{exp.summary}</p>
                      <p className="mt-1 font-mono text-[11px] text-forest-400">{exp.metrics_detail}</p>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </>
          )}

          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Persisted Scenario History</CardTitle>
              <CardDescription>Organization-scoped SimPy &amp; OR-Tools scenario audit trail.</CardDescription>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-oat text-[11px] uppercase text-forest-400">
                  <tr>
                    <th className="py-2 pr-3">Code</th>
                    <th className="py-2 pr-3">Scenario</th>
                    <th className="py-2 pr-3">Type</th>
                    <th className="py-2 pr-3">Power Cap</th>
                    <th className="py-2 pr-3">Origin</th>
                    <th className="py-2">Executed</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-oat">
                  {history.map((h) => (
                    <tr key={h.id}>
                      <td className="py-2 pr-3 font-mono text-[11px]">{h.run_code}</td>
                      <td className="py-2 pr-3 font-semibold text-forest">{h.scenario_name}</td>
                      <td className="py-2 pr-3">{h.scenario_type}</td>
                      <td className="py-2 pr-3 tabular-nums">{formatPowerKw(h.depot_power_cap_kw)}</td>
                      <td className="py-2 pr-3">
                        <StatusBadge label={h.status} tone="info" />
                      </td>
                      <td className="py-2 text-forest-400">{formatDateTime(h.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};
