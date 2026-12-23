import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Bell, CheckCheck, ExternalLink } from "lucide-react";
import { apiClient } from "@/services/api-client";
import { useAuthStore } from "@/stores/auth-store";
import { useNotificationStore } from "@/stores/notification-store";
import { StatusBadge } from "./StatusBadge";
import { formatDateTime } from "@/utils/formatters";
import { cn } from "@/utils/cn";

interface BackendNotificationItem {
  id: string;
  severity: "info" | "warning" | "critical" | "success";
  category: string;
  title: string;
  message: string;
  link_path: string | null;
  is_read: boolean;
  created_at: string;
}

export const NotificationPanel: React.FC = () => {
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const accessToken = useAuthStore((s) => s.accessToken);
  const queryClient = useQueryClient();
  const { notifications: demoNotifications, markAsRead, markAllAsRead } = useNotificationStore();

  const { data: liveNotifications } = useQuery({
    queryKey: ["backend", "notifications"],
    queryFn: async () => {
      const res = await apiClient.get<{ items: BackendNotificationItem[] }>("/notifications");
      return res.data.items;
    },
    enabled: Boolean(accessToken),
    retry: false,
  });

  const markBackendReadMut = useMutation({
    mutationFn: (id: string) => apiClient.post(`/notifications/${id}/read`),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["backend", "notifications"] }),
  });

  const markAllBackendReadMut = useMutation({
    mutationFn: () => apiClient.post("/notifications/read-all"),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["backend", "notifications"] }),
  });

  const items = accessToken && liveNotifications
    ? liveNotifications.map((n) => ({
        id: n.id,
        severity: n.severity,
        title: n.title,
        message: n.message,
        targetRoute: n.link_path || "/app/overview",
        read: n.is_read,
        createdAt: n.created_at,
        fromBackend: true,
      }))
    : demoNotifications.map((n) => ({ ...n, fromBackend: false }));

  const unreadCount = items.filter((n) => !n.read).length;

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-label="Operational notifications"
        className="relative flex h-9 w-9 items-center justify-center rounded-md border border-[#2E6D50] bg-[#123E2B] text-cream hover:bg-[#0D2F20]"
      >
        <Bell className="h-4 w-4" />
        {unreadCount > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-olive px-1 text-[10px] font-bold text-cream-50 tabular-nums">
            {unreadCount}
          </span>
        )}
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-30" onClick={() => setOpen(false)} />
          <div className="absolute right-0 z-40 mt-2 w-80 sm:w-96 rounded-xl border border-oat-300 bg-cream-50 text-forest shadow-xl">
            <div className="flex items-center justify-between border-b border-oat px-4 py-3">
              <div>
                <h4 className="text-sm font-bold text-forest">Operational Alerts</h4>
                <p className="text-[11px] text-forest-400">
                  {accessToken ? "Live workspace alerts · Click to open" : "Demo event stream · Click to inspect"}
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  if (accessToken) markAllBackendReadMut.mutate();
                  else markAllAsRead();
                }}
                className="inline-flex items-center gap-1 text-xs font-semibold text-olive-700 hover:text-forest"
              >
                <CheckCheck className="h-3.5 w-3.5" />
                Mark all read
              </button>
            </div>

            <div className="max-h-96 divide-y divide-oat overflow-y-auto">
              {items.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => {
                    if (n.fromBackend) markBackendReadMut.mutate(n.id);
                    else markAsRead(n.id);
                    setOpen(false);
                    navigate(n.targetRoute);
                  }}
                  className={cn(
                    "flex w-full flex-col gap-1 px-4 py-3 text-left transition-colors hover:bg-oat-50",
                    !n.read && "bg-olive-50/50",
                  )}
                >
                  <div className="flex items-center justify-between gap-2">
                    <StatusBadge
                      label={n.severity}
                      tone={
                        n.severity === "critical"
                          ? "danger"
                          : n.severity === "warning"
                            ? "warning"
                            : n.severity === "success"
                              ? "success"
                              : "info"
                      }
                    />
                    <span className="text-[10px] text-forest-400">{formatDateTime(n.createdAt)}</span>
                  </div>
                  <p className="text-xs font-bold text-forest">{n.title}</p>
                  <p className="text-[11px] text-forest-500">{n.message}</p>
                  <span className="mt-0.5 inline-flex items-center gap-1 text-[10px] font-semibold text-olive-700">
                    Open workspace <ExternalLink className="h-2.5 w-2.5" />
                  </span>
                </button>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
