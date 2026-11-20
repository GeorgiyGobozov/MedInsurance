/** Coloured status pill used across tables and detail cards. */

import {
  CLAIM_STATUS_LABELS,
  PAYMENT_STATUS_LABELS,
  POLICY_STATUS_LABELS,
  REGISTRY_STATUS_LABELS,
} from "@/auth/roles";
import type { ClaimStatus, PaymentStatus, PolicyStatus, RegistryStatus } from "@/types";

type KnownStatus = ClaimStatus | PolicyStatus | RegistryStatus | PaymentStatus;

interface StatusBadgeProps {
  status: KnownStatus;
  size?: "default" | "large";
}

const LABELS: Record<string, string> = {
  ...CLAIM_STATUS_LABELS,
  ...POLICY_STATUS_LABELS,
  ...REGISTRY_STATUS_LABELS,
  ...PAYMENT_STATUS_LABELS,
};

export function StatusBadge({ status, size = "default" }: StatusBadgeProps): JSX.Element {
  const className = size === "large" ? "badge badge--large" : "badge";
  return (
    <span className={className} data-status={status}>
      {LABELS[status] ?? status}
    </span>
  );
}
