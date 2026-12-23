import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2 } from "lucide-react";
import { Logo } from "@/components/common/Logo";
import { FormField } from "@/components/forms/FormField";
import { Input } from "@/components/ui/Input";
import { authService } from "@/services/auth-service";

const schema = z.object({
  email: z.string().email("Enter a valid email address."),
});

const DARK_INPUT_CLASS =
  "h-11 rounded-lg border-[#174D36] bg-[#0A110E] px-3.5 text-sm text-[#F5EEDC] placeholder:text-[#6B8578] transition-colors focus-visible:border-[#C1FF00] focus-visible:ring-2 focus-visible:ring-[#00E676]/40";

export const ForgotPasswordPage: React.FC = () => {
  const [notice, setNotice] = useState<{ sent: boolean; message: string } | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<{ email: string }>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: { email: string }) => {
    if (isSubmitting) return;
    const res = await authService.requestPasswordReset(values.email);
    setNotice(res);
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
            <h1 className="text-xl font-bold tracking-tight text-[#F5EEDC]">Reset Password</h1>
            <p className="mt-1 text-xs text-[#A7B27B]">
              Enter your email address to request a reset link.
            </p>
          </div>

          {notice && (
            <div
              role={notice.sent ? "status" : "alert"}
              className={`rounded-lg border px-3.5 py-2.5 text-xs ${
                notice.sent
                  ? "border-[#00CC44]/40 bg-[#0D2F20]/70 text-[#F5EEDC]"
                  : "border-[#FF6B6B]/40 bg-[#260D0D]/80 text-[#FFB4B4]"
              }`}
            >
              {notice.message}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <FormField
              label="Email Address"
              htmlFor="forgot-email"
              error={errors.email?.message}
              tone="dark"
              required
            >
              <Input
                id="forgot-email"
                type="email"
                placeholder="operator@enterprise-ev.com"
                className={DARK_INPUT_CLASS}
                {...register("email")}
              />
            </FormField>

            <button
              type="submit"
              disabled={isSubmitting}
              className="voltops-neon-cta inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#C1FF00] px-4 text-sm font-bold tracking-wide text-[#050807] hover:bg-[#A8FF00] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#00E676] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  <span>Sending Request...</span>
                </>
              ) : (
                <span>Request Password Reset</span>
              )}
            </button>
          </form>

          <p className="border-t border-[#174D36]/50 pt-4 text-center text-xs text-[#9BB5A7]">
            <Link to="/login" className="font-semibold text-[#00E676] hover:text-[#C1FF00]">
              Return to Sign In
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
