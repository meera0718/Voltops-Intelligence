import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { CheckCircle2, Plus, ShieldAlert, XCircle } from "lucide-react";
import { DataSourceBadge } from "@/components/common/DataSourceBadge";
import { Modal } from "@/components/common/Modal";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { FormField } from "@/components/forms/FormField";
import { SelectField } from "@/components/forms/SelectField";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useApproveTariffMutation, useBackendTariffsQuery } from "@/hooks/use-backend-data";
import { useTariffsQuery } from "@/hooks/use-voltops-queries";
import { useAuthStore } from "@/stores/auth-store";
import { useDashboardStore } from "@/stores/dashboard-store";
import type { TariffPeriod } from "@/types";

const tariffSchema = z.object({
  name: z.string().min(2),
  category: z.enum(["Off-Peak", "Mid-Peak", "On-Peak", "Super-Peak"]),
  startHour: z.coerce.number().min(0).max(23),
  endHour: z.coerce.number().min(0).max(23),
  ratePerKwh: z.coerce.number().positive(),
  demandChargePerKw: z.coerce.number().min(0),
  currency: z.string().min(3).max(3),
  effectiveFrom: z.string().min(4),
  effectiveTo: z.string().min(4),
});

type TariffValues = z.infer<typeof tariffSchema>;

export const TariffsPage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const { data: backendTariffsResp } = useBackendTariffsQuery();
  const approveTariff = useApproveTariffMutation();
  const { data: tariffsResp } = useTariffsQuery();
  const addTariffPeriod = useDashboardStore((s) => s.addTariffPeriod);
  const tariffs = tariffsResp?.data ?? [];
  const backendTariffs = backendTariffsResp?.items ?? [];
  const [open, setOpen] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<TariffValues>({
    resolver: zodResolver(tariffSchema),
    defaultValues: {
      name: "Weekend Solar Surplus",
      category: "Off-Peak",
      startHour: 11,
      endHour: 15,
      ratePerKwh: 0.07,
      demandChargePerKw: 6.0,
      currency: "USD",
      effectiveFrom: "2026-01-01",
      effectiveTo: "2026-12-31",
    },
  });

  const columns: ColumnDef<TariffPeriod>[] = [
    { key: "name", header: "Period Name", render: (t) => <span className="font-bold">{t.name}</span> },
    { key: "cat", header: "Category", render: (t) => <StatusBadge label={t.category} /> },
    {
      key: "hours",
      header: "Time-of-Day",
      render: (t) => (
        <span className="tabular-nums">
          {String(t.startHour).padStart(2, "0")}:00 – {String(t.endHour).padStart(2, "0")}:00
        </span>
      ),
    },
    {
      key: "rate",
      header: "Energy Rate",
      align: "right",
      render: (t) => `${t.currency} ${t.ratePerKwh.toFixed(3)} / ${t.unit}`,
    },
    {
      key: "demand",
      header: "Demand Billing",
      align: "right",
      render: (t) => `${t.currency} ${t.demandChargePerKw.toFixed(2)} / kW`,
    },
    {
      key: "dates",
      header: "Effective Dates",
      render: (t) => `${t.effectiveFrom} → ${t.effectiveTo}`,
    },
  ];

  const onSubmit = (values: TariffValues) => {
    addTariffPeriod({ ...values, unit: "kWh" });
    setOpen(false);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Electricity Tariff Management"
        description="Official TNERC tariff verification workflow: only VERIFIED tariffs are permitted in production optimization and financial calculations."
        breadcrumbs={[
          { label: "Energy", to: "/app/energy" },
          { label: "Electricity Tariffs" },
        ]}
        badge={accessToken ? "PRODUCTION_API" : "DEMO_SIMULATED"}
        actions={
          <Button size="sm" onClick={() => setOpen(true)}>
            <Plus className="h-3.5 w-3.5" /> Add Tariff Period
          </Button>
        }
      />

      {backendTariffs.length > 0 ? (
        <div className="space-y-4">
          {backendTariffs.map((t) => (
            <Card key={t.id} className="bg-cream-50">
              <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base">
                    {t.code} — {t.name}
                    <DataSourceBadge origin={t.data_origin} />
                  </CardTitle>
                  <CardDescription>
                    {t.regulator} · {t.consumer_category} · Effective {t.effective_from} · Unit: {t.currency}/{t.unit}
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge
                    label={t.approval_status}
                    tone={
                      t.approval_status === "VERIFIED"
                        ? "success"
                        : t.approval_status === "REJECTED"
                          ? "danger"
                          : "warning"
                    }
                  />
                  {t.approval_status !== "VERIFIED" && (
                    <Button
                      size="sm"
                      onClick={() =>
                        approveTariff.mutate({
                          tariffId: t.id,
                          decision: "VERIFIED",
                          notes: "Verified via Tariff Governance Workflow",
                        })
                      }
                      disabled={approveTariff.isPending}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Verify Tariff
                    </Button>
                  )}
                  {t.approval_status !== "REJECTED" && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() =>
                        approveTariff.mutate({
                          tariffId: t.id,
                          decision: "REJECTED",
                          notes: "Flagged for regulatory re-check",
                        })
                      }
                      disabled={approveTariff.isPending}
                    >
                      <XCircle className="h-3.5 w-3.5" /> Reject
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-2">
                <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
                  {t.periods.map((p) => (
                    <div key={p.id} className="rounded border border-oat bg-cream p-2.5 text-xs">
                      <p className="font-bold text-forest">{p.name}</p>
                      <p className="text-[11px] text-forest-400">
                        {String(p.start_hour).padStart(2, "0")}:00–{String(p.end_hour).padStart(2, "0")}:00 ({p.category})
                      </p>
                      <p className="mt-1 font-mono font-bold text-forest">
                        {t.currency} {p.energy_rate_per_kwh.toFixed(2)}/{t.unit}
                      </p>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <div className="space-y-3">
          {!accessToken && (
            <div className="flex items-center gap-2 rounded-lg border border-oat bg-cream-50 px-3.5 py-2 text-xs text-forest-500">
              <ShieldAlert className="h-4 w-4 text-olive" />
              Sign in with a FastAPI operator account on <code className="font-mono">/login</code> or <code className="font-mono">/register</code> to inspect &amp; verify PostgreSQL TNERC tariffs. Showing local demo tariff table below.
            </div>
          )}
          <DataTable data={tariffs} columns={columns} getRowKey={(t) => t.id} />
        </div>
      )}

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Add Configurable Tariff Period (Demo)"
      >
        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-3 sm:grid-cols-2">
          <FormField label="Period Name" error={errors.name?.message} required>
            <Input {...register("name")} />
          </FormField>
          <SelectField
            label="Category"
            options={[
              { value: "Off-Peak", label: "Off-Peak" },
              { value: "Mid-Peak", label: "Mid-Peak" },
              { value: "On-Peak", label: "On-Peak" },
              { value: "Super-Peak", label: "Super-Peak" },
            ]}
            {...register("category")}
          />
          <FormField label="Start Hour (0-23)" error={errors.startHour?.message} required>
            <Input type="number" {...register("startHour")} />
          </FormField>
          <FormField label="End Hour (0-23)" error={errors.endHour?.message} required>
            <Input type="number" {...register("endHour")} />
          </FormField>
          <FormField label="Rate (/kWh)" error={errors.ratePerKwh?.message} required>
            <Input type="number" step="0.01" {...register("ratePerKwh")} />
          </FormField>
          <FormField label="Demand Charge (/kW)" error={errors.demandChargePerKw?.message} required>
            <Input type="number" step="0.5" {...register("demandChargePerKw")} />
          </FormField>
          <FormField label="Currency" error={errors.currency?.message} required>
            <Input {...register("currency")} />
          </FormField>
          <FormField label="Effective From" error={errors.effectiveFrom?.message} required>
            <Input type="date" {...register("effectiveFrom")} />
          </FormField>
          <FormField label="Effective To" error={errors.effectiveTo?.message} required>
            <Input type="date" {...register("effectiveTo")} />
          </FormField>
          <div className="sm:col-span-2 flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Tariff Period</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
