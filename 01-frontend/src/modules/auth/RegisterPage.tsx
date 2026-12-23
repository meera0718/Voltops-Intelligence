import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Logo } from "@/components/common/Logo";
import { FormField } from "@/components/forms/FormField";
import { Button } from "@/components/ui/Button";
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

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const setAuthenticatedSession = useAuthStore((s) => s.setAuthenticatedSession);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: RegisterValues) => {
    const res = await authService.register(values);
    setStatusMessage(res.message);
    if (res.accepted && res.tokenResponse) {
      setAuthenticatedSession(res.tokenResponse);
      navigate("/app/overview");
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F5EEDC] p-6">
      <div className="w-full max-w-md space-y-5 rounded-xl border border-oat-300 bg-cream-50 p-7 shadow-sm">
        <Logo variant="dark" height={40} />
        <div>
          <h1 className="text-xl font-extrabold text-forest">Create Organization Account</h1>
          <p className="text-xs text-forest-400">
            Provision an enterprise EV fleet &amp; depot workspace.
          </p>
        </div>

        {statusMessage && (
          <div className="rounded-md border border-olive-200 bg-olive-50 px-3 py-2 text-xs text-forest">
            {statusMessage}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5" noValidate>
          <FormField label="Full Name" error={errors.name?.message} required>
            <Input placeholder="Elena Vance" {...register("name")} />
          </FormField>
          <FormField label="Organization Name" error={errors.organizationName?.message} required>
            <Input placeholder="GreenGrid Logistics" {...register("organizationName")} />
          </FormField>
          <FormField label="Work Email" error={errors.email?.message} required>
            <Input type="email" placeholder="elena@greengrid.io" {...register("email")} />
          </FormField>
          <FormField label="Password" error={errors.password?.message} required>
            <Input type="password" placeholder="Minimum 8 characters" {...register("password")} />
          </FormField>
          <Button type="submit" className="w-full" disabled={isSubmitting}>
            Register Workspace
          </Button>
        </form>

        <p className="text-center text-xs text-forest-400">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-forest hover:underline">
            Back to Sign In
          </Link>
        </p>
      </div>
    </div>
  );
};
