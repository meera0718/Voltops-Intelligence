import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { CheckCircle2, Loader2, MailCheck } from "lucide-react";
import { Logo } from "@/components/common/Logo";
import { authService } from "@/services/auth-service";

export const VerifyEmailPage: React.FC = () => {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const [state, setState] = useState<{ loading: boolean; verified: boolean; message: string }>({
    loading: Boolean(token),
    verified: false,
    message: token ? "Verifying email token..." : "No verification token supplied in link.",
  });

  useEffect(() => {
    if (!token) return;
    let active = true;
    void authService.verifyEmail(token).then((res) => {
      if (active) {
        setState({ loading: false, verified: res.verified, message: res.message });
      }
    });
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-x-hidden bg-[#050807] p-5 text-[#F5EEDC] sm:p-8">
      <div className="voltops-auth-enter relative z-10 w-full max-w-[420px]">
        <div className="flex justify-center">
          <Logo variant="neon" height={44} />
        </div>
        <div className="mt-6 space-y-4 rounded-2xl border border-[#174D36]/80 bg-[#080F0C]/90 p-6 text-center shadow-[0_24px_64px_rgba(0,0,0,0.65)] sm:p-8">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-[#00E676]/40 bg-[#0D2F20]/80">
            {state.loading ? (
              <Loader2 className="h-6 w-6 animate-spin text-[#C1FF00]" />
            ) : state.verified ? (
              <CheckCircle2 className="h-6 w-6 text-[#C1FF00]" />
            ) : (
              <MailCheck className="h-6 w-6 text-[#A7B27B]" />
            )}
          </div>
          <h1 className="text-xl font-bold text-[#F5EEDC]">Email Verification</h1>
          <p className="text-xs leading-relaxed text-[#C4D6CC]">{state.message}</p>
          <div className="pt-2">
            <Link
              to="/login"
              className="voltops-neon-cta inline-flex h-10 items-center justify-center rounded-lg bg-[#C1FF00] px-5 text-xs font-bold text-[#050807] hover:bg-[#A8FF00]"
            >
              Proceed to Sign In
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
