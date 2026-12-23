import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Flame, Pause, Play, RotateCcw } from "lucide-react";
import { DataSourceBadge } from "@/components/common/DataSourceBadge";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { TabsBar } from "@/components/ui/Tabs";
import { useBackendSimulationRunsQuery, useRunBackendSimulationMutation } from "@/hooks/use-backend-data";
import { useDepotsQuery, useOrdersQuery, useVehiclesQuery } from "@/hooks/use-voltops-queries";
import { useAuthStore } from "@/stores/auth-store";
import { useDepotStore } from "@/stores/depot-store";
import type { SimulationStatus } from "@/types";
import { formatPowerKw } from "@/utils/formatters";

export const DigitalTwinPage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const { data: simRunsResp } = useBackendSimulationRunsQuery();
  const runSimMutation = useRunBackendSimulationMutation();
  const latestSimRun = simRunsResp?.items?.[0];

  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { data: depotsResp } = useDepotsQuery();
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);
  const { data: ordersResp } = useOrdersQuery(selectedDepotId);

  const activeDepot =
    (depotsResp?.data ?? []).find((d) => d.id === selectedDepotId) ?? depotsResp?.data[0];
  const vehicles = vehiclesResp?.data ?? [];
  const orders = ordersResp?.data ?? [];

  const [simStatus, setSimStatus] = useState<SimulationStatus>("idle");
  const [speed, setSpeed] = useState<1 | 2 | 5 | 10>(1);
  const [elapsedMinutes, setElapsedMinutes] = useState(0);

  useEffect(() => {
    if (simStatus !== "running") return;
    const timer = window.setInterval(() => {
      setElapsedMinutes((m) => m + 5 * speed);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [simStatus, speed]);

  const simHour = (16 + Math.floor(elapsedMinutes / 60)) % 24;
  const simMin = elapsedMinutes % 60;
  const simulatedClock = `${String(simHour).padStart(2, "0")}:${String(simMin).padStart(2, "0")}`;
  const simulatedLoadKw = Math.round(
    (activeDepot?.currentPowerKw ?? 412) * (1 + Math.sin(elapsedMinutes / 45) * 0.08),
  );

  return (
    <div className="space-y-5">
      <PageHeader
        title="Digital Twin Simulation"
        description="Discrete-event operational twin representing vehicles, batteries, chargers, bays, and grid power limits. Strictly separated from live operational telemetry."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Digital Twin" }]}
        badge="SIMULATED DIGITAL TWIN"
        actions={
          <Link to="/app/simulation/chaos">
            <Button variant="outline" size="sm">
              <Flame className="h-3.5 w-3.5" /> Open Chaos Mode
            </Button>
          </Link>
        }
      />

      {/* Simulation Controls */}
      <Card className="bg-cream-50">
        <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
          <div className="flex flex-wrap items-center gap-2">
            {simStatus === "idle" || simStatus === "paused" ? (
              <Button size="sm" onClick={() => setSimStatus("running")}>
                <Play className="h-3.5 w-3.5" /> {simStatus === "paused" ? "Resume" : "Start"} Simulation
              </Button>
            ) : (
              <Button variant="secondary" size="sm" onClick={() => setSimStatus("paused")}>
                <Pause className="h-3.5 w-3.5" /> Pause
              </Button>
            )}
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setSimStatus("idle");
                setElapsedMinutes(0);
              }}
            >
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </Button>
            {accessToken && (
              <Button
                size="sm"
                variant="secondary"
                disabled={runSimMutation.isPending}
                onClick={() =>
                  runSimMutation.mutate({
                    depot_id: "DEPOT-CHENNAI-01",
                    scenario_name: "SimPy 8h Depot Baseline",
                    scenario_type: "baseline",
                    duration_hours: 8,
                    interval_minutes: 15,
                    speed_multiplier: speed,
                  })
                }
              >
                {runSimMutation.isPending ? "Running SimPy..." : "Run Backend SimPy Twin"}
              </Button>
            )}
            <StatusBadge label={simStatus} />
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <span className="text-xs font-semibold text-forest">Speed:</span>
            <TabsBar
              value={String(speed)}
              onValueChange={(v) => setSpeed(Number(v) as 1 | 2 | 5 | 10)}
              tabs={[
                { value: "1", label: "1x" },
                { value: "2", label: "2x" },
                { value: "5", label: "5x" },
                { value: "10", label: "10x" },
              ]}
            />
            <div className="rounded-md border border-oat bg-forest px-3 py-1.5 font-mono text-xs font-bold text-cream">
              SIM CLOCK {simulatedClock} (+{elapsedMinutes}m)
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Persisted SimPy Backend Run Banner when available */}
      {latestSimRun && (
        <Card className="bg-cream-50">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-sm">
                Latest Persisted SimPy Twin Run: {latestSimRun.run_code} ({latestSimRun.scenario_name})
              </CardTitle>
              <CardDescription>
                Seed {latestSimRun.random_seed} · {latestSimRun.duration_hours}h · {latestSimRun.status}
              </CardDescription>
            </div>
            <DataSourceBadge origin={latestSimRun.data_origin} />
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-4 text-xs">
            <div>
              <span className="text-forest-400">Completed Orders</span>
              <p className="font-bold text-forest">
                {latestSimRun.metrics?.fleet_metrics?.orders_completed ?? 0} / {latestSimRun.metrics?.fleet_metrics?.orders_total ?? 0}
              </p>
            </div>
            <div>
              <span className="text-forest-400">Peak Grid Demand</span>
              <p className="font-bold text-forest">
                {latestSimRun.metrics?.energy_metrics?.peak_grid_demand_kw ?? 0} kW
              </p>
            </div>
            <div>
              <span className="text-forest-400">Grid Energy</span>
              <p className="font-bold text-forest">
                {latestSimRun.metrics?.energy_metrics?.total_grid_energy_kwh ?? 0} kWh
              </p>
            </div>
            <div>
              <span className="text-forest-400">Simulated Cost</span>
              <p className="font-bold text-forest">
                INR {latestSimRun.metrics?.cost_metrics?.simulated_energy_cost_inr ?? 0}
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Twin Metrics */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Simulated Depot Load"
          value={formatPowerKw(simulatedLoadKw)}
          subtitle={`Cap ${formatPowerKw(activeDepot?.powerLimitKw ?? 650)}`}
          icon={Play}
        />
        <StatCard
          title="Simulated BESS Reserve"
          value={`${activeDepot?.bessSocPct ?? 74}%`}
          subtitle={`${activeDepot?.bessCapacityKwh ?? 500} kWh bank`}
          icon={Play}
        />
        <StatCard
          title="Active Twin Vehicles"
          value={vehicles.filter((v) => v.status === "in_transit" || v.status === "charging").length}
          subtitle={`${vehicles.length} modeled`}
          icon={Play}
        />
        <StatCard
          title="Simulated Orders"
          value={orders.length}
          subtitle={`${orders.filter((o) => o.status === "completed").length} completed`}
          icon={Play}
        />
      </div>

      {/* Twin Vehicle & Bay Matrix */}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Simulated Vehicle Battery States</CardTitle>
            <CardDescription>Projected SoC progression during active twin run</CardDescription>
          </CardHeader>
          <CardContent className="divide-y divide-oat text-xs">
            {vehicles.slice(0, 6).map((v) => {
              const delta =
                simStatus === "idle"
                  ? 0
                  : v.status === "charging"
                    ? Math.min(20, Math.round(elapsedMinutes * 0.25))
                    : v.status === "in_transit"
                      ? -Math.min(15, Math.round(elapsedMinutes * 0.12))
                      : 0;
              const simSoc = Math.max(5, Math.min(100, v.currentSocPct + delta));
              return (
                <div key={v.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <p className="font-bold text-forest">{v.code}</p>
                    <p className="text-forest-400">{v.status.replace(/_/g, " ")}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="h-2 w-24 overflow-hidden rounded-full bg-oat">
                      <div className="h-full bg-olive" style={{ width: `${simSoc}%` }} />
                    </div>
                    <span className="w-10 text-right font-bold tabular-nums">{simSoc}%</span>
                  </div>
                </div>
              );
            })}
          </CardContent>
        </Card>

        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Depot Electrical &amp; Bay Digital Twin</CardTitle>
            <CardDescription>{activeDepot?.name} simulated physical infrastructure</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-2.5 text-xs">
            {(activeDepot?.bays ?? []).map((bay) => (
              <div key={bay.id} className="rounded border border-oat bg-cream p-3">
                <div className="flex items-center justify-between">
                  <span className="font-bold">{bay.label}</span>
                  <StatusBadge label={bay.status} />
                </div>
                <p className="mt-1 text-[11px] text-forest-400">
                  {bay.vehicleId ? `Vehicle: ${bay.vehicleId}` : "Unoccupied"}
                </p>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
