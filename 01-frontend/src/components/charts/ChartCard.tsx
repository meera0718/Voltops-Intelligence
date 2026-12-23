import React from "react";
import type { EChartsOption } from "echarts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { EmptyState } from "@/components/common/StateViews";
import { EChartWrapper } from "./EChartWrapper";

interface ChartCardProps {
  title: string;
  subtitle?: string;
  unitLabel?: string;
  option: EChartsOption;
  height?: number;
  isEmpty?: boolean;
  emptyMessage?: string;
  headerRight?: React.ReactNode;
}

export const ChartCard: React.FC<ChartCardProps> = ({
  title,
  subtitle,
  unitLabel,
  option,
  height = 280,
  isEmpty = false,
  emptyMessage = "No chart series available for the current filter selection.",
  headerRight,
}) => (
  <Card className="bg-cream-50">
    <CardHeader className="flex flex-row items-start justify-between gap-2">
      <div>
        <div className="flex items-center gap-2">
          <CardTitle>{title}</CardTitle>
          {unitLabel && (
            <span className="rounded bg-oat-100 px-1.5 py-0.5 text-[10px] font-bold uppercase text-forest-500">
              {unitLabel}
            </span>
          )}
        </div>
        {subtitle && <CardDescription className="mt-0.5">{subtitle}</CardDescription>}
      </div>
      {headerRight}
    </CardHeader>
    <CardContent>
      {isEmpty ? (
        <EmptyState title="No Chart Data" description={emptyMessage} />
      ) : (
        <EChartWrapper option={option} height={height} />
      )}
    </CardContent>
  </Card>
);
