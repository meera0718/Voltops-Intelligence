import React from "react";
import { cn } from "@/utils/cn";

export type StatusTone = "success" | "warning" | "danger" | "info" | "neutral" | "forest";

const TONE_MAP: Record<StatusTone, string> = {
  success: "bg-[#EBF0DC] text-[#3F4B1F] border-[#CBD3AF]",
  warning: "bg-[#F7ECDA] text-[#7D5211] border-[#E5C99A]",
  danger: "bg-[#F5E1E1] text-[#7E2424] border-[#E3B7B7]",
  info: "bg-[#DFECEE] text-[#1E4A50] border-[#B4D1D5]",
  neutral: "bg-oat-50 text-forest-500 border-oat-200",
  forest: "bg-forest text-cream border-forest-700",
};

const AUTO_TONES: Record<string, StatusTone> = {
  available: "success",
  completed: "success",
  active: "success",
  feasible: "success",
  DEMO_SIMULATED: "info",
  BACKEND_VALIDATED: "success",
  charging: "info",
  in_transit: "forest",
  in_progress: "forest",
  assigned: "info",
  reserved: "info",
  scheduled: "info",
  pending: "warning",
  waiting: "warning",
  high: "warning",
  rush: "danger",
  maintenance: "warning",
  faulted: "danger",
  failed: "danger",
  infeasible: "danger",
  INFEASIBLE: "danger",
  offline: "neutral",
  cancelled: "neutral",
  low: "neutral",
  normal: "neutral",
};

interface StatusBadgeProps {
  label: string;
  tone?: StatusTone;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, tone, className }) => {
  const resolvedTone = tone ?? AUTO_TONES[label] ?? "neutral";
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold capitalize tracking-wide whitespace-nowrap",
        TONE_MAP[resolvedTone],
        className,
      )}
    >
      {label.replace(/_/g, " ")}
    </span>
  );
};
