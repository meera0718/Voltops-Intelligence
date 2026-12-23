export type OrderStatus =
  | "pending"
  | "assigned"
  | "in_progress"
  | "completed"
  | "failed"
  | "cancelled";

export type OrderPriority = "low" | "normal" | "high" | "rush";

export interface OrderLocation {
  label: string;
  address: string;
  lat: number;
  lng: number;
  isSimulated: boolean;
}

export interface DeliveryOrder {
  id: string;
  orderNumber: string;
  organizationId: string;
  depotId: string;
  customerName: string;
  pickup: OrderLocation;
  destination: OrderLocation;
  distanceKm: number;
  payloadKg: number;
  priority: OrderPriority;
  windowStart: string;
  windowEnd: string;
  assignedVehicleId: string | null;
  status: OrderStatus;
  estimatedEnergyKwh: number;
  createdAt: string;
}
