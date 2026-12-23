import React from "react";
import { Info, Radio } from "lucide-react";
import { useOrganizationWebSocket } from "@/hooks/use-organization-ws";
import type { AppDataMode } from "@/services/api-client";
import { useAuthStore } from "@/stores/auth-store";

const MODE_LABELS: Record<AppDataMode, string> = {
  PRODUCTION_API: "PRODUCTION_API (Authenticated PostgreSQL + OR-Tools CP-SAT)",
  HISTORICAL_DATA: "HISTORICAL_DATA (Canonical PostgreSQL Public Datasets)",
  SIMULATION: "SIMULATION (Digital Twin / Scenario Testing)",
  DEMO: "DEMO / SIMULATED MODE: Displaying controlled demonstration fallback where backend auth is not active.",
};

export const DemoBanner: React.FC<{ message?: string }> = ({ message }) => {
  const dataMode = useAuthStore((s) => s.dataMode);
  const setDataMode = useAuthStore((s) => s.setDataMode);
  const ws = useOrganizationWebSocket();

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-olive-200 bg-olive-50/80 px-3.5 py-2 text-xs text-forest">
      <div className="flex items-center gap-2.5">
        <Info className="h-4 w-4 shrink-0 text-olive-600" />
        <span className="font-medium">{message ?? MODE_LABELS[dataMode]}</span>
      </div>
      <div className="flex items-center gap-2">
        <span className="inline-flex items-center gap-1 rounded border border-oat bg-cream-50 px-2 py-0.5 text-[10px] font-semibold">
          <Radio className={`h-3 w-3 ${ws.connected ? "text-olive" : "text-forest-300"}`} />
          WS: {ws.connected ? "AUTHENTICATED (Devices UNAVAILABLE)" : "OFFLINE"}
        </span>
        <select
          aria-label="Application Data Mode"
          value={dataMode}
          onChange={(e) => setDataMode(e.target.value as AppDataMode)}
          className="rounded border border-oat bg-cream-50 px-2 py-0.5 text-[11px] font-semibold text-forest"
        >
          <option value="PRODUCTION_API">PRODUCTION_API</option>
          <option value="HISTORICAL_DATA">HISTORICAL_DATA</option>
          <option value="SIMULATION">SIMULATION</option>
          <option value="DEMO">DEMO</option>
        </select>
      </div>
    </div>
  );
};
