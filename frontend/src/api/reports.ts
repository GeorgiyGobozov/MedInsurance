/** Dashboard reports API. */

import { api } from "@/api/client";
import type { DashboardSummary } from "@/types";

export async function fetchDashboardSummary(signal?: AbortSignal): Promise<DashboardSummary> {
  const { data } = await api.get<DashboardSummary>("/reports/summary", { signal });
  return data;
}
