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
  acceptTerms?: boolean;
  role?:
    | "super_admin"
    | "org_admin"
    | "fleet_manager"
    | "depot_manager"
    | "analyst"
    | "admin"
    | "dispatcher"
    | "energy_manager"
    | "viewer";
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
    email_verified?: boolean;
    auth_provider?: string;
  };
}

interface RawAuthApiResponse {
  access_token: string | null;
  refresh_token: string | null;
  token_type: string;
  expires_in_minutes: number;
  requires_email_verification?: boolean;
  verification_sent?: boolean;
  message?: string | null;
  user: BackendTokenResponse["user"];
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

export interface AuthProvidersStatus {
  google_enabled: boolean;
  google_client_id: string | null;
  smtp_configured: boolean;
  require_email_verification: boolean;
}

function extractApiError(err: unknown, fallback: string): string {
  const axiosErr = err as {
    response?: { status?: number; data?: { detail?: string } };
  };
  if (axiosErr?.response?.data?.detail) {
    return axiosErr.response.data.detail;
  }
  const status = axiosErr?.response?.status;
  if (status === 401 || status === 403) {
    return "Invalid credentials or authorization denied.";
  }
  if (!axiosErr?.response || status === 502 || status === 503 || status === 504) {
    return fallback;
  }
  return "Request failed. Please verify your input and try again.";
}

export const authService = {
  async getProviders(): Promise<AuthProvidersStatus> {
    const response = await apiClient.get<AuthProvidersStatus>("/auth/providers", { timeout: 5000 });
    return response.data;
  },

  async login(payload: LoginPayload): Promise<AuthResult> {
    try {
      const response = await apiClient.post<BackendTokenResponse>(
        "/auth/login",
        {
          email: payload.email,
          password: payload.password,
        },
        { timeout: 6000 },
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
      return {
        authenticated: false,
        isDemoSession: false,
        user: { id: "", name: "", email: payload.email, role: "" },
        message: extractApiError(
          err,
          "Authentication service is unreachable. Verify the backend API and database are running.",
        ),
      };
    }
  },

  async googleLogin(payload: {
    idToken?: string;
    code?: string;
    redirectUri?: string;
  }): Promise<AuthResult> {
    try {
      const response = await apiClient.post<BackendTokenResponse>(
        "/auth/google",
        {
          id_token: payload.idToken,
          code: payload.code,
          redirect_uri: payload.redirectUri,
        },
        { timeout: 8000 },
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
        message: "Signed in via verified Google OAuth.",
      };
    } catch (err) {
      return {
        authenticated: false,
        isDemoSession: false,
        user: { id: "", name: "", email: "", role: "" },
        message: extractApiError(err, "Google authentication service is unavailable."),
      };
    }
  },

  async register(
    payload: RegisterPayload,
  ): Promise<{
    accepted: boolean;
    requiresEmailVerification?: boolean;
    verificationSent?: boolean;
    tokenResponse?: BackendTokenResponse;
    message: string;
  }> {
    try {
      const slug = payload.organizationName
        .trim()
        .toUpperCase()
        .replace(/[^A-Z0-9]+/g, "-")
        .replace(/^-|-$/g, "")
        .slice(0, 32);
      const orgCode = slug ? `ORG-${slug}` : "VOLTOPS-IN";
      const response = await apiClient.post<RawAuthApiResponse>("/auth/register", {
        email: payload.email,
        password: payload.password,
        full_name: payload.name,
        role: payload.role ?? "analyst",
        organization_code: orgCode,
        organization_name: payload.organizationName.trim(),
        accept_terms: payload.acceptTerms ?? true,
      });

      const data = response.data;
      const hasTokens = Boolean(data.access_token && data.refresh_token);
      return {
        accepted: true,
        requiresEmailVerification: Boolean(data.requires_email_verification),
        verificationSent: Boolean(data.verification_sent),
        tokenResponse: hasTokens
          ? {
              access_token: data.access_token!,
              refresh_token: data.refresh_token!,
              token_type: data.token_type,
              expires_in_minutes: data.expires_in_minutes,
              user: data.user,
            }
          : undefined,
        message:
          data.message ||
          `Account provisioned for ${data.user.email} (${data.user.role}).`,
      };
    } catch (err) {
      return {
        accepted: false,
        message: extractApiError(err, "Registration failed; check backend connection."),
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
    try {
      const res = await apiClient.post<{ sent: boolean; message: string }>("/auth/forgot-password", {
        email,
      });
      return res.data;
    } catch (err) {
      return {
        sent: false,
        message: extractApiError(
          err,
          "Password reset requires a configured SMTP email provider on the backend server.",
        ),
      };
    }
  },

  async resetPassword(payload: {
    token: string;
    newPassword: string;
  }): Promise<{ reset: boolean; message: string }> {
    try {
      const res = await apiClient.post<{ reset: boolean; message: string }>("/auth/reset-password", {
        token: payload.token,
        new_password: payload.newPassword,
      });
      return res.data;
    } catch (err) {
      return {
        reset: false,
        message: extractApiError(err, "Unable to complete password reset. Verify token validity."),
      };
    }
  },

  async verifyEmail(token: string): Promise<{ verified: boolean; message: string }> {
    try {
      const res = await apiClient.post<{ verified: boolean; message: string }>("/auth/verify-email", {
        token,
      });
      return res.data;
    } catch (err) {
      return {
        verified: false,
        message: extractApiError(err, "Email verification failed. The link may be invalid or expired."),
      };
    }
  },

  async resendVerification(email: string): Promise<{ sent: boolean; message: string }> {
    try {
      const res = await apiClient.post<{ sent: boolean; message: string }>("/auth/resend-verification", {
        email,
      });
      return res.data;
    } catch (err) {
      return {
        sent: false,
        message: extractApiError(err, "Unable to resend verification email; check SMTP configuration."),
      };
    }
  },
};
