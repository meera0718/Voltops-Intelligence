import React from "react";
import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";

export interface BreadcrumbItem {
  label: string;
  to?: string;
}

export const Breadcrumbs: React.FC<{ items: BreadcrumbItem[] }> = ({ items }) => (
  <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-1.5 text-xs text-forest-400">
    {items.map((item, idx) => (
      <React.Fragment key={`${item.label}-${idx}`}>
        {idx > 0 && <ChevronRight className="h-3.5 w-3.5 text-oat-300" />}
        {item.to ? (
          <Link to={item.to} className="font-medium hover:text-forest hover:underline">
            {item.label}
          </Link>
        ) : (
          <span className="font-semibold text-forest">{item.label}</span>
        )}
      </React.Fragment>
    ))}
  </nav>
);
