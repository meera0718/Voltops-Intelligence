import React from "react";
import { NavLink } from "react-router-dom";
import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { SIDEBAR_NAV_GROUPS } from "@/constants/navigation";
import { useUiStore } from "@/stores/ui-store";
import { Logo, LogoSymbol } from "./Logo";
import { cn } from "@/utils/cn";

export const AppSidebar: React.FC = () => {
  const { sidebarCollapsed, mobileNavOpen, toggleSidebar, setMobileNavOpen } = useUiStore();

  const renderNavContent = (collapsed: boolean) => (
    <div className="flex h-full flex-col bg-[#174D36] text-[#F5EEDC]">
      {/* Brand Header */}
      <div className="flex h-16 shrink-0 items-center justify-between border-b border-[#245F46] px-4">
        <NavLink
          to="/app/overview"
          onClick={() => setMobileNavOpen(false)}
          className="flex items-center gap-2.5 overflow-hidden"
        >
          {collapsed ? <LogoSymbol variant="light" height={32} /> : <Logo variant="light" height={36} />}
        </NavLink>

        {/* Desktop collapse toggle */}
        <button
          type="button"
          onClick={toggleSidebar}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="hidden lg:flex h-7 w-7 items-center justify-center rounded-md border border-[#2E6D50] bg-[#123E2B] text-[#F5EEDC] hover:bg-[#0D2F20]"
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>

        {/* Mobile close button */}
        <button
          type="button"
          onClick={() => setMobileNavOpen(false)}
          aria-label="Close navigation menu"
          className="flex lg:hidden h-8 w-8 items-center justify-center rounded-md border border-[#2E6D50] text-[#F5EEDC]"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Navigation Groups */}
      <nav aria-label="Main navigation" className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
        {SIDEBAR_NAV_GROUPS.map((group) => (
          <div key={group.group} className="space-y-1">
            {!collapsed && (
              <p className="px-2.5 pb-1 text-[10px] font-bold uppercase tracking-[0.14em] text-[#A7B27B]">
                {group.group}
              </p>
            )}
            {group.items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/app/overview" || item.to === "/app/charging" || item.to === "/app/energy" || item.to === "/app/optimization" || item.to === "/app/simulation" || item.to === "/app/settings"}
                  title={collapsed ? item.label : undefined}
                  onClick={() => setMobileNavOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      "group relative flex items-center gap-3 rounded-md px-2.5 py-2 text-xs font-semibold transition-colors",
                      collapsed && "justify-center px-2",
                      isActive
                        ? "bg-[#78864A] text-[#FCF9F3] shadow-sm"
                        : "text-[#E4ECE7] hover:bg-[#123E2B] hover:text-[#F5EEDC]",
                    )
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </NavLink>
              );
            })}
          </div>
        ))}
      </nav>

      {/* Footer status indicator */}
      <div className="border-t border-[#245F46] px-3 py-3 text-[11px] text-[#C4D6CC]">
        {collapsed ? (
          <div className="flex justify-center" title="Demo Mode Active">
            <span className="h-2.5 w-2.5 rounded-full bg-[#A7B27B]" />
          </div>
        ) : (
          <div className="flex items-center justify-between">
            <span className="font-medium">VoltOps UI v0.1</span>
            <span className="rounded bg-[#78864A]/30 px-1.5 py-0.5 text-[10px] font-bold text-[#F5EEDC]">
              DEMO
            </span>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden lg:block shrink-0 border-r border-[#123E2B] transition-all duration-200",
          sidebarCollapsed ? "w-[74px]" : "w-64",
        )}
      >
        {renderNavContent(sidebarCollapsed)}
      </aside>

      {/* Mobile Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-[#082015]/60" onClick={() => setMobileNavOpen(false)} />
          <aside className="relative z-10 w-64 max-w-[85vw]">{renderNavContent(false)}</aside>
        </div>
      )}
    </>
  );
};
