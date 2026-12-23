import React from "react";
import { Bike, Car, Truck, Zap } from "lucide-react";
import {
  EV_SHOWCASE_CONTENT,
  VEHICLE_CATEGORIES,
  type VehicleCategoryKey,
} from "./ev-showcase-data";

const CategoryIcon: React.FC<{ category: VehicleCategoryKey; active: boolean }> = ({
  category,
  active,
}) => {
  const cls = `h-4 w-4 shrink-0 ${active ? "text-[#050807]" : "text-[#00E676]"}`;
  if (category === "car") return <Car className={cls} aria-hidden="true" />;
  if (category === "bike") return <Bike className={cls} aria-hidden="true" />;
  if (category === "lorry") return <Truck className={cls} aria-hidden="true" />;
  if (category === "scooter") {
    return <Zap className={cls} aria-hidden="true" />;
  }
  // Distinct miniature 3-wheeler Electric Auto icon
  return (
    <svg viewBox="0 0 24 24" className={cls} fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
      <path d="M5 17V9a3 3 0 0 1 3-3h6l4 5v6H5z" />
      <circle cx="8" cy="18" r="2" />
      <circle cx="17" cy="18" r="2" />
    </svg>
  );
};

interface VehicleCategorySelectorProps {
  selected: VehicleCategoryKey;
  onSelect: (category: VehicleCategoryKey) => void;
}

export const VehicleCategorySelector: React.FC<VehicleCategorySelectorProps> = ({
  selected,
  onSelect,
}) => (
  <div className="w-full space-y-2 text-center">
    <p className="text-[10px] font-extrabold tracking-[0.2em] text-[#A8FF00] uppercase">
      {EV_SHOWCASE_CONTENT.selectorHeading}
    </p>
    <div
      role="tablist"
      aria-label="Electric vehicle fleet categories"
      className="flex flex-wrap items-center justify-center gap-1.5 sm:gap-2"
    >
      {VEHICLE_CATEGORIES.map((cat) => {
        const active = cat.key === selected;
        return (
          <button
            key={cat.key}
            type="button"
            role="tab"
            aria-selected={active}
            aria-label={`Select ${cat.categoryName}`}
            onClick={() => onSelect(cat.key)}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-[11px] font-bold tracking-wider transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C1FF00] sm:px-3 ${
              active
                ? "border-[#C1FF00] bg-[#C1FF00] text-[#050807] shadow-[0_0_16px_rgba(193,255,0,0.28)]"
                : "border-[#174D36] bg-[#080F0C]/90 text-[#F5EEDC] hover:border-[#00E676] hover:text-[#C1FF00]"
            }`}
          >
            <CategoryIcon category={cat.key} active={active} />
            <span>{cat.shortLabel}</span>
          </button>
        );
      })}
    </div>
  </div>
);
