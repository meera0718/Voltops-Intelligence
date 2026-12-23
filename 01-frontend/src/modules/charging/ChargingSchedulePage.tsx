import React from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { ChargingGanttTimeline } from "./ChargingGanttTimeline";
import { Button } from "@/components/ui/Button";
import {
  useChargersQuery,
  useChargingSessionsQuery,
  useDepotsQuery,
  useVehiclesQuery,
} from "@/hooks/use-voltops-queries";
import { useDepotStore } from "@/stores/depot-store";

export const ChargingSchedulePage: React.FC = () => {
  const selectedDepotId = useDepotStore((s) => s.selectedDepotId);
  const { data: depotsResp } = useDepotsQuery();
  const { data: chargersResp } = useChargersQuery(selectedDepotId);
  const { data: sessionsResp } = useChargingSessionsQuery(selectedDepotId);
  const { data: vehiclesResp } = useVehiclesQuery(selectedDepotId);

  const activeDepot =
    (depotsResp?.data ?? []).find((d) => d.id === selectedDepotId) ?? depotsResp?.data[0];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Charging Schedule Timeline"
        description="Gantt-style charging orchestration across vehicles, chargers, and power allocation slots."
        breadcrumbs={[
          { label: "Charging", to: "/app/charging" },
          { label: "Schedule Timeline" },
        ]}
        actions={
          <Link to="/app/charging">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" /> Back to Charging Operations
            </Button>
          </Link>
        }
      />

      <ChargingGanttTimeline
        sessions={sessionsResp?.data ?? []}
        chargers={chargersResp?.data ?? []}
        vehicles={vehiclesResp?.data ?? []}
        depotPowerLimitKw={activeDepot?.powerLimitKw ?? 650}
      />
    </div>
  );
};
