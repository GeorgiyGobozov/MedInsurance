/** Payment registry API. */

import { api } from "@/api/client";
import type { Page, Registry, RegistryPayload, RegistryStatus } from "@/types";

export interface RegistryFilters {
  page?: number;
  size?: number;
  status?: RegistryStatus;
  medical_organization_id?: number;
}

export async function fetchRegistries(
  filters: RegistryFilters = {},
  signal?: AbortSignal,
): Promise<Page<Registry>> {
  const { data } = await api.get<Page<Registry>>("/registries", { params: filters, signal });
  return data;
}

export async function createRegistry(payload: RegistryPayload): Promise<Registry> {
  const { data } = await api.post<Registry>("/registries", payload);
  return data;
}

export async function changeRegistryStatus(
  id: number,
  target: RegistryStatus,
): Promise<Registry> {
  const { data } = await api.post<Registry>(`/registries/${id}/status`, null, {
    params: { target },
  });
  return data;
}

export async function downloadRegistry(id: number, number: string): Promise<void> {
  const response = await api.get<Blob>(`/registries/${id}/export`, { responseType: "blob" });
  const url = URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${number}.xlsx`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
