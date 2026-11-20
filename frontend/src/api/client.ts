/** Axios instance with JWT injection and a single place for unauthorised handling. */

import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";

import type { ApiErrorBody } from "@/types";

export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

const TOKEN_STORAGE_KEY = "medinsurance.access_token";

/** Event fired when the backend rejects the stored token. */
export const UNAUTHORIZED_EVENT = "medinsurance:unauthorized";

// Токен живёт в sessionStorage: вкладки не делят сессию, а закрытие вкладки её завершает.
export function getStoredToken(): string | null {
  return window.sessionStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token === null) {
    window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    return;
  }
  window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 15_000,
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    if (error.response?.status === 401 && getStoredToken()) {
      setStoredToken(null);
      window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
    }
    return Promise.reject(error);
  },
);

/** Turn an unknown axios/react error into a human readable Russian message. */
export function getApiErrorMessage(error: unknown, fallback = "Не удалось выполнить запрос"): string {
  if (axios.isAxiosError<ApiErrorBody>(error)) {
    const body = error.response?.data;
    if (body?.detail) {
      if (typeof body.detail === "string") {
        return body.detail;
      }
      // FastAPI validation errors come as a list of {loc, msg}.
      return body.detail
        .map((item) => {
          const field = item.loc.filter((part) => part !== "body").join(".");
          return field ? `${field}: ${item.msg}` : item.msg;
        })
        .join("; ");
    }
    if (error.code === "ECONNABORTED") {
      return "Сервер не ответил вовремя. Повторите попытку.";
    }
    if (!error.response) {
      return `Нет соединения с API (${API_BASE_URL}). Проверьте, запущен ли backend.`;
    }
    return `${fallback} (HTTP ${error.response.status})`;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return fallback;
}
