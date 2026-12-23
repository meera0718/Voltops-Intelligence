export type VehicleCategoryKey = "car" | "scooter" | "bike" | "auto" | "lorry";

export interface EvSpecRow {
  id: string;
  label: string;
  value: string;
}

export interface EvHotspotSpec {
  id: "battery" | "charging_port" | "wheels" | "energy";
  label: string;
  title: string;
  description: string;
  localPosition: [number, number, number];
}

export interface VehicleCategoryProfile {
  key: VehicleCategoryKey;
  shortLabel: string;
  categoryName: string;
  vehicleName: string;
  vehicleType: string;
  glbAsset: string;
  fallbackSvg: string;
  cameraDistance: number;
  cameraHeight: number;
  modelScale: number;
  specs: readonly EvSpecRow[];
  hotspots: readonly EvHotspotSpec[];
}

export const SHOWCASE_SESSION_STORAGE_KEY = "voltops_showcase_category";

export const EV_SHOWCASE_CONTENT = {
  selectorHeading: "EXPLORE THE ELECTRIC FLEET",
  heading: "Meet the VoltOps Electric Fleet",
  subtitle: "Built for intelligent, efficient electric mobility.",
  profileBadge: "Illustrative Demo Specifications",
  disclaimer:
    "Illustrative demonstration specifications for fleet modeling — not verified manufacturer specifications.",
  caption: "Powered by Intelligent Energy Optimization",
  brandStatement: "Every vehicle has a journey. VoltOps makes every journey intelligent.",
  pills: ["SMART DISPATCH", "ENERGY INTELLIGENCE", "OPTIMIZED CHARGING"] as const,
} as const;

export const VEHICLE_CATEGORIES: readonly VehicleCategoryProfile[] = [
  {
    key: "car",
    shortLabel: "CAR",
    categoryName: "Electric Car",
    vehicleName: "VoltOps Aero EV Fastback",
    vehicleType: "Electric Passenger Vehicle",
    glbAsset: "/assets/vehicles/voltops-ev-car.glb",
    fallbackSvg: "/assets/vehicles/voltops-ev-car.svg",
    cameraDistance: 6.0,
    cameraHeight: 1.75,
    modelScale: 1.0,
    specs: [
      { id: "vehicle_category", label: "Vehicle Category", value: "Electric Car" },
      { id: "vehicle_name", label: "Vehicle Name", value: "VoltOps Aero EV Fastback" },
      { id: "vehicle_type", label: "Vehicle Type", value: "Electric Passenger Vehicle" },
      { id: "battery_capacity", label: "Battery Capacity", value: "62 kWh" },
      { id: "estimated_range", label: "Estimated Range", value: "340 km" },
      { id: "charging", label: "Charging Type", value: "AC Type-2 / DC Fast Charging" },
      { id: "max_power", label: "Maximum Charging Power", value: "110 kW" },
      { id: "drivetrain", label: "Drivetrain", value: "Dual-Motor AWD Electric" },
      { id: "energy_intelligence", label: "VoltOps Compatibility", value: "Full Joint Dispatch & Tariff Optimization" },
    ],
    hotspots: [
      { id: "battery", label: "Battery", title: "62 kWh Floor Pack", description: "Illustrative underfloor HV battery engineered for urban passenger and executive fleet ranges.", localPosition: [0, 0.2, 0] },
      { id: "charging_port", label: "Charging Port", title: "AC / CCS2 Port", description: "Supports 11 kW depot AC and up to 110 kW DC fast charging under tariff constraints.", localPosition: [-0.94, 0.78, 1.0] },
      { id: "wheels", label: "Wheels", title: "AWD Aero Drivetrain", description: "Regenerative dual-axle electric drive tuned for urban stop-and-go recovery.", localPosition: [-0.88, 0.34, 1.4] },
      { id: "energy", label: "Energy", title: "VoltOps Energy AI", description: "Continuous kWh/km consumption and off-peak tariff charge scheduling.", localPosition: [0, 1.38, -0.35] },
    ],
  },
  {
    key: "scooter",
    shortLabel: "SCOOTER",
    categoryName: "Electric Scooter",
    vehicleName: "VoltOps Metro E-Scooter",
    vehicleType: "Electric Two-Wheeler Scooter",
    glbAsset: "/assets/vehicles/voltops-ev-scooter.glb",
    fallbackSvg: "/assets/vehicles/voltops-ev-scooter.svg",
    cameraDistance: 4.4,
    cameraHeight: 1.45,
    modelScale: 1.35,
    specs: [
      { id: "vehicle_category", label: "Vehicle Category", value: "Electric Scooter" },
      { id: "vehicle_name", label: "Vehicle Name", value: "VoltOps Metro E-Scooter" },
      { id: "vehicle_type", label: "Vehicle Type", value: "Electric Two-Wheeler Scooter" },
      { id: "battery_capacity", label: "Battery Capacity", value: "3.4 kWh" },
      { id: "estimated_range", label: "Estimated Range", value: "115 km" },
      { id: "charging", label: "Charging Type", value: "AC Standard / Swappable Dock" },
      { id: "max_power", label: "Maximum Charging Power", value: "1.8 kW" },
      { id: "drivetrain", label: "Drivetrain", value: "Rear Hub Electric" },
      { id: "energy_intelligence", label: "VoltOps Compatibility", value: "Hyperlocal Dispatch & Bay Batch Charging" },
    ],
    hotspots: [
      { id: "battery", label: "Battery", title: "3.4 kWh Deck Battery", description: "Low center-of-gravity step-through LFP pack sized for rapid hyperlocal last-mile hops.", localPosition: [0, 0.4, 0] },
      { id: "charging_port", label: "Charging Port", title: "AC Fast / Dock Port", description: "1.8 kW depot AC charger or swap-bay compatible for high-turn shift operations.", localPosition: [-0.25, 0.85, -0.3] },
      { id: "wheels", label: "Wheels", title: "Rear Hub Motor", description: "Direct rear hub traction delivering agile zero-gear urban acceleration.", localPosition: [0, 0.32, 0.82] },
      { id: "energy", label: "Energy", title: "Micro-Mobility Telemetry", description: "Aggregates multi-bay scooter loads safely beneath depot transformer limits.", localPosition: [0, 1.28, 0.62] },
    ],
  },
  {
    key: "bike",
    shortLabel: "BIKE",
    categoryName: "Electric Bike",
    vehicleName: "VoltOps Torque E-Moto",
    vehicleType: "Electric Commercial Motorcycle",
    glbAsset: "/assets/vehicles/voltops-ev-bike.glb",
    fallbackSvg: "/assets/vehicles/voltops-ev-bike.svg",
    cameraDistance: 4.8,
    cameraHeight: 1.5,
    modelScale: 1.28,
    specs: [
      { id: "vehicle_category", label: "Vehicle Category", value: "Electric Bike" },
      { id: "vehicle_name", label: "Vehicle Name", value: "VoltOps Torque E-Moto" },
      { id: "vehicle_type", label: "Vehicle Type", value: "Electric Commercial Motorcycle" },
      { id: "battery_capacity", label: "Battery Capacity", value: "6.0 kWh" },
      { id: "estimated_range", label: "Estimated Range", value: "145 km" },
      { id: "charging", label: "Charging Type", value: "AC Type-2 Fast Charge" },
      { id: "max_power", label: "Maximum Charging Power", value: "3.3 kW" },
      { id: "drivetrain", label: "Drivetrain", value: "Mid-Drive Electric" },
      { id: "energy_intelligence", label: "VoltOps Compatibility", value: "Express Courier & Range-Aware Dispatch" },
    ],
    hotspots: [
      { id: "battery", label: "Battery", title: "6.0 kWh Core Module", description: "High-density frame-integrated battery supporting 145 km illustrative courier shifts.", localPosition: [0, 0.62, 0.08] },
      { id: "charging_port", label: "Charging Port", title: "Type-2 Inlet", description: "3.3 kW onboard charger scheduling turnaround top-ups between express dispatches.", localPosition: [-0.22, 0.98, 0.16] },
      { id: "wheels", label: "Wheels", title: "Mid-Drive & Regen", description: "17-inch sport tires with balanced mid-chassis weight distribution.", localPosition: [0, 0.38, 1.02] },
      { id: "energy", label: "Energy", title: "Dispatch Optimization", description: "Accounts for traffic speed multipliers when assigning express delivery windows.", localPosition: [0, 1.18, 0.54] },
    ],
  },
  {
    key: "auto",
    shortLabel: "AUTO",
    categoryName: "Electric Auto",
    vehicleName: "VoltOps Trike EV-Auto",
    vehicleType: "Electric Three-Wheeler Auto",
    glbAsset: "/assets/vehicles/voltops-ev-auto.glb",
    fallbackSvg: "/assets/vehicles/voltops-ev-auto.svg",
    cameraDistance: 5.2,
    cameraHeight: 1.65,
    modelScale: 1.1,
    specs: [
      { id: "vehicle_category", label: "Vehicle Category", value: "Electric Auto" },
      { id: "vehicle_name", label: "Vehicle Name", value: "VoltOps Trike EV-Auto" },
      { id: "vehicle_type", label: "Vehicle Type", value: "Electric Three-Wheeler Auto" },
      { id: "battery_capacity", label: "Battery Capacity", value: "10.5 kWh" },
      { id: "estimated_range", label: "Estimated Range", value: "160 km" },
      { id: "charging", label: "Charging Type", value: "AC Standard / Fast Depot Charge" },
      { id: "max_power", label: "Maximum Charging Power", value: "6.6 kW" },
      { id: "drivetrain", label: "Drivetrain", value: "Direct Rear-Axle Electric" },
      { id: "energy_intelligence", label: "VoltOps Compatibility", value: "Payload & Depot Power-Cap Scheduling" },
    ],
    hotspots: [
      { id: "battery", label: "Battery", title: "10.5 kWh Underfloor Pack", description: "Ruggedized LFP battery beneath cabin deck engineered for dense urban routes.", localPosition: [0, 0.28, -0.25] },
      { id: "charging_port", label: "Charging Port", title: "6.6 kW AC Charge Port", description: "Scheduled automatically during solar or off-peak tariff hours at regional micro-depots.", localPosition: [-0.66, 0.62, 0.18] },
      { id: "wheels", label: "Wheels", title: "3-Wheel Trike Chassis", description: "Tight turning-radius single front steering fork with dual rear drive wheels.", localPosition: [0, 0.28, 1.04] },
      { id: "energy", label: "Energy", title: "Canopy & Route Modeling", description: "Balances passenger/cargo load impact against real-time depot kW ceilings.", localPosition: [0, 1.76, -0.12] },
    ],
  },
  {
    key: "lorry",
    shortLabel: "LORRY",
    categoryName: "Electric Lorry",
    vehicleName: "VoltOps Heavy E-Lorry",
    vehicleType: "Electric Commercial Delivery Truck",
    glbAsset: "/assets/vehicles/voltops-ev-lorry.glb",
    fallbackSvg: "/assets/vehicles/voltops-ev-lorry.svg",
    cameraDistance: 6.9,
    cameraHeight: 2.05,
    modelScale: 0.92,
    specs: [
      { id: "vehicle_category", label: "Vehicle Category", value: "Electric Lorry" },
      { id: "vehicle_name", label: "Vehicle Name", value: "VoltOps Heavy E-Lorry" },
      { id: "vehicle_type", label: "Vehicle Type", value: "Electric Commercial Delivery Truck" },
      { id: "battery_capacity", label: "Battery Capacity", value: "180 kWh" },
      { id: "estimated_range", label: "Estimated Range", value: "260 km" },
      { id: "charging", label: "Charging Type", value: "CCS2 High-Power DC Fast" },
      { id: "max_power", label: "Maximum Charging Power", value: "150 kW" },
      { id: "drivetrain", label: "Drivetrain", value: "Heavy E-Axle Electric" },
      { id: "energy_intelligence", label: "VoltOps Compatibility", value: "CP-SAT Demand Charge & Transformer Shield" },
    ],
    hotspots: [
      { id: "battery", label: "Battery", title: "180 kWh Dual Rail Packs", description: "Split chassis-mounted HV battery racks optimized for heavy commercial freight windows.", localPosition: [-0.7, 0.44, -0.05] },
      { id: "charging_port", label: "Charging Port", title: "150 kW CCS2 DC Port", description: "Coordinated across high-power depot bays to avoid demand charge spikes.", localPosition: [-0.8, 0.78, 1.05] },
      { id: "wheels", label: "Wheels", title: "Heavy Commercial E-Axle", description: "High-torque regenerative rear e-axle engineered for stop-start freight corridors.", localPosition: [-0.8, 0.38, 1.46] },
      { id: "energy", label: "Energy", title: "Depot Load Governance", description: "Respects strict kW/kVA transformer limits when multiple lorries charge overnight.", localPosition: [0, 1.88, 1.4] },
    ],
  },
];

export function getVehicleProfile(key: VehicleCategoryKey): VehicleCategoryProfile {
  return VEHICLE_CATEGORIES.find((v) => v.key === key) ?? VEHICLE_CATEGORIES[0];
}
