import React from "react";
import type { LucideIcon } from "lucide-react";
import { Card, CardContent } from "@/components/ui/Card";
import { cn } from "@/utils/cn";

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  trend?: string;
  trendTone?: "positive" | "negative" | "neutral";
  className?: string;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  trendTone = "neutral",
  className,
}) => (
  <Card className={cn("bg-cream transition-shadow hover:shadow-sm", className)}>
    <CardContent className="pt-4 pb-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 space-y-1">
          <p className="text-xs font-semibold uppercase tracking-wider text-forest-400">{title}</p>
          <p className="text-2xl font-extrabold tracking-tight text-forest tabular-nums">{value}</p>
          {(subtitle || trend) && (
            <div className="flex flex-wrap items-center gap-2 pt-0.5 text-xs">
              {trend && (
                <span
                  className={cn(
                    "font-semibold",
                    trendTone === "positive" && "text-olive-600",
                    trendTone === "negative" && "text-[#A63A3A]",
                    trendTone === "neutral" && "text-forest-400",
                  )}
                >
                  {trend}
                </span>
              )}
              {subtitle && <span className="text-forest-400">{subtitle}</span>}
            </div>
          )}
        </div>
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-oat bg-oat-50 text-forest">
          <Icon className="h-5 w-5 text-olive-600" />
        </div>
      </div>
    </CardContent>
  </Card>
);
