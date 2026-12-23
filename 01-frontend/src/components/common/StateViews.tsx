import React from "react";
import { AlertTriangle, Inbox, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/Button";

export const EmptyState: React.FC<{
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}> = ({ title, description, actionLabel, onAction }) => (
  <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-oat-300 bg-oat-50/40 px-6 py-10 text-center">
    <Inbox className="h-8 w-8 text-olive" />
    <h4 className="mt-3 text-sm font-bold text-forest">{title}</h4>
    <p className="mt-1 max-w-md text-xs text-forest-400">{description}</p>
    {actionLabel && onAction && (
      <Button variant="outline" size="sm" className="mt-4" onClick={onAction}>
        {actionLabel}
      </Button>
    )}
  </div>
);

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Loading operational data..." }) => (
  <div className="flex items-center justify-center gap-2.5 rounded-lg border border-oat bg-cream-50 py-10 text-sm font-medium text-forest-500">
    <Loader2 className="h-4 w-4 animate-spin text-olive" />
    <span>{label}</span>
  </div>
);

export const ErrorState: React.FC<{
  title?: string;
  message: string;
  onRetry?: () => void;
}> = ({ title = "Unable to load data", message, onRetry }) => (
  <div className="flex flex-col items-center justify-center rounded-lg border border-[#E3B7B7] bg-[#F5E1E1]/60 px-6 py-8 text-center">
    <AlertTriangle className="h-7 w-7 text-[#A63A3A]" />
    <h4 className="mt-2.5 text-sm font-bold text-[#7E2424]">{title}</h4>
    <p className="mt-1 max-w-md text-xs text-[#7E2424]">{message}</p>
    {onRetry && (
      <Button variant="outline" size="sm" className="mt-4" onClick={onRetry}>
        Retry
      </Button>
    )}
  </div>
);
