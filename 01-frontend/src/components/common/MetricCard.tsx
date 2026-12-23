import React from "react";
import { Card, CardContent } from "@/components/ui/Card";
import { cn } from "@/utils/cn";

interface MetricCardProps {
  label: string;
  value: string;
  secondaryValue?: string;
  highlight?: boolean;
  className?: string;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  secondaryValue,
  highlight = false,
  className,
}) => (
  <Card className={cn(highlight ? "border-olive bg-olive-50/60" : "bg-cream-50", className)}>
    <CardContent className="py-3.5">
      <p className="text-[11px] font-semibold uppercase tracking-wider text-forest-400">{label}</p>
      <p className="mt-1 text-lg font-bold text-forest tabular-nums">{value}</p>
      {secondaryValue && <p className="mt-0.5 text-xs text-forest-400">{secondaryValue}</p>}
    </CardContent>
  </Card>
);
