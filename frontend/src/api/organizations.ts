/** Medical organization directory API. */

import { api } from "@/api/client";
import type { MedicalOrganization, MedicalOrganizationPayload } from "@/types";

export async function fetchOrganizations(
  signal?: AbortSignal,
  includeInactive = false,
): Promise<MedicalOrganization[]> {
  const { data } = await api.get<MedicalOrganization[]>("/organizations", {
    params: { include_inactive: includeInactive },
    signal,
  });
  return data;
}

export async function createOrganization(
  payload: MedicalOrganizationPayload,
): Promise<MedicalOrganization> {
  const { data } = await api.post<MedicalOrganization>("/organizations", payload);
  return data;
}

export async function updateOrganization(
  id: number,
  payload: MedicalOrganizationPayload,
): Promise<MedicalOrganization> {
  const { data } = await api.put<MedicalOrganization>(`/organizations/${id}`, payload);
  return data;
}
