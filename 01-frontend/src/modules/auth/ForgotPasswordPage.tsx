import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Logo } from "@/components/common/Logo";
import { FormField } from "@/components/forms/FormField";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { authService } from "@/services/auth-service";

const schema = z.object({
  email: z.string().email("Enter a valid email address."),
});

export const ForgotPasswordPage: React.FC = () => {
  const [notice, setNotice] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<{ email: string }>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: { email: string }) => {
    const res = await authService.requestPasswordReset(values.email);
    setNotice(res.message);
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F5EEDC] p-6">
      <div className="w-full max-w-md space-y-5 rounded-xl border border-oat-300 bg-cream-50 p-7 shadow-sm">
        <Logo variant="dark" height={40} />
        <div>
          <h1 className="text-xl font-extrabold text-forest">Reset Password</h1>
          <p className="text-xs text-forest-400">
            Enter your work email to request a reset link.
          </p>
        </div>

        {notice && (
          <div className="rounded-md border border-olive-200 bg-olive-50 px-3 py-2 text-xs text-forest">
            {notice}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <FormField label="Work Email" error={errors.email?.message} required>
            <Input type="email" placeholder="operator@company.com" {...register("email")} />
          </FormField>
          <Button type="submit" className="w-full" disabled={isSubmitting}>
            Request Password Reset
          </Button>
        </form>

        <p className="text-center text-xs text-forest-400">
          <Link to="/login" className="font-semibold text-forest hover:underline">
            Return to Sign In
          </Link>
        </p>
      </div>
    </div>
  );
};
