import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { WS_BASE_URL } from "@/services/api-client";
import { useAuthStore } from "@/stores/auth-store";

export interface WsConnectionState {
  connected: boolean;
  liveDeviceTelemetry: "DATA_UNAVAILABLE" | "LIVE_CONNECTED";
  lastEventType: string | null;
}

export function useOrganizationWebSocket(): WsConnectionState {
  const accessToken = useAuthStore((s) => s.accessToken);
  const orgId = useAuthStore((s) => s.session?.user.organizationId);
  const queryClient = useQueryClient();
  const [state, setState] = useState<WsConnectionState>({
    connected: false,
    liveDeviceTelemetry: "DATA_UNAVAILABLE",
    lastEventType: null,
  });

  useEffect(() => {
    if (!accessToken || !orgId || typeof WebSocket === "undefined") {
      setState({ connected: false, liveDeviceTelemetry: "DATA_UNAVAILABLE", lastEventType: null });
      return;
    }

    const ws = new WebSocket(`${WS_BASE_URL}/organizations/${orgId}?token=${encodeURIComponent(accessToken)}`);

    ws.onopen = () => {
      setState((prev) => ({ ...prev, connected: true }));
    };

    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data as string) as { event_type?: string };
        const evtType = msg.event_type ?? null;
        setState((prev) => ({ ...prev, connected: true, lastEventType: evtType }));
        if (evtType === "optimization_completed") {
          void queryClient.invalidateQueries({ queryKey: ["backend", "optimization"] });
          void queryClient.invalidateQueries({ queryKey: ["backend", "optimization-roi"] });
        } else if (evtType === "tariff_updated") {
          void queryClient.invalidateQueries({ queryKey: ["backend", "tariffs"] });
        } else if (evtType === "dispatch_assigned") {
          void queryClient.invalidateQueries({ queryKey: ["backend", "fleet-operations"] });
        }
      } catch {
        // ignore malformed frames
      }
    };

    ws.onclose = () => {
      setState((prev) => ({ ...prev, connected: false }));
    };

    return () => {
      ws.close();
    };
  }, [accessToken, orgId, queryClient]);

  return state;
}
