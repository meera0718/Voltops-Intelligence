import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Eye, EyeOff, Loader2 } from "lucide-react";
import { Logo } from "@/components/common/Logo";
import { FormField } from "@/components/forms/FormField";
import { Input } from "@/components/ui/Input";
import { authService } from "@/services/auth-service";
import { useAuthStore } from "@/stores/auth-store";

const registerSchema = z.object({
  name: z.string().min(2, "Full name is required."),
  organizationName: z.string().min(2, "Organization name is required."),
  email: z.string().email("Valid email required."),
  password: z.string().min(8, "Password must be at least 8 characters."),
});

type RegisterValues = z.infer<typeof registerSchema>;

const DARK_INPUT_CLASS =
  "h-10 rounded-lg border-[#174D36] bg-[#0A110E] px-3.5 text-sm text-[#F5EEDC] placeholder:text-[#6B8578] transition-colors focus-visible:border-[#C1FF00] focus-visible:ring-2 focus-visible:ring-[#00E676]/40";

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const setAuthenticatedSession = useAuthStore((s) => s.setAuthenticatedSession);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: RegisterValues) => {
    if (isSubmitting) return;
    setStatusMessage(null);
    const res = await authService.register(values);
    setStatusMessage(res.message);
    if (res.accepted && res.tokenResponse) {
      setAuthenticatedSession(res.tokenResponse);
      navigate("/app/overview");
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

      <div className="voltops-auth-enter relative z-10 w-full max-w-[440px]">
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

          {statusMessage && (
            <div
              role="status"
              className="rounded-lg border border-[#00CC44]/40 bg-[#0D2F20]/70 px-3.5 py-2.5 text-xs text-[#F5EEDC]"
            >
              {statusMessage}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5" noValidate>
            <FormField label="Full Name" htmlFor="reg-name" error={errors.name?.message} tone="dark" required>
              <Input
                id="reg-name"
                placeholder="Elena Vance"
                className={DARK_INPUT_CLASS}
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
                placeholder="GreenGrid Logistics"
                className={DARK_INPUT_CLASS}
                {...register("organizationName")}
              />
            </FormField>
            <FormField
              label="Email Address"
              htmlFor="reg-email"
              error={errors.email?.message}
              tone="dark"
              required
            >
              <Input
                id="reg-email"
                type="email"
                placeholder="operator@enterprise-ev.com"
                className={DARK_INPUT_CLASS}
                {...register("email")}
              />
            </FormField>
            <FormField
              label="Password"
              htmlFor="reg-password"
              error={errors.password?.message}
              tone="dark"
              required
            >
              <div className="relative">
                <Input
                  id="reg-password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Minimum 8 characters"
                  className={`${DARK_INPUT_CLASS} pr-11`}
                  {...register("password")}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  aria-pressed={showPassword}
                  className="absolute inset-y-0 right-0 flex w-10 items-center justify-center rounded-r-lg text-[#8FA89B] transition-colors hover:text-[#00E676] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C1FF00]"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </FormField>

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
                <span>Register Workspace</span>
              )}
            </button>
          </form>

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
