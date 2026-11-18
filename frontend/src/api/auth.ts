/** Authentication API calls. */

import { api } from "@/api/client";
import type { Page, Role, TokenResponse, User } from "@/types";

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
  role?: Role;
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  // The backend follows the OAuth2 password flow, so the body is form-urlencoded.
  const body = new URLSearchParams({ username: email, password });
  const { data } = await api.post<TokenResponse>("/auth/login", body, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return data;
}

export async function register(payload: RegisterPayload): Promise<User> {
  const { data } = await api.post<User>("/auth/register", payload);
  return data;
}

export async function fetchMe(signal?: AbortSignal): Promise<User> {
  const { data } = await api.get<User>("/auth/me", { signal });
  return data;
}

export interface UserFilters {
  page?: number;
  size?: number;
  role?: Role;
  search?: string;
}

export async function fetchUsers(filters: UserFilters = {}, signal?: AbortSignal): Promise<Page<User>> {
  const { data } = await api.get<Page<User>>("/auth/users", { params: filters, signal });
  return data;
}

export async function createUser(payload: RegisterPayload & { role: Role }): Promise<User> {
  const { data } = await api.post<User>("/auth/users", payload);
  return data;
}

export async function setUserActive(id: number, isActive: boolean): Promise<User> {
  const { data } = await api.patch<User>(`/auth/users/${id}/active`, { is_active: isActive });
  return data;
}
