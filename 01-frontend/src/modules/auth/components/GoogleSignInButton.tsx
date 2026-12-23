import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, Loader2 } from "lucide-react";
import { authService, type AuthProvidersStatus } from "@/services/auth-service";
import { useAuthStore } from "@/stores/auth-store";

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: {
          initialize: (cfg: {
            client_id: string;
            callback: (resp: { credential?: string }) => void;
          }) => void;
          renderButton: (el: HTMLElement, opts: Record<string, unknown>) => void;
        };
      };
    };
  }
}

interface GoogleSignInButtonProps {
  destination?: string;
}

export const GoogleSignInButton: React.FC<GoogleSignInButtonProps> = ({
  destination = "/app/overview",
}) => {
  const navigate = useNavigate();
  const setAuthenticatedSession = useAuthStore((s) => s.setAuthenticatedSession);
  const gsiContainerRef = useRef<HTMLDivElement | null>(null);
  const [providers, setProviders] = useState<AuthProvidersStatus | null>(null);
  const [configNotice, setConfigNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let mounted = true;
    void authService
      .getProviders()
      .then((res) => {
        if (mounted) setProviders(res);
      })
      .catch(() => {
        if (mounted) {
          setProviders({
            google_enabled: false,
            google_client_id: null,
            smtp_configured: false,
            require_email_verification: false,
          });
        }
      });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    const clientId = providers?.google_client_id;
    if (!providers?.google_enabled || !clientId || !gsiContainerRef.current) return;

    const handleCredential = async (resp: { credential?: string }) => {
      if (!resp.credential) {
        setConfigNotice("Google did not return a valid ID token.");
        return;
      }
      setLoading(true);
      setConfigNotice(null);
      const authRes = await authService.googleLogin({ idToken: resp.credential });
      setLoading(false);
      if (authRes.authenticated && authRes.tokenResponse) {
        setAuthenticatedSession(authRes.tokenResponse);
        navigate(destination, { replace: true });
      } else {
        setConfigNotice(authRes.message);
      }
    };

    const mountGsi = () => {
      if (!window.google?.accounts?.id || !gsiContainerRef.current) return;
      gsiContainerRef.current.innerHTML = "";
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: (r) => void handleCredential(r),
      });
      window.google.accounts.id.renderButton(gsiContainerRef.current, {
        theme: "filled_black",
        size: "large",
        width: "100%",
        text: "continue_with",
        shape: "rectangular",
      });
    };

    if (window.google?.accounts?.id) {
      mountGsi();
      return;
    }

    const existingScript = document.querySelector<HTMLScriptElement>(
      'script[src="https://accounts.google.com/gsi/client"]',
    );
    if (existingScript) {
      existingScript.addEventListener("load", mountGsi);
      return () => existingScript.removeEventListener("load", mountGsi);
    }

    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = mountGsi;
    script.onerror = () =>
      setConfigNotice("Could not load Google Identity Services SDK from accounts.google.com.");
    document.head.appendChild(script);
  }, [providers, destination, navigate, setAuthenticatedSession]);

  return (
    <div className="space-y-2.5">
      <div className="relative flex items-center py-1">
        <div className="flex-grow border-t border-[#174D36]/70" />
        <span className="mx-3 text-[11px] font-medium tracking-wider text-[#8FA89B] uppercase">
          or
        </span>
        <div className="flex-grow border-t border-[#174D36]/70" />
      </div>

      {providers?.google_enabled ? (
        <div className="space-y-2">
          <div ref={gsiContainerRef} className="flex min-h-[44px] w-full items-center justify-center" />
          {loading && (
            <p className="flex items-center justify-center gap-1.5 text-xs text-[#C1FF00]">
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> Verifying Google OIDC token...
            </p>
          )}
        </div>
      ) : (
        <button
          type="button"
          onClick={() =>
            setConfigNotice(
              "Google OAuth is not configured on the backend. Set GOOGLE_CLIENT_ID (and authorized JavaScript origin / redirect URI) in backend .env to enable Continue with Google.",
            )
          }
          className="inline-flex h-11 w-full items-center justify-center gap-2.5 rounded-lg border border-[#174D36] bg-[#0A110E] px-4 text-xs font-semibold text-[#F5EEDC] transition-colors hover:border-[#00E676] hover:text-[#C1FF00] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#00E676]"
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" aria-hidden="true">
            <path
              fill="#EA4335"
              d="M12 10.2v3.9h5.4c-.2 1.3-1.5 3.8-5.4 3.8-3.3 0-6-2.7-6-6s2.7-6 6-6c1.9 0 3.1.8 3.8 1.5l2.6-2.5C16.8 3.3 14.6 2.4 12 2.4A9.6 9.6 0 0 0 2.4 12 9.6 9.6 0 0 0 12 21.6c5.5 0 9.2-3.9 9.2-9.4 0-.6-.1-1.1-.2-1.6H12z"
            />
          </svg>
          <span>Continue with Google</span>
        </button>
      )}

      {configNotice && (
        <div
          role="status"
          className="flex items-start gap-2 rounded-lg border border-[#00CC44]/40 bg-[#0D2F20]/60 px-3 py-2 text-[11px] leading-relaxed text-[#F5EEDC]/90"
        >
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#C1FF00]" />
          <span>{configNotice}</span>
        </div>
      )}
    </div>
  );
};
