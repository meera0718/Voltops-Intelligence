import { create } from "zustand";
import { DEMO_ORGANIZATIONS } from "@/services/demo-data";
import type { Organization } from "@/types";

interface OrganizationState {
  organizations: Organization[];
  selectedOrganizationId: string;
  setSelectedOrganizationId: (id: string) => void;
  updateOrganization: (id: string, patch: Partial<Organization>) => void;
}

export const useOrganizationStore = create<OrganizationState>((set) => ({
  organizations: DEMO_ORGANIZATIONS,
  selectedOrganizationId: DEMO_ORGANIZATIONS[0].id,
  setSelectedOrganizationId: (id) => set({ selectedOrganizationId: id }),
  updateOrganization: (id, patch) =>
    set((state) => ({
      organizations: state.organizations.map((org) => (org.id === id ? { ...org, ...patch } : org)),
    })),
}));
