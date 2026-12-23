import React from "react";
import { Database, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { cn } from "@/utils/cn";

export type ProvenanceLabel =
  | "REAL_HISTORICAL_DATA"
  | "LIVE_CONNECTED_DATA"
  | "RECONSTRUCTED_DATA"
  | "SIMULATED_DEMO_DATA"
  | "DATA_UNAVAILABLE";

const LABELS: Record<ProvenanceLabel, { text: string; style: string }> = {
  REAL_HISTORICAL_DATA: {
    text: "REAL HISTORICAL DATA",
    style: "border-[#174D36] bg-[#EEF5F1] text-[#174D36]",
  },
  LIVE_CONNECTED_DATA: {
    text: "LIVE CONNECTED DATA",
    style: "border-[#5F6B3A] bg-[#EBF0DC] text-[#3F4B1F]",
  },
  RECONSTRUCTED_DATA: {
    text: "RECONSTRUCTED DATA",
    style: "border-[#2C646B] bg-[#DFECEE] text-[#1E4A50]",
  },
  SIMULATED_DEMO_DATA: {
    text: "SIMULATED DEMO DATA",
    style: "border-[#B57B24] bg-[#F7ECDA] text-[#7D5211]",
  },
  DATA_UNAVAILABLE: {
    text: "DATA UNAVAILABLE",
    style: "border-[#A63A3A] bg-[#F5E1E1] text-[#7E2424]",
  },
};

export const DataSourceBadge: React.FC<{ origin: string; className?: string }> = ({
  origin,
  className,
}) => {
  const key = (origin in LABELS ? origin : "REAL_HISTORICAL_DATA") as ProvenanceLabel;
  const meta = LABELS[key];
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-bold tracking-wider uppercase whitespace-nowrap",
        meta.style,
        className,
      )}
    >
      {meta.text}
    </span>
  );
};

export interface ProvenanceDatasetItem {
  slug: string;
  name: string;
  publisher: string;
  license: string;
  publication_period: string;
  source_url: string;
  latest_run?: {
    status: string;
    original_row_count: number;
    accepted_row_count: number;
    rejected_row_count: number;
  } | null;
}

export const DatasetProvenancePanel: React.FC<{
  datasets: ProvenanceDatasetItem[];
  onRefreshAggregates?: () => void;
  isRefreshing?: boolean;
}> = ({ datasets, onRefreshAggregates, isRefreshing }) => (
  <Card className="bg-cream-50">
    <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
      <div>
        <CardTitle className="flex items-center gap-2">
          <Database className="h-4 w-4 text-olive" /> Canonical Dataset Provenance &amp; Ingestion Audit
        </CardTitle>
        <CardDescription>
          PostgreSQL-backed sources shared across Overview, Fleet Operations, Depot Energy, and ROI dashboards
        </CardDescription>
      </div>
      {onRefreshAggregates && (
        <Button variant="outline" size="sm" onClick={onRefreshAggregates} disabled={isRefreshing}>
          <RefreshCw className={cn("h-3.5 w-3.5", isRefreshing && "animate-spin")} />
          {isRefreshing ? "Refreshing..." : "Refresh DB Aggregates"}
        </Button>
      )}
    </CardHeader>
    <CardContent className="grid gap-3 md:grid-cols-2">
      {datasets.map((ds) => (
        <div key={ds.slug} className="rounded-md border border-oat bg-cream p-3 text-xs space-y-1">
          <div className="flex items-start justify-between gap-2">
            <p className="font-bold text-forest">{ds.name}</p>
            <DataSourceBadge
              origin={
                ds.latest_run?.status === "auth_required"
                  ? "DATA_UNAVAILABLE"
                  : ds.slug === "tnerc_tariffs"
                    ? "REAL_HISTORICAL_DATA"
                    : "REAL_HISTORICAL_DATA"
              }
            />
          </div>
          <p className="text-forest-400">
            Publisher: {ds.publisher} · License: <strong>{ds.license}</strong>
          </p>
          <p className="text-forest-400">Period: {ds.publication_period}</p>
          {ds.latest_run && (
            <p className="font-mono text-[11px] text-forest">
              Status: {ds.latest_run.status} | Orig: {ds.latest_run.original_row_count.toLocaleString()} |
              Accepted: {ds.latest_run.accepted_row_count.toLocaleString()} | Rejected:{" "}
              {ds.latest_run.rejected_row_count.toLocaleString()}
            </p>
          )}
        </div>
      ))}
    </CardContent>
  </Card>
);
