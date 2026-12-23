import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { CheckCircle2, Loader2 } from "lucide-react";
import { Logo } from "@/components/common/Logo";
import { authService } from "@/services/auth-service";
import { PasswordField } from "./components/PasswordField";

const resetSchema = z
  .object({
    password: z
      .string()
      .min(8, "Password must be at least 8 characters.")
      .regex(/[A-Za-z]/, "Password must contain at least one letter.")
      .regex(/\d/, "Password must contain at least one number."),
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    path: ["confirmPassword"],
    message: "Passwords do not match.",
  });

type ResetValues = z.infer<typeof resetSchema>;

export const ResetPasswordPage: React.FC = () => {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const [status, setStatus] = useState<{ ok: boolean; message: string } | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ResetValues>({ resolver: zodResolver(resetSchema) });

  const onSubmit = async (values: ResetValues) => {
    if (isSubmitting || !token) return;
    const res = await authService.resetPassword({ token, newPassword: values.password });
    setStatus({ ok: res.reset, message: res.message });
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-x-hidden bg-[#050807] p-5 text-[#F5EEDC] sm:p-8">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0"
        style={{
          backgroundImage:
            "radial-gradient(circle at 50% 25%, rgba(23, 77, 54, 0.25) 0%, transparent 55%), linear-gradient(to right, rgba(23, 77, 54, 0.08) 1px, transparent 1px), linear-gradient(to bottom, rgba(23, 77, 54, 0.08) 1px, transparent 1px)",
          backgroundSize: "100% 100%, 56px 56px, 56px 56px",
        }}
      />

      <div className="voltops-auth-enter relative z-10 w-full max-w-[420px]">
        <div className="flex justify-center">
          <Logo variant="neon" height={44} />
        </div>
        <p className="mt-4 text-center text-xs font-medium tracking-wide text-[#F5EEDC]/80">
          Dispatch smarter. Charge strategically. Optimize every kilowatt.
        </p>

        <div className="mt-6 space-y-5 rounded-2xl border border-[#174D36]/80 bg-[#080F0C]/90 p-6 shadow-[0_24px_64px_rgba(0,0,0,0.65)] backdrop-blur-sm sm:p-8">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-[#F5EEDC]">Choose New Password</h1>
            <p className="mt-1 text-xs text-[#A7B27B]">
              Single-use reset tokens revoke all active refresh sessions upon completion.
            </p>
          </div>

          {!token && (
            <div role="alert" className="rounded-lg border border-[#FF6B6B]/40 bg-[#260D0D]/80 px-3.5 py-2.5 text-xs text-[#FFB4B4]">
              Missing password reset token. Request a fresh link from Forgot Password.
            </div>
          )}

          {status && (
            <div
              role="status"
              className={`flex items-start gap-2 rounded-lg border px-3.5 py-2.5 text-xs ${
                status.ok
                  ? "border-[#00E676]/50 bg-[#0D2F20]/80 text-[#F5EEDC]"
                  : "border-[#FF6B6B]/40 bg-[#260D0D]/80 text-[#FFB4B4]"
              }`}
            >
              {status.ok && <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#C1FF00]" />}
              <span>{status.message}</span>
            </div>
          )}

          {!status?.ok && (
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              <PasswordField
                id="reset-password"
                label="New Password"
                placeholder="Min 8 chars, letters + number"
                error={errors.password?.message}
                {...register("password")}
              />
              <PasswordField
                id="reset-confirm-password"
                label="Confirm New Password"
                placeholder="Re-enter new password"
                error={errors.confirmPassword?.message}
                {...register("confirmPassword")}
              />

              <button
                type="submit"
                disabled={isSubmitting || !token}
                className="voltops-neon-cta inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#C1FF00] px-4 text-sm font-bold tracking-wide text-[#050807] hover:bg-[#A8FF00] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#00E676] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    <span>Updating Password...</span>
                  </>
                ) : (
                  <span>Update Password</span>
                )}
              </button>
            </form>
          )}

          <p className="border-t border-[#174D36]/50 pt-4 text-center text-xs text-[#9BB5A7]">
            <Link to="/login" className="font-semibold text-[#00E676] hover:text-[#C1FF00]">
              Back to Sign In
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
