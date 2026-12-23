import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { CheckCircle2, Loader2 } from "lucide-react";
import { Logo } from "@/components/common/Logo";
import { FormField } from "@/components/forms/FormField";
import { Input } from "@/components/ui/Input";
import { authService } from "@/services/auth-service";
import { useAuthStore } from "@/stores/auth-store";
import { GoogleSignInButton } from "./components/GoogleSignInButton";
import { DARK_AUTH_INPUT_CLASS, PasswordField } from "./components/PasswordField";

const registerSchema = z
  .object({
    name: z.string().trim().min(2, "Full name is required."),
    organizationName: z.string().trim().min(2, "Organization name is required."),
    email: z.string().trim().email("Valid email required."),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters.")
      .regex(/[A-Za-z]/, "Password must include at least one letter.")
      .regex(/\d/, "Password must include at least one number."),
    confirmPassword: z.string(),
    acceptTerms: z.boolean().refine((val) => val === true, {
      message: "You must accept the Terms and Privacy Policy.",
    }),
  })
  .refine((data) => data.password === data.confirmPassword, {
    path: ["confirmPassword"],
    message: "Passwords do not match.",
  });

type RegisterValues = z.infer<typeof registerSchema>;

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const setAuthenticatedSession = useAuthStore((s) => s.setAuthenticatedSession);
  const [statusNotice, setStatusNotice] = useState<{ ok: boolean; text: string } | null>(null);
  const [pendingVerification, setPendingVerification] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { acceptTerms: false },
  });

  const onSubmit = async (values: RegisterValues) => {
    if (isSubmitting) return;
    setStatusNotice(null);
    const res = await authService.register({
      name: values.name,
      organizationName: values.organizationName,
      email: values.email,
      password: values.password,
      acceptTerms: values.acceptTerms,
      role: "analyst",
    });

    if (!res.accepted) {
      setStatusNotice({ ok: false, text: res.message });
      return;
    }

    if (res.requiresEmailVerification) {
      setPendingVerification(true);
      setStatusNotice({ ok: true, text: res.message });
      return;
    }

    if (res.tokenResponse) {
      setAuthenticatedSession(res.tokenResponse);
      navigate("/app/overview", { replace: true });
    } else {
      setStatusNotice({ ok: true, text: res.message });
    }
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

      <div className="voltops-auth-enter relative z-10 w-full max-w-[460px]">
        <div className="flex justify-center">
          <Logo variant="neon" height={44} />
        </div>
        <p className="mt-4 text-center text-xs font-medium tracking-wide text-[#F5EEDC]/80">
          Dispatch smarter. Charge strategically. Optimize every kilowatt.
        </p>

        <div className="mt-6 space-y-5 rounded-2xl border border-[#174D36]/80 bg-[#080F0C]/90 p-6 shadow-[0_24px_64px_rgba(0,0,0,0.65)] backdrop-blur-sm sm:p-8">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-[#F5EEDC]">
              Create Organization Account
            </h1>
            <p className="mt-1 text-xs text-[#A7B27B]">
              Provision an enterprise EV fleet &amp; depot workspace.
            </p>
          </div>

          {statusNotice && (
            <div
              role={statusNotice.ok ? "status" : "alert"}
              className={`flex items-start gap-2 rounded-lg border px-3.5 py-2.5 text-xs ${
                statusNotice.ok
                  ? "border-[#00E676]/45 bg-[#0D2F20]/80 text-[#F5EEDC]"
                  : "border-[#FF6B6B]/40 bg-[#260D0D]/80 text-[#FFB4B4]"
              }`}
            >
              {statusNotice.ok && <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#C1FF00]" />}
              <span>{statusNotice.text}</span>
            </div>
          )}

          {!pendingVerification && (
            <>
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5" noValidate>
                <FormField label="Full Name" htmlFor="reg-name" error={errors.name?.message} tone="dark" required>
                  <Input
                    id="reg-name"
                    placeholder="Alex Mercer"
                    className={DARK_AUTH_INPUT_CLASS}
                    {...register("name")}
                  />
                </FormField>
                <FormField
                  label="Organization Name"
                  htmlFor="reg-org"
                  error={errors.organizationName?.message}
                  tone="dark"
                  required
                >
                  <Input
                    id="reg-org"
                    placeholder="VoltFleet Operations"
                    className={DARK_AUTH_INPUT_CLASS}
                    {...register("organizationName")}
                  />
                </FormField>
                <FormField
                  label="Work Email / Gmail"
                  htmlFor="reg-email"
                  error={errors.email?.message}
                  tone="dark"
                  required
                >
                  <Input
                    id="reg-email"
                    type="email"
                    placeholder="operator@enterprise-ev.com"
                    className={DARK_AUTH_INPUT_CLASS}
                    {...register("email")}
                  />
                </FormField>

                <PasswordField
                  id="reg-password"
                  label="Password"
                  placeholder="Min 8 chars, letters + number"
                  error={errors.password?.message}
                  {...register("password")}
                />
                <PasswordField
                  id="reg-confirm-password"
                  label="Confirm Password"
                  placeholder="Re-enter password"
                  error={errors.confirmPassword?.message}
                  {...register("confirmPassword")}
                />

                <div className="space-y-1 pt-1">
                  <label className="flex cursor-pointer items-start gap-2.5 text-xs text-[#C4D6CC] select-none">
                    <input
                      type="checkbox"
                      aria-label="Accept Terms and Privacy Policy"
                      className="mt-0.5 h-4 w-4 rounded border-[#174D36] bg-[#0A110E] accent-[#C1FF00] focus:ring-2 focus:ring-[#00E676]"
                      {...register("acceptTerms")}
                    />
                    <span>
                      I accept the VoltOps{" "}
                      <span className="font-semibold text-[#C1FF00]">Terms of Service</span> and{" "}
                      <span className="font-semibold text-[#C1FF00]">Privacy Policy</span>.
                    </span>
                  </label>
                  {errors.acceptTerms?.message && (
                    <p role="alert" className="text-[11px] font-medium text-[#FF8A80]">
                      {errors.acceptTerms.message}
                    </p>
                  )}
                </div>

                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="voltops-neon-cta mt-2 inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#C1FF00] px-4 text-sm font-bold tracking-wide text-[#050807] hover:bg-[#A8FF00] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#00E676] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                      <span>Creating Workspace...</span>
                    </>
                  ) : (
                    <span>Create Account</span>
                  )}
                </button>
              </form>

              <GoogleSignInButton />
            </>
          )}

          <p className="border-t border-[#174D36]/50 pt-4 text-center text-xs text-[#9BB5A7]">
            Already have an account?{" "}
            <Link to="/login" className="font-semibold text-[#00E676] hover:text-[#C1FF00]">
              Back to Sign In
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
