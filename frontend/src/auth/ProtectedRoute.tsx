/** Route guards: authentication and role-based access. */

import type { ReactNode } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuth } from "@/auth/context";
import { ROLE_LABELS } from "@/auth/roles";
import type { Role } from "@/types";

interface ProtectedRouteProps {
  roles?: Role[];
  children?: ReactNode;
}

export function ProtectedRoute({ roles, children }: ProtectedRouteProps): JSX.Element {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="page-loader" role="status">
        Проверяем сессию…
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (roles && roles.length > 0 && !roles.includes(user.role)) {
    const allowed = roles.map((role) => ROLE_LABELS[role]).join(", ");
    return (
      <div className="forbidden">
        <h1>403 · Доступ запрещён</h1>
        <p>
          Раздел доступен только ролям: <strong>{allowed}</strong>. Ваша роль —{" "}
          <strong>{ROLE_LABELS[user.role]}</strong>.
        </p>
      </div>
    );
  }

  return <>{children ?? <Outlet />}</>;
}

export function PublicOnlyRoute({ children }: { children: ReactNode }): JSX.Element {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="page-loader" role="status">
        Проверяем сессию…
      </div>
    );
  }

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
}
