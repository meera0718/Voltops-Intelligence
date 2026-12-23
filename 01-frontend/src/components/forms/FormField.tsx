import React from "react";
import { cn } from "@/utils/cn";

interface FormFieldProps {
  label: string;
  htmlFor?: string;
  error?: string;
  hint?: string;
  required?: boolean;
  tone?: "light" | "dark";
  children: React.ReactNode;
  className?: string;
}

export const FormField: React.FC<FormFieldProps> = ({
  label,
  htmlFor,
  error,
  hint,
  required,
  tone = "light",
  children,
  className,
}) => (
  <div className={cn("space-y-1.5", className)}>
    <label
      htmlFor={htmlFor}
      className={cn(
        "block text-xs font-semibold",
        tone === "dark" ? "text-[#F5EEDC]" : "text-forest",
      )}
    >
      {label}
      {required && (
        <span className={cn("ml-0.5", tone === "dark" ? "text-[#C1FF00]" : "text-[#A63A3A]")}>*</span>
      )}
    </label>
    {children}
    {hint && !error && (
      <p className={cn("text-[11px]", tone === "dark" ? "text-[#A7B27B]" : "text-forest-400")}>{hint}</p>
    )}
    {error && (
      <p
        role="alert"
        className={cn(
          "text-[11px] font-medium",
          tone === "dark" ? "text-[#FF8A80]" : "text-[#A63A3A]",
        )}
      >
        {error}
      </p>
    )}
  </div>
);
