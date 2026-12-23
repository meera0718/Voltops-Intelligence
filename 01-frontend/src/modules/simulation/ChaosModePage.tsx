import React, { useState } from "react";
import { Flame, ShieldAlert } from "lucide-react";
import { MetricCard } from "@/components/common/MetricCard";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Select } from "@/components/ui/Input";
import { useRunBackendSimulationMutation } from "@/hooks/use-backend-data";
import { useAuthStore } from "@/stores/auth-store";
import { useDepotStore } from "@/stores/depot-store";
import type { ChaosDisruptionResult, DisruptionType } from "@/types";
import { formatCurrency, formatPowerKw } from "@/utils/formatters";

const SCENARIO_TEMPLATES: Record<DisruptionType, Omit<ChaosDisruptionResult, "id" | "injectedAt" | "depotId">> = {
  vehicle_breakdown: {
    disruptionType: "vehicle_breakdown",
    targetLabel: "EV-VAN-101 Drivetrain Fault",
    originalPlanSummary: { assignedOrders: 10, onTimeRatePct: 100, estimatedCostUsd: 486.4, peakLoadKw: 545 },
    updatedPlanSummary: { assignedOrders: 10, onTimeRatePct: 90, estimatedCostUsd: 528.9, peakLoadKw: 572 },
    reassignedVehicles: [
      { orderNumber: "VO-2026-8841", fromVehicle: "EV-VAN-101", toVehicle: "EV-CAR-301", reason: "Available at Oakwood with 91% SoC" },
    ],
    revisedChargingSlots: [
      { vehicleCode: "EV-CAR-301", chargerCode: "EVSE-OAK-03", window: "22:30–23:45", powerKw: 120 },
    ],
    recoveryTimeMinutes: 14,
    additionalCostUsd: 42.5,
    deliveryImpactSummary: "1 order delayed by ~14 minutes due to depot vehicle swap (Demo Simulation).",
    isSimulated: true,
  },
  charger_failure: {
    disruptionType: "charger_failure",
    targetLabel: "EVSE-OAK-01 (150 kW) Isolation Fault",
    originalPlanSummary: { assignedOrders: 10, onTimeRatePct: 100, estimatedCostUsd: 486.4, peakLoadKw: 545 },
    updatedPlanSummary: { assignedOrders: 10, onTimeRatePct: 100, estimatedCostUsd: 504.2, peakLoadKw: 518 },
    reassignedVehicles: [],
    revisedChargingSlots: [
      { vehicleCode: "EV-VAN-102", chargerCode: "EVSE-OAK-03", window: "16:30–18:10", powerKw: 120 },
    ],
    recoveryTimeMinutes: 6,
    additionalCostUsd: 17.8,
    deliveryImpactSummary: "EV-VAN-102 moved to EVSE-OAK-03 (120 kW); all delivery windows preserved.",
    isSimulated: true,
  },
  rush_order: {
    disruptionType: "rush_order",
    targetLabel: "Rush Order Injection (28 km, 900 kg)",
    originalPlanSummary: { assignedOrders: 10, onTimeRatePct: 100, estimatedCostUsd: 486.4, peakLoadKw: 545 },
    updatedPlanSummary: { assignedOrders: 11, onTimeRatePct: 91, estimatedCostUsd: 551.0, peakLoadKw: 590 },
    reassignedVehicles: [
      { orderNumber: "VO-RUSH-9001", fromVehicle: "UNASSIGNED", toVehicle: "EV-VAN-104", reason: "84% SoC standby capacity" },
    ],
    revisedChargingSlots: [
      { vehicleCode: "EV-VAN-104", chargerCode: "EVSE-SOU-02", window: "21:00–22:45", powerKw: 115 },
    ],
    recoveryTimeMinutes: 11,
    additionalCostUsd: 64.6,
    deliveryImpactSummary: "Rush order absorbed with 11-min dispatch buffer and off-peak recharge.",
    isSimulated: true,
  },
  traffic_increase: {
    disruptionType: "traffic_increase",
    targetLabel: "+35% Corridor Congestion & HVAC Draw",
    originalPlanSummary: { assignedOrders: 10, onTimeRatePct: 100, estimatedCostUsd: 486.4, peakLoadKw: 545 },
    updatedPlanSummary: { assignedOrders: 10, onTimeRatePct: 80, estimatedCostUsd: 539.0, peakLoadKw: 560 },
    reassignedVehicles: [],
    revisedChargingSlots: [
      { vehicleCode: "EV-COM-201", chargerCode: "EVSE-OAK-04", window: "20:45–23:30", powerKw: 165 },
    ],
    recoveryTimeMinutes: 22,
    additionalCostUsd: 52.6,
    deliveryImpactSummary: "2 afternoon deliveries experience traffic slippage; earlier depot recharge triggered.",
    isSimulated: true,
  },
  depot_power_cap_drop: {
    disruptionType: "depot_power_cap_drop",
    targetLabel: "Utility Curtailment: Depot Cap Dropped to 400 kW",
    originalPlanSummary: { assignedOrders: 10, onTimeRatePct: 100, estimatedCostUsd: 486.4, peakLoadKw: 545 },
    updatedPlanSummary: { assignedOrders: 10, onTimeRatePct: 90, estimatedCostUsd: 519.8, peakLoadKw: 396 },
    reassignedVehicles: [],
    revisedChargingSlots: [
      { vehicleCode: "EV-VAN-102", chargerCode: "EVSE-OAK-01", window: "22:00–00:30", powerKw: 100 },
      { vehicleCode: "EV-COM-202", chargerCode: "EVSE-OAK-04", window: "22:00–01:15", powerKw: 130 },
    ],
    recoveryTimeMinutes: 18,
    additionalCostUsd: 33.4,
    deliveryImpactSummary: "Active charging throttled under 400 kW curtailment ceiling using BESS assist.",
    isSimulated: true,
  },
  tariff_spike: {
    disruptionType: "tariff_spike",
    targetLabel: "Emergency Super-Peak Tariff ($0.48/kWh)",
    originalPlanSummary: { assignedOrders: 10, onTimeRatePct: 100, estimatedCostUsd: 486.4, peakLoadKw: 545 },
    updatedPlanSummary: { assignedOrders: 10, onTimeRatePct: 100, estimatedCostUsd: 514.2, peakLoadKw: 565 },
    reassignedVehicles: [],
    revisedChargingSlots: [
      { vehicleCode: "EV-VAN-103", chargerCode: "EVSE-OAK-02", window: "22:00–23:40", powerKw: 145 },
    ],
    recoveryTimeMinutes: 5,
    additionalCostUsd: 27.8,
    deliveryImpactSummary: "Non-urgent EVSE load deferred past 22:00 to avoid $0.48/kWh spike.",
    isSimulated: true,
  },
};

export const ChaosModePage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const runSimMutation = useRunBackendSimulationMutation();
  const [backendChaosSummary, setBackendChaosSummary] = useState<string | null>(null);
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const [selectedDisruption, setSelectedDisruption] = useState<DisruptionType>("vehicle_breakdown");
  const [result, setResult] = useState<ChaosDisruptionResult>({
    ...SCENARIO_TEMPLATES.vehicle_breakdown,
    id: "chaos-initial",
    injectedAt: new Date().toISOString(),
    depotId: selectedDepotId,
  });

  const injectDisruption = async () => {
    const template = SCENARIO_TEMPLATES[selectedDisruption];
    setResult({
      ...template,
      id: `chaos-${Date.now()}`,
      injectedAt: new Date().toISOString(),
      depotId: selectedDepotId,
    });
    if (accessToken) {
      const eventMap: Record<
        DisruptionType,
        "vehicle_breakdown" | "charger_failure" | "rush_orders" | "power_cap_reduction" | "traffic_congestion" | "tariff_change"
      > = {
        vehicle_breakdown: "vehicle_breakdown",
        charger_failure: "charger_failure",
        rush_order: "rush_orders",
        traffic_increase: "traffic_congestion",
        depot_power_cap_drop: "power_cap_reduction",
        tariff_spike: "tariff_change",
      };
      const simRes = (await runSimMutation.mutateAsync({
        depot_id: "DEPOT-CHENNAI-01",
        scenario_name: `Chaos: ${selectedDisruption}`,
        scenario_type: "multi_disruption",
        duration_hours: 6,
        trigger_reoptimization_on_chaos: true,
        chaos_events: [
          {
            trigger_minute: 30,
            event_type: eventMap[selectedDisruption],
            magnitude: selectedDisruption === "depot_power_cap_drop" ? 0.6 : 1.5,
          },
        ],
      })) as { run_code: string; reoptimization_triggered: boolean };
      setBackendChaosSummary(
        `Persisted SimPy Chaos run ${simRes.run_code} (OR-Tools reoptimization triggered: ${simRes.reoptimization_triggered ? "YES" : "NO"}).`,
      );
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Chaos Mode — Operational Disruption Testing"
        description="Simulate disruptions and inspect before-and-after recovery impacts. Real-time solver recovery requires connecting the Python simulation & OR-Tools backend."
        breadcrumbs={[
          { label: "Simulation", to: "/app/simulation" },
          { label: "Chaos Mode" },
        ]}
        badge="SIMULATED CHAOS SCENARIO"
      />

      <Card className="bg-cream-50">
        <CardContent className="flex flex-wrap items-end gap-3 py-4">
          <div className="min-w-[260px] flex-1 space-y-1">
            <label htmlFor="chaos-type" className="text-xs font-semibold text-forest">
              Disruption Scenario
            </label>
            <Select
              id="chaos-type"
              value={selectedDisruption}
              onChange={(e) => setSelectedDisruption(e.target.value as DisruptionType)}
            >
              <option value="vehicle_breakdown">Vehicle Breakdown</option>
              <option value="charger_failure">Charger Failure</option>
              <option value="rush_order">Rush Order Injection</option>
              <option value="traffic_increase">Traffic Increase</option>
              <option value="depot_power_cap_drop">Depot Power Cap Reduction</option>
              <option value="tariff_spike">Electricity Tariff Spike</option>
            </Select>
          </div>
          <Button onClick={injectDisruption} disabled={runSimMutation.isPending}>
            <Flame className="h-3.5 w-3.5" /> {runSimMutation.isPending ? "Running SimPy Chaos..." : "Inject Simulated Disruption"}
          </Button>
        </CardContent>
        {backendChaosSummary && (
          <div className="mx-6 mb-4 rounded border border-olive-200 bg-olive-50 px-3 py-2 text-xs font-medium text-forest">
            {backendChaosSummary}
          </div>
        )}
      </Card>

      {/* Impact Summary */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Disruption Event" value={result.targetLabel} highlight />
        <MetricCard label="Recovery Time (Sim)" value={`${result.recoveryTimeMinutes} min`} />
        <MetricCard label="Additional Cost (Sim)" value={`+${formatCurrency(result.additionalCostUsd)}`} />
        <MetricCard
          label="Updated On-Time Rate"
          value={`${result.updatedPlanSummary.onTimeRatePct}%`}
          secondaryValue={`Original ${result.originalPlanSummary.onTimeRatePct}%`}
        />
      </div>

      {/* Before vs After Plan Comparison */}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Original Operational Plan (Before)</CardTitle>
            <CardDescription>Pre-disruption baseline</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3 text-xs">
            <MetricCard label="Assigned Orders" value={String(result.originalPlanSummary.assignedOrders)} />
            <MetricCard label="On-Time Rate" value={`${result.originalPlanSummary.onTimeRatePct}%`} />
            <MetricCard label="Estimated Cost" value={formatCurrency(result.originalPlanSummary.estimatedCostUsd)} />
            <MetricCard label="Peak Depot Load" value={formatPowerKw(result.originalPlanSummary.peakLoadKw)} />
          </CardContent>
        </Card>

        <Card className="border-olive bg-cream-50">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-olive" /> Recovered Operational Plan (After)
              </CardTitle>
              <StatusBadge label="SIMULATED" tone="info" />
            </div>
            <CardDescription>{result.deliveryImpactSummary}</CardDescription>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3 text-xs">
            <MetricCard label="Assigned Orders" value={String(result.updatedPlanSummary.assignedOrders)} />
            <MetricCard label="On-Time Rate" value={`${result.updatedPlanSummary.onTimeRatePct}%`} />
            <MetricCard label="Updated Cost" value={formatCurrency(result.updatedPlanSummary.estimatedCostUsd)} />
            <MetricCard label="Updated Peak Load" value={formatPowerKw(result.updatedPlanSummary.peakLoadKw)} />
          </CardContent>
        </Card>
      </div>

      {/* Reassigned Vehicles & Revised Charging Slots */}
      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Reassigned Vehicles</CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-oat text-xs">
            {result.reassignedVehicles.length === 0 ? (
              <p className="text-forest-400">No vehicle reassignments required for this scenario.</p>
            ) : (
              result.reassignedVehicles.map((r) => (
                <div key={r.orderNumber} className="py-2">
                  <p className="font-bold text-forest">
                    {r.orderNumber}: {r.fromVehicle} → {r.toVehicle}
                  </p>
                  <p className="text-forest-400">{r.reason}</p>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Revised Charging Schedule Slots</CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-oat text-xs">
            {result.revisedChargingSlots.map((slot, idx) => (
              <div key={`${slot.vehicleCode}-${idx}`} className="flex items-center justify-between py-2">
                <div>
                  <p className="font-bold text-forest">
                    {slot.vehicleCode} @ {slot.chargerCode}
                  </p>
                  <p className="text-forest-400">Window: {slot.window}</p>
                </div>
                <span className="font-bold tabular-nums">{formatPowerKw(slot.powerKw)}</span>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
