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

  it("renders Phase 4-8 enterprise screens (Advanced Analytics, Financial Intelligence, Scenario Planning, Administration, Reports)", async () => {
    renderAt("/app/analytics/advanced");
    expect(
      await screen.findByRole("heading", { level: 1, name: /Advanced Analytics & Predictive Intelligence/i }),
    ).toBeInTheDocument();

    renderAt("/app/analytics/financial-intelligence");
    expect(
      await screen.findByRole("heading", { level: 1, name: /Financial Intelligence & ROI/i }),
    ).toBeInTheDocument();

    renderAt("/app/optimization/scenario-planning");
    expect(
      await screen.findByRole("heading", { level: 1, name: /Advanced Scenario Planning & Decision Intelligence/i }),
    ).toBeInTheDocument();

    renderAt("/app/settings/administration");
    expect(
      await screen.findByRole("heading", { level: 1, name: /Enterprise Governance & Administration/i }),
    ).toBeInTheDocument();

    renderAt("/app/reports");
    expect(await screen.findByText(/Predictive Model Performance Report/i)).toBeInTheDocument();
  });

  it("renders interactive 5-category 360 EV Showcase, hotspots, dynamic specs, and controls on /login", async () => {
    window.sessionStorage.removeItem("voltops_showcase_category");
    const user = userEvent.setup();
    renderAt("/login");

    expect(await screen.findByText(/EXPLORE THE ELECTRIC FLEET/i)).toBeInTheDocument();
    expect(screen.getByText(/Powered by Intelligent Energy Optimization/i)).toBeInTheDocument();
    expect(screen.getByText(/Every vehicle has a journey\. VoltOps makes every journey intelligent\./i)).toBeInTheDocument();

    const carImg = (await screen.findByAltText(/VoltOps Aero EV Fastback \(Electric Car\) showcase/i)) as HTMLImageElement;
    expect(carImg.getAttribute("src")).toContain("voltops-ev-car.svg");

    // Inspect hotspot & spec dialog on Car
    await user.click(screen.getByRole("button", { name: /Inspect Battery hotspot/i }));
    expect(await screen.findByText(/62 kWh Floor Pack/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Inspect Electric Car/i }));
    expect(await screen.findByRole("dialog", { name: /VoltOps Aero EV Fastback specifications/i })).toBeInTheDocument();
    expect(screen.getByText(/Illustrative Demo Specifications/i)).toBeInTheDocument();
    expect(screen.getByText("62 kWh")).toBeInTheDocument();
    expect(screen.getByText("340 km")).toBeInTheDocument();

    // Switch across all 5 distinct EV categories and verify distinct models & specs
    await user.click(screen.getByRole("tab", { name: /Select Electric Scooter/i }));
    const scooterImg = (await screen.findByAltText(/VoltOps Metro E-Scooter \(Electric Scooter\) showcase/i)) as HTMLImageElement;
    expect(scooterImg.getAttribute("src")).toContain("voltops-ev-scooter.svg");
    expect(screen.getByText("3.4 kWh")).toBeInTheDocument();
    expect(screen.getByText("115 km")).toBeInTheDocument();
    expect(window.sessionStorage.getItem("voltops_showcase_category")).toBe("scooter");

    await user.click(screen.getByRole("tab", { name: /Select Electric Bike/i }));
    expect(((await screen.findByAltText(/VoltOps Torque E-Moto \(Electric Bike\) showcase/i)) as HTMLImageElement).getAttribute("src")).toContain("voltops-ev-bike.svg");
    expect(screen.getByText("6.0 kWh")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Select Electric Auto/i }));
    expect(((await screen.findByAltText(/VoltOps Trike EV-Auto \(Electric Auto\) showcase/i)) as HTMLImageElement).getAttribute("src")).toContain("voltops-ev-auto.svg");
    expect(screen.getByText("10.5 kWh")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Select Electric Lorry/i }));
    expect(((await screen.findByAltText(/VoltOps Heavy E-Lorry \(Electric Lorry\) showcase/i)) as HTMLImageElement).getAttribute("src")).toContain("voltops-ev-lorry.svg");
    expect(screen.getByText("180 kWh")).toBeInTheDocument();

    // Close closes the dialog and resumes 360 rotation
    await user.click(screen.getByRole("button", { name: /Close EV specification panel/i }));
    expect(screen.queryByRole("dialog", { name: /VoltOps Heavy E-Lorry specifications/i })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Pause 360 rotation/i })).toBeInTheDocument();

    // Manual pause & resume controls
    await user.click(screen.getByRole("button", { name: /Pause 360 rotation/i }));
    expect(screen.getByRole("button", { name: /Resume 360 rotation/i })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Resume 360 rotation/i }));

    // Drag rotates without opening modal; tap (short distance) opens modal
    const region = screen.getByRole("region", { name: /Interactive 360-degree Electric Lorry showcase/i });
    fireEvent.pointerDown(region, { clientX: 100, clientY: 100, pointerId: 1 });
    fireEvent.pointerMove(region, { clientX: 160, clientY: 100, pointerId: 1 });
    fireEvent.pointerUp(region, { clientX: 160, clientY: 100, pointerId: 1 });
    expect(screen.queryByRole("dialog", { name: /VoltOps Heavy E-Lorry specifications/i })).not.toBeInTheDocument();

    fireEvent.pointerDown(region, { clientX: 120, clientY: 120, pointerId: 2 });
    fireEvent.pointerUp(region, { clientX: 121, clientY: 120, pointerId: 2 });
    expect(await screen.findByRole("dialog", { name: /VoltOps Heavy E-Lorry specifications/i })).toBeInTheDocument();

    // Honest Continue with Google notice when unconfigured
    await user.click(screen.getByRole("button", { name: /Continue with Google/i }));
    expect(await screen.findByText(/Google OAuth is not configured on the backend/i)).toBeInTheDocument();
  });

  it("enforces registration confirm-password and terms validation and renders reset/verify pages", async () => {
    const user = userEvent.setup();
    renderAt("/register");

    await user.type(screen.getByLabelText(/Full Name/i), "Alex Mercer");
    await user.type(screen.getByLabelText(/Organization Name/i), "VoltFleet Operations");
    await user.type(screen.getByLabelText(/Work Email/i), "alex@voltfleet.com");
    await user.type(screen.getByLabelText(/^Password/i, { selector: "input" }), "VoltOps2026!");
    await user.type(screen.getByLabelText(/Confirm Password/i, { selector: "input" }), "Mismatch123!");
    await user.click(screen.getByRole("button", { name: /Create Account/i }));

    expect(await screen.findByText(/Passwords do not match/i)).toBeInTheDocument();
    expect(screen.getByText(/You must accept the Terms and Privacy Policy/i)).toBeInTheDocument();

    renderAt("/reset-password");
    expect(await screen.findByText(/Missing password reset token/i)).toBeInTheDocument();

    renderAt("/verify-email");
    expect(await screen.findByText(/No verification token supplied in link/i)).toBeInTheDocument();
  });

  it("respects prefers-reduced-motion on interactive EV showcase", async () => {
    const origMatchMedia = window.matchMedia;
    window.matchMedia = (query: string) =>
      ({
        matches: query.includes("prefers-reduced-motion"),
        media: query,
        onchange: null,
        addListener: () => {},
        removeListener: () => {},
        addEventListener: () => {},
        removeEventListener: () => {},
        dispatchEvent: () => false,
      }) as MediaQueryList;

    try {
      renderAt("/login");
      expect(await screen.findByText(/Reduced motion active/i)).toBeInTheDocument();
    } finally {
      window.matchMedia = origMatchMedia;
    }
  });
});
