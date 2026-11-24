/** Application shell: role-aware navigation, page title and account controls. */

import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "@/auth/context";
import { ROLE_LABELS } from "@/auth/roles";
import { Icon, type IconName } from "@/shared/Icon";
import { NotificationBell } from "@/shared/NotificationBell";
import type { Role } from "@/types";

interface NavItem {
  to: string;
  label: string;
  icon: IconName;
  roles?: Role[];
  end?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/dashboard", label: "Рабочий стол", icon: "dashboard" },
  { to: "/claims", label: "Заявки", icon: "claims" },
  { to: "/claims/new", label: "Новая заявка", icon: "plus", roles: ["patient"], end: true },
  { to: "/policies", label: "Полисы", icon: "shield", roles: ["admin", "operator"] },
  { to: "/registries", label: "Реестры", icon: "registry", roles: ["admin", "financier"] },
  {
    to: "/reports",
    label: "Аналитика",
    icon: "chart",
    roles: ["admin", "operator", "doctor", "financier"],
  },
  { to: "/organizations", label: "Клиники", icon: "building", roles: ["admin"] },
  { to: "/users", label: "Пользователи", icon: "users", roles: ["admin"] },
];

const PAGE_TITLES: Array<{ match: RegExp; title: string }> = [
  { match: /^\/dashboard/, title: "Рабочий стол" },
  { match: /^\/claims\/new/, title: "Новая заявка" },
  { match: /^\/claims\/\d+\/edit/, title: "Редактирование заявки" },
  { match: /^\/claims\/\d+/, title: "Карточка заявки" },
  { match: /^\/claims/, title: "Заявки" },
  { match: /^\/policies/, title: "Полисы" },
  { match: /^\/registries/, title: "Реестры оплаты" },
  { match: /^\/reports/, title: "Аналитика" },
  { match: /^\/organizations/, title: "Медицинские организации" },
  { match: /^\/users/, title: "Пользователи" },
];

export function AppLayout(): JSX.Element {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState<boolean>(false);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  if (!user) {
    return <Outlet />;
  }

  const visibleItems = NAV_ITEMS.filter((item) => !item.roles || item.roles.includes(user.role));
  const pageTitle = PAGE_TITLES.find((entry) => entry.match.test(location.pathname))?.title ?? "MedInsurance";

  const handleSignOut = (): void => {
    signOut();
    navigate("/login", { replace: true });
  };

  const initials = user.full_name
    .split(" ")
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");

  return (
    <div className={menuOpen ? "app-shell app-shell--menu" : "app-shell"}>
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">
            <Icon name="shield" size={22} />
          </span>
          <div className="brand-text">
            <span className="brand-name">MedInsurance</span>
            <span className="brand-sub">ДМС · управление заявками</span>
          </div>
          <button
            type="button"
            className="icon-button sidebar-close"
            onClick={() => setMenuOpen(false)}
            aria-label="Закрыть меню"
          >
            <Icon name="close" size={19} />
          </button>
        </div>

        <nav className="nav" aria-label="Основная навигация">
          {visibleItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end ?? item.to === "/claims"}
              className={({ isActive }) => (isActive ? "nav-link nav-link--active" : "nav-link")}
            >
              <Icon name={item.icon} size={18} />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <div className="avatar" aria-hidden="true">
              {initials}
            </div>
            <div className="sidebar-user-meta">
              <span>{user.full_name}</span>
              <small>{ROLE_LABELS[user.role]}</small>
            </div>
          </div>
          <button type="button" className="nav-link nav-link--button" onClick={handleSignOut}>
            <Icon name="logout" size={18} />
            <span>Выйти</span>
          </button>
        </div>
      </aside>

      {menuOpen ? <button type="button" className="sidebar-backdrop" onClick={() => setMenuOpen(false)} /> : null}

      <div className="main-column">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="icon-button topbar-menu"
              onClick={() => setMenuOpen(true)}
              aria-label="Открыть меню"
            >
              <Icon name="menu" size={20} />
            </button>
            <h1 className="topbar-title">{pageTitle}</h1>
          </div>
          <div className="topbar-right">
            <span className="role-chip">{ROLE_LABELS[user.role]}</span>
            <NotificationBell />
            <div className="topbar-user">
              <div className="avatar avatar--small" aria-hidden="true">
                {initials}
              </div>
              <div className="topbar-user-meta">
                <span>{user.full_name}</span>
                <small>{user.email}</small>
              </div>
              <button type="button" className="icon-button" onClick={handleSignOut} aria-label="Выйти">
                <Icon name="logout" size={18} />
              </button>
            </div>
          </div>
        </header>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
