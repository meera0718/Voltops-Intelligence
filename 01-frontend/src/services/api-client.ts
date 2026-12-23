import axios, { type InternalAxiosRequestConfig } from "axios";

export type AppDataMode = "PRODUCTION_API" | "HISTORICAL_DATA" | "SIMULATION" | "DEMO";

export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) || "http://localhost:8000/api/v1";

export const WS_BASE_URL =
  (import.meta.env.VITE_WS_BASE_URL as string | undefined) || "ws://localhost:8000/api/v1/ws";

export const DEMO_MODE_ENABLED =
  (import.meta.env.VITE_DEMO_MODE as string | undefined) !== "false";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 12000,
  headers: {
    "Content-Type": "application/json",
  },
});

const TOKEN_STORAGE_KEY = "voltops_tokens_v1";

export interface StoredTokens {
  accessToken: string;
  refreshToken: string;
}

export function loadStoredTokens(): StoredTokens | null {
  try {
    const raw = window.localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<StoredTokens>;
    if (parsed.accessToken && parsed.refreshToken) {
      return { accessToken: parsed.accessToken, refreshToken: parsed.refreshToken };
    }
  } catch {
    // ignore storage parse failures
  }
  return null;
}

export function saveStoredTokens(tokens: StoredTokens | null): void {
  try {
    if (tokens) {
      window.localStorage.setItem(TOKEN_STORAGE_KEY, JSON.stringify(tokens));
    } else {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // ignore storage write failures in SSR/JSDOM
  }
}

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const tokens = loadStoredTokens();
  if (tokens?.accessToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${tokens.accessToken}`;
  }
  return config;
});

let refreshPromise: Promise<string | null> | null = null;

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error?.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;
    if (
      error?.response?.status === 401 &&
      original &&
      !original._retry &&
      !original.url?.includes("/auth/login") &&
      !original.url?.includes("/auth/refresh")
    ) {
      original._retry = true;
      const tokens = loadStoredTokens();
      if (tokens?.refreshToken) {
        if (!refreshPromise) {
          refreshPromise = axios
            .post(`${API_BASE_URL}/auth/refresh`, { refresh_token: tokens.refreshToken })
            .then((res) => {
              const nextAccess = res.data?.access_token as string;
              const nextRefresh = res.data?.refresh_token as string;
              if (nextAccess && nextRefresh) {
                saveStoredTokens({ accessToken: nextAccess, refreshToken: nextRefresh });
                return nextAccess;
              }
              return null;
            })
            .catch(() => {
              saveStoredTokens(null);
              return null;
            })
            .finally(() => {
              refreshPromise = null;
            });
        }
        const newAccess = await refreshPromise;
        if (newAccess) {
          original.headers.Authorization = `Bearer ${newAccess}`;
          return apiClient(original);
        }
      }
    }
    return Promise.reject(error);
  },
);

export type TelemetryChannel =
  | "fleet_locations"
  | "vehicle_status"
  | "charging_sessions"
  | "depot_power"
  | "optimization_progress"
  | "notifications";

export interface WebSocketStatus {
  connected: boolean;
  mode: "DEMO_OFFLINE" | "LIVE_WS";
  liveDeviceTelemetry: "DATA_UNAVAILABLE" | "LIVE_CONNECTED";
  url: string;
}

export function getTelemetryStreamStatus(
  channel: TelemetryChannel,
  organizationId?: string,
): WebSocketStatus {
  const tokens = loadStoredTokens();
  const orgSeg = organizationId ? `/organizations/${organizationId}` : `/${channel}`;
  return {
    connected: Boolean(tokens?.accessToken),
    mode: tokens?.accessToken ? "LIVE_WS" : "DEMO_OFFLINE",
    liveDeviceTelemetry: "DATA_UNAVAILABLE",
    url: `${WS_BASE_URL}${orgSeg}`,
  };
}
