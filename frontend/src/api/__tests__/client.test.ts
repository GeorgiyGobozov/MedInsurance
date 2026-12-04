import { AxiosError } from "axios";
import { describe, expect, it } from "vitest";

import { getApiErrorMessage } from "@/api/client";

function apiError(status: number, data: unknown, code = "ERR_BAD_REQUEST"): AxiosError {
  const response = {
    data,
    status,
    statusText: "",
    headers: {},
    config: {},
  };
  return new AxiosError("Request failed", code, undefined, undefined, response as never);
}

describe("getApiErrorMessage", () => {
  it("возвращает текст detail для 401", () => {
    const error = apiError(401, { detail: "Неверный email или пароль", code: "invalid_credentials" });
    expect(getApiErrorMessage(error)).toBe("Неверный email или пароль");
  });

  it("возвращает текст detail для 403", () => {
    const error = apiError(403, { detail: "Недостаточно прав", code: "permission_denied" });
    expect(getApiErrorMessage(error)).toBe("Недостаточно прав");
  });

  it("возвращает текст detail для 404", () => {
    const error = apiError(404, { detail: "Заявка не найдена", code: "not_found" });
    expect(getApiErrorMessage(error)).toBe("Заявка не найдена");
  });

  it("возвращает текст detail для 409", () => {
    const error = apiError(409, { detail: "Номер полиса уже существует", code: "policy_number_exists" });
    expect(getApiErrorMessage(error)).toBe("Номер полиса уже существует");
  });

  it("склеивает ошибки полей для 422", () => {
    const error = apiError(422, {
      detail: [
        { loc: ["body", "email"], msg: "value is not a valid email address" },
        { loc: ["body", "password"], msg: "too short" },
      ],
    });

    expect(getApiErrorMessage(error)).toBe("email: value is not a valid email address; password: too short");
  });

  it("сообщает об отсутствии сети, если ответа нет", () => {
    const error = new AxiosError("Network Error", "ERR_NETWORK");

    expect(getApiErrorMessage(error)).toContain("Нет соединения с API");
  });

  it("сообщает о таймауте", () => {
    const error = new AxiosError("timeout of 15000ms exceeded", "ECONNABORTED");

    expect(getApiErrorMessage(error)).toBe("Сервер не ответил вовремя. Повторите попытку.");
  });

  it("использует fallback для неизвестной ошибки", () => {
    expect(getApiErrorMessage(null, "Не удалось выполнить")).toBe("Не удалось выполнить");
  });

  it("показывает сообщение обычной ошибки", () => {
    expect(getApiErrorMessage(new Error("Что-то сломалось"))).toBe("Что-то сломалось");
  });
});
