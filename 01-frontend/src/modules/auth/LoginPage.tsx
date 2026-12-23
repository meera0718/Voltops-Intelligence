import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { BatteryCharging, Cpu, ShieldCheck, Zap } from "lucide-react";
import { Logo } from "@/components/common/Logo";
import { FormField } from "@/components/forms/FormField";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { BRAND } from "@/constants/brand";
import { authService } from "@/services/auth-service";
import { useAuthStore } from "@/stores/auth-store";

const loginSchema = z.object({
  email: z.string().email("Enter a valid corporate email address."),
  password: z.string().min(6, "Password must be at least 6 characters."),
  rememberMe: z.boolean().optional(),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const signInDemo = useAuthStore((s) => s.signInDemo);
  const setAuthenticatedSession = useAuthStore((s) => s.setAuthenticatedSession);
  const [serverNotice, setServerNotice] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "elena.vance@greengrid.io",
      password: "demo-password",
      rememberMe: true,
    },
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerNotice(null);
    const result = await authService.login({
      email: values.email,
      password: values.password,
      rememberMe: Boolean(values.rememberMe),
    });
    if (result.authenticated) {
      if (result.tokenResponse) {
        setAuthenticatedSession(result.tokenResponse);
      } else {
        signInDemo(values.email);
      }
      navigate("/app/overview");
    } else {
      setServerNotice(result.message);
    }
  };

  return (
    <div className="grid min-h-screen bg-[#F5EEDC] lg:grid-cols-2">
      {/* Left: Forest Luxury Branding & EV Operations Visual */}
      <div className="relative flex flex-col justify-between bg-[#174D36] p-8 text-[#F5EEDC] sm:p-12">
        <div className="space-y-6">
          <Logo variant="light" height={48} />
          <div className="max-w-md space-y-3 pt-4">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#78864A] bg-[#123E2B] px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-[#A7B27B]">
              Enterprise EV Operations
            </span>
            <h1 className="text-3xl font-extrabold leading-tight tracking-tight sm:text-4xl">
              {BRAND.tagline}
            </h1>
            <p className="text-sm leading-relaxed text-[#C4D6CC]">
              Jointly orchestrate electric fleet dispatch, charger power allocation, transformer
              capacity limits, and time-of-day electricity tariffs from one unified control plane.
            </p>
          </div>
        </div>

        {/* Clean EV Operations Architecture Summary Panel */}
        <div className="my-8 grid gap-3 sm:grid-cols-2">
          <div className="rounded-lg border border-[#245F46] bg-[#123E2B]/80 p-4">
            <Zap className="h-5 w-5 text-[#A7B27B]" />
            <p className="mt-2 text-xs font-bold">Joint Dispatch + Charging</p>
            <p className="mt-1 text-[11px] text-[#C4D6CC]">
              SoC-aware routing paired with depot kW/kVA load caps.
            </p>
          </div>
          <div className="rounded-lg border border-[#245F46] bg-[#123E2B]/80 p-4">
            <Cpu className="h-5 w-5 text-[#A7B27B]" />
            <p className="mt-2 text-xs font-bold">Explainable Optimization</p>
            <p className="mt-1 text-[11px] text-[#C4D6CC]">
              Audit-ready constraint checks &amp; baseline workload comparisons.
            </p>
          </div>
          <div className="rounded-lg border border-[#245F46] bg-[#123E2B]/80 p-4">
            <BatteryCharging className="h-5 w-5 text-[#A7B27B]" />
            <p className="mt-2 text-xs font-bold">Digital Twin &amp; Chaos Mode</p>
            <p className="mt-1 text-[11px] text-[#C4D6CC]">
              Stress-test charger faults, rush orders, and power reductions.
            </p>
          </div>
          <div className="rounded-lg border border-[#245F46] bg-[#123E2B]/80 p-4">
            <ShieldCheck className="h-5 w-5 text-[#A7B27B]" />
            <p className="mt-2 text-xs font-bold">Multi-Depot Tenancy</p>
            <p className="mt-1 text-[11px] text-[#C4D6CC]">
              Organization-scoped fleets, tariffs, and financial ROI reporting.
            </p>
          </div>
        </div>

        <p className="text-[11px] text-[#9BB5A7]">
          VoltOps Intelligence · Industrial Operations UI · Frontend Demo Mode
        </p>
      </div>

      {/* Right: Sign In Form */}
      <div className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md space-y-6 rounded-xl border border-oat-300 bg-cream-50 p-7 shadow-sm">
          <div className="space-y-1.5">
            <div className="lg:hidden pb-2">
              <Logo variant="dark" height={38} />
            </div>
            <h2 className="text-2xl font-extrabold tracking-tight text-forest">
              Operator Sign In
            </h2>
            <p className="text-xs text-forest-400">
              Sign in to access your fleet &amp; depot optimization workspace.
            </p>
          </div>

          <div className="rounded-md border border-olive-200 bg-olive-50 px-3 py-2 text-[11px] text-forest">
            <strong>Demo Authentication Notice:</strong> The FastAPI backend is not yet connected.
            Submitting opens a local frontend demonstration session.
          </div>

          {serverNotice && (
            <div className="rounded-md border border-[#E3B7B7] bg-[#F5E1E1] px-3 py-2 text-xs text-[#7E2424]">
              {serverNotice}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <FormField label="Work Email" htmlFor="login-email" error={errors.email?.message} required>
              <Input
                id="login-email"
                type="email"
                autoComplete="email"
                placeholder="operator@company.com"
                {...register("email")}
              />
            </FormField>

            <FormField
              label="Password"
              htmlFor="login-password"
              error={errors.password?.message}
              required
            >
              <Input
                id="login-password"
                type="password"
                autoComplete="current-password"
                placeholder="Enter password"
                {...register("password")}
              />
            </FormField>

            <div className="flex items-center justify-between text-xs">
              <label className="inline-flex items-center gap-2 text-forest-500">
                <input
                  type="checkbox"
                  className="h-4 w-4 rounded border-oat-300 text-forest focus:ring-olive"
                  {...register("rememberMe")}
                />
                Remember me
              </label>
              <Link to="/forgot-password" className="font-semibold text-olive-700 hover:underline">
                Forgot password?
              </Link>
            </div>

            <Button type="submit" className="w-full" size="lg" disabled={isSubmitting}>
              {isSubmitting ? "Signing in..." : "Sign In to Control Plane"}
            </Button>
          </form>

          <p className="text-center text-xs text-forest-400">
            New organization?{" "}
            <Link to="/register" className="font-semibold text-forest hover:underline">
              Request workspace registration
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
