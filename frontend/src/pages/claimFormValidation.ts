/** Значения и проверки формы черновика заявки (вынесены для тестов). */

export interface ClaimFormValues {
  policyId: string;
  service: string;
  diagnosis: string;
  amount: string;
  comment: string;
}

export type ClaimFormErrors = Partial<Record<"service" | "amount", string>>;

export const EMPTY_CLAIM_FORM: ClaimFormValues = {
  policyId: "",
  service: "",
  diagnosis: "",
  amount: "",
  comment: "",
};

/**
 * Проверяет поля формы черновика.
 *
 * Правила совпадают с ограничениями backend: описание услуги не короче 5 символов,
 * сумма — неотрицательное число (пустая сумма допустима).
 */
export function validateClaimForm(values: ClaimFormValues): ClaimFormErrors {
  const errors: ClaimFormErrors = {};

  if (values.service.trim().length < 5) {
    errors.service = "Опишите услугу (минимум 5 символов)";
  }

  if (values.amount.trim() !== "") {
    const amount = Number(values.amount);
    if (Number.isNaN(amount) || amount < 0) {
      errors.amount = "Сумма должна быть неотрицательным числом";
    }
  }

  return errors;
}
