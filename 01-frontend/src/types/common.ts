export type DataOrigin = "DEMO" | "SIMULATED" | "API";

export interface Organization {
  id: string;
  name: string;
  slug: string;
  currency: string;
  timezone: string;
  plan: "Enterprise" | "Growth";
}

export interface UserAccount {
  id: string;
  name: string;
  email: string;
  role: "Admin" | "Fleet Manager" | "Energy Engineer" | "Dispatcher" | "Viewer";
  organizationId: string;
  assignedDepotIds: string[];
  status: "active" | "invited" | "disabled";
  lastActiveAt: string;
}

export interface ApiEnvelope<T> {
  data: T;
  origin: DataOrigin;
  timestamp: string;
  notice?: string;
}
