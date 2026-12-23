import {
  Activity,
  BarChart3,
  BatteryCharging,
  Building2,
  CalendarClock,
  Cpu,
  FileSpreadsheet,
  Flame,
  Gauge,
  History,
  LayoutDashboard,
  Lightbulb,
  MapPin,
  Package,
  Radio,
  Settings,
  TrendingUp,
  Truck,
  Users,
  Zap,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  badge?: string;
}

export interface NavGroup {
  group: string;
  items: NavItem[];
}

export const SIDEBAR_NAV_GROUPS: NavGroup[] = [
  {
    group: "OVERVIEW",
    items: [
      { label: "Overview", to: "/app/overview", icon: LayoutDashboard },
      { label: "Live Fleet Ops", to: "/app/dashboard/fleet-operations", icon: Radio },
      { label: "Depot Energy", to: "/app/dashboard/depot-energy", icon: BatteryCharging },
      { label: "Optimization & ROI", to: "/app/dashboard/optimization-roi", icon: TrendingUp },
    ],
  },
  {
    group: "FLEET OPERATIONS",
    items: [
      { label: "Fleet Management", to: "/app/fleet", icon: Truck },
      { label: "Orders", to: "/app/orders", icon: Package },
      { label: "Live Dispatch", to: "/app/dispatch", icon: MapPin },
    ],
  },
  {
    group: "DEPOT OPERATIONS",
    items: [
      { label: "Depots", to: "/app/depots", icon: Building2 },
      { label: "Charging Management", to: "/app/charging", icon: Zap },
      { label: "Charging Schedule", to: "/app/charging/schedule", icon: CalendarClock },
    ],
  },
  {
    group: "ENERGY INTELLIGENCE",
    items: [
      { label: "Energy Overview", to: "/app/energy", icon: Gauge },
      { label: "Electricity Tariffs", to: "/app/energy/tariffs", icon: Activity },
      { label: "Energy Consumption", to: "/app/energy/consumption", icon: BarChart3 },
    ],
  },
  {
    group: "OPTIMIZATION",
    items: [
      { label: "Optimization Center", to: "/app/optimization", icon: Cpu },
      { label: "Scenario Planning", to: "/app/optimization/scenario-planning", icon: Flame },
      { label: "Decision Intelligence", to: "/app/optimization/run-20261222-01", icon: Lightbulb },
    ],
  },
  {
    group: "SIMULATION",
    items: [
      { label: "Digital Twin", to: "/app/simulation", icon: Activity },
      { label: "Chaos Mode", to: "/app/simulation/chaos", icon: Flame },
      { label: "Simulation History", to: "/app/simulation/history", icon: History },
    ],
  },
  {
    group: "INSIGHTS",
    items: [
      { label: "Analytics", to: "/app/analytics", icon: BarChart3 },
      { label: "Advanced Analytics", to: "/app/analytics/advanced", icon: TrendingUp },
      { label: "Financial & ROI", to: "/app/analytics/financial-intelligence", icon: Gauge },
      { label: "Reports", to: "/app/reports", icon: FileSpreadsheet },
    ],
  },
  {
    group: "ADMINISTRATION",
    items: [
      { label: "Settings", to: "/app/settings", icon: Settings },
      { label: "Administration", to: "/app/settings/administration", icon: Users },
      { label: "User Management", to: "/app/settings/users", icon: Users },
    ],
  },
];

export const ROUTE_TITLES: Record<string, string> = {
  "/app/overview": "Executive Control Overview",
  "/app/dashboard/fleet-operations": "Live Fleet Operations Dashboard",
  "/app/dashboard/depot-energy": "Depot Energy & Charging Operations",
  "/app/dashboard/optimization-roi": "Optimization & ROI Intelligence",
  "/app/fleet": "Fleet Management",
  "/app/orders": "Delivery Order Management",
  "/app/orders/new": "Create Delivery Order",
  "/app/dispatch": "Live Dispatch & Routing",
  "/app/depots": "Depot Management",
  "/app/charging": "Charging Operations",
  "/app/charging/schedule": "Charging Schedule Timeline",
  "/app/energy": "Energy Intelligence Overview",
  "/app/energy/tariffs": "Electricity Tariff Management",
  "/app/energy/consumption": "Energy Consumption Breakdown",
  "/app/optimization": "Optimization Center",
  "/app/optimization/scenario-planning": "Advanced Scenario Planning",
  "/app/simulation": "Digital Twin Simulation",
  "/app/simulation/chaos": "Chaos Mode — Disruption Testing",
  "/app/simulation/history": "Simulation History",
  "/app/analytics": "Enterprise Analytics",
  "/app/analytics/advanced": "Advanced Analytics & Predictive ML",
  "/app/analytics/financial-intelligence": "Financial Intelligence & ROI",
  "/app/reports": "Operational & Financial Reports",
  "/app/settings": "Platform Settings",
  "/app/settings/administration": "Enterprise Governance & Administration",
  "/app/settings/users": "User & Role Management",
  "/app/settings/organization": "Organization Settings",
};
