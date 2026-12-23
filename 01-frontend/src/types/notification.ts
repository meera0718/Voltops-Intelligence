export type NotificationType =
  | "vehicle_breakdown"
  | "low_battery"
  | "charger_failure"
  | "power_limit_approaching"
  | "charging_completed"
  | "delivery_delay"
  | "optimization_completed"
  | "optimization_infeasible";

export type NotificationSeverity = "info" | "success" | "warning" | "critical";

export interface OperationalNotification {
  id: string;
  type: NotificationType;
  severity: NotificationSeverity;
  title: string;
  message: string;
  depotId: string;
  entityId?: string;
  targetRoute: string;
  createdAt: string;
  read: boolean;
  isDemo: boolean;
}
