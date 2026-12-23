import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileText, Printer } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import {
  useChargingSessionsQuery,
  useDepotsQuery,
  useOptimizationRunsQuery,
  useOrdersQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { enterpriseService } from "@/services/enterprise-service";
import { useAuthStore } from "@/stores/auth-store";
import { useDepotStore } from "@/stores/depot-store";
import { exportRowsToCsv, formatDateTime } from "@/utils/formatters";

const ENTERPRISE_REPORTS = [
  {
    id: "fleet_performance",
    title: "Fleet Performance Report",
    description: "Vehicle inventory, categories, SoC capacity, and energy efficiency metrics.",
  },
  {
    id: "delivery_performance",
    title: "Delivery Performance Report",
    description: "Order distances, durations, city regions, and delivery completion status.",
  },
  {
    id: "energy_consumption",
    title: "Energy Consumption Report",
    description: "Depot kWh demand, reconstructed intervals, and energy expenditure rollup.",
  },
  {
    id: "charging_sessions",
    title: "Charging Session Report",
    description: "EVSE session durations, energy delivered, power draw, and measurement provenance.",
  },
  {
    id: "depot_utilization",
    title: "Depot Utilization Report",
    description: "Power allocation, headroom, charger counts, and depot throughput performance.",
  },
  {
    id: "tariff_financial",
    title: "Tariff & Financial Report",
    description: "Verified tariff rates, demand charges, and unit cost economics per session/delivery.",
  },
  {
    id: "optimization_comparison",
    title: "Optimization Comparison Report",
    description: "Same-workload baseline vs optimized operating cost and peak kW comparison.",
  },
  {
    id: "simulation_summary",
    title: "Simulation Report",
    description: "Digital twin chaos experiments, disruption impacts, and re-optimization summaries.",
  },
  {
    id: "predictive_model_performance",
    title: "Predictive Model Performance Report",
    description: "Registered ML versions, holdout evaluation metrics, and approval/fallback status.",
  },
];

export const ReportsPage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const queryClient = useQueryClient();

  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);
  const { data: ordersResp } = useOrdersQuery(selectedDepotId);
  const { data: sessionsResp } = useChargingSessionsQuery(selectedDepotId);
  const { data: depotsResp } = useDepotsQuery();
  const { data: runsResp } = useOptimizationRunsQuery(selectedDepotId);

  const { data: history = [] } = useQuery({
    queryKey: ["backend", "report-history"],
    queryFn: () => enterpriseService.getReportHistory(),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const exportMut = useMutation({
    mutationFn: async (reportType: string) => {
      if (!accessToken) {
        const demoRowsMap: Record<string, Record<string, unknown>[]> = {
          fleet_performance: (vehiclesResp?.data ?? []).map((v) => ({ code: v.code, status: v.status, socPct: v.currentSocPct })),
          delivery_performance: (ordersResp?.data ?? []).map((o) => ({ id: o.id, status: o.status, distanceKm: o.distanceKm })),
          charging_sessions: (sessionsResp?.data ?? []).map((s) => ({ id: s.id, powerKw: s.allocatedPowerKw, deliveredKwh: s.energyDeliveredKwh })),
          energy_consumption: (depotsResp?.data ?? []).map((d) => ({ depot: d.name, kwh: d.todayEnergyKwh })),
          depot_utilization: (depotsResp?.data ?? []).map((d) => ({ depot: d.name, kw: d.currentPowerKw, capKw: d.powerLimitKw })),
          tariff_financial: (depotsResp?.data ?? []).map((d) => ({ depot: d.name, costUsd: d.todayEnergyCostUsd })),
          optimization_comparison: (runsResp?.data ?? []).map((r) => ({ runId: r.id, status: r.validationStatus })),
          simulation_summary: [{ notice: "Demo Mode preview — sign in for live PostgreSQL history" }],
          predictive_model_performance: [{ notice: "Demo Mode preview — sign in for live ML registry" }],
        };
        exportRowsToCsv(`voltops-demo-${reportType}.csv`, demoRowsMap[reportType] ?? []);
        return;
      }
      const csvText = (await enterpriseService.generateReport({
        report_type: reportType,
        report_format: "csv",
      })) as string;
      const blob = new Blob([csvText], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `voltops_${reportType}.csv`;
      link.click();
      URL.revokeObjectURL(url);
    },
    onSuccess: () => {
      if (accessToken) {
        void queryClient.invalidateQueries({ queryKey: ["backend", "report-history"] });
      }
    },
  });

  return (
    <div className="space-y-5">
      <PageHeader
        title="Operational & Financial Reports"
        description="Audit-ready CSV and printable PDF extracts across all 9 VoltOps operational, financial, simulation, and ML domains."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Reports" }]}
        badge={accessToken ? "LIVE POSTGRESQL EXPORTS" : "DEMO PREVIEW MODE"}
        actions={
          <Button variant="outline" size="sm" onClick={() => window.print()}>
            <Printer className="h-3.5 w-3.5" /> Print / Save PDF
          </Button>
        }
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {ENTERPRISE_REPORTS.map((rep) => (
          <Card key={rep.id} className="bg-cream-50">
            <CardHeader>
              <div className="flex items-start justify-between gap-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <FileText className="h-4 w-4 text-olive" />
                  {rep.title}
                </CardTitle>
                <StatusBadge label={accessToken ? "Backend" : "Demo"} tone={accessToken ? "success" : "neutral"} />
              </div>
              <CardDescription>{rep.description}</CardDescription>
            </CardHeader>
            <CardContent className="flex gap-2">
              <Button
                size="sm"
                className="flex-1"
                disabled={exportMut.isPending}
                onClick={() => exportMut.mutate(rep.id)}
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

      {accessToken && (
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Report Generation History</CardTitle>
            <CardDescription>Audited organization report exports stored in PostgreSQL.</CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-oat text-[11px] uppercase text-forest-400">
                <tr>
                  <th className="py-2 pr-3">Report Type</th>
                  <th className="py-2 pr-3">Format</th>
                  <th className="py-2 pr-3">Rows</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2">Generated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-oat">
                {history.map((h) => (
                  <tr key={h.id}>
                    <td className="py-2 pr-3 font-semibold text-forest">{h.report_type}</td>
                    <td className="py-2 pr-3 uppercase">{h.report_format}</td>
                    <td className="py-2 pr-3 tabular-nums">{h.row_count}</td>
                    <td className="py-2 pr-3"><StatusBadge label={h.status} tone="success" /></td>
                    <td className="py-2 text-forest-400">{formatDateTime(h.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}
    </div>
  );
};
