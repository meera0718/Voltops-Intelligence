import { apiClient } from "./api-client";

export interface LoginPayload {
  email: string;
  password: string;
  rememberMe: boolean;
}

export interface RegisterPayload {
  name: string;
  organizationName: string;
  email: string;
  password: string;
  role?: "admin" | "dispatcher" | "energy_manager" | "analyst" | "viewer";
}

export interface BackendTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: {
    id: string;
    organization_id: string;
    email: string;
    full_name: string;
    role: string;
    is_active: boolean;
  };
}

export interface AuthResult {
  authenticated: boolean;
  isDemoSession: boolean;
  tokenResponse?: BackendTokenResponse;
  user: {
    id: string;
    name: string;
    email: string;
    role: string;
  };
  message: string;
}

export const authService = {
  async login(payload: LoginPayload): Promise<AuthResult> {
    try {
      const response = await apiClient.post<BackendTokenResponse>(
        "/auth/login",
        {
          email: payload.email,
          password: payload.password,
        },
        { timeout: 5000 },
      );
      return {
        authenticated: true,
        isDemoSession: false,
        tokenResponse: response.data,
        user: {
          id: response.data.user.id,
          name: response.data.user.full_name,
          email: response.data.user.email,
          role: response.data.user.role,
        },
        message: "Authenticated against FastAPI backend.",
      };
    } catch (err) {
      const axiosErr = err as {
        response?: { status?: number; data?: { detail?: string } };
        message?: string;
      };
      const status = axiosErr?.response?.status;
      const serverDetail = axiosErr?.response?.data?.detail;
      const detail =
        serverDetail ??
        (status === 401 || status === 403
          ? "Invalid email address or password."
          : !axiosErr?.response || status === 502 || status === 503 || status === 504
            ? "Authentication service is unreachable. Verify the backend API and database are running."
            : "Authentication failed. Please check your credentials and try again.");
      return {
        authenticated: false,
        isDemoSession: false,
        user: {
          id: "",
          name: "",
          email: payload.email,
          role: "",
        },
        message: detail,
      };
    }
  },

  async register(
    payload: RegisterPayload,
  ): Promise<{ accepted: boolean; tokenResponse?: BackendTokenResponse; message: string }> {
    try {
      const response = await apiClient.post<BackendTokenResponse>("/auth/register", {
        email: payload.email,
        password: payload.password,
        full_name: payload.name,
        role: payload.role ?? "admin",
        organization_code: "VOLTOPS-IN",
      });
      return {
        accepted: true,
        tokenResponse: response.data,
        message: `Account provisioned for ${response.data.user.email} (${response.data.user.role}).`,
      };
    } catch (err) {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Registration failed; check backend connection.";
      return {
        accepted: false,
        message: detail,
      };
    }
  },

  async logout(refreshToken: string | null): Promise<void> {
    try {
      await apiClient.post("/auth/logout", { refresh_token: refreshToken });
    } catch {
      // ignore if offline
    }
  },

  async requestPasswordReset(email: string): Promise<{ sent: boolean; message: string }> {
    return {
      sent: false,
      message: `Password reset email for ${email} requires SMTP integration on the deployment server.`,
    };
  },
};
