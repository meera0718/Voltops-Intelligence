import React from "react";
import { Link } from "react-router-dom";
import { BatteryCharging, Building2, Grid, Zap } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { useDepotsQuery, useVehiclesQuery } from "@/hooks/use-voltops-queries";
import { useOrganizationStore } from "@/stores/organization-store";
import { formatApparentPowerKva, formatEnergyKwh, formatPowerKw } from "@/utils/formatters";

export const DepotsPage: React.FC = () => {
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const { data: depotsResp } = useDepotsQuery(orgId);
  const { data: vehiclesResp } = useVehiclesQuery("all");

  const depots = depotsResp?.data ?? [];
  const vehicles = vehiclesResp?.data ?? [];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Depot Management"
        description="Inspect charging infrastructure, bay occupancy, transformer capacity, and depot power limits."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Depots" }]}
      />

      <div className="grid gap-5 lg:grid-cols-2">
        {depots.map((depot) => {
          const connectedVehicles = vehicles.filter((v) => v.depotId === depot.id);
          const availableHeadroom = Math.max(0, depot.powerLimitKw - depot.currentPowerKw);
          return (
            <Card key={depot.id} className="bg-cream-50">
              <CardHeader className="border-b border-oat">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <CardTitle className="flex items-center gap-2 text-base">
                      <Building2 className="h-4 w-4 text-olive" /> {depot.name}
                    </CardTitle>
                    <CardDescription>
                      {depot.code} · {depot.address}
                    </CardDescription>
                  </div>
                  <span className="rounded bg-oat-100 px-2 py-0.5 text-[11px] font-bold text-forest">
                    {connectedVehicles.length} Vehicles
                  </span>
                </div>
              </CardHeader>
              <CardContent className="space-y-4 pt-4 text-xs">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <div className="rounded border border-oat bg-cream p-2.5">
                    <span className="text-[10px] font-semibold uppercase text-forest-400">
                      Current Load
                    </span>
                    <p className="font-extrabold text-forest tabular-nums">
                      {formatPowerKw(depot.currentPowerKw)}
                    </p>
                    <p className="text-[10px] text-forest-400">
                      {formatApparentPowerKva(depot.apparentPowerKva)}
                    </p>
                  </div>
                  <div className="rounded border border-oat bg-cream p-2.5">
                    <span className="text-[10px] font-semibold uppercase text-forest-400">
                      Power Limit
                    </span>
                    <p className="font-extrabold text-forest tabular-nums">
                      {formatPowerKw(depot.powerLimitKw)}
                    </p>
                    <p className="text-[10px] text-olive-700">
                      Avail: {formatPowerKw(availableHeadroom)}
                    </p>
                  </div>
                  <div className="rounded border border-oat bg-cream p-2.5">
                    <span className="text-[10px] font-semibold uppercase text-forest-400">
                      Bays / Chargers
                    </span>
                    <p className="font-extrabold text-forest tabular-nums">
                      {depot.totalBays} bays / {depot.totalChargers} EVSE
                    </p>
                    <p className="text-[10px] text-forest-400">
                      Today: {formatEnergyKwh(depot.todayEnergyKwh)}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  <Link to={`/app/depots/${depot.id}`}>
                    <Button size="sm">
                      <Zap className="h-3.5 w-3.5" /> Open Depot Overview
                    </Button>
                  </Link>
                  <Link to={`/app/depots/${depot.id}/layout`}>
                    <Button variant="outline" size="sm">
                      <Grid className="h-3.5 w-3.5" /> Visual Bay Layout
                    </Button>
                  </Link>
                  <Link to="/app/dashboard/depot-energy">
                    <Button variant="outline" size="sm">
                      <BatteryCharging className="h-3.5 w-3.5" /> Depot Energy Dashboard
                    </Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
};
