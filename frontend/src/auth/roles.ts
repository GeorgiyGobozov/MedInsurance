/** Role metadata shared by navigation, dashboards and badges. */

import type {
  ClaimHistoryAction,
  ClaimStatus,
  PaymentStatus,
  PaymentType,
  PolicyStatus,
  RegistryStatus,
  Role,
} from "@/types";

export const ROLE_LABELS: Record<Role, string> = {
  patient: "Пациент",
  operator: "Оператор",
  doctor: "Врач-эксперт",
  financier: "Финансист",
  admin: "Администратор",
};

/** Landing route after login, one per role. */
export const ROLE_HOME: Record<Role, string> = {
  patient: "/dashboard",
  operator: "/dashboard",
  doctor: "/dashboard",
  financier: "/dashboard",
  admin: "/dashboard",
};

export const CLAIM_STATUS_LABELS: Record<ClaimStatus, string> = {
  DRAFT: "Черновик",
  SUBMITTED: "На проверке полиса",
  POLICY_CHECK_OK: "Передана врачу",
  MEDICAL_REVIEW: "Медицинская экспертиза",
  APPROVED: "Одобрена",
  REJECTED: "Отклонена",
  FINANCE_REVIEW: "Финансовый анализ",
  FINANCE_APPROVED: "Одобрена к оплате",
  PAID: "Оплачена",
};

export const POLICY_STATUS_LABELS: Record<PolicyStatus, string> = {
  ACTIVE: "Действует",
  EXPIRED: "Истёк",
  BLOCKED: "Заблокирован",
};

export const PAYMENT_TYPE_LABELS: Record<PaymentType, string> = {
  ADVANCE: "Авансовая",
  ACTUAL: "Фактовая",
};

export const PAYMENT_STATUS_LABELS: Record<PaymentStatus, string> = {
  PLANNED: "Запланирована",
  SENT: "В реестре",
  PAID: "Оплачена",
  CANCELED: "Отменена",
};

export const REGISTRY_STATUS_LABELS: Record<RegistryStatus, string> = {
  DRAFT: "Черновик",
  SENT: "Отправлен",
  PAID: "Оплачен",
};

export const HISTORY_ACTION_LABELS: Record<ClaimHistoryAction, string> = {
  CREATED: "Создание заявки",
  UPDATED: "Изменение данных",
  STATUS_CHANGE: "Смена статуса",
  COMMENT: "Комментарий",
};

export function formatMoney(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  const numeric = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(numeric)) {
    return "—";
  }
  return new Intl.NumberFormat("ru-RU", {
    style: "currency",
    currency: "RUB",
    maximumFractionDigits: 2,
  }).format(numeric);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "—";
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return "—";
  }
  return parsed.toLocaleDateString("ru-RU");
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) {
    return "—";
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return "—";
  }
  return parsed.toLocaleString("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} Б`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} КБ`;
  }
  return `${(bytes / 1024 / 1024).toFixed(1)} МБ`;
}
