import React from "react";
import { Card, CardContent } from "@/components/ui/Card";
import { cn } from "@/utils/cn";

interface FilterPanelProps {
  children: React.ReactNode;
  className?: string;
}

export const FilterPanel: React.FC<FilterPanelProps> = ({ children, className }) => (
  <Card className={cn("bg-cream-50", className)}>
    <CardContent className="flex flex-wrap items-center gap-3 py-3">{children}</CardContent>
  </Card>
);
