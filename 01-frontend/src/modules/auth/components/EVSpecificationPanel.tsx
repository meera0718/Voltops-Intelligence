import React from "react";
import {
  BatteryCharging,
  Cog,
  Cpu,
  Gauge,
  PlugZap,
  Route,
  Tag,
  Truck,
  X,
  Zap,
  type LucideIcon,
} from "lucide-react";
import { EV_SHOWCASE_CONTENT, type VehicleCategoryProfile } from "./ev-showcase-data";

const SPEC_ICONS: Record<string, LucideIcon> = {
  vehicle_category: Tag,
  vehicle_name: Truck,
  vehicle_type: Truck,
  battery_capacity: BatteryCharging,
  estimated_range: Route,
  charging: PlugZap,
  max_power: Gauge,
  drivetrain: Cog,
  energy_intelligence: Cpu,
};

interface EVSpecificationPanelProps {
  profile: VehicleCategoryProfile;
  isOpen: boolean;
  onClose: () => void;
}

export const EVSpecificationPanel: React.FC<EVSpecificationPanelProps> = ({
  profile,
  isOpen,
  onClose,
}) => {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-label={`${profile.vehicleName} specifications`}
      className="voltops-auth-enter w-full rounded-2xl border border-[#00E676]/45 bg-[#050807]/92 p-4 text-[#F5EEDC] shadow-[0_18px_48px_rgba(0,0,0,0.8),0_0_24px_rgba(0,230,118,0.12)] backdrop-blur-md sm:p-5"
      onPointerDown={(e) => e.stopPropagation()}
      onClick={(e) => e.stopPropagation()}
    >
      <div className="flex items-start justify-between gap-3 border-b border-[#174D36]/80 pb-3">
        <div>
          <span className="inline-flex items-center rounded-full border border-[#00CC44]/50 bg-[#0D2F20]/80 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-[#A8FF00]">
            {EV_SHOWCASE_CONTENT.profileBadge}
          </span>
          <h2 className="mt-1.5 text-base font-bold tracking-tight text-[#C1FF00] sm:text-lg">
            {profile.vehicleName}
          </h2>
          <p className="text-xs text-[#F5EEDC]/80">
            {profile.categoryName} · {EV_SHOWCASE_CONTENT.subtitle}
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close EV specification panel"
          className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#174D36] bg-[#0A110E] text-[#F5EEDC] transition-colors hover:border-[#C1FF00] hover:text-[#C1FF00] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#00E676]"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <dl className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {profile.specs.map((spec) => {
          const Icon = SPEC_ICONS[spec.id] ?? Zap;
          return (
            <div
              key={spec.id}
              className="flex items-center gap-2.5 rounded-lg border border-[#174D36]/60 bg-[#0A110E]/85 px-3 py-2"
            >
              <Icon className="h-4 w-4 shrink-0 text-[#00E676]" aria-hidden="true" />
              <div className="min-w-0">
                <dt className="text-[10px] font-semibold uppercase tracking-wider text-[#A7B27B]">
                  {spec.label}
                </dt>
                <dd className="truncate text-xs font-semibold text-[#F5EEDC]">{spec.value}</dd>
              </div>
            </div>
          );
        })}
      </dl>

      <p className="mt-3 text-[11px] leading-relaxed text-[#9BB5A7]">
        {EV_SHOWCASE_CONTENT.disclaimer}
      </p>
    </div>
  );
};

export const VehicleSpecificationPanel = EVSpecificationPanel;
