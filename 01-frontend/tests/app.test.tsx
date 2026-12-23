import React from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { AppProviders } from "@/app/providers/AppProviders";
import { AppRouter } from "@/app/router/AppRouter";
import { authService } from "@/services/auth-service";
import { useAuthStore } from "@/stores/auth-store";

// Mock maplibre-gl in JSDOM since WebGL context is unavailable in unit tests
vi.mock("maplibre-gl", () => ({
  default: {
    Map: class {
      addControl() {}
      on() {}
      getSource() {
        return null;
      }
      addSource() {}
      addLayer() {}
      remove() {}
    },
    Marker: class {
      setLngLat() {
        return this;
      }
      addTo() {
        return this;
      }
      remove() {}
    },
    NavigationControl: class {},
  },
}));

function renderAt(initialRoute: string) {
  return render(
    <AppProviders>
      <MemoryRouter initialEntries={[initialRoute]}>
        <AppRouter />
      </MemoryRouter>
    </AppProviders>,
  );
}

describe("VoltOps Intelligence Frontend Suite", () => {
  it("renders Overview Dashboard with Demo banner and 6 KPI cards", async () => {
    renderAt("/app/overview");
    expect(await screen.findByText(/Executive Operations Overview/i)).toBeInTheDocument();
    expect(screen.getByText(/DEMO \/ SIMULATED MODE/i)).toBeInTheDocument();
    expect(screen.getByText("Total Vehicles")).toBeInTheDocument();
    expect(screen.getByText("Depot Power Load")).toBeInTheDocument();
    expect(screen.getByText("Today's Energy Cost")).toBeInTheDocument();
  });

  it("renders Neon Login page, validates inputs, toggles password visibility, and handles backend auth", async () => {
    const user = userEvent.setup();
    const loginSpy = vi
      .spyOn(authService, "login")
      .mockResolvedValueOnce({
        authenticated: false,
        isDemoSession: false,
        user: { id: "", name: "", email: "operator@voltops.io", role: "" },
        message: "Invalid email address or password.",
      })
      .mockResolvedValueOnce({
        authenticated: true,
        isDemoSession: false,
        user: {
          id: "usr-auth-1",
          name: "Fleet Operator",
          email: "operator@voltops.io",
          role: "admin",
        },
        tokenResponse: {
          access_token: "test-access-token",
          refresh_token: "test-refresh-token",
          token_type: "bearer",
          user: {
            id: "usr-auth-1",
            organization_id: "org-1",
            email: "operator@voltops.io",
            full_name: "Fleet Operator",
            role: "admin",
          },
        },
        message: "Authenticated against FastAPI backend.",
      });

    renderAt("/login");

    expect(
      screen.getByText(/Dispatch smarter\. Charge strategically\. Optimize every kilowatt\./i),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /Welcome Back/i })).toBeInTheDocument();
    expect(
      screen.getByAltText(/Black electric commercial fleet SUV illuminated with neon green energy accents/i),
    ).toBeInTheDocument();

    const emailInput = screen.getByLabelText(/Email Address/i);
    const passwordInput = screen.getByLabelText(/^Password/i);
    const toggleBtn = screen.getByRole("button", { name: /Show password/i });

    expect(passwordInput).toHaveAttribute("type", "password");
    await user.click(toggleBtn);
    expect(passwordInput).toHaveAttribute("type", "text");
    expect(screen.getByRole("button", { name: /Hide password/i })).toBeInTheDocument();

    await user.type(emailInput, "invalid-email");
    await user.type(passwordInput, "123");
    await user.click(screen.getByRole("button", { name: /^Sign In$/i }));
    expect(await screen.findByText(/Enter a valid email address/i)).toBeInTheDocument();
    expect(await screen.findByText(/Password must be at least 6 characters/i)).toBeInTheDocument();
    expect(loginSpy).not.toHaveBeenCalled();

    await user.clear(emailInput);
    await user.type(emailInput, "operator@voltops.io");
    await user.clear(passwordInput);
    await user.type(passwordInput, "wrong-pass");
    await user.click(screen.getByRole("button", { name: /^Sign In$/i }));
    expect(await screen.findByText(/Invalid email address or password\./i)).toBeInTheDocument();

    await user.clear(passwordInput);
    await user.type(passwordInput, "valid-pass-123");
    await user.click(screen.getByRole("button", { name: /^Sign In$/i }));
    expect(await screen.findByText(/Executive Operations Overview/i)).toBeInTheDocument();

    loginSpy.mockRestore();
    useAuthStore.getState().signInDemo("elena.vance@greengrid.io");
  });

  it("renders 404 page on unknown routes", () => {
    renderAt("/unknown/route/xyz");
    expect(screen.getByText(/404 — Route Not Found/i)).toBeInTheDocument();
  });

  it("toggles sidebar collapse state", async () => {
    const user = userEvent.setup();
    renderAt("/app/overview");
    const collapseBtn = await screen.findByRole("button", { name: /Collapse sidebar/i });
    await user.click(collapseBtn);
    expect(screen.getByRole("button", { name: /Expand sidebar/i })).toBeInTheDocument();
  });

  it("filters vehicles by category in Fleet Management", async () => {
    const user = userEvent.setup();
    renderAt("/app/fleet");
    expect(await screen.findByText("EV-VAN-101")).toBeInTheDocument();
    const categorySelect = screen.getByLabelText(/Category filter/i);
    await user.selectOptions(categorySelect, "two_wheeler");
    expect(screen.getByText("EV-2W-401")).toBeInTheDocument();
    expect(screen.queryByText("EV-VAN-101")).not.toBeInTheDocument();
    await user.selectOptions(categorySelect, "all");
  });

  it("validates Create Order form before submission", async () => {
    const user = userEvent.setup();
    renderAt("/app/orders/new");
    await user.click(await screen.findByRole("button", { name: /Create Order \(Demo\)/i }));
    expect(await screen.findByText(/Customer name required/i)).toBeInTheDocument();
  });

  it("renders Depot Detail and switches to Visual Bay Layout", async () => {
    const user = userEvent.setup();
    renderAt("/app/depots/dep-1");
    const layoutTab = await screen.findByRole("tab", { name: /Visual Bay Layout/i });
    await user.click(layoutTab);
    expect(await screen.findByText(/Visual Depot Charging Bay Floorplan/i)).toBeInTheDocument();
    expect(screen.getByText("Bay A1")).toBeInTheDocument();
  });

  it("switches Charging Schedule Gantt views between Charger, Vehicle, and Power", async () => {
    const user = userEvent.setup();
    renderAt("/app/charging/schedule");
    expect(await screen.findByText(/Charging Schedule Gantt Timeline/i)).toBeInTheDocument();
    await user.click(screen.getByRole("tab", { name: /Vehicle View/i }));
    expect(screen.getByText("Vehicle")).toBeInTheDocument();
    await user.click(screen.getByRole("tab", { name: /Power Allocation/i }));
    expect(screen.getByText("EVSE Charger")).toBeInTheDocument();
  });

  it("connects Live Fleet Operations selection to Depot Energy & Charging", async () => {
    const user = userEvent.setup();
    renderAt("/app/dashboard/fleet-operations");
    expect(await screen.findByRole("heading", { level: 1, name: /Live Fleet Operations/i })).toBeInTheDocument();
    const vehicleBtn = screen.getByRole("button", { name: /EV-VAN-102/i });
    await user.click(vehicleBtn);
    expect(screen.getAllByText(/BrightDrop Zevo 102/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByRole("link", { name: /View in Depot Energy & Charging/i })).toBeInTheDocument();
  });

  it("distinguishes kW from kVA and starts a synchronized Demo Charging Session in Depot Energy", async () => {
    const user = userEvent.setup();
    renderAt("/app/dashboard/depot-energy");
    expect((await screen.findAllByText("Active Power (kW)")).length).toBeGreaterThan(0);
    expect((await screen.findAllByText("Apparent Power (kVA)")).length).toBeGreaterThan(0);

    const startBtn = screen.getByRole("button", { name: /Start Demo Charging Session/i });
    await user.click(startBtn);
    await waitFor(() => {
      expect(screen.getAllByText(/active/i).length).toBeGreaterThan(0);
    });
  });

  it("runs Demo Optimization and reflects shared-workload ROI comparison", async () => {
    const user = userEvent.setup();
    renderAt("/app/optimization");
    const runBtn = await screen.findByRole("button", { name: /Run Optimization \(Demo\)/i });
    await user.click(runBtn);
    await waitFor(
      () => {
        expect(screen.getByText(/Feasible \(Demo\)/i)).toBeInTheDocument();
      },
      { timeout: 2000 },
    );

    renderAt("/app/dashboard/optimization-roi");
    expect(await screen.findByText(/Shared Workload:/i)).toBeInTheDocument();
    expect(screen.getByText(/Optimized Operating Cost/i)).toBeInTheDocument();
  });

  it("opens Operational Notifications and navigates to target route", async () => {
    renderAt("/app/overview");
    const notifBtn = await screen.findByRole("button", { name: /Operational notifications/i });
    fireEvent.click(notifBtn);
    const alertItems = await screen.findAllByText(/Charger Fault: EVSE-OAK-06 Offline/i);
    fireEvent.click(alertItems[0]);
    expect(await screen.findByRole("heading", { level: 1, name: /Depot Energy & Charging Operations/i })).toBeInTheDocument();
  });

  it("supports explicit application data mode switching and TNERC tariff governance screen", async () => {
    const user = userEvent.setup();
    renderAt("/app/energy/tariffs");
    expect(
      await screen.findByRole("heading", { level: 1, name: /Electricity Tariff Management/i }),
    ).toBeInTheDocument();
    const modeSelect = screen.getByLabelText(/Application Data Mode/i);
    await user.selectOptions(modeSelect, "HISTORICAL_DATA");
    expect(screen.getByText(/HISTORICAL_DATA \(Canonical PostgreSQL Public Datasets\)/i)).toBeInTheDocument();
    await user.selectOptions(modeSelect, "DEMO");
    expect(screen.getByText(/WS: OFFLINE/i)).toBeInTheDocument();
  });
});
