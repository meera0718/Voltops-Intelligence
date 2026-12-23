import React, { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { AlertCircle, Eye, EyeOff, Loader2 } from "lucide-react";
import { Logo } from "@/components/common/Logo";
import { FormField } from "@/components/forms/FormField";
import { Input } from "@/components/ui/Input";
import { BRAND } from "@/constants/brand";
import { authService } from "@/services/auth-service";
import { useAuthStore } from "@/stores/auth-store";

const loginSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(6, "Password must be at least 6 characters."),
  rememberMe: z.boolean().optional(),
});

type LoginFormValues = z.infer<typeof loginSchema>;

const DARK_INPUT_CLASS =
  "h-11 rounded-lg border-[#174D36] bg-[#0A110E] px-3.5 text-sm text-[#F5EEDC] placeholder:text-[#6B8578] transition-colors focus-visible:border-[#C1FF00] focus-visible:ring-2 focus-visible:ring-[#00E676]/40";

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const session = useAuthStore((s) => s.session);
  const accessToken = useAuthStore((s) => s.accessToken);
  const setAuthenticatedSession = useAuthStore((s) => s.setAuthenticatedSession);
  const [serverNotice, setServerNotice] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);

  const destination =
    (location.state as { from?: { pathname?: string } } | null)?.from?.pathname || "/app/overview";

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: "",
      password: "",
      rememberMe: true,
    },
  });

  if (accessToken && session && !session.isDemoSession) {
    return <Navigate to={destination} replace />;
  }

  const onSubmit = async (values: LoginFormValues) => {
    if (isSubmitting) return;
    setServerNotice(null);
    const result = await authService.login({
      email: values.email,
      password: values.password,
      rememberMe: Boolean(values.rememberMe),
    });

    if (result.authenticated && result.tokenResponse) {
      setAuthenticatedSession(result.tokenResponse);
      navigate(destination, { replace: true });
    } else {
      setServerNotice(result.message);
    }
  };

  return (
    <div className="relative flex min-h-screen w-full overflow-x-hidden bg-[#050807] text-[#F5EEDC]">
      {/* Subtle architectural dark grid + controlled forest/neon ambient lighting */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0"
        style={{
          backgroundImage:
            "radial-gradient(circle at 22% 28%, rgba(23, 77, 54, 0.26) 0%, transparent 48%), radial-gradient(circle at 82% 52%, rgba(0, 230, 118, 0.12) 0%, transparent 52%), linear-gradient(to right, rgba(23, 77, 54, 0.1) 1px, transparent 1px), linear-gradient(to bottom, rgba(23, 77, 54, 0.1) 1px, transparent 1px)",
          backgroundSize: "100% 100%, 100% 100%, 56px 56px, 56px 56px",
        }}
      />

      {/* Left / Central Content Area: Logo -> Quote -> Login Form */}
      <main className="relative z-10 flex w-full flex-col items-center justify-center px-5 py-10 sm:px-10 md:w-[56%] lg:w-[48%] lg:px-14">
        <div className="voltops-auth-enter w-full max-w-[420px]">
          {/* 1. Centered VoltOps Logo */}
          <div className="flex justify-center">
            <Logo variant="neon" height={48} className="select-none" />
          </div>

          {/* 2. Centered Brand Quote immediately below the logo */}
          <p className="mt-5 text-center text-sm font-medium tracking-wide text-[#F5EEDC]/90 sm:text-[15px]">
            <span className="text-[#C1FF00]">&ldquo;</span>
            Dispatch smarter. Charge strategically. Optimize every kilowatt.
            <span className="text-[#C1FF00]">&rdquo;</span>
          </p>

          {/* 3. Login Form directly below the quote */}
          <section
            aria-labelledby="login-heading"
            className="mt-7 rounded-2xl border border-[#174D36]/80 bg-[#080F0C]/90 p-6 shadow-[0_24px_64px_rgba(0,0,0,0.65)] backdrop-blur-sm sm:p-8"
          >
            <div className="space-y-1.5">
              <h1 id="login-heading" className="text-2xl font-bold tracking-tight text-[#F5EEDC]">
                Welcome Back
              </h1>
              <p className="text-xs leading-relaxed text-[#A7B27B]">
                Sign in to your VoltOps Intelligence workspace.
              </p>
            </div>

            {serverNotice && (
              <div
                role="alert"
                className="mt-4 flex items-start gap-2.5 rounded-lg border border-[#FF6B6B]/40 bg-[#260D0D]/80 px-3.5 py-2.5 text-xs text-[#FFB4B4]"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#FF6B6B]" />
                <span>{serverNotice}</span>
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4" noValidate>
              <FormField
                label="Email Address"
                htmlFor="login-email"
                error={errors.email?.message}
                tone="dark"
                required
              >
                <Input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  placeholder="operator@enterprise-ev.com"
                  className={DARK_INPUT_CLASS}
                  aria-invalid={Boolean(errors.email)}
                  {...register("email")}
                />
              </FormField>

              <FormField
                label="Password"
                htmlFor="login-password"
                error={errors.password?.message}
                tone="dark"
                required
              >
                <div className="relative">
                  <Input
                    id="login-password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    placeholder="Enter your password"
                    className={`${DARK_INPUT_CLASS} pr-11`}
                    aria-invalid={Boolean(errors.password)}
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

              <div className="flex items-center justify-between pt-0.5 text-xs">
                <label className="inline-flex cursor-pointer items-center gap-2 text-[#C4D6CC] select-none">
                  <input
                    type="checkbox"
                    className="h-4 w-4 rounded border-[#174D36] bg-[#0A110E] accent-[#C1FF00] focus:ring-2 focus:ring-[#00E676]"
                    {...register("rememberMe")}
                  />
                  <span>Remember me</span>
                </label>

                <Link
                  to="/forgot-password"
                  className="font-medium text-[#00CC44] transition-colors hover:text-[#C1FF00] focus-visible:outline-none focus-visible:underline"
                >
                  Forgot password?
                </Link>
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="voltops-neon-cta mt-2 inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#C1FF00] px-4 text-sm font-bold tracking-wide text-[#050807] hover:bg-[#A8FF00] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#00E676] focus-visible:ring-offset-2 focus-visible:ring-offset-[#050807] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    <span>Signing In...</span>
                  </>
                ) : (
                  <span>Sign In</span>
                )}
              </button>
            </form>

            <p className="mt-6 border-t border-[#174D36]/50 pt-4 text-center text-xs text-[#9BB5A7]">
              New organization?{" "}
              <Link
                to="/register"
                className="font-semibold text-[#00E676] transition-colors hover:text-[#C1FF00] focus-visible:outline-none focus-visible:underline"
              >
                Request workspace registration
              </Link>
            </p>
          </section>
        </div>
      </main>

      {/* Right-Side EV Vehicle Visual (hidden on mobile, compact on tablet, expansive on desktop) */}
      <aside
        aria-label="VoltOps Electric Fleet Showcase"
        className="relative hidden items-center justify-center overflow-hidden border-l border-[#174D36]/40 bg-[#050807] md:flex md:w-[44%] lg:w-[52%]"
      >
        {/* Subtle geometric energy rings & forest-emerald ambient backdrop */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0"
          style={{
            background:
              "radial-gradient(ellipse 75% 60% at 55% 52%, rgba(23, 77, 54, 0.34) 0%, rgba(0, 230, 118, 0.08) 45%, rgba(5, 8, 7, 0.96) 80%)",
          }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute right-10 top-10 h-2 w-2 rounded-full bg-[#A8FF00] shadow-[0_0_16px_#A8FF00]"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute bottom-14 left-12 h-1.5 w-1.5 rounded-full bg-[#00E676] shadow-[0_0_14px_#00E676]"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 top-1/4 h-px bg-gradient-to-r from-transparent via-[#00CC44]/25 to-transparent"
        />

        <div className="relative z-10 flex w-full max-w-[780px] items-center justify-center px-4 lg:px-8">
          <img
            src={BRAND.assets.evHero}
            alt="Black electric commercial fleet SUV illuminated with neon green energy accents"
            className="h-auto w-full select-none object-contain drop-shadow-[0_20px_50px_rgba(0,230,118,0.12)]"
          />
        </div>
      </aside>
    </div>
  );
};
