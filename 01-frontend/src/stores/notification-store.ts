import { create } from "zustand";
import { DEMO_NOTIFICATIONS } from "@/services/demo-data";
import type { OperationalNotification } from "@/types";

interface NotificationState {
  notifications: OperationalNotification[];
  addNotification: (notification: Omit<OperationalNotification, "id" | "createdAt" | "read">) => void;
  markAsRead: (id: string) => void;
  markAllAsRead: () => void;
}

export const useNotificationStore = create<NotificationState>((set) => ({
  notifications: DEMO_NOTIFICATIONS,
  addNotification: (input) =>
    set((state) => ({
      notifications: [
        {
          ...input,
          id: `notif-${Date.now()}`,
          createdAt: new Date().toISOString(),
          read: false,
        },
        ...state.notifications,
      ],
    })),
  markAsRead: (id) =>
    set((state) => ({
      notifications: state.notifications.map((n) => (n.id === id ? { ...n, read: true } : n)),
    })),
  markAllAsRead: () =>
    set((state) => ({
      notifications: state.notifications.map((n) => ({ ...n, read: true })),
    })),
}));
