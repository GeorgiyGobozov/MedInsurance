import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ProtectedRoute } from "@/auth/ProtectedRoute";
import type { Role, User } from "@/types";

const auth = vi.hoisted(() => ({ user: null as unknown }));

vi.mock("@/auth/context", () => ({
  useAuth: () => ({
    user: auth.user,
    loading: false,
    signIn: vi.fn(),
    signOut: vi.fn(),
    refresh: vi.fn(),
  }),
}));

const makeUser = (role: Role): User => ({
  id: 1,
  email: "user@example.com",
  full_name: "Тестов Тест Тестович",
  role,
  is_active: true,
  created_at: "2026-10-17T00:00:00Z",
});

function renderAt(path: string): void {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/login" element={<div>login-page</div>} />
        <Route path="/dashboard" element={<div>dashboard-page</div>} />
        <Route element={<ProtectedRoute />}>
          <Route path="/claims" element={<div>claims-page</div>} />
        </Route>
        <Route
          path="/admin-only"
          element={
            <ProtectedRoute roles={["admin"]}>
              <div>admin-page</div>
            </ProtectedRoute>
          }
        />
      </Routes>
    </MemoryRouter>,
  );
}

describe("ProtectedRoute", () => {
  beforeEach(() => {
    auth.user = null;
  });

  it("гостя перенаправляет на страницу входа", () => {
    renderAt("/claims");

    expect(screen.getByText("login-page")).toBeInTheDocument();
    expect(screen.queryByText("claims-page")).not.toBeInTheDocument();
  });

  it("показывает 403, если роли нет доступа", () => {
    auth.user = makeUser("patient");

    renderAt("/admin-only");

    expect(screen.getByText(/403 · Доступ запрещён/)).toBeInTheDocument();
    expect(screen.queryByText("admin-page")).not.toBeInTheDocument();
  });

  it("рендерит содержимое для разрешённой роли", () => {
    auth.user = makeUser("admin");

    renderAt("/admin-only");

    expect(screen.getByText("admin-page")).toBeInTheDocument();
  });

  it("пускает любую авторизованную роль в раздел без ограничений", () => {
    auth.user = makeUser("doctor");

    renderAt("/claims");

    expect(screen.getByText("claims-page")).toBeInTheDocument();
  });
});
