import React from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Battery, MapPin, Wrench, Zap } from "lucide-react";
import { MetricCard } from "@/components/common/MetricCard";
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorState, LoadingState } from "@/components/common/StateViews";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import {
  useChargingSessionsQuery,
  useDepotsQuery,
  useOrdersQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { formatDateTime, formatEnergyKwh, formatPowerKw } from "@/utils/formatters";

export const VehicleDetailPage: React.FC = () => {
  const { vehicleId } = useParams<{ vehicleId: string }>();
  const { data: vehiclesResp, isLoading } = useVehiclesQuery("all");
  const { data: depotsResp } = useDepotsQuery();
  const { data: sessionsResp } = useChargingSessionsQuery("all");
  const { data: ordersResp } = useOrdersQuery("all");

  const vehicle = (vehiclesResp?.data ?? []).find((v) => v.id === vehicleId);

  if (isLoading && !vehicle) {
    return <LoadingState label="Loading vehicle telemetry..." />;
  }

  if (!vehicle) {
    return (
      <div className="space-y-4">
        <Link to="/app/fleet">
          <Button variant="outline" size="sm">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Fleet
          </Button>
        </Link>
        <ErrorState title="Vehicle not found" message={`No vehicle matching ID "${vehicleId}".`} />
      </div>
    );
  }

  const depot = (depotsResp?.data ?? []).find((d) => d.id === vehicle.depotId);
  const chargingHistory = (sessionsResp?.data ?? []).filter((s) => s.vehicleId === vehicle.id);
  const deliveryHistory = (ordersResp?.data ?? []).filter((o) => o.assignedVehicleId === vehicle.id);

  return (
    <div className="space-y-5">
      <PageHeader
        title={`${vehicle.code} — ${vehicle.name}`}
        description={`License ${vehicle.licensePlate} · Depot: ${depot?.name ?? vehicle.depotId}`}
        breadcrumbs={[
          { label: "Overview", to: "/app/overview" },
          { label: "Fleet", to: "/app/fleet" },
          { label: vehicle.code },
        ]}
        badge={vehicle.status}
        actions={
          <>
            <Link to="/app/dashboard/depot-energy">
              <Button variant="outline" size="sm">
                <Zap className="h-3.5 w-3.5" /> Depot Energy &amp; Charging
              </Button>
            </Link>
            <Link to="/app/dispatch">
              <Button size="sm">
                <MapPin className="h-3.5 w-3.5" /> Live Dispatch
              </Button>
            </Link>
          </>
        }
      />

      {/* Battery & Spec Cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <MetricCard label="Current SoC" value={`${vehicle.currentSocPct}%`} highlight />
        <MetricCard label="Battery Capacity" value={formatEnergyKwh(vehicle.batteryCapacityKwh)} />
        <MetricCard label="Battery Health (SoH)" value={`${vehicle.batteryHealthPct}%`} />
        <MetricCard label="Max Charge Rate" value={formatPowerKw(vehicle.maxChargingPowerKw)} />
        <MetricCard label="Payload Capacity" value={`${vehicle.payloadCapacityKg.toLocaleString()} kg`} />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        {/* Location & Status Timeline */}
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Battery className="h-4 w-4 text-olive" /> Battery, Location &amp; Status Timeline
            </CardTitle>
            <CardDescription>Simulated telemetry coordinates and operational timeline</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="rounded-md border border-oat bg-cream p-3">
              <p className="font-bold text-forest">
                Simulated Coordinate: {vehicle.telemetry.lat.toFixed(4)}, {vehicle.telemetry.lng.toFixed(4)}
              </p>
              <p className="mt-0.5 text-forest-400">
                Speed: {vehicle.telemetry.speedKmh} km/h · Odometer: {vehicle.odometerKm.toLocaleString()} km ·
                Efficiency: {vehicle.efficiencyKwhPerKm} kWh/km
              </p>
            </div>

            <div className="space-y-2 border-l-2 border-olive pl-3">
              <div>
                <p className="font-bold text-forest">Current State: {vehicle.status.replace(/_/g, " ")}</p>
                <p className="text-[11px] text-forest-400">
                  Updated {formatDateTime(vehicle.telemetry.updatedAt)} (Demo)
                </p>
              </div>
              <div>
                <p className="font-semibold text-forest">Connector Standard: {vehicle.connectorType}</p>
                <p className="text-[11px] text-forest-400">Target operational SoC: {vehicle.targetSocPct}%</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Maintenance History */}
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Wrench className="h-4 w-4 text-olive" /> Maintenance History
            </CardTitle>
          </CardHeader>
          <CardContent>
            {vehicle.maintenanceHistory.length === 0 ? (
              <p className="text-xs text-forest-400">No open or historical maintenance tickets recorded.</p>
            ) : (
              <div className="divide-y divide-oat text-xs">
                {vehicle.maintenanceHistory.map((m) => (
                  <div key={m.id} className="flex items-start justify-between py-2.5">
                    <div>
                      <p className="font-bold text-forest">{m.type}</p>
                      <p className="text-forest-400">{m.notes}</p>
                    </div>
                    <div className="text-right">
                      <StatusBadge label={m.status} />
                      <p className="mt-1 text-[11px] text-forest-400">{m.date}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Charging History */}
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Charging History</CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-oat text-xs">
            {chargingHistory.length === 0 ? (
              <p className="text-forest-400">No charging sessions logged for this vehicle.</p>
            ) : (
              chargingHistory.map((s) => (
                <div key={s.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <p className="font-bold text-forest">
                      {formatPowerKw(s.allocatedPowerKw)} · {s.tariffPeriodName}
                    </p>
                    <p className="text-forest-400">
                      {s.startSocPct}% → {s.currentSocPct}% (Target {s.targetSocPct}%)
                    </p>
                  </div>
                  <StatusBadge label={s.status} />
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Trips & Delivery History */}
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Trips &amp; Delivery History</CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-oat text-xs">
            {deliveryHistory.length === 0 ? (
              <p className="text-forest-400">No trips assigned to this vehicle yet.</p>
            ) : (
              deliveryHistory.map((o) => (
                <div key={o.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <Link to={`/app/orders/${o.id}`} className="font-bold text-forest hover:underline">
                      {o.orderNumber} — {o.customerName}
                    </Link>
                    <p className="text-forest-400">
                      {o.destination.label} · {o.distanceKm} km
                    </p>
                  </div>
                  <StatusBadge label={o.status} />
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
