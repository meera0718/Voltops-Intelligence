import React, { useMemo, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { TabsBar } from "@/components/ui/Tabs";
import { StatusBadge } from "@/components/common/StatusBadge";
import type { Charger, ChargingSession, Vehicle } from "@/types";
import { formatPowerKw, formatTime } from "@/utils/formatters";
import { cn } from "@/utils/cn";

type GanttViewMode = "charger" | "vehicle" | "power";

interface ChargingGanttTimelineProps {
  sessions: ChargingSession[];
  chargers: Charger[];
  vehicles: Vehicle[];
  depotPowerLimitKw: number;
  selectedChargerId?: string | null;
  onSelectCharger?: (chargerId: string) => void;
  onSelectVehicle?: (vehicleId: string) => void;
}

function getHourOffsetPct(iso: string, startHour: number, spanHours: number): number {
  const d = new Date(iso);
  const hourFloat = d.getUTCHours() + d.getUTCMinutes() / 60;
  const normalized = hourFloat < startHour ? hourFloat + 24 : hourFloat;
  return Math.max(0, Math.min(100, ((normalized - startHour) / spanHours) * 100));
}

export const ChargingGanttTimeline: React.FC<ChargingGanttTimelineProps> = ({
  sessions,
  chargers,
  vehicles,
  depotPowerLimitKw,
  selectedChargerId,
  onSelectCharger,
  onSelectVehicle,
}) => {
  const [viewMode, setViewMode] = useState<GanttViewMode>("charger");
  const [rangeHours, setRangeHours] = useState<12 | 24>(12);

  const startHour = rangeHours === 12 ? 14 : 0;
  const tickHours = useMemo(() => {
    const step = rangeHours === 12 ? 2 : 4;
    const ticks: number[] = [];
    for (let h = startHour; h <= startHour + rangeHours; h += step) {
      ticks.push(h % 24);
    }
    return ticks;
  }, [rangeHours, startHour]);

  const rows = useMemo(() => {
    if (viewMode === "vehicle") {
      const relevantVehicleIds = Array.from(new Set(sessions.map((s) => s.vehicleId)));
      return relevantVehicleIds.map((vid) => {
        const vehicle = vehicles.find((v) => v.id === vid);
        return {
          id: vid,
          label: vehicle?.code ?? vid,
          sublabel: vehicle ? `${vehicle.currentSocPct}% SoC` : "",
          items: sessions.filter((s) => s.vehicleId === vid),
          isVehicle: true,
        };
      });
    }
    return chargers.map((chg) => ({
      id: chg.id,
      label: chg.code,
      sublabel: `${chg.maxPowerKw} kW · ${chg.status}`,
      items: sessions.filter((s) => s.chargerId === chg.id),
      isVehicle: false,
    }));
  }, [chargers, sessions, vehicles, viewMode]);

  const totalAllocatedKw = sessions
    .filter((s) => s.status === "active")
    .reduce((acc, s) => acc + s.allocatedPowerKw, 0);

  return (
    <Card className="bg-cream-50">
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <CardTitle>Charging Schedule Gantt Timeline</CardTitle>
          <CardDescription>
            Active allocated load: <strong className="text-forest">{formatPowerKw(totalAllocatedKw)}</strong>{" "}
            against <strong className="text-forest">{formatPowerKw(depotPowerLimitKw)}</strong> depot power cap
          </CardDescription>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <TabsBar
            value={viewMode}
            onValueChange={(v) => setViewMode(v as GanttViewMode)}
            tabs={[
              { value: "charger", label: "Charger View" },
              { value: "vehicle", label: "Vehicle View" },
              { value: "power", label: "Power Allocation" },
            ]}
          />
          <TabsBar
            value={String(rangeHours)}
            onValueChange={(v) => setRangeHours(Number(v) as 12 | 24)}
            tabs={[
              { value: "12", label: "12h Window" },
              { value: "24", label: "24h Window" },
            ]}
          />
        </div>
      </CardHeader>

      <CardContent className="space-y-2 overflow-x-auto">
        <div className="min-w-[640px]">
          {/* Time Axis */}
          <div className="grid grid-cols-[170px_1fr] items-center border-b border-oat pb-2 text-[10px] font-bold uppercase tracking-wider text-forest-400">
            <span>{viewMode === "vehicle" ? "Vehicle" : "EVSE Charger"}</span>
            <div className="flex justify-between px-1">
              {tickHours.map((hr) => (
                <span key={hr} className="tabular-nums">
                  {String(hr).padStart(2, "0")}:00
                </span>
              ))}
            </div>
          </div>

          {/* Rows */}
          <div className="divide-y divide-oat">
            {rows.map((row) => (
              <div
                key={row.id}
                onClick={() => {
                  if (row.isVehicle) onSelectVehicle?.(row.id);
                  else onSelectCharger?.(row.id);
                }}
                className={cn(
                  "grid grid-cols-[170px_1fr] items-center py-2.5 transition-colors hover:bg-oat-50/70",
                  !row.isVehicle && selectedChargerId === row.id && "bg-olive-50/60",
                  (onSelectCharger || onSelectVehicle) && "cursor-pointer",
                )}
              >
                <div className="pr-3">
                  <p className="text-xs font-bold text-forest">{row.label}</p>
                  <p className="text-[10px] text-forest-400">{row.sublabel}</p>
                </div>

                <div className="relative h-8 rounded border border-oat bg-oat-50/60">
                  {row.items.length === 0 ? (
                    <span className="flex h-full items-center px-2.5 text-[10px] text-forest-300">
                      No scheduled window
                    </span>
                  ) : (
                    row.items.map((session) => {
                      const left = getHourOffsetPct(session.startTime, startHour, rangeHours);
                      const right = getHourOffsetPct(session.endTime, startHour, rangeHours);
                      const width = Math.max(10, right > left ? right - left : 18);
                      const veh = vehicles.find((v) => v.id === session.vehicleId);
                      const barLabel =
                        viewMode === "power"
                          ? `${session.allocatedPowerKw} kW (${session.tariffPeriodName})`
                          : `${veh?.code ?? session.vehicleId} · ${session.allocatedPowerKw} kW → ${session.targetSocPct}%`;

                      return (
                        <div
                          key={session.id}
                          title={`${barLabel} (${formatTime(session.startTime)} - ${formatTime(session.endTime)}) [${session.scheduleType}]`}
                          style={{ left: `${left}%`, width: `${Math.min(100 - left, width)}%` }}
                          className={cn(
                            "absolute top-1 bottom-1 flex items-center justify-between gap-1 overflow-hidden rounded px-2 text-[10px] font-bold shadow-sm",
                            session.scheduleType === "proposed"
                              ? "border border-dashed border-olive-600 bg-olive-100 text-forest"
                              : session.status === "completed"
                                ? "bg-oat-200 text-forest"
                                : "bg-forest text-cream",
                          )}
                        >
                          <span className="truncate">{barLabel}</span>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Legend */}
          <div className="mt-3 flex flex-wrap items-center gap-4 pt-1 text-[11px] text-forest-500">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded bg-forest" /> Executed / Active Session
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded border border-dashed border-olive-600 bg-olive-100" />
              Proposed Optimizer Slot
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded bg-oat-200" /> Completed
            </span>
            <StatusBadge label="DEMO_SIMULATED" tone="info" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
};
