import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import type { EChartsOption } from "echarts";
import {
  AlertOctagon,
  BatteryCharging,
  CalendarClock,
  DollarSign,
  Gauge,
  Play,
  Settings2,
  Zap,
} from "lucide-react";
import { ChartCard } from "@/components/charts/ChartCard";
import { DataSourceBadge } from "@/components/common/DataSourceBadge";
import { FilterPanel } from "@/components/common/FilterPanel";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/Input";
import {
  useBackendChargingSessionsQuery,
  useBackendDepotEnergyQuery,
  useBackendHourlyEnergyQuery,
  useBackendVehicleInventoryQuery,
} from "@/hooks/use-backend-data";
import { ChargingGanttTimeline } from "@/modules/charging/ChargingGanttTimeline";
import {
  useChargersQuery,
  useChargingSessionsQuery,
  useDepotsQuery,
  useEnergySummaryQuery,
  useTariffsQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import { useOrganizationStore } from "@/stores/organization-store";
import type { ChargingSession } from "@/types";
import {
  formatApparentPowerKva,
  formatCurrency,
  formatDateTime,
  formatEnergyKwh,
  formatPowerKw,
} from "@/utils/formatters";

export const DepotEnergyDashboard: React.FC = () => {
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const {
    backendDepotCode,
    setBackendDepotCode,
    startDate,
    setStartDate,
    endDate,
    setEndDate,
    chargingType,
    setChargingType,
  } = useFilterStore();
  const {
    selectedChargerId,
    setSelectedChargerId,
    setSelectedVehicleId,
    startChargingSession,
    completeChargingSession,
  } = useDashboardStore();

  const [page, setPage] = useState(1);

  const filterParams = useMemo(
    () => ({
      depot_id: backendDepotCode,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
      charging_type: chargingType,
    }),
    [backendDepotCode, chargingType, endDate, startDate],
  );

  // Database-backed PostgreSQL queries
  const { data: dbDepotEnergy } = useBackendDepotEnergyQuery(filterParams);
  const { data: dbHourly } = useBackendHourlyEnergyQuery(filterParams);
  const { data: dbVehicleInv } = useBackendVehicleInventoryQuery(filterParams);
  const { data: dbSessionsPage } = useBackendChargingSessionsQuery({
    ...filterParams,
    page,
    page_size: 15,
  });

  // Fallback demo queries when FastAPI backend is offline
  const { data: depotsResp } = useDepotsQuery(orgId);
  const depots = depotsResp?.data ?? [];
  const activeDepot = depots.find((d) => d.id === selectedDepotId) ?? depots[0];
  const depotId = activeDepot?.id ?? "dep-1";

  const { data: chargersResp } = useChargersQuery(depotId);
  const { data: sessionsResp } = useChargingSessionsQuery(depotId);
  const { data: vehiclesResp } = useVehiclesQuery(depotId);
  const { data: energyResp } = useEnergySummaryQuery(depotId);
  const { data: tariffsResp } = useTariffsQuery();

  const isBackendLive = Boolean(dbDepotEnergy);
  const chargers = chargersResp?.data ?? [];
  const sessions = sessionsResp?.data ?? [];
  const vehicles = vehiclesResp?.data ?? [];
  const tariffs = useMemo(() => tariffsResp?.data ?? [], [tariffsResp?.data]);
  const energy = energyResp?.data;

  const availableVehicles = vehicles.filter((v) => v.status === "available");
  const availableChargers = chargers.filter((c) => c.status === "available");
  const [demoVehId, setDemoVehId] = useState<string>("");
  const [demoChgId, setDemoChgId] = useState<string>("");
  const effectiveVehId = demoVehId || availableVehicles[0]?.id || "";
  const effectiveChgId = demoChgId || availableChargers[0]?.id || "";

  const activeSessions = sessions.filter((s) => s.status === "active");
  const waitingSessions = sessions.filter((s) => s.status === "waiting");
  const faultedChargers = chargers.filter((c) => c.status === "faulted" || c.status === "offline");
  const availableHeadroomKw = activeDepot
    ? Math.max(0, activeDepot.powerLimitKw - activeDepot.currentPowerKw)
    : 0;
  const selectedCharger = chargers.find((c) => c.id === selectedChargerId) ?? chargers[0];

  // Graph A: Depot power demand over 24 hours (kW) vs cap
  const graphAOption: EChartsOption = useMemo(() => {
    if (dbHourly?.hourly_profile?.length) {
      const p = dbHourly.hourly_profile;
      return {
        grid: { left: 52, right: 20, top: 32, bottom: 28 },
        legend: {
          data: ["Peak Reconstructed Load (kW)", "Avg Load (kW)", "Configured Cap (kW)"],
          top: 0,
          textStyle: { fontSize: 10 },
        },
        tooltip: { trigger: "axis" },
        xAxis: { type: "category", data: p.map((x) => x.hour_label), axisLabel: { fontSize: 10 } },
        yAxis: { type: "value", name: "kW", axisLabel: { fontSize: 10 } },
        series: [
          {
            name: "Peak Reconstructed Load (kW)",
            type: "line",
            smooth: true,
            areaStyle: { opacity: 0.14 },
            data: p.map((x) => x.peak_demand_kw),
          },
          {
            name: "Avg Load (kW)",
            type: "line",
            smooth: true,
            data: p.map((x) => x.avg_demand_kw),
          },
          {
            name: "Configured Cap (kW)",
            type: "line",
            symbol: "none",
            lineStyle: { type: "dashed", width: 2 },
            data: p.map((x) => x.power_cap_kw),
          },
        ],
      };
    }
    const profile = energy?.loadProfile ?? [];
    return {
      grid: { left: 46, right: 44, top: 30, bottom: 28 },
      legend: {
        data: ["Active Power (kW)", "Apparent Power (kVA)", "Power Cap (kW)"],
        top: 0,
        textStyle: { fontSize: 11 },
      },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: profile.map((p) => p.hourLabel), axisLabel: { fontSize: 10 } },
      yAxis: { type: "value", name: "kW / kVA", axisLabel: { fontSize: 10 } },
      series: [
        { name: "Active Power (kW)", type: "bar", barMaxWidth: 14, data: profile.map((p) => p.activePowerKw) },
        { name: "Apparent Power (kVA)", type: "line", smooth: true, data: profile.map((p) => p.apparentPowerKva) },
        {
          name: "Power Cap (kW)",
          type: "line",
          symbol: "none",
          lineStyle: { type: "dashed", width: 2 },
          data: profile.map((p) => p.powerCapKw),
        },
      ],
    };
  }, [dbHourly, energy?.loadProfile]);

  // Graph B: Hourly charging energy (kWh)
  const graphBOption: EChartsOption = useMemo(() => {
    const p = dbHourly?.hourly_profile ?? [];
    return {
      grid: { left: 56, right: 18, top: 28, bottom: 28 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: p.map((x) => x.hour_label), axisLabel: { fontSize: 10 } },
      yAxis: { type: "value", name: "kWh", axisLabel: { fontSize: 10 } },
      series: [
        {
          name: "Hourly Charging Energy (kWh)",
          type: "bar",
          barMaxWidth: 18,
          data: p.map((x) => x.total_energy_kwh),
        },
      ],
    };
  }, [dbHourly]);

  // Charger utilization by location category
  const locationChartOption: EChartsOption = useMemo(() => {
    const rows = dbDepotEnergy?.charger_utilization_by_location ?? [];
    return {
      grid: { left: 115, right: 22, top: 20, bottom: 28 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "value", name: "kWh", axisLabel: { fontSize: 10 } },
      yAxis: {
        type: "category",
        data: rows.map((r) => r.location_category).reverse(),
        axisLabel: { fontSize: 10 },
      },
      series: [
        {
          name: "Energy (kWh)",
          type: "bar",
          data: rows.map((r) => r.total_energy_kwh).reverse(),
        },
      ],
    };
  }, [dbDepotEnergy]);

  // Duration distribution histogram
  const durationOption: EChartsOption = useMemo(() => {
    const rows = dbDepotEnergy?.duration_distribution ?? [];
    return {
      grid: { left: 56, right: 18, top: 24, bottom: 28 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: rows.map((r) => r.bucket), axisLabel: { fontSize: 10 } },
      yAxis: { type: "value", name: "Sessions", axisLabel: { fontSize: 10 } },
      series: [
        {
          name: "Sessions",
          type: "bar",
          barMaxWidth: 28,
          data: rows.map((r) => r.session_count),
        },
      ],
    };
  }, [dbDepotEnergy]);

  // Energy by charging type + Cost by TNERC tariff period
  const typeOption: EChartsOption = useMemo(() => {
    const rows = dbDepotEnergy?.energy_by_charging_type ?? [];
    return {
      tooltip: { trigger: "item" },
      legend: { bottom: 0, textStyle: { fontSize: 11 } },
      series: [
        {
          name: "Energy (kWh)",
          type: "pie",
          radius: ["45%", "72%"],
          data: rows.map((r) => ({ name: r.charging_type, value: r.total_energy_kwh })),
        },
      ],
    };
  }, [dbDepotEnergy]);

  const tariffCostOption: EChartsOption = useMemo(() => {
    const rows = dbDepotEnergy?.cost_by_tariff_period ?? [];
    return {
      grid: { left: 64, right: 20, top: 24, bottom: 32 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: rows.map((r) => r.period_name), axisLabel: { fontSize: 10 } },
      yAxis: { type: "value", name: "INR", axisLabel: { fontSize: 10 } },
      series: [
        {
          name: "Reconstructed Cost (INR)",
          type: "bar",
          barMaxWidth: 28,
          data: rows.map((r) => r.total_cost_inr),
        },
      ],
    };
  }, [dbDepotEnergy]);

  const tariffChartOption: EChartsOption = useMemo(() => {
    const hours = Array.from({ length: 24 }, (_, h) => h);
    const rates = hours.map((h) => {
      const match = tariffs.find((t) =>
        t.startHour < t.endHour ? h >= t.startHour && h < t.endHour : h >= t.startHour || h < t.endHour,
      );
      return match?.ratePerKwh ?? 0.12;
    });
    return {
      grid: { left: 46, right: 16, top: 28, bottom: 28 },
      tooltip: { trigger: "axis" },
      xAxis: {
        type: "category",
        data: hours.map((h) => `${String(h).padStart(2, "0")}:00`),
        axisLabel: { fontSize: 10 },
      },
      yAxis: { type: "value", name: "$/kWh", axisLabel: { fontSize: 10 } },
      series: [{ name: "Energy Rate ($/kWh)", type: "line", step: "end", areaStyle: { opacity: 0.18 }, data: rates }],
    };
  }, [tariffs]);

  const dbSessionColumns: ColumnDef<NonNullable<typeof dbSessionsPage>["items"][number]>[] = [
    {
      key: "id",
      header: "Session ID",
      render: (s) => <span className="font-mono text-[11px] font-bold">{s.external_session_id}</span>,
    },
    { key: "charger", header: "Charger", render: (s) => s.charger_code },
    { key: "location", header: "Location", render: (s) => s.location_category ?? "—" },
    { key: "type", header: "Mode", render: (s) => s.charging_type ?? s.ac_dc_mode ?? "—" },
    { key: "start", header: "Start (UTC)", render: (s) => formatDateTime(s.start_time) },
    {
      key: "dur",
      header: "Duration",
      align: "right",
      render: (s) => `${s.duration_minutes} min`,
    },
    {
      key: "kwh",
      header: "Energy",
      align: "right",
      render: (s) => formatEnergyKwh(s.energy_demand_kwh),
    },
    {
      key: "kw",
      header: "Avg Power",
      align: "right",
      render: (s) => (s.avg_power_kw ? formatPowerKw(s.avg_power_kw) : "—"),
    },
    {
      key: "origin",
      header: "Origin",
      render: (s) => <DataSourceBadge origin={s.data_origin} />,
    },
  ];

  const sessionColumns: ColumnDef<ChargingSession>[] = [
    {
      key: "vehicle",
      header: "Vehicle",
      render: (s) => (
        <Link to={`/app/fleet/${s.vehicleId}`} className="font-bold text-forest hover:underline">
          {vehicles.find((veh) => veh.id === s.vehicleId)?.code ?? s.vehicleId}
        </Link>
      ),
    },
    {
      key: "charger",
      header: "Charger",
      render: (s) => chargers.find((c) => c.id === s.chargerId)?.code ?? s.chargerId,
    },
    { key: "status", header: "Status", render: (s) => <StatusBadge label={s.status} /> },
    {
      key: "power",
      header: "Power (kW / kVA)",
      align: "right",
      render: (s) => (
        <span className="tabular-nums">
          {formatPowerKw(s.allocatedPowerKw)} · {formatApparentPowerKva(s.apparentPowerKva)}
        </span>
      ),
    },
    {
      key: "soc",
      header: "SoC Progress",
      render: (s) => (
        <span className="tabular-nums font-semibold">
          {s.currentSocPct}% → {s.targetSocPct}%
        </span>
      ),
    },
    { key: "energy", header: "Delivered", align: "right", render: (s) => formatEnergyKwh(s.energyDeliveredKwh) },
    {
      key: "action",
      header: "Action",
      render: (s) =>
        s.status === "active" ? (
          <Button
            size="sm"
            variant="outline"
            onClick={(e) => {
              e.stopPropagation();
              completeChargingSession(s.id);
            }}
          >
            Complete (Demo)
          </Button>
        ) : (
          <span className="text-[11px] text-forest-400">{s.scheduleType}</span>
        ),
    },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Depot Energy & Charging Operations"
        description={
          isBackendLive
            ? "Database-backed charging analytics (IEEE PES historical records + reconstructed hourly kW intervals + TNERC ToD tariff costs). Active Power (kW) is kept distinct from Apparent Power (kVA)."
            : "Real-time electrical capacity control distinguishing Active Power (kW) from Apparent Power (kVA)."
        }
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Depot Energy & Charging" }]}
        badge={isBackendLive ? "REAL_HISTORICAL_DATA" : "DEMO_MODE"}
        actions={
          <>
            <Link to="/app/charging/schedule">
              <Button variant="outline" size="sm">
                <CalendarClock className="h-3.5 w-3.5" /> Full Schedule
              </Button>
            </Link>
            <Link to="/app/energy/tariffs">
              <Button variant="outline" size="sm">
                Tariffs
              </Button>
            </Link>
            <Link to={`/app/depots/${depotId}`}>
              <Button size="sm">
                <Settings2 className="h-3.5 w-3.5" /> Depot Config
              </Button>
            </Link>
          </>
        }
      />

      {isBackendLive && dbDepotEnergy ? (
        <>
          <FilterPanel>
            <Select
              aria-label="Filter depot"
              value={backendDepotCode}
              onChange={(e) => {
                setBackendDepotCode(e.target.value);
                setPage(1);
              }}
              className="w-56 text-xs"
            >
              <option value="all">All Canonical Depots</option>
              {dbDepotEnergy.depots.map((d) => (
                <option key={d.id} value={d.code}>
                  {d.name}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Filter charging type"
              value={chargingType}
              onChange={(e) => {
                setChargingType(e.target.value);
                setPage(1);
              }}
              className="w-48 text-xs"
            >
              <option value="all">All Charging Types</option>
              <option value="AC Standard (Type 0)">AC Standard (Type 0)</option>
              <option value="DC Fast (Type 1)">DC Fast (Type 1)</option>
            </Select>
            <Input
              type="date"
              aria-label="Start date"
              value={startDate}
              onChange={(e) => {
                setStartDate(e.target.value);
                setPage(1);
              }}
              className="w-40 text-xs"
            />
            <Input
              type="date"
              aria-label="End date"
              value={endDate}
              onChange={(e) => {
                setEndDate(e.target.value);
                setPage(1);
              }}
              className="w-40 text-xs"
            />
          </FilterPanel>

          {/* KPI Summary Strip */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <StatCard
              title="Configured Power Cap"
              value={formatPowerKw(dbDepotEnergy.electrical_config.configured_power_cap_kw)}
              subtitle="DEMO CONFIG"
              icon={Zap}
            />
            <StatCard
              title="Transformer Capacity"
              value={formatApparentPowerKva(dbDepotEnergy.electrical_config.transformer_capacity_kva)}
              subtitle="Distinct kVA rating"
              icon={Gauge}
            />
            <StatCard
              title="Historical Chargers"
              value={dbDepotEnergy.chargers_summary.total_chargers.toLocaleString()}
              subtitle={`${dbDepotEnergy.chargers_summary.ac_chargers} AC · ${dbDepotEnergy.chargers_summary.dc_chargers} DC`}
              icon={BatteryCharging}
            />
            <StatCard
              title="Historical Sessions"
              value={(dbSessionsPage?.total ?? 0).toLocaleString()}
              subtitle="Active live OCPP: 0 (Unavailable)"
              icon={BatteryCharging}
            />
            <StatCard
              title="Reconstructed Cost"
              value={`₹${dbDepotEnergy.cost_by_tariff_period
                .reduce((acc, c) => acc + c.total_cost_inr, 0)
                .toLocaleString("en-IN", { maximumFractionDigits: 0 })}`}
              subtitle="TNERC ToD applied"
              icon={DollarSign}
            />
          </div>

          {/* Graph A & Graph B */}
          <div className="grid gap-5 lg:grid-cols-2">
            <ChartCard
              title="Graph A: Depot Power Demand Over 24 Hours vs Cap"
              subtitle="Reconstructed hourly kW profile from IEEE session duration & energy demand"
              unitLabel="kW"
              option={graphAOption}
              headerRight={<DataSourceBadge origin="RECONSTRUCTED_DATA" />}
            />
            <ChartCard
              title="Graph B: Hourly Charging Energy"
              subtitle="Hourly charging energy aggregated from charging_power_readings"
              unitLabel="kWh"
              option={graphBOption}
              headerRight={<DataSourceBadge origin="RECONSTRUCTED_DATA" />}
            />
          </div>

          {/* Graph C: Vehicle Stored Energy Inventory */}
          <Card className="bg-cream-50">
            <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle>Graph C: Vehicle Stored Energy Inventory</CardTitle>
                <CardDescription>
                  Formula: usable_energy_kwh = battery_capacity_kwh × soc_percent / 100
                </CardDescription>
              </div>
              <DataSourceBadge origin={dbVehicleInv?.data_origin ?? "DATA_UNAVAILABLE"} />
            </CardHeader>
            <CardContent>
              {!dbVehicleInv?.available ? (
                <div className="rounded-md border border-[#E3B7B7] bg-[#F5E1E1]/60 p-4 text-xs text-[#7E2424]">
                  <strong>DATA UNAVAILABLE:</strong> {dbVehicleInv?.message}
                </div>
              ) : (
                <div className="grid gap-3 sm:grid-cols-4 text-xs">
                  {dbVehicleInv.items.slice(0, 8).map((v) => (
                    <div key={v.vehicle_code} className="rounded border border-oat bg-cream p-3">
                      <p className="font-bold text-forest">{v.vehicle_code}</p>
                      <p className="text-forest-400">{v.vehicle_name}</p>
                      <p className="mt-1 font-extrabold tabular-nums">
                        {formatEnergyKwh(v.usable_energy_kwh)} ({v.soc_percent}%)
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Remaining Required Graphs: Location Utilization, Duration Distribution, Charging Type, Tariff Cost */}
          <div className="grid gap-5 lg:grid-cols-2">
            <ChartCard
              title="Charger Utilization by Location Category"
              subtitle="Energy delivered (kWh) across IEEE location types"
              unitLabel="kWh"
              option={locationChartOption}
              headerRight={<DataSourceBadge origin="REAL_HISTORICAL_DATA" />}
            />
            <ChartCard
              title="Charging Session Duration Distribution"
              subtitle="Session count across duration intervals"
              unitLabel="Sessions"
              option={durationOption}
              headerRight={<DataSourceBadge origin="REAL_HISTORICAL_DATA" />}
            />
            <ChartCard
              title="Energy Consumption by Charging Type"
              subtitle="AC Standard (Type 0) vs DC Fast (Type 1)"
              unitLabel="kWh"
              option={typeOption}
              headerRight={<DataSourceBadge origin="REAL_HISTORICAL_DATA" />}
            />
            <ChartCard
              title="Reconstructed Charging Cost by TNERC Tariff Period"
              subtitle="TNERC LT-VII ToD rates applied to reconstructed hourly intervals"
              unitLabel="INR"
              option={tariffCostOption}
              headerRight={<DataSourceBadge origin="RECONSTRUCTED_DATA" />}
            />
          </div>

          {/* Paginated Database Charging Sessions */}
          <Card className="bg-cream-50">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Historical Charging Sessions (PostgreSQL)</CardTitle>
                <CardDescription>
                  Showing page {dbSessionsPage?.page ?? 1} of{" "}
                  {Math.max(1, Math.ceil((dbSessionsPage?.total ?? 0) / 15))} (
                  {(dbSessionsPage?.total ?? 0).toLocaleString()} sessions)
                </CardDescription>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page * 15 >= (dbSessionsPage?.total ?? 0)}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <DataTable
                data={dbSessionsPage?.items ?? []}
                columns={dbSessionColumns}
                getRowKey={(s) => s.id}
              />
            </CardContent>
          </Card>
        </>
      ) : (
        /* Offline Demo Fallback (preserves JSDOM unit tests & offline UI interactivity) */
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
            <StatCard
              title="Active Power (kW)"
              value={formatPowerKw(activeDepot?.currentPowerKw ?? 0)}
              subtitle={`PF ${activeDepot?.powerFactor ?? 0.94}`}
              icon={Zap}
            />
            <StatCard
              title="Apparent Power (kVA)"
              value={formatApparentPowerKva(activeDepot?.apparentPowerKva ?? 0)}
              subtitle={`Xfmr ${activeDepot?.transformerCapacityKva ?? 800} kVA`}
              icon={Gauge}
            />
            <StatCard
              title="Power Cap (kW)"
              value={formatPowerKw(activeDepot?.powerLimitKw ?? 0)}
              subtitle={`Headroom ${formatPowerKw(availableHeadroomKw)}`}
              icon={Zap}
            />
            <StatCard
              title="Active Sessions"
              value={activeSessions.length}
              subtitle={`${waitingSessions.length} waiting`}
              icon={BatteryCharging}
            />
            <StatCard
              title="Available Chargers"
              value={availableChargers.length}
              subtitle={`of ${chargers.length} EVSE`}
              icon={BatteryCharging}
            />
            <StatCard
              title="Faulted / Offline"
              value={faultedChargers.length}
              trend={faultedChargers.length > 0 ? "Action needed" : "Nominal"}
              trendTone={faultedChargers.length > 0 ? "negative" : "positive"}
              icon={AlertOctagon}
            />
            <StatCard
              title="Charging Cost"
              value={formatCurrency(activeDepot?.todayEnergyCostUsd ?? 0)}
              subtitle={`Peak ${formatPowerKw(energy?.peakDemandKw ?? 0)}`}
              icon={DollarSign}
            />
          </div>

          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Connected Charging Control (Demo Simulation)</CardTitle>
              <CardDescription>
                Starting or completing a session immediately updates Vehicle SoC, Charger occupancy, and Depot kW/kVA load across all dashboards.
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-wrap items-end gap-3">
              <div className="w-56">
                <label className="mb-1 block text-[11px] font-semibold text-forest">
                  Available Vehicle
                </label>
                <Select
                  aria-label="Select available vehicle for charging"
                  value={effectiveVehId}
                  onChange={(e) => setDemoVehId(e.target.value)}
                >
                  {availableVehicles.length === 0 ? (
                    <option value="">No available vehicles</option>
                  ) : (
                    availableVehicles.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.code} ({v.currentSocPct}% SoC)
                      </option>
                    ))
                  )}
                </Select>
              </div>
              <div className="w-56">
                <label className="mb-1 block text-[11px] font-semibold text-forest">
                  Available Charger
                </label>
                <Select
                  aria-label="Select available charger"
                  value={effectiveChgId}
                  onChange={(e) => setDemoChgId(e.target.value)}
                >
                  {availableChargers.length === 0 ? (
                    <option value="">No available chargers</option>
                  ) : (
                    availableChargers.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.code} ({c.maxPowerKw} kW)
                      </option>
                    ))
                  )}
                </Select>
              </div>
              <Button
                disabled={!effectiveVehId || !effectiveChgId}
                onClick={() => startChargingSession(effectiveVehId, effectiveChgId, 88)}
              >
                <Play className="h-3.5 w-3.5" /> Start Demo Charging Session
              </Button>
              {selectedCharger && (
                <div className="ml-auto rounded-md border border-oat bg-oat-50 px-3 py-1.5 text-xs">
                  <span className="font-semibold text-forest">Selected Charger:</span>{" "}
                  <span className="font-bold">{selectedCharger.code}</span> ·{" "}
                  {selectedCharger.connectorType} · {formatPowerKw(selectedCharger.currentOutputKw)} (
                  {formatApparentPowerKva(selectedCharger.apparentOutputKva)})
                </div>
              )}
            </CardContent>
          </Card>

          <ChargingGanttTimeline
            sessions={sessions}
            chargers={chargers}
            vehicles={vehicles}
            depotPowerLimitKw={activeDepot?.powerLimitKw ?? 650}
            selectedChargerId={selectedChargerId}
            onSelectCharger={setSelectedChargerId}
            onSelectVehicle={setSelectedVehicleId}
          />

          <div className="grid gap-5 lg:grid-cols-2">
            <ChartCard
              title="Depot Load Profile: Active (kW) vs Apparent (kVA)"
              subtitle="Hourly active load, apparent load, and configured power cap"
              unitLabel="kW / kVA"
              option={graphAOption}
            />
            <ChartCard
              title="Time-of-Day Electricity Tariff Schedule"
              subtitle="Configurable utility rate windows driving off-peak shifting"
              unitLabel="USD / kWh"
              option={tariffChartOption}
            />
          </div>

          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Depot Charging Sessions</CardTitle>
              <CardDescription>Executed and proposed sessions at {activeDepot?.name}</CardDescription>
            </CardHeader>
            <CardContent>
              <DataTable
                data={sessions}
                columns={sessionColumns}
                getRowKey={(s) => s.id}
                onRowClick={(s) => setSelectedChargerId(s.chargerId)}
              />
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
};
