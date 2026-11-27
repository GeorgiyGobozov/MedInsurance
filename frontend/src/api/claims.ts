/** Claim API calls: list, draft, workflow transitions and documents. */

import { api } from "@/api/client";
import type {
  Claim,
  ClaimDetail,
  ClaimFile,
  ClaimPayload,
  ClaimStatus,
  Page,
  PaymentType,
} from "@/types";

export interface ClaimFilters {
  page?: number;
  size?: number;
  status?: ClaimStatus;
  search?: string;
  scope?: "operator" | "doctor" | "finance";
}

export async function fetchClaims(filters: ClaimFilters = {}, signal?: AbortSignal): Promise<Page<Claim>> {
  const { data } = await api.get<Page<Claim>>("/claims", { params: filters, signal });
  return data;
}

export async function fetchMyClaims(filters: ClaimFilters = {}, signal?: AbortSignal): Promise<Page<Claim>> {
  const { data } = await api.get<Page<Claim>>("/claims", {
    params: { ...filters, mine: true },
    signal,
  });
  return data;
}

export async function fetchClaim(id: number, signal?: AbortSignal): Promise<ClaimDetail> {
  const { data } = await api.get<ClaimDetail>(`/claims/${id}`, { signal });
  return data;
}

export async function createClaim(payload: ClaimPayload): Promise<ClaimDetail> {
  const { data } = await api.post<ClaimDetail>("/claims", payload);
  return data;
}

export async function updateClaim(id: number, payload: Partial<ClaimPayload>): Promise<ClaimDetail> {
  const { data } = await api.patch<ClaimDetail>(`/claims/${id}`, payload);
  return data;
}

export async function submitClaim(id: number): Promise<ClaimDetail> {
  const { data } = await api.post<ClaimDetail>(`/claims/${id}/submit`);
  return data;
}

export async function policyCheck(
  id: number,
  approved: boolean,
  comment: string,
): Promise<ClaimDetail> {
  const { data } = await api.post<ClaimDetail>(`/claims/${id}/policy-check`, { approved, comment });
  return data;
}

export async function startMedicalReview(id: number): Promise<ClaimDetail> {
  const { data } = await api.post<ClaimDetail>(`/claims/${id}/medical-review`);
  return data;
}

export interface MedicalDecisionPayload {
  decision: "APPROVED" | "REJECTED";
  comment: string;
  approved_amount?: string | null;
}

export async function medicalDecision(
  id: number,
  payload: MedicalDecisionPayload,
): Promise<ClaimDetail> {
  const { data } = await api.post<ClaimDetail>(`/claims/${id}/medical-decision`, payload);
  return data;
}

export async function startFinanceReview(id: number, comment: string): Promise<ClaimDetail> {
  const { data } = await api.post<ClaimDetail>(`/claims/${id}/finance-start`, { comment });
  return data;
}

export interface FinanceDecisionPayload {
  decision: "APPROVED" | "REJECTED";
  payment_type?: PaymentType;
  approved_amount?: string;
  comment: string;
}

export async function financeDecision(
  id: number,
  payload: FinanceDecisionPayload,
): Promise<ClaimDetail> {
  const { data } = await api.post<ClaimDetail>(`/claims/${id}/finance-decision`, payload);
  return data;
}

export async function addComment(id: number, detail: string): Promise<ClaimDetail> {
  const { data } = await api.post<ClaimDetail>(`/claims/${id}/comments`, { detail });
  return data;
}

export async function uploadClaimFile(id: number, file: File): Promise<ClaimFile> {
  const body = new FormData();
  body.append("file", file);
  const { data } = await api.post<ClaimFile>(`/claims/${id}/files`, body, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function deleteClaimFile(claimId: number, fileId: number): Promise<void> {
  await api.delete(`/claims/${claimId}/files/${fileId}`);
}

export async function downloadClaimFile(
  claimId: number,
  file: ClaimFile,
): Promise<void> {
  const response = await api.get<Blob>(`/claims/${claimId}/files/${file.id}/download`, {
    responseType: "blob",
  });
  const url = URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = file.original_name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
