import React from "react";
import { Navigate, Outlet } from "react-router-dom";
import { AppHeader } from "@/components/common/AppHeader";
import { AppSidebar } from "@/components/common/AppSidebar";
import { DemoBanner } from "@/components/common/DemoBanner";
import { useAuthStore } from "@/stores/auth-store";

export const AppLayout: React.FC = () => {
  const session = useAuthStore((s) => s.session);

  if (!session) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="flex min-h-screen bg-[#F5EEDC] text-[#174D36]">
      <AppSidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <AppHeader />
        <main className="flex-1 space-y-5 p-4 sm:p-6">
          <DemoBanner />
          <Outlet />
        </main>
      </div>
    </div>
  );
};
