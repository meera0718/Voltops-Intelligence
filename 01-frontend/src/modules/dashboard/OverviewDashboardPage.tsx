import React, { useMemo } from "react";
import { Link } from "react-router-dom";
import type { EChartsOption } from "echarts";
import {
  ArrowRight,
  BatteryCharging,
  Cpu,
  DollarSign,
  Package,
  Truck,
  Zap,
} from "lucide-react";
import { ChartCard } from "@/components/charts/ChartCard";
import { DataSourceBadge, DatasetProvenancePanel } from "@/components/common/DataSourceBadge";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { FleetOperationsMap } from "@/components/maps/FleetOperationsMap";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/Input";
import {
  useBackendDailyEnergyQuery,
  useBackendDatasetsQuery,
  useBackendHourlyEnergyQuery,
  useBackendOverviewQuery,
  useRefreshAggregatesMutation,
} from "@/hooks/use-backend-data";
import {
  useAnalyticsQuery,
  useChargersQuery,
  useChargingSessionsQuery,
  useDepotsQuery,
  useEnergySummaryQuery,
  useOptimizationRunsQuery,
  useOrdersQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import { useNotificationStore } from "@/stores/notification-store";
import { useOrganizationStore } from "@/stores/organization-store";
import {
  formatApparentPowerKva,
  formatCurrency,
  formatDateTime,
  formatEnergyKwh,
  formatPowerKw,
} from "@/utils/formatters";

export const OverviewDashboardPage: React.FC = () => {
  const selectedOrgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { startDate, setStartDate, endDate, setEndDate, backendDepotCode, setBackendDepotCode } =
    useFilterStore();
  const { selectedVehicleId, setSelectedVehicleId } = useDashboardStore();
  const notifications = useNotificationStore((s) => s.notifications);

  const filterParams = useMemo(
    () => ({
      depot_id: backendDepotCode,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
    }),
    [backendDepotCode, endDate, startDate],
  );

  // Database-backed PostgreSQL queries (primary when FastAPI is running)
  const { data: dbOverview } = useBackendOverviewQuery(filterParams);
  const { data: dbDaily } = useBackendDailyEnergyQuery(filterParams);
  const { data: dbHourly } = useBackendHourlyEnergyQuery(filterParams);
  const { data: dbDatasets } = useBackendDatasetsQuery();
  const refreshMutation = useRefreshAggregatesMutation();

  // Fallback demo operational queries (only used when backend API is offline)
  const { data: depotsResp } = useDepotsQuery(selectedOrgId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);
  const { data: ordersResp } = useOrdersQuery(selectedDepotId);
  const { data: chargersResp } = useChargersQuery(selectedDepotId);
  const { data: sessionsResp } = useChargingSessionsQuery(selectedDepotId);
  const activeDepotId =
    selectedDepotId === "all" ? depotsResp?.data[0]?.id ?? "dep-1" : selectedDepotId;
  const { data: energyResp } = useEnergySummaryQuery(activeDepotId);
  const { data: runsResp } = useOptimizationRunsQuery(selectedDepotId);
  const { data: analyticsResp } = useAnalyticsQuery(selectedDepotId);

  const isBackendLive = Boolean(dbOverview);
  const depots = useMemo(
    () =>
      (depotsResp?.data ?? []).filter((d) =>
        selectedDepotId === "all" ? true : d.id === selectedDepotId,
      ),
    [depotsResp?.data, selectedDepotId],
  );
  const vehicles = vehiclesResp?.data ?? [];
  const orders = ordersResp?.data ?? [];
  const chargers = chargersResp?.data ?? [];
  const sessions = sessionsResp?.data ?? [];
  const latestRun = runsResp?.data[0];

  const totalPowerKw = depots.reduce((acc, d) => acc + d.currentPowerKw, 0);
  const totalPowerKva = depots.reduce((acc, d) => acc + d.apparentPowerKva, 0);
  const totalPowerCapKw = depots.reduce((acc, d) => acc + d.powerLimitKw, 0);
  const todayCostUsd = depots.reduce((acc, d) => acc + d.todayEnergyCostUsd, 0);

  const powerChartOption: EChartsOption = useMemo(() => {
    if (dbHourly?.hourly_profile?.length) {
      const profile = dbHourly.hourly_profile;
      return {
        grid: { left: 52, right: 20, top: 30, bottom: 28 },
        legend: {
          data: ["Peak Reconstructed Demand (kW)", "Configured Cap (kW)"],
          top: 0,
          textStyle: { fontSize: 11 },
        },
        tooltip: { trigger: "axis" },
        xAxis: { type: "category", data: profile.map((p) => p.hour_label), axisLabel: { fontSize: 10 } },
        yAxis: { type: "value", name: "kW", axisLabel: { fontSize: 10 } },
        series: [
          {
            name: "Peak Reconstructed Demand (kW)",
            type: "line",
            smooth: true,
            areaStyle: { opacity: 0.16 },
            data: profile.map((p) => p.peak_demand_kw),
          },
          {
            name: "Configured Cap (kW)",
            type: "line",
            lineStyle: { type: "dashed", width: 2 },
            symbol: "none",
            data: profile.map((p) => p.power_cap_kw),
          },
        ],
      };
    }
    const profile = energyResp?.data.loadProfile ?? [];
    return {
      grid: { left: 46, right: 20, top: 30, bottom: 28 },
      legend: { data: ["Active Power (kW)", "Power Cap (kW)"], top: 0, textStyle: { fontSize: 11 } },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: profile.map((p) => p.hourLabel), axisLabel: { fontSize: 10 } },
      yAxis: { type: "value", name: "kW", axisLabel: { fontSize: 10 } },
      series: [
        {
          name: "Active Power (kW)",
          type: "line",
          smooth: true,
          areaStyle: { opacity: 0.16 },
          data: profile.map((p) => p.activePowerKw),
        },
        {
          name: "Power Cap (kW)",
          type: "line",
          lineStyle: { type: "dashed", width: 2 },
          symbol: "none",
          data: profile.map((p) => p.powerCapKw),
        },
      ],
    };
  }, [dbHourly, energyResp?.data.loadProfile]);

  const dailyCostOption: EChartsOption = useMemo(() => {
    if (dbDaily?.series?.length) {
      const s = dbDaily.series;
      return {
        grid: { left: 54, right: 54, top: 30, bottom: 28 },
        legend: {
          data: ["Daily Energy (kWh)", "Reconstructed Cost (INR)"],
          top: 0,
          textStyle: { fontSize: 11 },
        },
        tooltip: { trigger: "axis" },
        xAxis: { type: "category", data: s.map((x) => x.date), axisLabel: { fontSize: 10 } },
        yAxis: [
          { type: "value", name: "kWh", axisLabel: { fontSize: 10 } },
          { type: "value", name: "INR", axisLabel: { fontSize: 10 } },
        ],
        series: [
          {
            name: "Daily Energy (kWh)",
            type: "bar",
            barMaxWidth: 16,
            data: s.map((x) => x.total_energy_kwh),
          },
          {
            name: "Reconstructed Cost (INR)",
            type: "line",
            yAxisIndex: 1,
            smooth: true,
            data: s.map((x) => x.reconstructed_cost_inr),
          },
        ],
      };
    }
    const series = analyticsResp?.data.series ?? [];
    return {
      grid: { left: 46, right: 44, top: 30, bottom: 28 },
      legend: {
        data: ["On-Time Delivery (%)", "Energy Cost ($)"],
        top: 0,
        textStyle: { fontSize: 11 },
      },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: series.map((s) => s.dateLabel), axisLabel: { fontSize: 10 } },
      yAxis: [
        { type: "value", name: "%", min: 70, max: 100, axisLabel: { fontSize: 10 } },
        { type: "value", name: "USD", axisLabel: { fontSize: 10 } },
      ],
      series: [
        {
          name: "On-Time Delivery (%)",
          type: "bar",
          barMaxWidth: 22,
          data: series.map((s) => s.onTimeDeliveryPct),
        },
        {
          name: "Energy Cost ($)",
          type: "line",
          yAxisIndex: 1,
          smooth: true,
          data: series.map((s) => s.energyCostUsd),
        },
      ],
    };
  }, [analyticsResp?.data.series, dbDaily]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Operations Overview"
        description={
          isBackendLive
            ? `Connected to PostgreSQL canonical store (${dbOverview?.organization.name}). Historical period: ${
                dbOverview?.historical_period.min_start_time?.slice(0, 10) ?? "N/A"
              } to ${dbOverview?.historical_period.max_end_time?.slice(0, 10) ?? "N/A"}.`
            : "Unified command view across EV fleet readiness, depot electrical load, charging operations, and optimization runs."
        }
        badge={isBackendLive ? "REAL_HISTORICAL_DATA" : "DEMO_MODE"}
        actions={
          <>
            <Link to="/app/dashboard/fleet-operations">
              <Button variant="outline" size="sm">
                Live Fleet Ops <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
            <Link to="/app/dashboard/depot-energy">
              <Button variant="outline" size="sm">
                Depot Energy <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
            <Link to="/app/dashboard/optimization-roi">
              <Button size="sm">
                Optimization &amp; ROI <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
          </>
        }
      />

      {/* Shared PostgreSQL Filter Controls */}
      {isBackendLive && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-oat bg-cream-50 px-4 py-2.5 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <DataSourceBadge origin="REAL_HISTORICAL_DATA" />
            <DataSourceBadge origin="RECONSTRUCTED_DATA" />
            <span className="font-semibold text-forest">
              Filter canonical PostgreSQL records:
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Select
              aria-label="Database depot scope"
              value={backendDepotCode}
              onChange={(e) => setBackendDepotCode(e.target.value)}
              className="h-8 w-52 text-xs"
            >
              <option value="all">All Canonical Depots</option>
              <option value="DEPOT-IEEE-HIST">IEEE Historical Charging Network</option>
              <option value="DEPOT-CHENNAI-01">Chennai Guindy EV Depot</option>
              <option value="DEPOT-JILIN-LADE">LaDe Jilin Delivery Region</option>
              <option value="DEPOT-US-PATTERNS">US Multi-City EV Patterns</option>
            </Select>
            <Input
              type="date"
              aria-label="Start date filter"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="h-8 w-36 text-xs"
            />
            <Input
              type="date"
              aria-label="End date filter"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="h-8 w-36 text-xs"
            />
            {(startDate || endDate || backendDepotCode !== "all") && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setStartDate("");
                  setEndDate("");
                  setBackendDepotCode("all");
                }}
              >
                Reset
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Top 6 KPI Cards */}
      {isBackendLive && dbOverview ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          <StatCard
            title="Total Vehicles"
            value={
              dbOverview.kpis.total_vehicles > 0
                ? dbOverview.kpis.total_vehicles
                : "Unavailable"
            }
            subtitle={
              dbOverview.kpis.total_vehicles > 0
                ? "Kaggle EV Patterns"
                : "DATA_UNAVAILABLE (No vehicle registry)"
            }
            icon={Truck}
          />
          <StatCard
            title="Charging Sessions"
            value={dbOverview.kpis.total_charging_sessions.toLocaleString()}
            subtitle={`Avg ${dbOverview.kpis.avg_session_duration_min} min · Real historical`}
            icon={BatteryCharging}
          />
          <StatCard
            title="Historical Chargers"
            value={dbOverview.kpis.total_chargers.toLocaleString()}
            subtitle="Live OCPP: DATA_UNAVAILABLE"
            icon={Zap}
          />
          <StatCard
            title="Delivery Orders"
            value={dbOverview.kpis.total_delivery_orders.toLocaleString()}
            subtitle={`${dbOverview.kpis.completed_deliveries.toLocaleString()} historical completed`}
            icon={Package}
          />
          <StatCard
            title="Total Energy (kWh)"
            value={formatEnergyKwh(dbOverview.kpis.total_energy_kwh)}
            subtitle={`Peak ${formatPowerKw(dbOverview.kpis.peak_hourly_load_kw)} / Cap ${dbOverview.kpis.configured_power_cap_kw} kW`}
            icon={Zap}
          />
          <StatCard
            title="Energy Cost (INR)"
            value={`₹${dbOverview.kpis.reconstructed_energy_cost.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`}
            subtitle="RECONSTRUCTED (TNERC ToD)"
            icon={DollarSign}
          />
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          <StatCard
            title="Total Vehicles"
            value={vehicles.length}
            subtitle={`${vehicles.filter((v) => v.status === "maintenance").length} maintenance`}
            icon={Truck}
          />
          <StatCard
            title="Active Vehicles"
            value={vehicles.filter((v) => v.status !== "maintenance" && v.status !== "offline").length}
            subtitle={`${vehicles.filter((v) => v.status === "in_transit").length} in transit`}
            trend="Demo"
            trendTone="positive"
            icon={Truck}
          />
          <StatCard
            title="Pending Deliveries"
            value={orders.filter((o) => o.status === "pending" || o.status === "assigned").length}
            subtitle={`${orders.filter((o) => o.status === "completed").length} completed`}
            icon={Package}
          />
          <StatCard
            title="Charging Sessions"
            value={sessions.filter((s) => s.status === "active").length}
            subtitle={`${chargers.filter((c) => c.status === "available").length} EVSE available`}
            icon={BatteryCharging}
          />
          <StatCard
            title="Depot Power Load"
            value={formatPowerKw(totalPowerKw)}
            subtitle={`${formatApparentPowerKva(totalPowerKva)} · Cap ${totalPowerCapKw} kW`}
            icon={Zap}
          />
          <StatCard
            title="Today's Energy Cost"
            value={formatCurrency(todayCostUsd)}
            subtitle="Demo TOU rate"
            icon={DollarSign}
          />
        </div>
      )}

      {/* Charts Row */}
      <div className="grid gap-5 lg:grid-cols-2">
        <ChartCard
          title="Graph A: Depot Power Demand Over 24 Hours"
          subtitle={
            isBackendLive
              ? "Reconstructed hourly kW profile from IEEE sessions vs configured power cap"
              : "24-hour active load curve (kW) against configured transformer cap"
          }
          unitLabel="kW"
          option={powerChartOption}
          headerRight={
            isBackendLive ? <DataSourceBadge origin="RECONSTRUCTED_DATA" /> : undefined
          }
        />
        <ChartCard
          title={
            isBackendLive
              ? "Daily Charging Energy & Reconstructed Tariff Cost"
              : "Delivery Performance & Energy Cost Trend"
          }
          subtitle={
            isBackendLive
              ? "Canonical daily aggregation from charging_sessions and TNERC energy_cost_records"
              : "7-day on-time completion percentage and daily energy spend"
          }
          unitLabel={isBackendLive ? "kWh / INR" : "% / USD"}
          option={dailyCostOption}
          headerRight={
            isBackendLive ? <DataSourceBadge origin="REAL_HISTORICAL_DATA" /> : undefined
          }
        />
      </div>

      {/* Dataset Provenance Panel (when PostgreSQL backend is connected) */}
      {dbDatasets?.datasets && (
        <DatasetProvenancePanel
          datasets={dbDatasets.datasets}
          onRefreshAggregates={() => refreshMutation.mutate()}
          isRefreshing={refreshMutation.isPending}
        />
      )}

      {/* Map + Operational Summaries */}
      <div className="grid gap-5 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <FleetOperationsMap
            depots={depots}
            vehicles={vehicles}
            orders={orders}
            selectedVehicleId={selectedVehicleId}
            onSelectVehicle={setSelectedVehicleId}
          />
        </div>

        <div className="space-y-4">
          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Latest Optimization Run</CardTitle>
              <CardDescription>
                {isBackendLive && !dbOverview?.kpis.latest_optimization_run
                  ? "No optimization run executed in database yet"
                  : latestRun?.name ?? "Demo optimization summary"}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              {isBackendLive && !dbOverview?.kpis.latest_optimization_run ? (
                <div className="space-y-2">
                  <DataSourceBadge origin="DATA_UNAVAILABLE" />
                  <p className="text-forest-400">
                    Optimization results not yet available in PostgreSQL. Historical data supports
                    baseline analytics only.
                  </p>
                  <Link to="/app/dashboard/optimization-roi">
                    <Button size="sm" variant="outline" className="w-full">
                      <Cpu className="h-3.5 w-3.5" /> Inspect Optimization &amp; ROI
                    </Button>
                  </Link>
                </div>
              ) : latestRun ? (
                <>
                  <div className="flex items-center justify-between">
                    <span className="font-semibold">Status</span>
                    <StatusBadge label={latestRun.validationStatus} />
                  </div>
                  <div className="flex gap-2">
                    <Link to={`/app/optimization/${latestRun.id}`} className="flex-1">
                      <Button variant="outline" size="sm" className="w-full">
                        Inspect Decisions
                      </Button>
                    </Link>
                    <Link to="/app/optimization" className="flex-1">
                      <Button size="sm" className="w-full">
                        Run Center
                      </Button>
                    </Link>
                  </div>
                </>
              ) : null}
            </CardContent>
          </Card>

          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Operational Alerts</CardTitle>
              <CardDescription>Demo notification stream</CardDescription>
            </CardHeader>
            <CardContent className="divide-y divide-oat">
              {notifications.slice(0, 3).map((alert) => (
                <Link
                  key={alert.id}
                  to={alert.targetRoute}
                  className="flex items-start justify-between gap-2 py-2 text-xs hover:bg-oat-50/70"
                >
                  <span className="font-semibold text-forest">{alert.title}</span>
                  <span className="shrink-0 text-[10px] text-forest-400">
                    {formatDateTime(alert.createdAt)}
                  </span>
                </Link>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};
