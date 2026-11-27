/** Policy catalogue API calls. */

import { api } from "@/api/client";
import type { Page, Policy, PolicyPayload, PolicyStatus } from "@/types";

export interface PolicyFilters {
  page?: number;
  size?: number;
  search?: string;
  status?: PolicyStatus;
  patient_id?: number;
  include_deleted?: boolean;
}

export async function fetchPolicies(
  filters: PolicyFilters = {},
  signal?: AbortSignal,
): Promise<Page<Policy>> {
  const { data } = await api.get<Page<Policy>>("/policies", { params: filters, signal });
  return data;
}

/** Policies of the authenticated patient (used by the claim form). */
export async function fetchMyPolicies(signal?: AbortSignal): Promise<Page<Policy>> {
  const { data } = await api.get<Page<Policy>>("/policies/mine", {
    params: { size: 100 },
    signal,
  });
  return data;
}

export async function createPolicy(payload: PolicyPayload): Promise<Policy> {
  const { data } = await api.post<Policy>("/policies", payload);
  return data;
}

export async function updatePolicy(id: number, payload: Partial<PolicyPayload>): Promise<Policy> {
  const { data } = await api.patch<Policy>(`/policies/${id}`, payload);
  return data;
}

export async function deletePolicy(id: number): Promise<void> {
  await api.delete(`/policies/${id}`);
}
