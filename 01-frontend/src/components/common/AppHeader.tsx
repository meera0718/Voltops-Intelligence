import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Menu, Search, Settings } from "lucide-react";
import { ROUTE_TITLES } from "@/constants/navigation";
import { useDepotStore } from "@/stores/depot-store";
import { useFilterStore } from "@/stores/filter-store";
import { useOrganizationStore } from "@/stores/organization-store";
import { useUiStore } from "@/stores/ui-store";
import { NotificationPanel } from "./NotificationPanel";
import { UserProfileMenu } from "./UserProfileMenu";

export const AppHeader: React.FC = () => {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const setMobileNavOpen = useUiStore((s) => s.setMobileNavOpen);

  const { organizations, selectedOrganizationId, setSelectedOrganizationId } =
    useOrganizationStore();
  const { depots, selectedDepotId, setSelectedDepotId } = useDepotStore();
  const { searchQuery, setSearchQuery, datePeriod, setDatePeriod } = useFilterStore();

  const orgDepots = depots.filter((d) => d.organizationId === selectedOrganizationId);

  const resolvedTitle =
    ROUTE_TITLES[pathname] ??
    (pathname.startsWith("/app/fleet/")
      ? "Vehicle Telemetry & Lifecycle"
      : pathname.startsWith("/app/orders/")
        ? "Delivery Order Details"
        : pathname.startsWith("/app/depots/")
          ? "Depot Operations & Infrastructure"
          : pathname.startsWith("/app/optimization/")
            ? "Optimization Decision Intelligence"
            : "VoltOps Intelligence");

  const handleOrgChange = (orgId: string) => {
    setSelectedOrganizationId(orgId);
    const firstDepot = depots.find((d) => d.organizationId === orgId);
    if (firstDepot) {
      setSelectedDepotId(firstDepot.id);
    }
  };

  return (
    <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-[#123E2B] bg-[#174D36] px-4 py-2.5 text-[#F5EEDC] sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={() => setMobileNavOpen(true)}
          aria-label="Open navigation menu"
          className="flex lg:hidden h-9 w-9 items-center justify-center rounded-md border border-[#2E6D50] bg-[#123E2B] text-cream"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div>
          <h2 className="text-sm sm:text-base font-bold tracking-tight text-[#F5EEDC]">
            {resolvedTitle}
          </h2>
          <p className="hidden sm:block text-[11px] text-[#C4D6CC]">
            Enterprise EV Fleet Dispatch &amp; Depot Energy Platform
          </p>
        </div>
      </div>

      {/* Global Context Selectors & Actions */}
      <div className="flex flex-wrap items-center gap-2">
        <select
          aria-label="Select organization"
          value={selectedOrganizationId}
          onChange={(e) => handleOrgChange(e.target.value)}
          className="h-9 rounded-md border border-[#2E6D50] bg-[#123E2B] px-2.5 text-xs font-semibold text-[#F5EEDC] focus:outline-none focus:ring-2 focus:ring-olive"
        >
          {organizations.map((org) => (
            <option key={org.id} value={org.id}>
              {org.name}
            </option>
          ))}
        </select>

        <select
          aria-label="Select depot"
          value={selectedDepotId}
          onChange={(e) => setSelectedDepotId(e.target.value)}
          className="h-9 rounded-md border border-[#2E6D50] bg-[#123E2B] px-2.5 text-xs font-semibold text-[#F5EEDC] focus:outline-none focus:ring-2 focus:ring-olive"
        >
          <option value="all">All Org Depots</option>
          {orgDepots.map((depot) => (
            <option key={depot.id} value={depot.id}>
              {depot.name}
            </option>
          ))}
        </select>

        <select
          aria-label="Operational period"
          value={datePeriod}
          onChange={(e) => setDatePeriod(e.target.value as "today" | "7d" | "30d")}
          className="hidden md:block h-9 rounded-md border border-[#2E6D50] bg-[#123E2B] px-2.5 text-xs font-semibold text-[#F5EEDC] focus:outline-none focus:ring-2 focus:ring-olive"
        >
          <option value="today">Today (Dec 22)</option>
          <option value="7d">Last 7 Days</option>
          <option value="30d">Last 30 Days</option>
        </select>

        <div className="relative hidden xl:block">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#C4D6CC]" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && searchQuery.trim()) {
                navigate("/app/fleet");
              }
            }}
            placeholder="Search vehicle, order, charger..."
            aria-label="Global operational search"
            className="h-9 w-52 rounded-md border border-[#2E6D50] bg-[#123E2B] pl-8 pr-3 text-xs text-[#F5EEDC] placeholder:text-[#9BB5A7] focus:outline-none focus:ring-2 focus:ring-olive"
          />
        </div>

        <NotificationPanel />

        <Link
          to="/app/settings"
          aria-label="Platform settings"
          className="hidden sm:flex h-9 w-9 items-center justify-center rounded-md border border-[#2E6D50] bg-[#123E2B] text-cream hover:bg-[#0D2F20]"
        >
          <Settings className="h-4 w-4" />
        </Link>

        <UserProfileMenu />
      </div>
    </header>
  );
};
