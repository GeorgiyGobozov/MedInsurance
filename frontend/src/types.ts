/** Domain types mirroring the Pydantic schemas of the FastAPI backend. */

export type Role = "patient" | "operator" | "doctor" | "financier" | "admin";

export type PolicyStatus = "ACTIVE" | "EXPIRED" | "BLOCKED";

export type ClaimStatus =
  | "DRAFT"
  | "SUBMITTED"
  | "POLICY_CHECK_OK"
  | "MEDICAL_REVIEW"
  | "APPROVED"
  | "REJECTED"
  | "FINANCE_REVIEW"
  | "FINANCE_APPROVED"
  | "PAID";

export type ClaimHistoryAction = "STATUS_CHANGE" | "CREATED" | "UPDATED" | "COMMENT";

export type PaymentType = "ADVANCE" | "ACTUAL";

export type PaymentStatus = "PLANNED" | "SENT" | "PAID" | "CANCELED";

export type RegistryStatus = "DRAFT" | "SENT" | "PAID";

export interface UserShort {
  id: number;
  full_name: string;
  email: string;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export interface MedicalOrganization {
  id: number;
  name: string;
  inn: string | null;
  address: string | null;
  contact_email: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface MedicalOrganizationPayload {
  name: string;
  inn: string | null;
  address: string | null;
  contact_email: string | null;
  is_active: boolean;
}

export interface Policy {
  id: number;
  number: string;
  patient_id: number;
  patient: UserShort | null;
  program_name: string;
  insurance_company: string;
  valid_from: string;
  valid_to: string;
  coverage_limit: string;
  used_amount: string;
  remaining_limit: string;
  status: PolicyStatus;
  comment: string | null;
  created_at: string;
  updated_at: string;
}

export interface PolicyPayload {
  number: string;
  patient_id: number;
  program_name: string;
  insurance_company: string;
  valid_from: string;
  valid_to: string;
  coverage_limit: string;
  status: PolicyStatus;
  comment: string | null;
}

export interface ClaimFile {
  id: number;
  claim_id: number;
  original_name: string;
  content_type: string;
  size_bytes: number;
  uploaded_by_id: number;
  uploaded_by: UserShort | null;
  created_at: string;
}

export interface Claim {
  id: number;
  number: string;
  status: ClaimStatus;
  author_id: number;
  author: UserShort | null;
  policy: Policy | null;
  policy_id: number | null;
  medical_organization: MedicalOrganization | null;
  medical_organization_id: number | null;
  service_description: string | null;
  diagnosis: string | null;
  requested_amount: string | null;
  approved_amount: string | null;
  payment_type: PaymentType | null;
  assigned_operator_id: number | null;
  assigned_doctor_id: number | null;
  comment: string | null;
  submitted_at: string | null;
  policy_checked_at: string | null;
  medical_decision_at: string | null;
  financed_at: string | null;
  paid_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ClaimHistoryEntry {
  id: number;
  claim_id: number;
  user_id: number | null;
  from_status: ClaimStatus | null;
  to_status: ClaimStatus;
  action: ClaimHistoryAction;
  comment: string | null;
  created_at: string;
}

export interface ClaimDetail extends Claim {
  policy_check_comment: string | null;
  medical_comment: string | null;
  finance_comment: string | null;
  history: ClaimHistoryEntry[];
  files: ClaimFile[];
}

export interface ClaimPayload {
  policy_id: number | null;
  medical_organization_id: number | null;
  service_description: string | null;
  diagnosis: string | null;
  requested_amount: string | null;
  comment: string | null;
}

export interface Notification {
  id: number;
  claim_id: number | null;
  kind: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface Payment {
  id: number;
  claim_id: number;
  claim_number: string | null;
  patient_name: string | null;
  registry_id: number | null;
  payment_type: PaymentType;
  amount: string;
  status: PaymentStatus;
  paid_at: string | null;
  comment: string | null;
}

export interface Registry {
  id: number;
  number: string;
  medical_organization_id: number;
  medical_organization: MedicalOrganization | null;
  payment_type: PaymentType;
  period_start: string;
  period_end: string;
  status: RegistryStatus;
  total_amount: string;
  comment: string | null;
  created_by: UserShort | null;
  created_at: string;
  updated_at: string;
  payments: Payment[];
}

export interface RegistryPayload {
  medical_organization_id: number;
  payment_type: PaymentType;
  period_start: string;
  period_end: string;
  comment: string | null;
}

export interface StatusCount {
  status: ClaimStatus;
  count: number;
}

export interface ProgramSummary {
  program: string;
  claims: number;
  approved_amount: string;
}

export interface RecentClaim {
  id: number;
  number: string;
  status: ClaimStatus;
  patient_name: string | null;
  service_description: string | null;
  created_at: string;
}

export interface DashboardSummary {
  total_claims: number;
  active_claims: number;
  paid_claims: number;
  rejected_claims: number;
  approved_amount: string;
  paid_amount: string;
  average_review_hours: number | null;
  by_status: StatusCount[];
  by_program: ProgramSummary[];
  recent_claims: RecentClaim[];
}

/** Body of an error response produced by the backend exception handlers. */
export interface ApiErrorBody {
  detail?: string | Array<{ msg: string; loc: Array<string | number> }>;
  code?: string;
}
