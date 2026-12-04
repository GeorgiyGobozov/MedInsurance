import { describe, expect, it } from "vitest";

import { EMPTY_CLAIM_FORM, validateClaimForm, type ClaimFormValues } from "@/pages/claimFormValidation";

function form(overrides: Partial<ClaimFormValues> = {}): ClaimFormValues {
  return { ...EMPTY_CLAIM_FORM, service: "Консультация кардиолога", ...overrides };
}

describe("validateClaimForm", () => {
  it("пропускает корректную форму", () => {
    expect(validateClaimForm(form())).toEqual({});
  });

  it("требует описание услуги не короче 5 символов", () => {
    expect(validateClaimForm(form({ service: "" })).service).toBeDefined();
    expect(validateClaimForm(form({ service: "МРТ" })).service).toBe("Опишите услугу (минимум 5 символов)");
  });

  it("принимает услугу ровно из 5 символов", () => {
    expect(validateClaimForm(form({ service: "Приём" })).service).toBeUndefined();
  });

  it("отклоняет отрицательную сумму", () => {
    expect(validateClaimForm(form({ amount: "-1" })).amount).toBe("Сумма должна быть неотрицательным числом");
  });

  it("отклоняет нечисловую сумму", () => {
    expect(validateClaimForm(form({ amount: "много" })).amount).toBeDefined();
  });

  it("принимает пустую и нулевую сумму", () => {
    expect(validateClaimForm(form({ amount: "" })).amount).toBeUndefined();
    expect(validateClaimForm(form({ amount: "0" })).amount).toBeUndefined();
    expect(validateClaimForm(form({ amount: "4500.50" })).amount).toBeUndefined();
  });
});
