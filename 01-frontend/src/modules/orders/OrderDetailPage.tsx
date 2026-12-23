import React from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { MetricCard } from "@/components/common/MetricCard";
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorState, LoadingState } from "@/components/common/StateViews";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { useOrdersQuery, useVehiclesQuery } from "@/hooks/use-voltops-queries";
import { formatDateTime, formatEnergyKwh } from "@/utils/formatters";

export const OrderDetailPage: React.FC = () => {
  const { orderId } = useParams<{ orderId: string }>();
  const { data: ordersResp, isLoading } = useOrdersQuery("all");
  const { data: vehiclesResp } = useVehiclesQuery("all");

  const order = (ordersResp?.data ?? []).find((o) => o.id === orderId);

  if (isLoading && !order) {
    return <LoadingState label="Loading delivery order..." />;
  }

  if (!order) {
    return (
      <div className="space-y-4">
        <Link to="/app/orders">
          <Button variant="outline" size="sm">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Orders
          </Button>
        </Link>
        <ErrorState title="Order not found" message={`No order matching "${orderId}".`} />
      </div>
    );
  }

  const vehicle = (vehiclesResp?.data ?? []).find((v) => v.id === order.assignedVehicleId);

  return (
    <div className="space-y-5">
      <PageHeader
        title={`${order.orderNumber} — ${order.customerName}`}
        description={`Delivery window ${formatDateTime(order.windowStart)} to ${formatDateTime(order.windowEnd)}`}
        breadcrumbs={[
          { label: "Orders", to: "/app/orders" },
          { label: order.orderNumber },
        ]}
        badge={order.status}
      />

      <div className="grid gap-3 sm:grid-cols-4">
        <MetricCard label="Distance" value={`${order.distanceKm} km`} />
        <MetricCard label="Payload" value={`${order.payloadKg} kg`} />
        <MetricCard label="Est. Energy" value={formatEnergyKwh(order.estimatedEnergyKwh)} highlight />
        <MetricCard label="Assigned Vehicle" value={vehicle?.code ?? "Unassigned"} />
      </div>

      <Card className="bg-cream-50">
        <CardHeader>
          <CardTitle>Route &amp; Simulated Coordinates</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 text-xs sm:grid-cols-2">
          <div className="rounded-md border border-oat bg-cream p-3">
            <p className="font-bold text-forest">Pickup: {order.pickup.label}</p>
            <p className="text-forest-400">{order.pickup.address}</p>
            <p className="mt-1 font-mono text-[11px] text-olive-700">
              {order.pickup.lat.toFixed(4)}, {order.pickup.lng.toFixed(4)} (Simulated)
            </p>
          </div>
          <div className="rounded-md border border-oat bg-cream p-3">
            <p className="font-bold text-forest">Destination: {order.destination.label}</p>
            <p className="text-forest-400">{order.destination.address}</p>
            <p className="mt-1 font-mono text-[11px] text-olive-700">
              {order.destination.lat.toFixed(4)}, {order.destination.lng.toFixed(4)} (Simulated)
            </p>
          </div>
          <div className="sm:col-span-2 flex items-center gap-3">
            <StatusBadge label={order.priority} />
            {vehicle && (
              <Link to={`/app/fleet/${vehicle.id}`}>
                <Button variant="outline" size="sm">
                  Inspect Assigned Vehicle ({vehicle.code})
                </Button>
              </Link>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};
