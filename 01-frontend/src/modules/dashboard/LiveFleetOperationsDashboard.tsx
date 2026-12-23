import React, { useMemo } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BatteryCharging,
  CheckCircle2,
  MapPin,
  Package,
  Route,
  Truck,
  Wrench,
  Zap,
} from "lucide-react";
import { DataSourceBadge } from "@/components/common/DataSourceBadge";
import { FilterPanel } from "@/components/common/FilterPanel";
import { PageHeader } from "@/components/common/PageHeader";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { FleetOperationsMap } from "@/components/maps/FleetOperationsMap";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/Input";
import { useBackendFleetOperationsQuery } from "@/hooks/use-backend-data";
import {
  useChargingSessionsQuery,
  useDepotsQuery,
  useOrdersQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import { useNotificationStore } from "@/stores/notification-store";
import { useOrganizationStore } from "@/stores/organization-store";
import type { DeliveryOrder, Depot, Vehicle, VehicleCategory, VehicleStatus } from "@/types";
import { formatDateTime, formatEnergyKwh, formatPercent } from "@/utils/formatters";

export const LiveFleetOperationsDashboard: React.FC = () => {
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const { selectedDepotId, setSelectedDepotId } = useDepotStore();
  const {
    vehicleCategory,
    setVehicleCategory,
    vehicleStatus,
    setVehicleStatus,
    backendDepotCode,
    setBackendDepotCode,
    startDate,
    setStartDate,
    endDate,
    setEndDate,
  } = useFilterStore();
  const { selectedVehicleId, setSelectedVehicleId } = useDashboardStore();
  const notifications = useNotificationStore((s) => s.notifications);

  const { data: dbFleet } = useBackendFleetOperationsQuery({
    depot_id: backendDepotCode,
    start_date: startDate || undefined,
    end_date: endDate || undefined,
  });

  const { data: depotsResp } = useDepotsQuery(orgId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);
  const { data: ordersResp } = useOrdersQuery(selectedDepotId);
  const { data: sessionsResp } = useChargingSessionsQuery(selectedDepotId);

  const isBackendLive = Boolean(dbFleet);
  const depots = useMemo(() => depotsResp?.data ?? [], [depotsResp?.data]);
  const allVehicles = useMemo(() => vehiclesResp?.data ?? [], [vehiclesResp?.data]);
  const orders = useMemo(() => ordersResp?.data ?? [], [ordersResp?.data]);
  const sessions = sessionsResp?.data ?? [];

  const filteredVehicles = useMemo(
    () =>
      allVehicles.filter((v) => {
        if (vehicleCategory !== "all" && v.category !== vehicleCategory) return false;
        if (vehicleStatus !== "all" && v.status !== vehicleStatus) return false;
        return true;
      }),
    [allVehicles, vehicleCategory, vehicleStatus],
  );

  const selectedVehicle =
    filteredVehicles.find((v) => v.id === selectedVehicleId) ??
    allVehicles.find((v) => v.id === selectedVehicleId) ??
    filteredVehicles[0] ??
    null;

  const assignedOrder = selectedVehicle?.assignedOrderId
    ? orders.find((o) => o.id === selectedVehicle.assignedOrderId)
    : null;
  const activeSession = selectedVehicle?.activeChargingSessionId
    ? sessions.find((s) => s.id === selectedVehicle.activeChargingSessionId)
    : sessions.find((s) => s.vehicleId === selectedVehicle?.id && s.status === "active") ?? null;
  const vehicleDepot = depots.find((d) => d.id === selectedVehicle?.depotId);

  // Convert real database depots & sample orders into MapLibre format when backend is live
  const mapDepots: Depot[] = useMemo(() => {
    if (!dbFleet?.depots.length) {
      return depots.filter((d) => selectedDepotId === "all" || d.id === selectedDepotId);
    }
    return dbFleet.depots.map((d) => ({
      id: d.id,
      code: d.code,
      name: d.name,
      address: d.city,
      city: d.city,
      organizationId: "org-db",
      lat: d.latitude,
      lng: d.longitude,
      isSimulatedCoordinate: d.data_origin === "SIMULATED_DEMO_DATA",
      totalBays: 0,
      totalChargers: 0,
      powerLimitKw: 0,
      transformerCapacityKva: 0,
      powerFactor: 0.94,
      currentPowerKw: 0,
      apparentPowerKva: 0,
      todayEnergyKwh: 0,
      todayEnergyCostUsd: 0,
      bessCapacityKwh: 0,
      bessSocPct: 0,
      bays: [],
    }));
  }, [dbFleet?.depots, depots, selectedDepotId]);

  const mapOrders: DeliveryOrder[] = useMemo(() => {
    if (!dbFleet?.orders.length) return orders;
    return dbFleet.orders
      .filter((o) => o.pickup_lat && o.pickup_lng && o.delivery_lat && o.delivery_lng)
      .slice(0, 25)
      .map((o) => ({
        id: o.id,
        orderNumber: o.external_order_id,
        organizationId: "org-db",
        depotId: "db",
        customerName: `${o.city ?? "LaDe"} Region ${o.region_code ?? ""}`,
        pickup: {
          label: "Courier Accept GPS",
          address: o.city ?? "Jilin",
          lat: o.pickup_lat ?? 43.84,
          lng: o.pickup_lng ?? 126.56,
          isSimulated: false,
        },
        destination: {
          label: "Delivery GPS",
          address: o.city ?? "Jilin",
          lat: o.delivery_lat ?? 43.84,
          lng: o.delivery_lng ?? 126.56,
          isSimulated: false,
        },
        distanceKm: o.distance_km ?? 0,
        payloadKg: o.payload_kg ?? 0,
        priority: "normal",
        windowStart: o.pickup_time ?? "",
        windowEnd: o.delivery_time ?? "",
        assignedVehicleId: null,
        status: "completed",
        estimatedEnergyKwh: 0,
        createdAt: o.pickup_time ?? "",
      }));
  }, [dbFleet?.orders, orders]);

  const dbOrderColumns: ColumnDef<NonNullable<typeof dbFleet>["orders"][number]>[] = [
    {
      key: "order",
      header: "Order ID",
      sortValue: (o) => o.external_order_id,
      render: (o) => <span className="font-mono text-xs font-bold">{o.external_order_id}</span>,
    },
    {
      key: "city",
      header: "City / Region",
      render: (o) => `${o.city ?? "—"} (R-${o.region_code ?? "—"})`,
    },
    {
      key: "distance",
      header: "Haversine Distance",
      align: "right",
      sortValue: (o) => o.distance_km ?? 0,
      render: (o) => (o.distance_km !== null ? `${o.distance_km} km` : "—"),
    },
    {
      key: "duration",
      header: "Trip Duration",
      align: "right",
      sortValue: (o) => o.duration_minutes ?? 0,
      render: (o) => (o.duration_minutes !== null ? `${o.duration_minutes} min` : "—"),
    },
    {
      key: "payload",
      header: "Payload",
      render: () => <span className="text-[11px] text-forest-400">Unavailable in LaDe</span>,
    },
    {
      key: "delivery_time",
      header: "Historical Delivery Time",
      render: (o) => (o.delivery_time ? formatDateTime(o.delivery_time) : "—"),
    },
    {
      key: "origin",
      header: "Provenance",
      render: (o) => <DataSourceBadge origin={o.data_origin} />,
    },
  ];

  const columns: ColumnDef<Vehicle>[] = [
    {
      key: "code",
      header: "Vehicle",
      sortValue: (v) => v.code,
      render: (v) => (
        <div>
          <p className="font-bold text-forest">{v.code}</p>
          <p className="text-[11px] text-forest-400">{v.name}</p>
        </div>
      ),
    },
    {
      key: "status",
      header: "Status",
      sortValue: (v) => v.status,
      render: (v) => <StatusBadge label={v.status} />,
    },
    {
      key: "soc",
      header: "Battery SoC",
      sortValue: (v) => v.currentSocPct,
      render: (v) => (
        <div className="flex items-center gap-2">
          <div className="h-2 w-16 overflow-hidden rounded-full bg-oat">
            <div className="h-full bg-olive" style={{ width: `${Math.min(100, v.currentSocPct)}%` }} />
          </div>
          <span className="font-bold tabular-nums">{formatPercent(v.currentSocPct)}</span>
        </div>
      ),
    },
    {
      key: "feasibility",
      header: "Energy Feasible",
      render: (v) =>
        v.energyFeasible ? (
          <StatusBadge label="feasible" tone="success" />
        ) : (
          <StatusBadge label="infeasible" tone="danger" />
        ),
    },
    {
      key: "eta",
      header: "ETA / Route",
      render: (v) =>
        v.etaMinutes ? (
          <span className="text-xs font-medium tabular-nums">
            {v.etaMinutes} min · {v.remainingDistanceKm} km
          </span>
        ) : (
          <span className="text-xs text-forest-400">At depot</span>
        ),
    },
  ];

  const fleetAlerts = notifications.filter(
    (n) => n.type === "vehicle_breakdown" || n.type === "low_battery" || n.type === "delivery_delay",
  );

  return (
    <div className="space-y-5">
      <PageHeader
        title="Live Fleet Operations"
        description={
          isBackendLive
            ? "Connected to PostgreSQL delivery_orders, depots, and road geometry. Live GPS telematics are marked unavailable until connected."
            : "Unified EV fleet visibility connected to Depot Energy charging sessions and Dispatch routing."
        }
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Live Fleet Operations" }]}
        badge={isBackendLive ? "REAL_HISTORICAL_DATA" : "SIMULATED TELEMETRY"}
        actions={
          <>
            <Link to="/app/dispatch">
              <Button variant="outline" size="sm">
                <Route className="h-3.5 w-3.5" /> Open Dispatch
              </Button>
            </Link>
            <Link to="/app/orders">
              <Button size="sm">
                <Package className="h-3.5 w-3.5" /> Order Management
              </Button>
            </Link>
          </>
        }
      />

      {isBackendLive && dbFleet && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#E3B7B7] bg-[#F5E1E1]/60 px-4 py-2.5 text-xs text-[#7E2424]">
            <div className="flex items-center gap-2">
              <DataSourceBadge origin={dbFleet.live_gps_status} />
              <span className="font-semibold">{dbFleet.live_gps_notice}</span>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <StatCard
              title="Historical Orders"
              value={dbFleet.delivery_summary.total_orders.toLocaleString()}
              subtitle="Cainiao-AI LaDe (Jilin)"
              icon={Package}
            />
            <StatCard
              title="Avg Haversine Distance"
              value={`${dbFleet.delivery_summary.avg_distance_km} km`}
              subtitle="From real GPS coordinates"
              icon={Route}
            />
            <StatCard
              title="Avg Trip Duration"
              value={`${dbFleet.delivery_summary.avg_duration_minutes} min`}
              subtitle="Accept → Delivery"
              icon={CheckCircle2}
            />
            <StatCard
              title="Real Vehicles / Live GPS"
              value={dbFleet.vehicles.length > 0 ? dbFleet.vehicles.length : "Unavailable"}
              subtitle={dbFleet.vehicles.length > 0 ? "Kaggle EVs" : "DATA_UNAVAILABLE"}
              icon={Truck}
            />
            <StatCard
              title="Canonical Depots"
              value={dbFleet.depots.length}
              subtitle="PostgreSQL PostGIS"
              icon={MapPin}
            />
          </div>

          <FilterPanel>
            <Select
              aria-label="Filter canonical depot"
              value={backendDepotCode}
              onChange={(e) => setBackendDepotCode(e.target.value)}
              className="w-56 text-xs"
            >
              <option value="all">All Canonical Depots</option>
              {dbFleet.depots.map((d) => (
                <option key={d.id} value={d.code}>
                  {d.name}
                </option>
              ))}
            </Select>
            <Input
              type="date"
              aria-label="Order start date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-40 text-xs"
            />
            <Input
              type="date"
              aria-label="Order end date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-40 text-xs"
            />
          </FilterPanel>

          <FleetOperationsMap
            depots={mapDepots}
            vehicles={[]}
            orders={mapOrders}
            selectedVehicleId={null}
            onSelectVehicle={() => { }}
            heightClass="h-[360px]"
          />

          <Card className="bg-cream-50">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Historical Delivery Orders (Cainiao-AI LaDe)</CardTitle>
                <CardDescription>
                  Original 2023 courier delivery records (Payload field absent in source dataset)
                </CardDescription>
              </div>
              <DataSourceBadge origin="REAL_HISTORICAL_DATA" />
            </CardHeader>
            <CardContent>
              <DataTable
                data={dbFleet.orders}
                columns={dbOrderColumns}
                getRowKey={(o) => o.id}
              />
            </CardContent>
          </Card>
        </>
      )}

      {/* Offline / Demo Interactive Fleet View (used when FastAPI backend is offline) */}
      {!isBackendLive && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            <StatCard title="Total Fleet" value={allVehicles.length} icon={Truck} />
            <StatCard
              title="Active"
              value={allVehicles.filter((v) => v.status !== "maintenance" && v.status !== "offline").length}
              icon={CheckCircle2}
            />
            <StatCard
              title="Available"
              value={allVehicles.filter((v) => v.status === "available").length}
              icon={CheckCircle2}
            />
            <StatCard
              title="In Transit"
              value={allVehicles.filter((v) => v.status === "in_transit").length}
              icon={MapPin}
            />
            <StatCard
              title="Charging"
              value={allVehicles.filter((v) => v.status === "charging").length}
              icon={BatteryCharging}
            />
            <StatCard
              title="Maintenance"
              value={allVehicles.filter((v) => v.status === "maintenance").length}
              icon={Wrench}
            />
          </div>

          <FilterPanel>
            <div className="flex items-center gap-2 text-xs font-bold text-forest">
              <span>Filters:</span>
            </div>
            <Select
              aria-label="Filter by depot"
              value={selectedDepotId}
              onChange={(e) => setSelectedDepotId(e.target.value)}
              className="w-48 text-xs"
            >
              <option value="all">All Org Depots</option>
              {depots.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Filter by vehicle category"
              value={vehicleCategory}
              onChange={(e) => setVehicleCategory(e.target.value as VehicleCategory | "all")}
              className="w-48 text-xs"
            >
              <option value="all">All EV Categories</option>
              <option value="two_wheeler">Electric Two-Wheelers</option>
              <option value="three_wheeler">Electric Three-Wheelers</option>
              <option value="car">Electric Cars</option>
              <option value="van">Electric Vans</option>
              <option value="commercial">Commercial EVs</option>
            </Select>
            <Select
              aria-label="Filter by vehicle status"
              value={vehicleStatus}
              onChange={(e) => setVehicleStatus(e.target.value as VehicleStatus | "all")}
              className="w-44 text-xs"
            >
              <option value="all">All Statuses</option>
              <option value="available">Available</option>
              <option value="in_transit">In Transit</option>
              <option value="charging">Charging</option>
              <option value="maintenance">Maintenance</option>
            </Select>
          </FilterPanel>

          <div className="grid gap-5 xl:grid-cols-3">
            <div className="xl:col-span-2">
              <FleetOperationsMap
                depots={depots.filter((d) => selectedDepotId === "all" || d.id === selectedDepotId)}
                vehicles={filteredVehicles}
                orders={orders}
                selectedVehicleId={selectedVehicle?.id ?? null}
                onSelectVehicle={setSelectedVehicleId}
                heightClass="h-[400px]"
              />
            </div>

            <Card className="bg-cream-50">
              <CardHeader className="border-b border-oat">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <CardTitle>{selectedVehicle ? selectedVehicle.code : "Select a Vehicle"}</CardTitle>
                    <CardDescription>
                      {selectedVehicle?.name ?? "Click any marker or row to inspect"}
                    </CardDescription>
                  </div>
                  {selectedVehicle && <StatusBadge label={selectedVehicle.status} />}
                </div>
              </CardHeader>
              <CardContent className="space-y-4 pt-4 text-xs">
                {selectedVehicle && (
                  <>
                    <div className="grid grid-cols-2 gap-2.5">
                      <div className="rounded-md border border-oat bg-cream p-2.5">
                        <span className="text-[10px] font-semibold uppercase text-forest-400">
                          Current SoC
                        </span>
                        <p className="text-base font-extrabold text-forest tabular-nums">
                          {selectedVehicle.currentSocPct}%
                        </p>
                      </div>
                      <div className="rounded-md border border-oat bg-cream p-2.5">
                        <span className="text-[10px] font-semibold uppercase text-forest-400">
                          Depot Association
                        </span>
                        <p className="truncate text-xs font-bold text-forest">
                          {vehicleDepot?.name ?? selectedVehicle.depotId}
                        </p>
                      </div>
                      <div className="rounded-md border border-oat bg-cream p-2.5">
                        <span className="text-[10px] font-semibold uppercase text-forest-400">
                          Energy Requirement
                        </span>
                        <p className="text-xs font-bold text-forest tabular-nums">
                          {selectedVehicle.estimatedEnergyRequiredKwh
                            ? formatEnergyKwh(selectedVehicle.estimatedEnergyRequiredKwh)
                            : "Idle at depot"}
                        </p>
                      </div>
                      <div className="rounded-md border border-oat bg-cream p-2.5">
                        <span className="text-[10px] font-semibold uppercase text-forest-400">
                          Feasibility
                        </span>
                        <p className="mt-0.5">
                          <StatusBadge
                            label={selectedVehicle.energyFeasible ? "Feasible" : "Check Required"}
                            tone={selectedVehicle.energyFeasible ? "success" : "danger"}
                          />
                        </p>
                      </div>
                    </div>

                    <div className="rounded-md border border-oat bg-oat-50/70 p-3">
                      <p className="text-[11px] font-bold uppercase text-forest-500">Assigned Delivery</p>
                      {assignedOrder ? (
                        <div className="mt-1 space-y-1">
                          <p className="font-bold text-forest">
                            {assignedOrder.orderNumber} — {assignedOrder.customerName}
                          </p>
                          <p className="text-forest-400">
                            Dest: {assignedOrder.destination.label} ({assignedOrder.distanceKm} km)
                          </p>
                          {selectedVehicle.etaMinutes && (
                            <p className="font-semibold text-olive-700">
                              ETA: {selectedVehicle.etaMinutes} min · Remaining{" "}
                              {selectedVehicle.remainingDistanceKm} km
                            </p>
                          )}
                        </div>
                      ) : (
                        <p className="mt-1 text-forest-400">No active delivery assigned.</p>
                      )}
                    </div>

                    <div className="rounded-md border border-oat bg-oat-50/70 p-3">
                      <p className="text-[11px] font-bold uppercase text-forest-500">
                        Connected Charging Session
                      </p>
                      {activeSession ? (
                        <div className="mt-1 space-y-1">
                          <p className="font-bold text-forest">
                            {activeSession.allocatedPowerKw} kW · Target {activeSession.targetSocPct}% SoC
                          </p>
                          <p className="text-forest-400">
                            Delivered: {formatEnergyKwh(activeSession.energyDeliveredKwh)} ·{" "}
                            {activeSession.tariffPeriodName}
                          </p>
                        </div>
                      ) : (
                        <p className="mt-1 text-forest-400">Not currently plugged into a charger.</p>
                      )}
                    </div>

                    <div className="flex flex-col gap-2">
                      <Link to={`/app/fleet/${selectedVehicle.id}`}>
                        <Button className="w-full" size="sm">
                          Open Vehicle Details
                        </Button>
                      </Link>
                      <Link to="/app/dashboard/depot-energy">
                        <Button variant="outline" className="w-full" size="sm">
                          <Zap className="h-3.5 w-3.5" /> View in Depot Energy &amp; Charging
                        </Button>
                      </Link>
                    </div>
                  </>
                )}
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-5 xl:grid-cols-3">
            <div className="xl:col-span-2">
              <DataTable
                data={filteredVehicles}
                columns={columns}
                getRowKey={(v) => v.id}
                selectedRowKey={selectedVehicle?.id}
                onRowClick={(v) => setSelectedVehicleId(v.id)}
              />
            </div>

            <Card className="bg-cream-50">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-[#B57B24]" /> Fleet Operational Alerts
                </CardTitle>
                <CardDescription>Demo alerts from vehicle &amp; battery telemetry</CardDescription>
              </CardHeader>
              <CardContent className="divide-y divide-oat">
                {fleetAlerts.map((alert) => (
                  <Link
                    key={alert.id}
                    to={alert.targetRoute}
                    className="block py-2.5 text-xs hover:bg-oat-50"
                  >
                    <p className="font-bold text-forest">{alert.title}</p>
                    <p className="mt-0.5 text-[11px] text-forest-400">{alert.message}</p>
                  </Link>
                ))}
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
};
