import React, { useMemo } from "react";
import type { EChartsOption } from "echarts";
import { ChartCard } from "@/components/charts/ChartCard";
import { PageHeader } from "@/components/common/PageHeader";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { useChargingSessionsQuery, useVehiclesQuery } from "@/hooks/use-voltops-queries";
import { useDepotStore } from "@/stores/depot-store";
import type { ChargingSession } from "@/types";
import { formatCurrency, formatEnergyKwh, formatPowerKw } from "@/utils/formatters";

export const EnergyConsumptionPage: React.FC = () => {
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { data: sessionsResp } = useChargingSessionsQuery(selectedDepotId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);

  const sessions = useMemo(() => sessionsResp?.data ?? [], [sessionsResp?.data]);
  const vehicles = vehiclesResp?.data ?? [];

  const distributionOption: EChartsOption = useMemo(() => {
    const byTariff = sessions.reduce<Record<string, number>>((acc, s) => {
      acc[s.tariffPeriodName] = (acc[s.tariffPeriodName] ?? 0) + s.energyDeliveredKwh;
      return acc;
    }, {});
    return {
      tooltip: { trigger: "item" },
      legend: { bottom: 0 },
      series: [
        {
          name: "Charging Energy (kWh)",
          type: "pie",
          radius: ["45%", "72%"],
          data: Object.entries(byTariff).map(([name, value]) => ({
            name,
            value: Number(value.toFixed(1)),
          })),
        },
      ],
    };
  }, [sessions]);

  const columns: ColumnDef<ChargingSession>[] = [
    {
      key: "vehicle",
      header: "Vehicle",
      render: (s) => vehicles.find((v) => v.id === s.vehicleId)?.code ?? s.vehicleId,
    },
    { key: "tariff", header: "Tariff Window", render: (s) => s.tariffPeriodName },
    { key: "power", header: "Power", align: "right", render: (s) => formatPowerKw(s.allocatedPowerKw) },
    { key: "kwh", header: "Energy", align: "right", render: (s) => formatEnergyKwh(s.energyDeliveredKwh) },
    { key: "cost", header: "Est. Cost", align: "right", render: (s) => formatCurrency(s.estimatedCostUsd) },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Energy Consumption Breakdown"
        description="Charging energy distribution across tariff windows and individual fleet vehicles."
        breadcrumbs={[
          { label: "Energy", to: "/app/energy" },
          { label: "Consumption" },
        ]}
      />

      <div className="grid gap-5 lg:grid-cols-2">
        <ChartCard
          title="Charging Energy Distribution by Tariff Period"
          unitLabel="kWh"
          option={distributionOption}
        />
        <DataTable data={sessions} columns={columns} getRowKey={(s) => s.id} />
      </div>
    </div>
  );
};
