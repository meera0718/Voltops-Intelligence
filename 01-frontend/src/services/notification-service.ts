import { useNotificationStore } from "@/stores/notification-store";
import type { ApiEnvelope, OperationalNotification } from "@/types";

export const notificationService = {
  async listNotifications(depotId?: string): Promise<ApiEnvelope<OperationalNotification[]>> {
    const all = useNotificationStore.getState().notifications;
    const filtered = depotId && depotId !== "all" ? all.filter((n) => n.depotId === depotId) : all;
    return {
      data: filtered,
      origin: "DEMO",
      timestamp: new Date().toISOString(),
    };
  },
};
