import { create } from "zustand";
import { saveStoredTokens, type AppDataMode } from "@/services/api-client";

export interface AuthSession {
  user: {
    id: string;
    organizationId?: string;
    name: string;
    email: string;
    role: string;
  };
  isDemoSession: boolean;
}

interface AuthState {
  session: AuthSession | null;
  accessToken: string | null;
  refreshToken: string | null;
  dataMode: AppDataMode;
  setAuthenticatedSession: (payload: {
    user: {
      id: string;
      organization_id: string;
      email: string;
      full_name: string;
      role: string;
    };
    access_token: string;
    refresh_token: string;
  }) => void;
  setDataMode: (mode: AppDataMode) => void;
  signInDemo: (email: string) => void;
  signOut: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  session: {
    user: {
      id: "usr-1",
      name: "Elena Vance",
      email: "elena.vance@greengrid.io",
      role: "Enterprise Operations Admin",
    },
    isDemoSession: true,
  },
  accessToken: null,
  refreshToken: null,
  dataMode: "DEMO",
  setAuthenticatedSession: ({ user, access_token, refresh_token }) => {
    saveStoredTokens({ accessToken: access_token, refreshToken: refresh_token });
    set({
      session: {
        user: {
          id: user.id,
          organizationId: user.organization_id,
          name: user.full_name,
          email: user.email,
          role: user.role,
        },
        isDemoSession: false,
      },
      accessToken: access_token,
      refreshToken: refresh_token,
      dataMode: "PRODUCTION_API",
    });
  },
  setDataMode: (mode) => set({ dataMode: mode }),
  signInDemo: (email) => {
    saveStoredTokens(null);
    set({
      session: {
        user: {
          id: "usr-1",
          name: email.split("@")[0] || "Operator",
          email,
          role: "Enterprise Operations Admin (Demo Mode)",
        },
        isDemoSession: true,
      },
      accessToken: null,
      refreshToken: null,
      dataMode: "DEMO",
    });
  },
  signOut: () => {
    saveStoredTokens(null);
    set({ session: null, accessToken: null, refreshToken: null, dataMode: "DEMO" });
  },
}));
