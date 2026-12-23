import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { FormField } from "@/components/forms/FormField";
import { SelectField } from "@/components/forms/SelectField";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useDepotsQuery } from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useOrganizationStore } from "@/stores/organization-store";

const orderSchema = z.object({
  orderNumber: z.string().min(4, "Order number required."),
  customerName: z.string().min(2, "Customer name required."),
  depotId: z.string().min(1),
  destinationLabel: z.string().min(2, "Destination label required."),
  destinationAddress: z.string().min(4, "Destination address required."),
  distanceKm: z.coerce.number().positive("Distance must be > 0."),
  payloadKg: z.coerce.number().positive("Payload must be > 0."),
  priority: z.enum(["low", "normal", "high", "rush"]),
});

type OrderFormValues = z.infer<typeof orderSchema>;

export const CreateOrderPage: React.FC = () => {
  const navigate = useNavigate();
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const { data: depotsResp } = useDepotsQuery(orgId);
  const depots = depotsResp?.data ?? [];
  const addOrder = useDashboardStore((s) => s.addOrder);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<OrderFormValues>({
    resolver: zodResolver(orderSchema),
    defaultValues: {
      orderNumber: `VO-2026-${Math.floor(8851 + Math.random() * 100)}`,
      customerName: "",
      depotId: depots[0]?.id ?? "dep-1",
      destinationLabel: "",
      destinationAddress: "",
      distanceKm: 20,
      payloadKg: 500,
      priority: "normal",
    },
  });

  const onSubmit = (values: OrderFormValues) => {
    const depot = depots.find((d) => d.id === values.depotId) ?? depots[0];
    addOrder({
      orderNumber: values.orderNumber,
      organizationId: orgId,
      depotId: values.depotId,
      customerName: values.customerName,
      pickup: {
        label: depot?.name ?? "Origin Depot",
        address: depot?.address ?? "Depot Address",
        lat: depot?.lat ?? 41.8868,
        lng: depot?.lng ?? -87.6625,
        isSimulated: true,
      },
      destination: {
        label: values.destinationLabel,
        address: values.destinationAddress,
        lat: (depot?.lat ?? 41.8868) + 0.025,
        lng: (depot?.lng ?? -87.6625) + 0.031,
        isSimulated: true,
      },
      distanceKm: values.distanceKm,
      payloadKg: values.payloadKg,
      priority: values.priority,
      windowStart: "2026-12-22T18:00:00Z",
      windowEnd: "2026-12-22T20:30:00Z",
      assignedVehicleId: null,
      status: "pending",
      estimatedEnergyKwh: Number((values.distanceKm * 0.38).toFixed(1)),
    });
    navigate("/app/orders");
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Create Delivery Order"
        description="Register a new delivery workload in demo mode for dispatch or optimization."
        breadcrumbs={[
          { label: "Orders", to: "/app/orders" },
          { label: "Create Order" },
        ]}
        actions={
          <Link to="/app/orders">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" /> Back to Orders
            </Button>
          </Link>
        }
      />

      <Card className="max-w-2xl bg-cream-50">
        <CardContent className="pt-6">
          <form onSubmit={handleSubmit(onSubmit)} className="grid gap-4 sm:grid-cols-2" noValidate>
            <FormField label="Order Number" htmlFor="ord-num" error={errors.orderNumber?.message} required>
              <Input id="ord-num" {...register("orderNumber")} />
            </FormField>
            <FormField label="Customer Name" htmlFor="ord-cust" error={errors.customerName?.message} required>
              <Input id="ord-cust" placeholder="Acme Cold Logistics" {...register("customerName")} />
            </FormField>
            <SelectField
              id="ord-depot"
              label="Origin Depot"
              options={depots.map((d) => ({ value: d.id, label: d.name }))}
              {...register("depotId")}
            />
            <SelectField
              id="ord-priority"
              label="Priority"
              options={[
                { value: "low", label: "Low" },
                { value: "normal", label: "Normal" },
                { value: "high", label: "High" },
                { value: "rush", label: "Rush" },
              ]}
              {...register("priority")}
            />
            <FormField
              label="Destination Name"
              htmlFor="ord-dest-lbl"
              error={errors.destinationLabel?.message}
              required
            >
              <Input id="ord-dest-lbl" placeholder="North Shore Hub" {...register("destinationLabel")} />
            </FormField>
            <FormField
              label="Destination Address"
              htmlFor="ord-dest-addr"
              error={errors.destinationAddress?.message}
              required
            >
              <Input id="ord-dest-addr" placeholder="450 Skokie Blvd" {...register("destinationAddress")} />
            </FormField>
            <FormField label="Distance (km)" htmlFor="ord-dist" error={errors.distanceKm?.message} required>
              <Input id="ord-dist" type="number" step="0.1" {...register("distanceKm")} />
            </FormField>
            <FormField label="Payload (kg)" htmlFor="ord-payload" error={errors.payloadKg?.message} required>
              <Input id="ord-payload" type="number" {...register("payloadKg")} />
            </FormField>
            <div className="sm:col-span-2 flex justify-end gap-2 pt-2">
              <Link to="/app/orders">
                <Button variant="outline">Cancel</Button>
              </Link>
              <Button type="submit">Create Order (Demo)</Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};
