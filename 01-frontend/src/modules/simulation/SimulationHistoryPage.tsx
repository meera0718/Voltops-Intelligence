import React from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { DEMO_SIMULATION_HISTORY } from "@/services/demo-data";
import type { SimulationHistoryRecord } from "@/types";
import { formatCurrency, formatDateTime, formatPowerKw } from "@/utils/formatters";

export const SimulationHistoryPage: React.FC = () => {
  const columns: ColumnDef<SimulationHistoryRecord>[] = [
    { key: "name", header: "Scenario", render: (r) => <span className="font-bold">{r.name}</span> },
    { key: "created", header: "Run Date", render: (r) => formatDateTime(r.createdAt) },
    {
      key: "disruption",
      header: "Disruption",
      render: (r) =>
        r.disruptionInjected ? (
          <StatusBadge label={r.disruptionInjected} tone="warning" />
        ) : (
          <StatusBadge label="Nominal" tone="success" />
        ),
    },
    {
      key: "completion",
      header: "Completion",
      align: "right",
      render: (r) => `${r.completionRatePct}%`,
    },
    {
      key: "peak",
      header: "Peak Load",
      align: "right",
      render: (r) => formatPowerKw(r.peakDepotLoadKw),
    },
    {
      key: "cost",
      header: "Est. Cost",
      align: "right",
      render: (r) => formatCurrency(r.estimatedEnergyCostUsd),
    },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Simulation History"
        description="Archive of Digital Twin and Chaos Mode scenario runs (Demo Simulated)."
        breadcrumbs={[
          { label: "Simulation", to: "/app/simulation" },
          { label: "History" },
        ]}
        actions={
          <Link to="/app/simulation">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" /> Digital Twin
            </Button>
          </Link>
        }
      />

      <DataTable data={DEMO_SIMULATION_HISTORY} columns={columns} getRowKey={(r) => r.id} />
    </div>
  );
};
