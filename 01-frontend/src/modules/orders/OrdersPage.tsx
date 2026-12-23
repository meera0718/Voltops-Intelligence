import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Package, Plus, Upload } from "lucide-react";
import { FilterPanel } from "@/components/common/FilterPanel";
import { ConfirmDialog, Modal } from "@/components/common/Modal";
import { PageHeader } from "@/components/common/PageHeader";
import { SearchBar } from "@/components/common/SearchBar";
import { StatCard } from "@/components/common/StatCard";
import { StatusBadge } from "@/components/common/StatusBadge";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/Input";
import { useOrdersQuery, useVehiclesQuery } from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import type { DeliveryOrder, OrderPriority, OrderStatus } from "@/types";
import { formatTime } from "@/utils/formatters";

export const OrdersPage: React.FC = () => {
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { data: ordersResp } = useOrdersQuery(selectedDepotId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);
  const { assignVehicleToOrder, updateOrder, addOrder } = useDashboardStore();

  const orders = useMemo(() => ordersResp?.data ?? [], [ordersResp?.data]);
  const vehicles = vehiclesResp?.data ?? [];

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<OrderStatus | "all">("all");
  const [priorityFilter, setPriorityFilter] = useState<OrderPriority | "all">("all");
  const [assignModalOrder, setAssignModalOrder] = useState<DeliveryOrder | null>(null);
  const [selectedVehId, setSelectedVehId] = useState("");
  const [cancelOrderTarget, setCancelOrderTarget] = useState<DeliveryOrder | null>(null);
  const [csvOpen, setCsvOpen] = useState(false);
  const [csvPayload, setCsvPayload] = useState(
    "orderNumber,customerName,destinationLabel,distanceKm,payloadKg,priority\nVO-2026-8899,Oak Park Co-op,Oak Park Plaza,16.5,520,high",
  );

  const filtered = useMemo(
    () =>
      orders.filter((o) => {
        if (statusFilter !== "all" && o.status !== statusFilter) return false;
        if (priorityFilter !== "all" && o.priority !== priorityFilter) return false;
        if (search.trim()) {
          const q = search.toLowerCase();
          return (
            o.orderNumber.toLowerCase().includes(q) ||
            o.customerName.toLowerCase().includes(q) ||
            o.destination.label.toLowerCase().includes(q)
          );
        }
        return true;
      }),
    [orders, priorityFilter, search, statusFilter],
  );

  const columns: ColumnDef<DeliveryOrder>[] = [
    {
      key: "orderNumber",
      header: "Order ID",
      sortValue: (o) => o.orderNumber,
      render: (o) => (
        <Link to={`/app/orders/${o.id}`} className="font-bold text-forest hover:underline">
          {o.orderNumber}
        </Link>
      ),
    },
    {
      key: "pickup",
      header: "Pickup",
      render: (o) => <span className="text-xs">{o.pickup.label}</span>,
    },
    {
      key: "destination",
      header: "Destination",
      render: (o) => (
        <div>
          <p className="text-xs font-semibold">{o.destination.label}</p>
          <p className="text-[11px] text-forest-400">{o.customerName}</p>
        </div>
      ),
    },
    {
      key: "payload",
      header: "Payload",
      sortValue: (o) => o.payloadKg,
      align: "right",
      render: (o) => `${o.payloadKg} kg`,
    },
    {
      key: "priority",
      header: "Priority",
      render: (o) => <StatusBadge label={o.priority} />,
    },
    {
      key: "window",
      header: "Time Window",
      render: (o) => (
        <span className="text-xs tabular-nums">
          {formatTime(o.windowStart)} – {formatTime(o.windowEnd)}
        </span>
      ),
    },
    {
      key: "vehicle",
      header: "Assigned Vehicle",
      render: (o) => {
        const v = vehicles.find((veh) => veh.id === o.assignedVehicleId);
        return v ? (
          <Link to={`/app/fleet/${v.id}`} className="font-semibold text-forest hover:underline">
            {v.code}
          </Link>
        ) : (
          <span className="text-xs text-forest-400">Unassigned</span>
        );
      },
    },
    {
      key: "status",
      header: "Status",
      render: (o) => <StatusBadge label={o.status} />,
    },
    {
      key: "actions",
      header: "Actions",
      render: (o) => (
        <div className="flex items-center gap-1.5">
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              setAssignModalOrder(o);
              setSelectedVehId(o.assignedVehicleId ?? vehicles[0]?.id ?? "");
            }}
          >
            {o.assignedVehicleId ? "Reassign" : "Assign"}
          </Button>
          {o.status !== "cancelled" && o.status !== "completed" && (
            <Button variant="ghost" size="sm" onClick={() => setCancelOrderTarget(o)}>
              Cancel
            </Button>
          )}
        </div>
      ),
    },
  ];

  const handleCsvImport = () => {
    const lines = csvPayload.trim().split(/\r?\n/).slice(1);
    lines.forEach((line) => {
      const [orderNumber, customerName, destLabel, distanceKm, payloadKg, priority] = line
        .split(",")
        .map((s) => s.trim());
      if (!orderNumber) return;
      addOrder({
        orderNumber,
        organizationId: "org-1",
        depotId: selectedDepotId === "all" ? "dep-1" : selectedDepotId,
        customerName: customerName || "Imported Customer",
        pickup: {
          label: "Oakwood Central Depot",
          address: "1420 W Fulton Market, Chicago",
          lat: 41.8868,
          lng: -87.6625,
          isSimulated: true,
        },
        destination: {
          label: destLabel || "Regional Drop",
          address: "Simulated Address",
          lat: 41.901,
          lng: -87.69,
          isSimulated: true,
        },
        distanceKm: Number(distanceKm) || 15,
        payloadKg: Number(payloadKg) || 400,
        priority: (["low", "normal", "high", "rush"].includes(priority) ? priority : "normal") as OrderPriority,
        windowStart: "2026-12-22T18:00:00Z",
        windowEnd: "2026-12-22T20:00:00Z",
        assignedVehicleId: null,
        status: "pending",
        estimatedEnergyKwh: Number(((Number(distanceKm) || 15) * 0.38).toFixed(1)),
      });
    });
    setCsvOpen(false);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Delivery Order Management"
        description="Track, assign, and import delivery workloads for EV dispatch and optimization."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Orders" }]}
        actions={
          <>
            <Button variant="outline" size="sm" onClick={() => setCsvOpen(true)}>
              <Upload className="h-3.5 w-3.5" /> Import CSV
            </Button>
            <Link to="/app/orders/new">
              <Button size="sm">
                <Plus className="h-3.5 w-3.5" /> Create Order
              </Button>
            </Link>
          </>
        }
      />

      <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
        <StatCard title="Total Orders" value={orders.length} icon={Package} />
        <StatCard title="Pending" value={orders.filter((o) => o.status === "pending").length} icon={Package} />
        <StatCard title="Assigned" value={orders.filter((o) => o.status === "assigned").length} icon={Package} />
        <StatCard title="In Progress" value={orders.filter((o) => o.status === "in_progress").length} icon={Package} />
        <StatCard title="Completed" value={orders.filter((o) => o.status === "completed").length} icon={Package} />
        <StatCard title="Failed" value={orders.filter((o) => o.status === "failed").length} icon={Package} />
      </div>

      <FilterPanel>
        <SearchBar value={search} onChange={setSearch} placeholder="Search order ID, customer, destination..." />
        <Select
          aria-label="Order status filter"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as OrderStatus | "all")}
          className="w-40 text-xs"
        >
          <option value="all">All Statuses</option>
          <option value="pending">Pending</option>
          <option value="assigned">Assigned</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
          <option value="failed">Failed</option>
          <option value="cancelled">Cancelled</option>
        </Select>
        <Select
          aria-label="Order priority filter"
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value as OrderPriority | "all")}
          className="w-40 text-xs"
        >
          <option value="all">All Priorities</option>
          <option value="rush">Rush</option>
          <option value="high">High</option>
          <option value="normal">Normal</option>
          <option value="low">Low</option>
        </Select>
      </FilterPanel>

      <DataTable data={filtered} columns={columns} getRowKey={(o) => o.id} />

      <Modal
        open={Boolean(assignModalOrder)}
        onClose={() => setAssignModalOrder(null)}
        title={`Assign Vehicle to ${assignModalOrder?.orderNumber ?? ""}`}
        footer={
          <>
            <Button variant="outline" size="sm" onClick={() => setAssignModalOrder(null)}>
              Cancel
            </Button>
            <Button
              size="sm"
              disabled={!selectedVehId}
              onClick={() => {
                if (assignModalOrder && selectedVehId) {
                  assignVehicleToOrder(assignModalOrder.id, selectedVehId);
                }
                setAssignModalOrder(null);
              }}
            >
              Confirm Assignment
            </Button>
          </>
        }
      >
        <Select value={selectedVehId} onChange={(e) => setSelectedVehId(e.target.value)}>
          {vehicles.map((v) => (
            <option key={v.id} value={v.id}>
              {v.code} — {v.currentSocPct}% SoC ({v.status})
            </option>
          ))}
        </Select>
      </Modal>

      <ConfirmDialog
        open={Boolean(cancelOrderTarget)}
        onClose={() => setCancelOrderTarget(null)}
        onConfirm={() => {
          if (cancelOrderTarget) updateOrder(cancelOrderTarget.id, { status: "cancelled" });
        }}
        title="Cancel Delivery Order"
        message={`Cancel order ${cancelOrderTarget?.orderNumber}? This updates local demo state.`}
        confirmLabel="Cancel Order"
        destructive
      />

      <Modal
        open={csvOpen}
        onClose={() => setCsvOpen(false)}
        title="Import Orders CSV (Demo)"
        footer={
          <>
            <Button variant="outline" size="sm" onClick={() => setCsvOpen(false)}>
              Cancel
            </Button>
            <Button size="sm" onClick={handleCsvImport}>
              Import Orders
            </Button>
          </>
        }
      >
        <textarea
          rows={5}
          value={csvPayload}
          onChange={(e) => setCsvPayload(e.target.value)}
          className="w-full rounded-md border border-oat-300 bg-cream p-3 font-mono text-xs text-forest"
        />
      </Modal>
    </div>
  );
};
