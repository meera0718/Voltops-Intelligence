import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronDown, LogOut, Settings, Shield, User } from "lucide-react";
import { useAuthStore } from "@/stores/auth-store";

export const UserProfileMenu: React.FC = () => {
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const { session, signOut } = useAuthStore();

  const displayName = session?.user.name ?? "Demo Operator";
  const initials = displayName
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex items-center gap-2 rounded-md border border-[#2E6D50] bg-[#123E2B] px-2.5 py-1.5 text-left text-xs text-cream hover:bg-[#0D2F20]"
      >
        <span className="flex h-6 w-6 items-center justify-center rounded-full bg-olive text-[11px] font-bold text-cream-50">
          {initials}
        </span>
        <span className="hidden md:block">
          <span className="block font-semibold leading-tight">{displayName}</span>
          <span className="block text-[10px] text-[#C4D6CC]">Demo Session</span>
        </span>
        <ChevronDown className="h-3.5 w-3.5 text-[#C4D6CC]" />
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-30" onClick={() => setOpen(false)} />
          <div className="absolute right-0 z-40 mt-2 w-60 rounded-xl border border-oat-300 bg-cream-50 p-1.5 text-forest shadow-xl">
            <div className="border-b border-oat px-3 py-2">
              <p className="text-xs font-bold text-forest">{displayName}</p>
              <p className="text-[11px] text-forest-400">{session?.user.email ?? "demo@voltops.io"}</p>
            </div>
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                navigate("/app/settings");
              }}
              className="mt-1 flex w-full items-center gap-2 rounded-md px-3 py-2 text-xs font-medium hover:bg-oat-100"
            >
              <Settings className="h-3.5 w-3.5 text-olive" /> Account &amp; Preferences
            </button>
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                navigate("/app/settings/organization");
              }}
              className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-xs font-medium hover:bg-oat-100"
            >
              <Shield className="h-3.5 w-3.5 text-olive" /> Organization Settings
            </button>
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                navigate("/app/settings/users");
              }}
              className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-xs font-medium hover:bg-oat-100"
            >
              <User className="h-3.5 w-3.5 text-olive" /> User Management
            </button>
            <div className="my-1 border-t border-oat" />
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                signOut();
                navigate("/login");
              }}
              className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-xs font-semibold text-[#A63A3A] hover:bg-[#F5E1E1]"
            >
              <LogOut className="h-3.5 w-3.5" /> Sign Out
            </button>
          </div>
        </>
      )}
    </div>
  );
};
