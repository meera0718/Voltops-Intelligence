import React from "react";
import { Calendar } from "lucide-react";
import { Input, Select } from "@/components/ui/Input";
import type { DatePeriod } from "@/stores/filter-store";

interface DateRangePickerProps {
  date: string;
  onDateChange: (date: string) => void;
  period: DatePeriod;
  onPeriodChange: (period: DatePeriod) => void;
}

export const DateRangePicker: React.FC<DateRangePickerProps> = ({
  date,
  onDateChange,
  period,
  onPeriodChange,
}) => (
  <div className="flex flex-wrap items-center gap-2">
    <div className="relative flex items-center">
      <Calendar className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-forest-400" />
      <Input
        type="date"
        value={date}
        onChange={(e) => onDateChange(e.target.value)}
        className="h-8 w-[145px] pl-8 text-xs"
        aria-label="Operational date"
      />
    </div>
    <Select
      value={period}
      onChange={(e) => onPeriodChange(e.target.value as DatePeriod)}
      className="h-8 w-[125px] text-xs"
      aria-label="Operational period"
    >
      <option value="today">Today</option>
      <option value="7d">Last 7 Days</option>
      <option value="30d">Last 30 Days</option>
    </Select>
  </div>
);
