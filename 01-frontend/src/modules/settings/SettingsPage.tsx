import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Check, Users } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Input, Select } from "@/components/ui/Input";
import { useDepotStore } from "@/stores/depot-store";

export const SettingsPage: React.FC = () => {
  const { depots, updateDepotPowerLimit } = useDepotStore();
  const [selectedDepot, setSelectedDepot] = useState(depots[0]?.id ?? "dep-1");
  const depotObj = depots.find((d) => d.id === selectedDepot) ?? depots[0];
  const [capKw, setCapKw] = useState(depotObj?.powerLimitKw ?? 650);
  const [notifyLowSoc, setNotifyLowSoc] = useState(true);
  const [notifyChargerFault, setNotifyChargerFault] = useState(true);
  const [savedNotice, setSavedNotice] = useState(false);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Platform Settings"
        description="Configure account preferences, depot thresholds, and operational alert routing."
        breadcrumbs={[{ label: "Overview", to: "/app/overview" }, { label: "Settings" }]}
        actions={
          <>
            <Link to="/app/settings/organization">
              <Button variant="outline" size="sm">
                <Building2 className="h-3.5 w-3.5" /> Organization
              </Button>
            </Link>
            <Link to="/app/settings/users">
              <Button size="sm">
                <Users className="h-3.5 w-3.5" /> User Management
              </Button>
            </Link>
          </>
        }
      />

      {savedNotice && (
        <div className="flex items-center gap-2 rounded-md border border-olive-200 bg-olive-50 px-3 py-2 text-xs font-semibold text-forest">
          <Check className="h-4 w-4 text-olive" /> Settings saved to local demo state.
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Depot Power Limit Defaults</CardTitle>
            <CardDescription>Adjust depot electrical thresholds used across dashboards</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <Select
              value={selectedDepot}
              onChange={(e) => {
                setSelectedDepot(e.target.value);
                const d = depots.find((item) => item.id === e.target.value);
                if (d) setCapKw(d.powerLimitKw);
              }}
            >
              {depots.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </Select>
            <Input type="number" value={capKw} onChange={(e) => setCapKw(Number(e.target.value))} />
            <Button
              size="sm"
              onClick={() => {
                updateDepotPowerLimit(selectedDepot, capKw);
                setSavedNotice(true);
              }}
            >
              Save Depot Cap
            </Button>
          </CardContent>
        </Card>

        <Card className="bg-cream-50">
          <CardHeader>
            <CardTitle>Notification Preferences</CardTitle>
            <CardDescription>Choose operational alert triggers</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={notifyLowSoc}
                onChange={(e) => setNotifyLowSoc(e.target.checked)}
              />
              <span>Alert when vehicle SoC drops below 25% reserve</span>
            </label>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={notifyChargerFault}
                onChange={(e) => setNotifyChargerFault(e.target.checked)}
              />
              <span>Alert immediately on OCPP charger fault or offline heartbeat</span>
            </label>
            <Button size="sm" variant="outline" onClick={() => setSavedNotice(true)}>
              Save Notification Preferences
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
