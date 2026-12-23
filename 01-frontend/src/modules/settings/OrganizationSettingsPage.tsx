import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { PageHeader } from "@/components/common/PageHeader";
import { FormField } from "@/components/forms/FormField";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useOrganizationStore } from "@/stores/organization-store";

const orgSchema = z.object({
  name: z.string().min(2),
  currency: z.string().min(3).max(3),
  timezone: z.string().min(3),
});

export const OrganizationSettingsPage: React.FC = () => {
  const { organizations, selectedOrganizationId, updateOrganization } = useOrganizationStore();
  const org = organizations.find((o) => o.id === selectedOrganizationId) ?? organizations[0];
  const [saved, setSaved] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(orgSchema),
    values: {
      name: org.name,
      currency: org.currency,
      timezone: org.timezone,
    },
  });

  return (
    <div className="space-y-5">
      <PageHeader
        title="Organization Settings"
        description="Manage tenant identity, billing currency, and regional timezone."
        breadcrumbs={[
          { label: "Settings", to: "/app/settings" },
          { label: "Organization" },
        ]}
      />

      <Card className="max-w-xl bg-cream-50">
        <CardContent className="pt-6">
          <form
            onSubmit={handleSubmit((vals) => {
              updateOrganization(org.id, vals);
              setSaved(true);
            })}
            className="space-y-4"
          >
            <FormField label="Organization Name" error={errors.name?.message} required>
              <Input {...register("name")} />
            </FormField>
            <FormField label="Default Currency (ISO)" error={errors.currency?.message} required>
              <Input {...register("currency")} />
            </FormField>
            <FormField label="Timezone" error={errors.timezone?.message} required>
              <Input {...register("timezone")} />
            </FormField>
            {saved && (
              <p className="text-xs font-semibold text-olive-700">
                Organization profile updated in demo state.
              </p>
            )}
            <Button type="submit">Save Organization Profile</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};
