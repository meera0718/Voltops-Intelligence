import React, { useMemo } from "react";
import { Link } from "react-router-dom";
import type { EChartsOption } from "echarts";
import { DollarSign, Gauge, Zap } from "lucide-react";
import { ChartCard } from "@/components/charts/ChartCard";
import { DataSourceBadge } from "@/components/common/DataSourceBadge";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import {
  useBackendDailyEnergyQuery,
  useBackendHourlyEnergyQuery,
  useBackendOverviewQuery,
  useBackendVehicleInventoryQuery,
} from "@/hooks/use-backend-data";
import {
  useDepotsQuery,
  useEnergySummaryQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import {
  formatApparentPowerKva,
  formatCurrency,
  formatEnergyKwh,
  formatPowerKw,
} from "@/utils/formatters";

export const EnergyOverviewPage: React.FC = () => {
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { backendDepotCode, startDate, endDate } = useFilterStore();

  const filterParams = useMemo(
    () => ({
      depot_id: backendDepotCode,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
    }),
    [backendDepotCode, endDate, startDate],
  );

  const { data: dbOverview } = useBackendOverviewQuery(filterParams);
  const { data: dbHourly } = useBackendHourlyEnergyQuery(filterParams);
  const { data: dbDaily } = useBackendDailyEnergyQuery(filterParams);
  const { data: dbVehicleInv } = useBackendVehicleInventoryQuery(filterParams);

  const { data: depotsResp } = useDepotsQuery();
  const activeDepot =
    (depotsResp?.data ?? []).find((d) => d.id === selectedDepotId) ?? depotsResp?.data[0];
  const depotId = activeDepot?.id ?? "dep-1";

  const { data: energyResp } = useEnergySummaryQuery(depotId);
  const { data: vehiclesResp } = useVehiclesQuery(depotId);
  const energy = energyResp?.data;
  const vehicles = useMemo(() => vehiclesResp?.data ?? [], [vehiclesResp?.data]);
  const isBackendLive = Boolean(dbOverview);

  const graphAOption: EChartsOption = useMemo(() => {
    if (dbHourly?.hourly_profile?.length) {
      const p = dbHourly.hourly_profile;
      return {
        grid: { left: 52, right: 20, top: 30, bottom: 28 },
        legend: { data: ["Peak Demand (kW)", "Configured Cap (kW)"], top: 0 },
        tooltip: { trigger: "axis" },
        xAxis: { type: "category", data: p.map((x) => x.hour_label), axisLabel: { fontSize: 10 } },
        yAxis: { type: "value", name: "kW" },
        series: [
          {
            name: "Peak Demand (kW)",
            type: "line",
            smooth: true,
            areaStyle: { opacity: 0.16 },
            data: p.map((x) => x.peak_demand_kw),
          },
          {
            name: "Configured Cap (kW)",
            type: "line",
            symbol: "none",
            lineStyle: { type: "dashed" },
            data: p.map((x) => x.power_cap_kw),
          },
        ],
      };
    }
    const profile = energy?.loadProfile ?? [];
    return {
      grid: { left: 46, right: 20, top: 30, bottom: 28 },
      legend: { data: ["Active Power (kW)", "Power Cap (kW)"], top: 0 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: profile.map((p) => p.hourLabel), axisLabel: { fontSize: 10 } },
      yAxis: { type: "value", name: "kW" },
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
          symbol: "none",
          lineStyle: { type: "dashed" },
          data: profile.map((p) => p.powerCapKw),
        },
      ],
    };
  }, [dbHourly, energy?.loadProfile]);

  const graphBOption: EChartsOption = useMemo(() => {
    if (dbHourly?.hourly_profile?.length) {
      const p = dbHourly.hourly_profile;
      return {
        grid: { left: 56, right: 20, top: 26, bottom: 28 },
        tooltip: { trigger: "axis" },
        xAxis: { type: "category", data: p.map((x) => x.hour_label), axisLabel: { fontSize: 10 } },
        yAxis: { type: "value", name: "kWh" },
        series: [{ name: "Hourly Charging Energy (kWh)", type: "bar", data: p.map((x) => x.total_energy_kwh) }],
      };
    }
    const profile = energy?.loadProfile ?? [];
    return {
      grid: { left: 46, right: 20, top: 26, bottom: 28 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: profile.map((p) => p.hourLabel), axisLabel: { fontSize: 10 } },
      yAxis: { type: "value", name: "USD" },
      series: [{ name: "Hourly Energy Cost", type: "bar", data: profile.map((p) => p.costUsd) }],
    };
  }, [dbHourly, energy?.loadProfile]);

  const vehicleEnergyOption: EChartsOption = useMemo(() => {
    if (dbVehicleInv?.available && dbVehicleInv.items.length) {
      return {
        grid: { left: 95, right: 20, top: 16, bottom: 28 },
        tooltip: { trigger: "axis" },
        xAxis: { type: "value", name: "kWh" },
        yAxis: { type: "category", data: dbVehicleInv.items.map((v) => v.vehicle_code), axisLabel: { fontSize: 10 } },
        series: [
          {
            name: "Usable Stored Energy (kWh)",
            type: "bar",
            data: dbVehicleInv.items.map((v) => v.usable_energy_kwh),
          },
        ],
      };
    }
    return {
      grid: { left: 95, right: 20, top: 16, bottom: 28 },
      tooltip: { trigger: "axis" },
      xAxis: { type: "value", name: "kWh" },
      yAxis: { type: "category", data: vehicles.map((v) => v.code), axisLabel: { fontSize: 10 } },
      series: [
        {
          name: "Battery Capacity (kWh)",
          type: "bar",
          data: vehicles.map((v) => Math.round((v.batteryCapacityKwh * v.currentSocPct) / 100)),
        },
      ],
    };
  }, [dbVehicleInv, vehicles]);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Energy Intelligence Overview"
        description={
          isBackendLive
            ? "Database-backed energy intelligence (Graphs A, B, and C) queried from PostgreSQL charging_power_readings and energy_cost_records."
            : `Real-time depot load, peak demand, and cost attribution for ${activeDepot?.name ?? "Depot"}.`
        }
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Energy Overview" }]}
        badge={isBackendLive ? "RECONSTRUCTED_DATA" : "DEMO_MODE"}
        actions={
          <>
            <Link to="/app/energy/tariffs">
              <Button variant="outline" size="sm">
                Manage Tariffs
              </Button>
            </Link>
            <Link to="/app/energy/consumption">
              <Button size="sm">Detailed Consumption</Button>
            </Link>
          </>
        }
      />

      {isBackendLive && dbOverview ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <StatCard
            title="Peak Reconstructed Load"
            value={formatPowerKw(dbOverview.kpis.peak_hourly_load_kw)}
            icon={Zap}
          />
          <StatCard
            title="Configured Power Cap"
            value={formatPowerKw(dbOverview.kpis.configured_power_cap_kw)}
            icon={Gauge}
          />
          <StatCard
            title="Historical Energy"
            value={formatEnergyKwh(dbOverview.kpis.total_energy_kwh)}
            subtitle={`${dbDaily?.series.length ?? 0} days`}
            icon={Zap}
          />
          <StatCard
            title="Reconstructed Cost"
            value={`₹${dbOverview.kpis.reconstructed_energy_cost.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`}
            subtitle="TNERC ToD"
            icon={DollarSign}
          />
          <StatCard
            title="Charging Sessions"
            value={dbOverview.kpis.total_charging_sessions.toLocaleString()}
            icon={Gauge}
          />
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <StatCard
            title="Current Depot Load"
            value={formatPowerKw(energy?.currentLoadKw ?? 0)}
            subtitle={formatApparentPowerKva(energy?.apparentLoadKva ?? 0)}
            icon={Zap}
          />
          <StatCard title="Depot Power Cap" value={formatPowerKw(energy?.powerCapKw ?? 0)} icon={Gauge} />
          <StatCard title="Energy Consumed" value={formatEnergyKwh(energy?.totalEnergyKwh ?? 0)} icon={Zap} />
          <StatCard title="Today's Energy Cost" value={formatCurrency(energy?.totalCostUsd ?? 0)} icon={DollarSign} />
          <StatCard
            title="Peak Demand"
            value={formatPowerKw(energy?.peakDemandKw ?? 0)}
            subtitle={energy?.activeTariffPeriod.name}
            icon={Gauge}
          />
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <ChartCard
          title="Graph A: Depot Power Demand Over 24 Hours"
          unitLabel="kW"
          option={graphAOption}
          headerRight={isBackendLive ? <DataSourceBadge origin="RECONSTRUCTED_DATA" /> : undefined}
        />
        <ChartCard
          title={isBackendLive ? "Graph B: Hourly Charging Energy" : "Hourly Energy Cost"}
          unitLabel={isBackendLive ? "kWh" : "USD"}
          option={graphBOption}
          headerRight={isBackendLive ? <DataSourceBadge origin="RECONSTRUCTED_DATA" /> : undefined}
        />
      </div>

      {isBackendLive && !dbVehicleInv?.available ? (
        <Card className="bg-cream-50">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Graph C: Vehicle Stored Energy Inventory</CardTitle>
              <CardDescription>
                usable_energy_kwh = battery_capacity_kwh × soc_percent / 100
              </CardDescription>
            </div>
            <DataSourceBadge origin="DATA_UNAVAILABLE" />
          </CardHeader>
          <CardContent className="text-xs text-[#7E2424]">
            {dbVehicleInv?.message ?? "Vehicle battery capacity & SoC dataset not ingested."}
          </CardContent>
        </Card>
      ) : (
        <ChartCard
          title="Graph C: Vehicle Stored Energy Inventory"
          subtitle="Usable stored energy (battery_capacity_kwh × soc_percent / 100)"
          unitLabel="kWh"
          option={vehicleEnergyOption}
          height={260}
        />
      )}
    </div>
  );
};
