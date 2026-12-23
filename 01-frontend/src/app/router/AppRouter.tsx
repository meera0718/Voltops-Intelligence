import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "@/app/layouts/AppLayout";
import { ForgotPasswordPage } from "@/modules/auth/ForgotPasswordPage";
import { LoginPage } from "@/modules/auth/LoginPage";
import { NotFoundPage } from "@/modules/auth/NotFoundPage";
import { RegisterPage } from "@/modules/auth/RegisterPage";
import { ResetPasswordPage } from "@/modules/auth/ResetPasswordPage";
import { VerifyEmailPage } from "@/modules/auth/VerifyEmailPage";
import { DepotEnergyDashboard } from "@/modules/dashboard/DepotEnergyDashboard";
import { LiveFleetOperationsDashboard } from "@/modules/dashboard/LiveFleetOperationsDashboard";
import { OptimizationRoiDashboard } from "@/modules/dashboard/OptimizationRoiDashboard";
import { OverviewDashboardPage } from "@/modules/dashboard/OverviewDashboardPage";
import { FleetManagementPage } from "@/modules/fleet/FleetManagementPage";
import { VehicleDetailPage } from "@/modules/fleet/VehicleDetailPage";
import { CreateOrderPage } from "@/modules/orders/CreateOrderPage";
import { OrderDetailPage } from "@/modules/orders/OrderDetailPage";
import { OrdersPage } from "@/modules/orders/OrdersPage";
import { LiveDispatchPage } from "@/modules/dispatch/LiveDispatchPage";
import { DepotDetailPage } from "@/modules/depots/DepotDetailPage";
import { DepotsPage } from "@/modules/depots/DepotsPage";
import { ChargingManagementPage } from "@/modules/charging/ChargingManagementPage";
import { ChargingSchedulePage } from "@/modules/charging/ChargingSchedulePage";
import { EnergyConsumptionPage } from "@/modules/energy/EnergyConsumptionPage";
import { EnergyOverviewPage } from "@/modules/energy/EnergyOverviewPage";
import { TariffsPage } from "@/modules/energy/TariffsPage";
import { DecisionIntelligencePage } from "@/modules/optimization/DecisionIntelligencePage";
import { OptimizationCenterPage } from "@/modules/optimization/OptimizationCenterPage";
import { ScenarioPlanningPage } from "@/modules/optimization/ScenarioPlanningPage";
import { ChaosModePage } from "@/modules/simulation/ChaosModePage";
import { DigitalTwinPage } from "@/modules/simulation/DigitalTwinPage";
import { SimulationHistoryPage } from "@/modules/simulation/SimulationHistoryPage";
import { AdvancedAnalyticsPage } from "@/modules/analytics/AdvancedAnalyticsPage";
import { AnalyticsPage } from "@/modules/analytics/AnalyticsPage";
import { FinancialIntelligencePage } from "@/modules/analytics/FinancialIntelligencePage";
import { ReportsPage } from "@/modules/analytics/ReportsPage";
import { AdministrationPage } from "@/modules/settings/AdministrationPage";
import { OrganizationSettingsPage } from "@/modules/settings/OrganizationSettingsPage";
import { SettingsPage } from "@/modules/settings/SettingsPage";
import { UsersSettingsPage } from "@/modules/settings/UsersSettingsPage";

export const AppRouter: React.FC = () => (
  <Routes>
    <Route path="/" element={<Navigate to="/app/overview" replace />} />
    <Route path="/login" element={<LoginPage />} />
    <Route path="/register" element={<RegisterPage />} />
    <Route path="/forgot-password" element={<ForgotPasswordPage />} />
    <Route path="/reset-password" element={<ResetPasswordPage />} />
    <Route path="/verify-email" element={<VerifyEmailPage />} />

    <Route path="/app" element={<AppLayout />}>
      <Route index element={<Navigate to="/app/overview" replace />} />
      <Route path="overview" element={<OverviewDashboardPage />} />

      {/* Three Connected Operational Dashboards */}
      <Route path="dashboard/fleet-operations" element={<LiveFleetOperationsDashboard />} />
      <Route path="dashboard/depot-energy" element={<DepotEnergyDashboard />} />
      <Route path="dashboard/optimization-roi" element={<OptimizationRoiDashboard />} />

      {/* Fleet */}
      <Route path="fleet" element={<FleetManagementPage />} />
      <Route path="fleet/:vehicleId" element={<VehicleDetailPage />} />

      {/* Orders */}
      <Route path="orders" element={<OrdersPage />} />
      <Route path="orders/new" element={<CreateOrderPage />} />
      <Route path="orders/:orderId" element={<OrderDetailPage />} />

      {/* Dispatch */}
      <Route path="dispatch" element={<LiveDispatchPage />} />

      {/* Depots */}
      <Route path="depots" element={<DepotsPage />} />
      <Route path="depots/:depotId" element={<DepotDetailPage />} />
      <Route path="depots/:depotId/layout" element={<DepotDetailPage />} />

      {/* Charging */}
      <Route path="charging" element={<ChargingManagementPage />} />
      <Route path="charging/schedule" element={<ChargingSchedulePage />} />

      {/* Energy */}
      <Route path="energy" element={<EnergyOverviewPage />} />
      <Route path="energy/tariffs" element={<TariffsPage />} />
      <Route path="energy/consumption" element={<EnergyConsumptionPage />} />

      {/* Optimization */}
      <Route path="optimization" element={<OptimizationCenterPage />} />
      <Route path="optimization/scenario-planning" element={<ScenarioPlanningPage />} />
      <Route path="optimization/:runId" element={<DecisionIntelligencePage />} />

      {/* Simulation */}
      <Route path="simulation" element={<DigitalTwinPage />} />
      <Route path="simulation/chaos" element={<ChaosModePage />} />
      <Route path="simulation/history" element={<SimulationHistoryPage />} />

      {/* Analytics & Reports */}
      <Route path="analytics" element={<AnalyticsPage />} />
      <Route path="analytics/advanced" element={<AdvancedAnalyticsPage />} />
      <Route path="analytics/financial-intelligence" element={<FinancialIntelligencePage />} />
      <Route path="reports" element={<ReportsPage />} />

      {/* Settings */}
      <Route path="settings" element={<SettingsPage />} />
      <Route path="settings/administration" element={<AdministrationPage />} />
      <Route path="settings/users" element={<UsersSettingsPage />} />
      <Route path="settings/organization" element={<OrganizationSettingsPage />} />
    </Route>

    <Route path="*" element={<NotFoundPage />} />
  </Routes>
);
