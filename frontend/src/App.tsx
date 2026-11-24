/** Routing: public auth pages plus the protected application shell with role guards. */

import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AuthProvider } from "@/auth/AuthContext";
import { ProtectedRoute, PublicOnlyRoute } from "@/auth/ProtectedRoute";
import { AppLayout } from "@/layout/AppLayout";
import { DashboardPage } from "@/pages/DashboardPage";
import { LoginPage } from "@/pages/LoginPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { ErrorBoundary } from "@/shared/ErrorBoundary";

// Heavy sections are split into separate chunks; auth and the dashboard stay in the main bundle.
const PoliciesPage = lazy(() =>
  import("@/pages/PoliciesPage").then((module) => ({ default: module.PoliciesPage })),
);
const ClaimsPage = lazy(() =>
  import("@/pages/ClaimsPage").then((module) => ({ default: module.ClaimsPage })),
);
const ClaimFormPage = lazy(() =>
  import("@/pages/ClaimFormPage").then((module) => ({ default: module.ClaimFormPage })),
);
const ClaimDetailPage = lazy(() =>
  import("@/pages/ClaimDetailPage").then((module) => ({ default: module.ClaimDetailPage })),
);
const RegistriesPage = lazy(() =>
  import("@/pages/RegistriesPage").then((module) => ({ default: module.RegistriesPage })),
);
const ReportsPage = lazy(() =>
  import("@/pages/ReportsPage").then((module) => ({ default: module.ReportsPage })),
);
const UsersPage = lazy(() =>
  import("@/pages/UsersPage").then((module) => ({ default: module.UsersPage })),
);
const OrganizationsPage = lazy(() =>
  import("@/pages/OrganizationsPage").then((module) => ({ default: module.OrganizationsPage })),
);

export function App(): JSX.Element {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ErrorBoundary>
          <Suspense
            fallback={
              <div className="page-loader" role="status">
                Загружаем раздел…
              </div>
            }
          >
            <Routes>
              <Route
                path="/login"
                element={
                  <PublicOnlyRoute>
                    <LoginPage />
                  </PublicOnlyRoute>
                }
              />
              <Route
                path="/register"
                element={
                  <PublicOnlyRoute>
                    <RegisterPage />
                  </PublicOnlyRoute>
                }
              />

              <Route element={<ProtectedRoute />}>
                <Route element={<AppLayout />}>
                  <Route path="/dashboard" element={<DashboardPage />} />
                  <Route path="/policies" element={<PoliciesPage />} />
                  <Route path="/claims" element={<ClaimsPage />} />
                  <Route path="/claims/new" element={<ClaimFormPage />} />
                  <Route path="/claims/:id/edit" element={<ClaimFormPage />} />
                  <Route path="/claims/:id" element={<ClaimDetailPage />} />
                  <Route
                    path="/registries"
                    element={
                      <ProtectedRoute roles={["admin", "financier"]}>
                        <RegistriesPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/reports"
                    element={
                      <ProtectedRoute roles={["admin", "operator", "doctor", "financier"]}>
                        <ReportsPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/organizations"
                    element={
                      <ProtectedRoute roles={["admin"]}>
                        <OrganizationsPage />
                      </ProtectedRoute>
                    }
                  />
                  <Route
                    path="/users"
                    element={
                      <ProtectedRoute roles={["admin"]}>
                        <UsersPage />
                      </ProtectedRoute>
                    }
                  />
                </Route>
              </Route>

              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </Suspense>
        </ErrorBoundary>
      </AuthProvider>
    </BrowserRouter>
  );
}
