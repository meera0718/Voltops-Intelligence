import React from "react";
import { cn } from "@/utils/cn";

interface FormFieldProps {
  label: string;
  htmlFor?: string;
  error?: string;
  hint?: string;
  required?: boolean;
  children: React.ReactNode;
  className?: string;
}

export const FormField: React.FC<FormFieldProps> = ({
  label,
  htmlFor,
  error,
  hint,
  required,
  children,
  className,
}) => (
  <div className={cn("space-y-1.5", className)}>
    <label htmlFor={htmlFor} className="block text-xs font-semibold text-forest">
      {label}
      {required && <span className="ml-0.5 text-[#A63A3A]">*</span>}
    </label>
    {children}
    {hint && !error && <p className="text-[11px] text-forest-400">{hint}</p>}
    {error && <p className="text-[11px] font-medium text-[#A63A3A]">{error}</p>}
  </div>
);
