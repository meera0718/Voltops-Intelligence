import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Route, Send } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { FleetOperationsMap } from "@/components/maps/FleetOperationsMap";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Select } from "@/components/ui/Input";
import { useDepotsQuery, useOrdersQuery, useVehiclesQuery } from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import { useOrganizationStore } from "@/stores/organization-store";
import { formatEnergyKwh } from "@/utils/formatters";

export const LiveDispatchPage: React.FC = () => {
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { selectedVehicleId, setSelectedVehicleId, assignVehicleToOrder } = useDashboardStore();

  const { data: depotsResp } = useDepotsQuery(orgId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);
  const { data: ordersResp } = useOrdersQuery(selectedDepotId);

  const depots = (depotsResp?.data ?? []).filter((d) =>
    selectedDepotId === "all" ? true : d.id === selectedDepotId,
  );
  const vehicles = vehiclesResp?.data ?? [];
  const orders = ordersResp?.data ?? [];
  const pendingOrders = orders.filter((o) => o.status === "pending" || o.status === "assigned");

  const selectedVehicle = vehicles.find((v) => v.id === selectedVehicleId) ?? vehicles[0] ?? null;
  const activeDelivery = selectedVehicle?.assignedOrderId
    ? orders.find((o) => o.id === selectedVehicle.assignedOrderId)
    : null;

  const [dispatchOrderId, setDispatchOrderId] = useState("");
  const effectiveOrderId = dispatchOrderId || pendingOrders[0]?.id || "";

  return (
    <div className="space-y-5">
      <PageHeader
        title="Live Dispatch & Routing"
        description="Coordinate EV assignments, simulated route telemetry, and energy feasibility before departure."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Live Dispatch" }]}
        badge="SIMULATED TELEMETRY"
      />

      <div className="grid gap-5 xl:grid-cols-3">
        <div className="xl:col-span-2 space-y-4">
          <FleetOperationsMap
            depots={depots}
            vehicles={vehicles}
            orders={orders}
            selectedVehicleId={selectedVehicle?.id ?? null}
            onSelectVehicle={setSelectedVehicleId}
            heightClass="h-[440px]"
          />

          {/* Route Summaries */}
          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Route className="h-4 w-4 text-olive" /> Active &amp; Scheduled Dispatch Routes
              </CardTitle>
            </CardHeader>
            <CardContent className="divide-y divide-oat text-xs">
              {orders
                .filter((o) => o.status === "in_progress" || o.status === "assigned")
                .map((o) => {
                  const v = vehicles.find((veh) => veh.id === o.assignedVehicleId);
                  return (
                    <div key={o.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                      <div>
                        <p className="font-bold text-forest">
                          {o.orderNumber} · {o.pickup.label} → {o.destination.label}
                        </p>
                        <p className="text-forest-400">
                          {o.distanceKm} km · Est. Energy {formatEnergyKwh(o.estimatedEnergyKwh)} · Vehicle:{" "}
                          {v?.code ?? "Unassigned"}
                        </p>
                      </div>
                      <StatusBadge label={o.status} />
                    </div>
                  );
                })}
            </CardContent>
          </Card>
        </div>

        {/* Dispatch Side Panel */}
        <div className="space-y-4">
          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Selected Vehicle Telemetry</CardTitle>
              <CardDescription>
                {selectedVehicle ? `${selectedVehicle.code} · ${selectedVehicle.name}` : "None selected"}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              {selectedVehicle && (
                <>
                  <div className="grid grid-cols-2 gap-2">
                    <div className="rounded border border-oat bg-cream p-2.5">
                      <span className="text-[10px] font-semibold uppercase text-forest-400">SoC</span>
                      <p className="text-sm font-extrabold tabular-nums">{selectedVehicle.currentSocPct}%</p>
                    </div>
                    <div className="rounded border border-oat bg-cream p-2.5">
                      <span className="text-[10px] font-semibold uppercase text-forest-400">Status</span>
                      <div className="mt-0.5">
                        <StatusBadge label={selectedVehicle.status} />
                      </div>
                    </div>
                  </div>
                  <div className="rounded border border-oat bg-oat-50 p-3 space-y-1">
                    <p className="font-bold text-forest">Simulated Position</p>
                    <p className="font-mono text-[11px] text-forest-400">
                      {selectedVehicle.telemetry.lat.toFixed(4)}, {selectedVehicle.telemetry.lng.toFixed(4)}
                    </p>
                    <p className="text-forest-500">
                      Current Delivery: {activeDelivery?.orderNumber ?? "None"}
                    </p>
                    <p className="text-forest-500">
                      ETA: {selectedVehicle.etaMinutes ? `${selectedVehicle.etaMinutes} min` : "At depot"} ·
                      Remaining: {selectedVehicle.remainingDistanceKm ?? 0} km
                    </p>
                    <p className="text-forest-500">
                      Energy Req:{" "}
                      {selectedVehicle.estimatedEnergyRequiredKwh
                        ? formatEnergyKwh(selectedVehicle.estimatedEnergyRequiredKwh)
                        : "—"}
                    </p>
                  </div>
                  <Link to={`/app/fleet/${selectedVehicle.id}`} className="block">
                    <Button variant="outline" size="sm" className="w-full">
                      View Vehicle Profile
                    </Button>
                  </Link>
                </>
              )}
            </CardContent>
          </Card>

          <Card className="bg-cream-50">
            <CardHeader>
              <CardTitle>Dispatch Assignment (Demo)</CardTitle>
              <CardDescription>Assign an unassigned order to {selectedVehicle?.code}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <Select
                aria-label="Order to dispatch"
                value={effectiveOrderId}
                onChange={(e) => setDispatchOrderId(e.target.value)}
              >
                {pendingOrders.length === 0 ? (
                  <option value="">No pending orders</option>
                ) : (
                  pendingOrders.map((o) => (
                    <option key={o.id} value={o.id}>
                      {o.orderNumber} — {o.destination.label} ({o.distanceKm} km)
                    </option>
                  ))
                )}
              </Select>
              <Button
                className="w-full"
                size="sm"
                disabled={!selectedVehicle || !effectiveOrderId || selectedVehicle.status === "maintenance"}
                onClick={() => {
                  if (selectedVehicle && effectiveOrderId) {
                    assignVehicleToOrder(effectiveOrderId, selectedVehicle.id);
                  }
                }}
              >
                <Send className="h-3.5 w-3.5" /> Assign Order to {selectedVehicle?.code ?? "Vehicle"}
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};
