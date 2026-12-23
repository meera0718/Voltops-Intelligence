import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, ShieldCheck, UserPlus } from "lucide-react";
import { MetricCard } from "@/components/common/MetricCard";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { FormField } from "@/components/forms/FormField";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/Input";
import { enterpriseService } from "@/services/enterprise-service";
import { useAuthStore } from "@/stores/auth-store";
import { formatDateTime } from "@/utils/formatters";

export const AdministrationPage: React.FC = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const queryClient = useQueryClient();

  const [newEmail, setNewEmail] = useState("");
  const [newName, setNewName] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState("analyst");

  const [currencyInput, setCurrencyInput] = useState("INR");
  const [timezoneInput, setTimezoneInput] = useState("Asia/Kolkata");

  const { data: roles = [] } = useQuery({
    queryKey: ["backend", "admin-roles"],
    queryFn: () => enterpriseService.getAdminRoles(),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const { data: users = [], error: usersError } = useQuery({
    queryKey: ["backend", "admin-users"],
    queryFn: () => enterpriseService.getAdminUsers(),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const { data: orgConfig } = useQuery({
    queryKey: ["backend", "admin-org"],
    queryFn: () => enterpriseService.getAdminOrganization(),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const { data: auditData } = useQuery({
    queryKey: ["backend", "admin-audits"],
    queryFn: () => enterpriseService.getAuditLogs(),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const { data: sessions = [] } = useQuery({
    queryKey: ["backend", "admin-sessions"],
    queryFn: () => enterpriseService.getSessions(),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const { data: secStatus } = useQuery({
    queryKey: ["backend", "admin-security"],
    queryFn: () => enterpriseService.getSecurityStatus(),
    enabled: Boolean(accessToken),
    retry: false,
  });

  const createUserMut = useMutation({
    mutationFn: () =>
      enterpriseService.createAdminUser({
        email: newEmail,
        full_name: newName,
        password: newPassword,
        role: newRole,
      }),
    onSuccess: () => {
      setNewEmail("");
      setNewName("");
      setNewPassword("");
      void queryClient.invalidateQueries({ queryKey: ["backend", "admin-users"] });
      void queryClient.invalidateQueries({ queryKey: ["backend", "admin-audits"] });
    },
  });

  const updateUserMut = useMutation({
    mutationFn: ({ id, role, is_active }: { id: string; role?: string; is_active?: boolean }) =>
      enterpriseService.updateAdminUser(id, { role, is_active }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["backend", "admin-users"] });
      void queryClient.invalidateQueries({ queryKey: ["backend", "admin-audits"] });
    },
  });

  const updateOrgMut = useMutation({
    mutationFn: () =>
      enterpriseService.updateAdminOrganization({
        currency: currencyInput,
        timezone: timezoneInput,
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["backend", "admin-org"] });
      void queryClient.invalidateQueries({ queryKey: ["backend", "financial-intelligence"] });
      void queryClient.invalidateQueries({ queryKey: ["backend", "admin-audits"] });
    },
  });

  const revokeSessionMut = useMutation({
    mutationFn: (sessionId: string) => enterpriseService.revokeSession(sessionId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["backend", "admin-sessions"] });
      void queryClient.invalidateQueries({ queryKey: ["backend", "admin-audits"] });
    },
  });

  return (
    <div className="space-y-5">
      <PageHeader
        title="Enterprise Governance & Administration"
        description="Role-based access control, multi-organization tenant boundaries, refresh-token session revocation, security policy, and audit log viewer."
        breadcrumbs={[
          { label: "Settings", to: "/app/settings" },
          { label: "Administration" },
        ]}
        badge="RBAC + AUDIT"
      />

      {!accessToken && (
        <Card className="border-amber-300 bg-[#F7ECDA]">
          <CardContent className="py-3 text-xs text-[#7D5211]">
            Sign in with an Organization Administrator (`org_admin`) or Super Administrator account on <strong>/login</strong> to manage users, sessions, and audit logs.
          </CardContent>
        </Card>
      )}

      {usersError && (
        <Card className="border-red-300 bg-[#F5E1E1]">
          <CardContent className="py-3 text-xs text-[#7E2424]">
            Governance endpoints require administrative permissions: {(usersError as Error).message}
          </CardContent>
        </Card>
      )}

      {secStatus && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <MetricCard label="Password Hashing" value={String(secStatus.password_hashing)} />
          <MetricCard label="Tenant Boundary" value={String(secStatus.multi_tenant_isolation)} />
          <MetricCard label="Login Rate Limit" value={`${secStatus.login_rate_limit_max_failures} failures`} />
          <MetricCard label="JWT Access TTL" value={`${secStatus.access_token_expire_minutes} min`} />
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <UserPlus className="h-4 w-4 text-olive" /> Provision Organization User
            </CardTitle>
            <CardDescription>Assign explicit RBAC roles strictly within your tenant boundary.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <FormField label="Full Name">
              <Input value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="Alex Mercer" />
            </FormField>
            <FormField label="Email Address">
              <Input type="email" value={newEmail} onChange={(e) => setNewEmail(e.target.value)} placeholder="alex@enterprise.com" />
            </FormField>
            <div className="grid gap-3 sm:grid-cols-2">
              <FormField label="Temporary Password">
                <Input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} placeholder="Minimum 8 chars" />
              </FormField>
              <FormField label="Enterprise Role">
                <Select value={newRole} onChange={(e) => setNewRole(e.target.value)}>
                  <option value="org_admin">Organization Administrator</option>
                  <option value="fleet_manager">Fleet Manager</option>
                  <option value="depot_manager">Depot Manager</option>
                  <option value="analyst">Analyst</option>
                </Select>
              </FormField>
            </div>
            <Button
              disabled={!accessToken || createUserMut.isPending}
              onClick={() => createUserMut.mutate()}
            >
              Provision Account
            </Button>
          </CardContent>
        </Card>

        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-olive" /> Organization Configuration
            </CardTitle>
            <CardDescription>
              {orgConfig ? `${orgConfig.name} (${orgConfig.code}) · Currency: ${orgConfig.currency}` : "Tenant settings"}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <FormField label="Reporting Currency">
                <Select value={currencyInput} onChange={(e) => setCurrencyInput(e.target.value)}>
                  <option value="INR">INR (₹)</option>
                  <option value="USD">USD ($)</option>
                  <option value="EUR">EUR (€)</option>
                  <option value="GBP">GBP (£)</option>
                </Select>
              </FormField>
              <FormField label="Operational Timezone">
                <Input value={timezoneInput} onChange={(e) => setTimezoneInput(e.target.value)} />
              </FormField>
            </div>
            <Button
              variant="outline"
              disabled={!accessToken || updateOrgMut.isPending}
              onClick={() => updateOrgMut.mutate()}
            >
              Update Organization Settings
            </Button>

            {roles.length > 0 && (
              <div className="pt-2">
                <p className="text-[11px] font-bold uppercase text-forest-400">Enterprise RBAC Role Matrix</p>
                <div className="mt-2 space-y-1.5">
                  {roles.map((r) => (
                    <div key={r.role} className="rounded border border-oat bg-cream px-2.5 py-1.5 text-[11px]">
                      <span className="font-bold text-forest">{r.label}</span>{" "}
                      <span className="font-mono text-forest-400">({r.permissions.length} perms)</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card className="bg-cream-50">
        <CardHeader>
          <CardTitle>Tenant Users &amp; Status Controls</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-oat text-[11px] uppercase text-forest-400">
              <tr>
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 pr-3">Email</th>
                <th className="py-2 pr-3">Role</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-oat">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2 pr-3 font-semibold text-forest">{u.full_name}</td>
                  <td className="py-2 pr-3">{u.email}</td>
                  <td className="py-2 pr-3">
                    <StatusBadge label={u.role} tone="info" />
                  </td>
                  <td className="py-2 pr-3">
                    <StatusBadge label={u.is_active ? "Active" : "Disabled"} tone={u.is_active ? "success" : "danger"} />
                  </td>
                  <td className="py-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => updateUserMut.mutate({ id: u.id, is_active: !u.is_active })}
                    >
                      {u.is_active ? "Disable" : "Activate"}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-olive" /> Refresh Token Sessions
            </CardTitle>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-oat text-[11px] uppercase text-forest-400">
                <tr>
                  <th className="py-2 pr-3">User</th>
                  <th className="py-2 pr-3">State</th>
                  <th className="py-2">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-oat">
                {sessions.slice(0, 10).map((s) => (
                  <tr key={s.id}>
                    <td className="py-2 pr-3">{s.user_email}</td>
                    <td className="py-2 pr-3">
                      <StatusBadge label={s.revoked ? "Revoked" : "Active"} tone={s.revoked ? "neutral" : "success"} />
                    </td>
                    <td className="py-2">
                      {!s.revoked && (
                        <Button size="sm" variant="outline" onClick={() => revokeSessionMut.mutate(s.id)}>
                          Revoke
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>

        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Audit Log Trail</CardTitle>
            <CardDescription>{auditData?.total ?? 0} total governance events recorded.</CardDescription>
          </CardHeader>
          <CardContent className="max-h-80 space-y-2 overflow-y-auto">
            {(auditData?.items ?? []).map((log) => (
              <div key={log.id} className="rounded border border-oat bg-cream p-2.5 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono font-bold text-forest">{log.action}</span>
                  <span className="text-[10px] text-forest-400">{formatDateTime(log.created_at)}</span>
                </div>
                <p className="mt-0.5 text-[11px] text-forest-500">
                  {log.resource_type} {log.resource_id ? `· ${log.resource_id}` : ""}
                </p>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
