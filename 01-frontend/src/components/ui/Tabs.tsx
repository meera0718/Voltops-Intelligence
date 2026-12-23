import * as React from "react";
import { cn } from "@/utils/cn";

export interface TabsProps {
  value: string;
  onValueChange: (value: string) => void;
  tabs: { value: string; label: string; count?: number }[];
  className?: string;
}

export const TabsBar: React.FC<TabsProps> = ({ value, onValueChange, tabs, className }) => (
  <div
    role="tablist"
    className={cn(
      "inline-flex flex-wrap items-center gap-1 rounded-lg border border-oat bg-oat-50 p-1",
      className,
    )}
  >
    {tabs.map((tab) => {
      const active = tab.value === value;
      return (
        <button
          key={tab.value}
          role="tab"
          type="button"
          aria-selected={active}
          onClick={() => onValueChange(tab.value)}
          className={cn(
            "inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition-colors",
            active
              ? "bg-forest text-cream shadow-sm"
              : "text-forest-500 hover:bg-oat-100 hover:text-forest",
          )}
        >
          <span>{tab.label}</span>
          {tab.count !== undefined && (
            <span
              className={cn(
                "rounded-full px-1.5 py-0.5 text-[10px] font-bold tabular-nums",
                active ? "bg-olive text-cream-50" : "bg-oat-200 text-forest",
              )}
            >
              {tab.count}
            </span>
          )}
        </button>
      );
    })}
  </div>
);
