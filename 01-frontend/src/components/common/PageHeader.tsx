import React from "react";
import { Breadcrumbs, type BreadcrumbItem } from "./Breadcrumbs";
import { StatusBadge } from "./StatusBadge";

interface PageHeaderProps {
  title: string;
  description?: string;
  breadcrumbs?: BreadcrumbItem[];
  badge?: string;
  actions?: React.ReactNode;
}

export const PageHeader: React.FC<PageHeaderProps> = ({
  title,
  description,
  breadcrumbs,
  badge,
  actions,
}) => (
  <div className="flex flex-col gap-3 border-b border-oat pb-4 sm:flex-row sm:items-end sm:justify-between">
    <div className="space-y-1">
      {breadcrumbs && breadcrumbs.length > 0 && <Breadcrumbs items={breadcrumbs} />}
      <div className="flex flex-wrap items-center gap-2.5">
        <h1 className="text-xl font-extrabold tracking-tight text-forest sm:text-2xl">{title}</h1>
        {badge && <StatusBadge label={badge} tone="info" />}
      </div>
      {description && <p className="max-w-3xl text-xs sm:text-sm text-forest-400">{description}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);
