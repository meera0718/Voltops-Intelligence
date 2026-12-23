import React, { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Edit2, Plus, Upload } from "lucide-react";
import { FilterPanel } from "@/components/common/FilterPanel";
import { Modal } from "@/components/common/Modal";
import { PageHeader } from "@/components/common/PageHeader";
import { SearchBar } from "@/components/common/SearchBar";
import { StatusBadge } from "@/components/common/StatusBadge";
import { FormField } from "@/components/forms/FormField";
import { SelectField } from "@/components/forms/SelectField";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { Input, Select } from "@/components/ui/Input";
import { useDepotsQuery, useVehiclesQuery } from "@/hooks/use-voltops-queries";
import { useDashboardStore } from "@/stores/dashboard-store";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import { useOrganizationStore } from "@/stores/organization-store";
import type { Vehicle, VehicleCategory, VehicleStatus } from "@/types";
import { formatPercent } from "@/utils/formatters";

const vehicleFormSchema = z.object({
  code: z.string().min(3, "Vehicle code is required."),
  name: z.string().min(2, "Model name is required."),
  licensePlate: z.string().min(3, "License plate is required."),
  category: z.enum(["two_wheeler", "three_wheeler", "car", "van", "commercial"]),
  depotId: z.string().min(1),
  batteryCapacityKwh: z.coerce.number().positive(),
  currentSocPct: z.coerce.number().min(0).max(100),
  batteryHealthPct: z.coerce.number().min(50).max(100),
  payloadCapacityKg: z.coerce.number().positive(),
  maxChargingPowerKw: z.coerce.number().positive(),
});

type VehicleFormValues = z.infer<typeof vehicleFormSchema>;

const CATEGORY_LABELS: Record<VehicleCategory, string> = {
  two_wheeler: "Electric 2-Wheeler",
  three_wheeler: "Electric 3-Wheeler",
  car: "Electric Car",
  van: "Electric Van",
  commercial: "Commercial EV",
};

export const FleetManagementPage: React.FC = () => {
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { searchQuery, setSearchQuery, vehicleCategory, setVehicleCategory, vehicleStatus, setVehicleStatus } =
    useFilterStore();
  const { addVehicle, updateVehicle } = useDashboardStore();

  const { data: depotsResp } = useDepotsQuery(orgId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);
  const depots = depotsResp?.data ?? [];
  const vehicles = useMemo(() => vehiclesResp?.data ?? [], [vehiclesResp?.data]);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingVehicle, setEditingVehicle] = useState<Vehicle | null>(null);
  const [csvModalOpen, setCsvModalOpen] = useState(false);
  const [csvText, setCsvText] = useState(
    "code,name,licensePlate,category,batteryCapacityKwh,currentSocPct,payloadCapacityKg\nEV-VAN-109,E-Transit 109,IL-EV-4109,van,89,82,1400",
  );

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<VehicleFormValues>({
    resolver: zodResolver(vehicleFormSchema),
    defaultValues: {
      code: "",
      name: "",
      licensePlate: "",
      category: "van",
      depotId: depots[0]?.id ?? "dep-1",
      batteryCapacityKwh: 100,
      currentSocPct: 80,
      batteryHealthPct: 98,
      payloadCapacityKg: 1200,
      maxChargingPowerKw: 120,
    },
  });

  const openAddModal = () => {
    setEditingVehicle(null);
    reset({
      code: `EV-VAN-${vehicles.length + 110}`,
      name: "New Electric Fleet Unit",
      licensePlate: `IL-EV-${4110 + vehicles.length}`,
      category: "van",
      depotId: selectedDepotId === "all" ? depots[0]?.id ?? "dep-1" : selectedDepotId,
      batteryCapacityKwh: 100,
      currentSocPct: 85,
      batteryHealthPct: 98,
      payloadCapacityKg: 1400,
      maxChargingPowerKw: 120,
    });
    setModalOpen(true);
  };

  const openEditModal = (v: Vehicle) => {
    setEditingVehicle(v);
    reset({
      code: v.code,
      name: v.name,
      licensePlate: v.licensePlate,
      category: v.category,
      depotId: v.depotId,
      batteryCapacityKwh: v.batteryCapacityKwh,
      currentSocPct: v.currentSocPct,
      batteryHealthPct: v.batteryHealthPct,
      payloadCapacityKg: v.payloadCapacityKg,
      maxChargingPowerKw: v.maxChargingPowerKw,
    });
    setModalOpen(true);
  };

  const onSubmit = (values: VehicleFormValues) => {
    if (editingVehicle) {
      updateVehicle(editingVehicle.id, values);
    } else {
      const depot = depots.find((d) => d.id === values.depotId) ?? depots[0];
      addVehicle({
        ...values,
        status: "available",
        organizationId: orgId,
        targetSocPct: 90,
        efficiencyKwhPerKm: 0.36,
        connectorType: "CCS2",
        assignedOrderId: null,
        activeChargingSessionId: null,
        etaMinutes: null,
        remainingDistanceKm: null,
        estimatedEnergyRequiredKwh: null,
        energyFeasible: values.currentSocPct >= 25,
        odometerKm: 0,
        telemetry: {
          lat: depot?.lat ?? 41.8868,
          lng: depot?.lng ?? -87.6625,
          headingDeg: 0,
          speedKmh: 0,
          isSimulated: true,
          updatedAt: new Date().toISOString(),
        },
        maintenanceHistory: [],
      });
    }
    setModalOpen(false);
  };

  const handleCsvImport = () => {
    const lines = csvText.trim().split(/\r?\n/).slice(1);
    const depot = depots[0];
    lines.forEach((line) => {
      const [code, name, licensePlate, category, batteryCapacityKwh, currentSocPct, payloadCapacityKg] =
        line.split(",").map((s) => s.trim());
      if (!code || !name) return;
      addVehicle({
        code,
        name,
        licensePlate: licensePlate || "DEMO-PLATE",
        category: (["two_wheeler", "three_wheeler", "car", "van", "commercial"].includes(category)
          ? category
          : "van") as VehicleCategory,
        status: "available",
        depotId: selectedDepotId === "all" ? depot?.id ?? "dep-1" : selectedDepotId,
        organizationId: orgId,
        batteryCapacityKwh: Number(batteryCapacityKwh) || 90,
        currentSocPct: Number(currentSocPct) || 80,
        targetSocPct: 90,
        batteryHealthPct: 97,
        efficiencyKwhPerKm: 0.35,
        payloadCapacityKg: Number(payloadCapacityKg) || 1200,
        maxChargingPowerKw: 115,
        connectorType: "CCS2",
        assignedOrderId: null,
        activeChargingSessionId: null,
        etaMinutes: null,
        remainingDistanceKm: null,
        estimatedEnergyRequiredKwh: null,
        energyFeasible: true,
        odometerKm: 0,
        telemetry: {
          lat: depot?.lat ?? 41.8868,
          lng: depot?.lng ?? -87.6625,
          headingDeg: 0,
          speedKmh: 0,
          isSimulated: true,
          updatedAt: new Date().toISOString(),
        },
        maintenanceHistory: [],
      });
    });
    setCsvModalOpen(false);
  };

  const filtered = useMemo(
    () =>
      vehicles.filter((v) => {
        if (vehicleCategory !== "all" && v.category !== vehicleCategory) return false;
        if (vehicleStatus !== "all" && v.status !== vehicleStatus) return false;
        if (searchQuery.trim()) {
          const q = searchQuery.toLowerCase();
          return (
            v.code.toLowerCase().includes(q) ||
            v.name.toLowerCase().includes(q) ||
            v.licensePlate.toLowerCase().includes(q)
          );
        }
        return true;
      }),
    [searchQuery, vehicleCategory, vehicleStatus, vehicles],
  );

  const columns: ColumnDef<Vehicle>[] = [
    {
      key: "code",
      header: "Vehicle",
      sortValue: (v) => v.code,
      render: (v) => (
        <div>
          <Link to={`/app/fleet/${v.id}`} className="font-bold text-forest hover:underline">
            {v.code}
          </Link>
          <p className="text-[11px] text-forest-400">
            {v.name} · {v.licensePlate}
          </p>
        </div>
      ),
    },
    {
      key: "category",
      header: "Category",
      sortValue: (v) => v.category,
      render: (v) => <span className="text-xs font-medium">{CATEGORY_LABELS[v.category]}</span>,
    },
    {
      key: "depot",
      header: "Depot",
      render: (v) => depots.find((d) => d.id === v.depotId)?.name ?? v.depotId,
    },
    {
      key: "soc",
      header: "Battery SoC",
      sortValue: (v) => v.currentSocPct,
      render: (v) => (
        <span className="font-bold tabular-nums">
          {formatPercent(v.currentSocPct)} ({v.batteryCapacityKwh} kWh)
        </span>
      ),
    },
    {
      key: "health",
      header: "Health",
      sortValue: (v) => v.batteryHealthPct,
      align: "right",
      render: (v) => formatPercent(v.batteryHealthPct),
    },
    {
      key: "payload",
      header: "Payload",
      sortValue: (v) => v.payloadCapacityKg,
      align: "right",
      render: (v) => `${v.payloadCapacityKg.toLocaleString()} kg`,
    },
    {
      key: "status",
      header: "Status",
      sortValue: (v) => v.status,
      render: (v) => <StatusBadge label={v.status} />,
    },
    {
      key: "actions",
      header: "Actions",
      render: (v) => (
        <div className="flex items-center gap-2">
          <Link to={`/app/fleet/${v.id}`}>
            <Button variant="outline" size="sm">
              View
            </Button>
          </Link>
          <Button variant="ghost" size="sm" onClick={() => openEditModal(v)} aria-label={`Edit ${v.code}`}>
            <Edit2 className="h-3.5 w-3.5" />
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Fleet Management"
        description="Manage mixed EV categories, battery health, payload capacities, and depot associations."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Fleet Management" }]}
        actions={
          <>
            <Button variant="outline" size="sm" onClick={() => setCsvModalOpen(true)}>
              <Upload className="h-3.5 w-3.5" /> Import CSV
            </Button>
            <Button size="sm" onClick={openAddModal}>
              <Plus className="h-3.5 w-3.5" /> Add Vehicle
            </Button>
          </>
        }
      />

      <FilterPanel>
        <SearchBar
          value={searchQuery}
          onChange={setSearchQuery}
          placeholder="Search vehicle code, model, or plate..."
        />
        <Select
          aria-label="Category filter"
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
          aria-label="Status filter"
          value={vehicleStatus}
          onChange={(e) => setVehicleStatus(e.target.value as VehicleStatus | "all")}
          className="w-40 text-xs"
        >
          <option value="all">All Statuses</option>
          <option value="available">Available</option>
          <option value="in_transit">In Transit</option>
          <option value="charging">Charging</option>
          <option value="maintenance">Maintenance</option>
        </Select>
      </FilterPanel>

      <DataTable data={filtered} columns={columns} getRowKey={(v) => v.id} />

      {/* Add / Edit Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingVehicle ? `Edit ${editingVehicle.code}` : "Add Electric Vehicle (Demo)"}
        description="Updates local demo inventory across Fleet Operations and Depot Energy."
      >
        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-3 sm:grid-cols-2">
          <FormField label="Vehicle Code" error={errors.code?.message} required>
            <Input {...register("code")} />
          </FormField>
          <FormField label="Model Name" error={errors.name?.message} required>
            <Input {...register("name")} />
          </FormField>
          <FormField label="License Plate" error={errors.licensePlate?.message} required>
            <Input {...register("licensePlate")} />
          </FormField>
          <SelectField
            label="Category"
            options={[
              { value: "two_wheeler", label: "Electric Two-Wheeler" },
              { value: "three_wheeler", label: "Electric Three-Wheeler" },
              { value: "car", label: "Electric Car" },
              { value: "van", label: "Electric Van" },
              { value: "commercial", label: "Commercial EV" },
            ]}
            {...register("category")}
          />
          <SelectField
            label="Depot"
            options={depots.map((d) => ({ value: d.id, label: d.name }))}
            {...register("depotId")}
          />
          <FormField label="Battery Capacity (kWh)" error={errors.batteryCapacityKwh?.message} required>
            <Input type="number" {...register("batteryCapacityKwh")} />
          </FormField>
          <FormField label="Current SoC (%)" error={errors.currentSocPct?.message} required>
            <Input type="number" {...register("currentSocPct")} />
          </FormField>
          <FormField label="Payload Capacity (kg)" error={errors.payloadCapacityKg?.message} required>
            <Input type="number" {...register("payloadCapacityKg")} />
          </FormField>
          <div className="sm:col-span-2 flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">{editingVehicle ? "Save Changes" : "Add Vehicle"}</Button>
          </div>
        </form>
      </Modal>

      {/* CSV Import Modal */}
      <Modal
        open={csvModalOpen}
        onClose={() => setCsvModalOpen(false)}
        title="Import Fleet CSV (Demo)"
        description="Paste CSV rows to batch-register demo EVs into the selected depot."
        footer={
          <>
            <Button variant="outline" size="sm" onClick={() => setCsvModalOpen(false)}>
              Cancel
            </Button>
            <Button size="sm" onClick={handleCsvImport}>
              Import Rows
            </Button>
          </>
        }
      >
        <textarea
          rows={6}
          value={csvText}
          onChange={(e) => setCsvText(e.target.value)}
          className="w-full rounded-md border border-oat-300 bg-cream p-3 font-mono text-xs text-forest focus:outline-none focus:ring-2 focus:ring-olive"
        />
      </Modal>
    </div>
  );
};
