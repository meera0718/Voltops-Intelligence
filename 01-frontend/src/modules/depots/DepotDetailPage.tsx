import React, { useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ArrowLeft, BatteryCharging, Save, Wrench } from "lucide-react";
import { MetricCard } from "@/components/common/MetricCard";
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorState, LoadingState } from "@/components/common/StateViews";
import { StatusBadge } from "@/components/common/StatusBadge";
import { ChargingGanttTimeline } from "@/modules/charging/ChargingGanttTimeline";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { TabsBar } from "@/components/ui/Tabs";
import {
  useChargersQuery,
  useChargingSessionsQuery,
  useDepotsQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { useDepotStore } from "@/stores/depot-store";
import {
  formatApparentPowerKva,
  formatEnergyKwh,
  formatPowerKw,
} from "@/utils/formatters";
import { cn } from "@/utils/cn";

type DepotTab = "overview" | "layout" | "infrastructure" | "schedule" | "electrical" | "equipment";

export const DepotDetailPage: React.FC = () => {
  const { depotId } = useParams<{ depotId: string }>();
  const { pathname } = useLocation();
  const initialTab: DepotTab = pathname.endsWith("/layout") ? "layout" : "overview";
  const [activeTab, setActiveTab] = useState<DepotTab>(initialTab);

  const { data: depotsResp, isLoading: depotsLoading } = useDepotsQuery();
  const { data: chargersResp } = useChargersQuery(depotId);
  const { data: sessionsResp } = useChargingSessionsQuery(depotId);
  const { data: vehiclesResp } = useVehiclesQuery(depotId);
  const updateDepotPowerLimit = useDepotStore((s) => s.updateDepotPowerLimit);

  const depot = (depotsResp?.data ?? []).find((d) => d.id === depotId);
  const [capInput, setCapInput] = useState<number>(depot?.powerLimitKw ?? 650);

  if (depotsLoading && !depot) {
    return <LoadingState label="Loading depot configuration..." />;
  }

  if (!depot) {
    return (
      <div className="space-y-4">
        <Link to="/app/depots">
          <Button variant="outline" size="sm">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Depots
          </Button>
        </Link>
        <ErrorState title="Depot not found" message={`No depot matching "${depotId}".`} />
      </div>
    );
  }

  const chargers = chargersResp?.data ?? [];
  const sessions = sessionsResp?.data ?? [];
  const vehicles = vehiclesResp?.data ?? [];
  const availableCapacityKw = Math.max(0, depot.powerLimitKw - depot.currentPowerKw);

  return (
    <div className="space-y-5">
      <PageHeader
        title={`${depot.name} (${depot.code})`}
        description={depot.address}
        breadcrumbs={[
          { label: "Depots", to: "/app/depots" },
          { label: depot.name },
        ]}
        badge="DEMO_MODE"
        actions={
          <Link to="/app/dashboard/depot-energy">
            <Button size="sm">Open Depot Energy Dashboard</Button>
          </Link>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <MetricCard
          label="Active Power (kW)"
          value={formatPowerKw(depot.currentPowerKw)}
          secondaryValue={formatApparentPowerKva(depot.apparentPowerKva)}
          highlight
        />
        <MetricCard label="Configured Power Limit" value={formatPowerKw(depot.powerLimitKw)} />
        <MetricCard label="Available Capacity" value={formatPowerKw(availableCapacityKw)} />
        <MetricCard
          label="Charging Bays / EVSE"
          value={`${depot.totalBays} Bays · ${depot.totalChargers} EVSE`}
        />
        <MetricCard label="Today Energy" value={formatEnergyKwh(depot.todayEnergyKwh)} />
      </div>

      <TabsBar
        value={activeTab}
        onValueChange={(v) => setActiveTab(v as DepotTab)}
        tabs={[
          { value: "overview", label: "Overview" },
          { value: "layout", label: "Visual Bay Layout", count: depot.bays.length },
          { value: "infrastructure", label: "Charging Infrastructure", count: chargers.length },
          { value: "schedule", label: "Charging Schedule", count: sessions.length },
          { value: "electrical", label: "Electrical Config" },
          { value: "equipment", label: "Equipment Status" },
        ]}
      />

      {activeTab === "overview" && (
        <div className="grid gap-5 lg:grid-cols-2">
          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Connected Fleet Summary</CardTitle>
              <CardDescription>{vehicles.length} vehicles assigned to {depot.name}</CardDescription>
            </CardHeader>
            <CardContent className="divide-y divide-oat text-xs">
              {vehicles.map((v) => (
                <div key={v.id} className="flex items-center justify-between py-2">
                  <Link to={`/app/fleet/${v.id}`} className="font-bold text-forest hover:underline">
                    {v.code} — {v.name}
                  </Link>
                  <div className="flex items-center gap-2">
                    <span className="tabular-nums font-semibold">{v.currentSocPct}% SoC</span>
                    <StatusBadge label={v.status} />
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>On-Site BESS &amp; Transformer Telemetry</CardTitle>
              <CardDescription>Demo storage buffer &amp; apparent power headroom</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div className="rounded-md border border-oat bg-cream p-3">
                <p className="font-bold text-forest">
                  Stationary BESS: {depot.bessCapacityKwh} kWh ({depot.bessSocPct}% SoC)
                </p>
                <p className="mt-1 text-forest-400">
                  Transformer Rating: {depot.transformerCapacityKva} kVA · Power Factor:{" "}
                  {depot.powerFactor}
                </p>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === "layout" && (
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Visual Depot Charging Bay Floorplan</CardTitle>
            <CardDescription>
              Live bay occupancy, assigned EVSE hardware, and out-of-service bays
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {depot.bays.map((bay) => {
                const chg = chargers.find((c) => c.id === bay.chargerId);
                const occVeh = vehicles.find(
                  (v) => v.id === (chg?.activeVehicleId ?? bay.vehicleId),
                );
                const isOut = bay.status === "out_of_service" || chg?.status === "faulted";
                const isOccupied = Boolean(occVeh) || bay.status === "occupied";
                return (
                  <div
                    key={bay.id}
                    className={cn(
                      "rounded-lg border p-4 text-xs transition-colors",
                      isOut
                        ? "border-[#E3B7B7] bg-[#F5E1E1]/60"
                        : isOccupied
                          ? "border-forest bg-forest text-cream"
                          : "border-oat-300 bg-cream",
                    )}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-extrabold">{bay.label}</span>
                      <StatusBadge
                        label={isOut ? "out of service" : isOccupied ? "occupied" : "available"}
                        tone={isOut ? "danger" : isOccupied ? "success" : "neutral"}
                      />
                    </div>
                    <p
                      className={cn(
                        "mt-2 font-semibold",
                        isOccupied && !isOut ? "text-[#C4D6CC]" : "text-forest-400",
                      )}
                    >
                      Charger: {chg ? `${chg.code} (${chg.maxPowerKw} kW)` : "No EVSE mounted"}
                    </p>
                    {occVeh ? (
                      <div className="mt-2 rounded bg-[#123E2B] px-2.5 py-1.5 text-[#F5EEDC]">
                        <p className="font-bold">{occVeh.code}</p>
                        <p className="text-[11px] text-[#A7B27B]">
                          SoC {occVeh.currentSocPct}% → {occVeh.targetSocPct}%
                        </p>
                      </div>
                    ) : (
                      <p className="mt-3 text-[11px] opacity-75">
                        {isOut ? "Bay blocked for maintenance" : "Ready for vehicle pull-in"}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "infrastructure" && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {chargers.map((c) => (
            <Card key={c.id} className="bg-cream-50">
              <CardContent className="space-y-2 pt-4 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-forest">{c.code}</span>
                  <StatusBadge label={c.status} />
                </div>
                <p className="text-forest-400">
                  {c.name} · {c.connectorType} · Max {c.maxPowerKw} kW
                </p>
                <p className="font-semibold tabular-nums">
                  Output: {formatPowerKw(c.currentOutputKw)} ({formatApparentPowerKva(c.apparentOutputKva)})
                </p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {activeTab === "schedule" && (
        <ChargingGanttTimeline
          sessions={sessions}
          chargers={chargers}
          vehicles={vehicles}
          depotPowerLimitKw={depot.powerLimitKw}
        />
      )}

      {activeTab === "electrical" && (
        <Card className="max-w-xl bg-cream-50">
          <CardHeader>
            <CardTitle>Depot Electrical Configuration (Demo)</CardTitle>
            <CardDescription>
              Adjust the soft depot power cap used by the Demo Optimization &amp; Charging engines.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <MetricCard
                label="Transformer Capacity"
                value={formatApparentPowerKva(depot.transformerCapacityKva)}
              />
              <MetricCard label="Assumed Power Factor" value={String(depot.powerFactor)} />
            </div>
            <div className="flex items-end gap-3">
              <div className="flex-1 space-y-1">
                <label htmlFor="depot-cap-kw" className="block font-semibold text-forest">
                  Configured Power Limit (kW)
                </label>
                <Input
                  id="depot-cap-kw"
                  type="number"
                  value={capInput}
                  onChange={(e) => setCapInput(Number(e.target.value))}
                />
              </div>
              <Button onClick={() => updateDepotPowerLimit(depot.id, Math.max(100, capInput))}>
                <Save className="h-3.5 w-3.5" /> Apply Cap
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "equipment" && (
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Wrench className="h-4 w-4 text-olive" /> Equipment Health &amp; Heartbeats
            </CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-oat text-xs">
            {chargers.map((c) => (
              <div key={c.id} className="flex items-center justify-between py-2.5">
                <div>
                  <p className="font-bold text-forest">{c.code} — {c.name}</p>
                  <p className="text-forest-400">Firmware: {c.firmwareVersion}</p>
                </div>
                <div className="flex items-center gap-2">
                  <BatteryCharging className="h-4 w-4 text-olive" />
                  <StatusBadge label={c.status} />
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
};
