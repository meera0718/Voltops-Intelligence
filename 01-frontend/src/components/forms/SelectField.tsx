import React from "react";
import { Select } from "@/components/ui/Input";
import { FormField } from "./FormField";

interface SelectOption {
  value: string;
  label: string;
}

interface SelectFieldProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  options: SelectOption[];
  error?: string;
  hint?: string;
  required?: boolean;
}

export const SelectField = React.forwardRef<HTMLSelectElement, SelectFieldProps>(
  ({ label, id, options, error, hint, required, ...props }, ref) => (
    <FormField label={label} htmlFor={id} error={error} hint={hint} required={required}>
      <Select ref={ref} id={id} {...props}>
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </Select>
    </FormField>
  ),
);
SelectField.displayName = "SelectField";
