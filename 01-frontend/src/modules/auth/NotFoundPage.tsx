import React from "react";
import { Link } from "react-router-dom";
import { Compass } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Logo } from "@/components/common/Logo";

export const NotFoundPage: React.FC = () => (
  <div className="flex min-h-screen flex-col items-center justify-center bg-[#F5EEDC] p-6 text-center text-forest">
    <Logo variant="dark" height={42} />
    <div className="mt-8 flex h-14 w-14 items-center justify-center rounded-full border border-oat-300 bg-oat-50">
      <Compass className="h-7 w-7 text-olive" />
    </div>
    <h1 className="mt-4 text-3xl font-extrabold tracking-tight">404 — Route Not Found</h1>
    <p className="mt-2 max-w-md text-sm text-forest-400">
      The operational workspace or endpoint you requested does not exist in VoltOps Intelligence.
    </p>
    <div className="mt-6 flex gap-3">
      <Link to="/app/overview">
        <Button>Return to Overview</Button>
      </Link>
      <Link to="/app/dashboard/fleet-operations">
        <Button variant="outline">Open Fleet Operations</Button>
      </Link>
    </div>
  </div>
);
