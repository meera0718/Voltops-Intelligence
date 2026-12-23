import React from "react";
import { Download, FileText, Printer } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import {
  useChargingSessionsQuery,
  useDepotsQuery,
  useOptimizationRunsQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { useDepotStore } from "@/stores/depot-store";
import { exportRowsToCsv } from "@/utils/formatters";

export const ReportsPage: React.FC = () => {
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);
  const { data: sessionsResp } = useChargingSessionsQuery(selectedDepotId);
  const { data: depotsResp } = useDepotsQuery();
  const { data: runsResp } = useOptimizationRunsQuery(selectedDepotId);

  const vehicles = vehiclesResp?.data ?? [];
  const sessions = sessionsResp?.data ?? [];
  const depots = depotsResp?.data ?? [];
  const runs = runsResp?.data ?? [];

  const reports = [
    {
      id: "daily-fleet",
      title: "Daily Fleet Operations Report",
      description: "Vehicle inventory, SoC levels, battery health, and operational availability.",
      rows: vehicles.map((v) => ({
        code: v.code,
        category: v.category,
        status: v.status,
        socPct: v.currentSocPct,
        healthPct: v.batteryHealthPct,
      })),
    },
    {
      id: "charging",
      title: "Charging Operations Report",
      description: "Active, scheduled, and completed EVSE sessions with kW/kVA and energy delivered.",
      rows: sessions.map((s) => ({
        sessionId: s.id,
        vehicleId: s.vehicleId,
        chargerId: s.chargerId,
        powerKw: s.allocatedPowerKw,
        apparentKva: s.apparentPowerKva,
        deliveredKwh: s.energyDeliveredKwh,
        costUsd: s.estimatedCostUsd,
      })),
    },
    {
      id: "energy",
      title: "Energy & Tariff Cost Report",
      description: "Depot kWh consumption and daily electricity expenditure summary.",
      rows: depots.map((d) => ({
        depot: d.name,
        todayEnergyKwh: d.todayEnergyKwh,
        todayCostUsd: d.todayEnergyCostUsd,
      })),
    },
    {
      id: "depot-power",
      title: "Depot Power & Headroom Report",
      description: "Active power (kW), apparent power (kVA), power limits, and transformer capacity.",
      rows: depots.map((d) => ({
        depot: d.name,
        activeKw: d.currentPowerKw,
        apparentKva: d.apparentPowerKva,
        limitKw: d.powerLimitKw,
        transformerKva: d.transformerCapacityKva,
      })),
    },
    {
      id: "optimization-comparison",
      title: "Optimization Comparison Report",
      description: "Same-workload baseline vs optimized operating cost and peak kW comparison.",
      rows: runs.map((r) => ({
        runId: r.id,
        validationStatus: r.validationStatus,
        baselineCostUsd: r.comparison.baselineOperatingCostUsd,
        optimizedCostUsd: r.comparison.optimizedOperatingCostUsd,
        baselinePeakKw: r.comparison.baselinePeakPowerKw,
        optimizedPeakKw: r.comparison.optimizedPeakPowerKw,
      })),
    },
    {
      id: "financial",
      title: "Financial Performance Report",
      description: "Cost per delivery and fleet energy unit economics (Demo Simulated).",
      rows: runs.map((r) => ({
        runId: r.id,
        sharedOrders: r.comparison.sharedWorkloadOrderCount,
        baselineCostPerDeliveryUsd: r.comparison.baselineCostPerDeliveryUsd,
        optimizedCostPerDeliveryUsd: r.comparison.optimizedCostPerDeliveryUsd,
      })),
    },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Operational & Financial Reports"
        description="Export audit-ready CSV extracts or print PDF summaries across fleet, charging, depot power, and optimization."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Reports" }]}
        badge="DEMO REPORTS"
        actions={
          <Button variant="outline" size="sm" onClick={() => window.print()}>
            <Printer className="h-3.5 w-3.5" /> Print / Save PDF
          </Button>
        }
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {reports.map((rep) => (
          <Card key={rep.id} className="bg-cream-50">
            <CardHeader>
              <div className="flex items-start justify-between gap-2">
                <CardTitle className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-olive" />
                  {rep.title}
                </CardTitle>
                <StatusBadge label={`${rep.rows.length} rows`} tone="neutral" />
              </div>
              <CardDescription>{rep.description}</CardDescription>
            </CardHeader>
            <CardContent className="flex gap-2">
              <Button
                size="sm"
                className="flex-1"
                onClick={() => exportRowsToCsv(`voltops-${rep.id}.csv`, rep.rows)}
              >
                <Download className="h-3.5 w-3.5" /> Export CSV
              </Button>
              <Button variant="outline" size="sm" onClick={() => window.print()}>
                PDF
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
};
