import React, { useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { FormField } from "@/components/forms/FormField";
import { Input } from "@/components/ui/Input";

export const DARK_AUTH_INPUT_CLASS =
  "h-11 rounded-lg border-[#174D36] bg-[#0A110E] px-3.5 text-sm text-[#F5EEDC] placeholder:text-[#6B8578] transition-colors focus-visible:border-[#C1FF00] focus-visible:ring-2 focus-visible:ring-[#00E676]/40";

interface PasswordFieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  id: string;
  label: string;
  error?: string;
  hint?: string;
  required?: boolean;
}

export const PasswordField = React.forwardRef<HTMLInputElement, PasswordFieldProps>(
  ({ id, label, error, hint, required = true, placeholder = "Enter password", ...rest }, ref) => {
    const [visible, setVisible] = useState(false);

    return (
      <FormField label={label} htmlFor={id} error={error} hint={hint} tone="dark" required={required}>
        <div className="relative">
          <Input
            ref={ref}
            id={id}
            type={visible ? "text" : "password"}
            placeholder={placeholder}
            className={`${DARK_AUTH_INPUT_CLASS} pr-11`}
            aria-invalid={Boolean(error)}
            {...rest}
          />
          <button
            type="button"
            onClick={() => setVisible((prev) => !prev)}
            aria-label={visible ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`}
            aria-pressed={visible}
            className="absolute inset-y-0 right-0 flex w-10 items-center justify-center rounded-r-lg text-[#8FA89B] transition-colors hover:text-[#00E676] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C1FF00]"
          >
            {visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
      </FormField>
    );
  },
);
PasswordField.displayName = "PasswordField";
