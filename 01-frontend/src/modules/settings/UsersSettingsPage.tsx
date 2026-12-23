import React, { useState } from "react";
import { Plus } from "lucide-react";
import { Modal } from "@/components/common/Modal";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { FormField } from "@/components/forms/FormField";
import { SelectField } from "@/components/forms/SelectField";
import { DataTable, type ColumnDef } from "@/components/tables/DataTable";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { DEMO_USERS } from "@/services/demo-data";
import { useOrganizationStore } from "@/stores/organization-store";
import type { UserAccount } from "@/types";
import { formatDateTime } from "@/utils/formatters";

export const UsersSettingsPage: React.FC = () => {
  const orgId = useOrganizationStore((s) => s.selectedOrganizationId);
  const [users, setUsers] = useState<UserAccount[]>(DEMO_USERS);
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<UserAccount["role"]>("Dispatcher");

  const columns: ColumnDef<UserAccount>[] = [
    { key: "name", header: "User", render: (u) => <span className="font-bold">{u.name}</span> },
    { key: "email", header: "Email", render: (u) => u.email },
    { key: "role", header: "Role", render: (u) => <StatusBadge label={u.role} tone="forest" /> },
    { key: "status", header: "Status", render: (u) => <StatusBadge label={u.status} /> },
    { key: "active", header: "Last Active", render: (u) => formatDateTime(u.lastActiveAt) },
  ];

  return (
    <div className="space-y-5">
      <PageHeader
        title="User & Role Management"
        description="Manage enterprise operators, dispatchers, energy engineers, and RBAC permissions (Demo Mode)."
        breadcrumbs={[
          { label: "Settings", to: "/app/settings" },
          { label: "User Management" },
        ]}
        actions={
          <Button size="sm" onClick={() => setOpen(true)}>
            <Plus className="h-3.5 w-3.5" /> Invite Operator
          </Button>
        }
      />

      <DataTable data={users} columns={columns} getRowKey={(u) => u.id} />

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Invite User (Demo)"
        footer={
          <>
            <Button variant="outline" size="sm" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button
              size="sm"
              disabled={!name || !email}
              onClick={() => {
                setUsers([
                  {
                    id: `usr-${Date.now()}`,
                    name,
                    email,
                    role,
                    organizationId: orgId,
                    assignedDepotIds: ["dep-1"],
                    status: "invited",
                    lastActiveAt: new Date().toISOString(),
                  },
                  ...users,
                ]);
                setOpen(false);
                setName("");
                setEmail("");
              }}
            >
              Send Demo Invite
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          <FormField label="Full Name" required>
            <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Alex Rivera" />
          </FormField>
          <FormField label="Email" required>
            <Input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="alex@company.com"
            />
          </FormField>
          <SelectField
            label="Role"
            value={role}
            onChange={(e) => setRole(e.target.value as UserAccount["role"])}
            options={[
              { value: "Admin", label: "Admin" },
              { value: "Fleet Manager", label: "Fleet Manager" },
              { value: "Energy Engineer", label: "Energy Engineer" },
              { value: "Dispatcher", label: "Dispatcher" },
              { value: "Viewer", label: "Viewer" },
            ]}
          />
        </div>
      </Modal>
    </div>
  );
};
