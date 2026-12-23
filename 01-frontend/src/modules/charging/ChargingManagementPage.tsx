import React, { useState } from "react";
import { Link } from "react-router-dom";
import { AlertOctagon, BatteryCharging, CalendarClock, Zap } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import {
  useChargersQuery,
  useChargingSessionsQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import type { ChargingSession } from "@/types";
import {
  formatApparentPowerKva,
  formatCurrency,
  formatEnergyKwh,
  formatPowerKw,
  formatTime,
} from "@/utils/formatters";

export const ChargingManagementPage: React.FC = () => {
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { completeChargingSession } = useDashboardStore();
  const { data: sessionsResp } = useChargingSessionsQuery(selectedDepotId);
  const { data: chargersResp } = useChargersQuery(selectedDepotId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);

  const sessions = sessionsResp?.data ?? [];
  const chargers = chargersResp?.data ?? [];
  const vehicles = vehiclesResp?.data ?? [];

  const [selectedSession, setSelectedSession] = useState<ChargingSession | null>(sessions[0] ?? null);

  const activeSessions = sessions.filter((s) => s.status === "active");
  const waitingCount = sessions.filter((s) => s.status === "waiting").length;
  const availableChargers = chargers.filter((c) => c.status === "available").length;
  const faultedChargers = chargers.filter((c) => c.status === "faulted" || c.status === "offline").length;
  const totalPowerKw = activeSessions.reduce((acc, s) => acc + s.allocatedPowerKw, 0);

  const columns: ColumnDef<ChargingSession>[] = [
    {
      key: "id",
      header: "Session",
      render: (s) => <span className="font-mono text-xs font-bold">{s.id}</span>,
    },
    {
      key: "vehicle",
      header: "Vehicle",
      render: (s) => vehicles.find((v) => v.id === s.vehicleId)?.code ?? s.vehicleId,
    },
    {
      key: "charger",
      header: "Charger",
      render: (s) => chargers.find((c) => c.id === s.chargerId)?.code ?? s.chargerId,
    },
    {
      key: "power",
      header: "Power (kW / kVA)",
      align: "right",
      render: (s) => `${formatPowerKw(s.allocatedPowerKw)} (${formatApparentPowerKva(s.apparentPowerKva)})`,
    },
    {
      key: "energy",
      header: "Delivered",
      align: "right",
      render: (s) => formatEnergyKwh(s.energyDeliveredKwh),
    },
    {
      key: "soc",
      header: "SoC Target",
      render: (s) => `${s.currentSocPct}% → ${s.targetSocPct}%`,
    },
    {
      key: "status",
      header: "Status",
      render: (s) => <StatusBadge label={s.status} />,
    },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Charging Management"
        description="Monitor active charging sessions, waiting queues, charger availability, and energy delivered."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Charging Management" }]}
        actions={
          <Link to="/app/charging/schedule">
            <Button size="sm">
              <CalendarClock className="h-3.5 w-3.5" /> Open Schedule Gantt
            </Button>
          </Link>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard title="Active Sessions" value={activeSessions.length} icon={BatteryCharging} />
        <StatCard title="Waiting Vehicles" value={waitingCount} icon={BatteryCharging} />
        <StatCard title="Available Chargers" value={availableChargers} icon={Zap} />
        <StatCard title="Faulted Chargers" value={faultedChargers} icon={AlertOctagon} />
        <StatCard title="Active Charge Power" value={formatPowerKw(totalPowerKw)} icon={Zap} />
      </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <DataTable
            data={sessions}
            columns={columns}
            getRowKey={(s) => s.id}
            selectedRowKey={selectedSession?.id}
            onRowClick={setSelectedSession}
          />
        </div>

        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Session Details</CardTitle>
            <CardDescription>
              {selectedSession ? `Inspecting ${selectedSession.id}` : "Select a session row"}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            {selectedSession && (
              <>
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-forest-400">Schedule Origin</span>
                  <StatusBadge label={selectedSession.scheduleType} />
                </div>
                <div className="rounded-md border border-oat bg-cream p-3 space-y-1">
                  <p className="font-bold text-forest">
                    Window: {formatTime(selectedSession.startTime)} – {formatTime(selectedSession.endTime)}
                  </p>
                  <p>Tariff Period: {selectedSession.tariffPeriodName}</p>
                  <p>Estimated Cost: {formatCurrency(selectedSession.estimatedCostUsd)}</p>
                  <p>
                    Power: {formatPowerKw(selectedSession.allocatedPowerKw)} /{" "}
                    {formatApparentPowerKva(selectedSession.apparentPowerKva)}
                  </p>
                </div>
                {selectedSession.status === "active" && (
                  <Button
                    size="sm"
                    className="w-full"
                    onClick={() => completeChargingSession(selectedSession.id)}
                  >
                    Mark Completed (Demo)
                  </Button>
                )}
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
