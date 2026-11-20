/** Compact KPI tile used on the dashboard and analytics screens. */

import type { ReactNode } from "react";

import { Icon, type IconName } from "@/shared/Icon";

interface StatCardProps {
  label: string;
  value: string;
  hint?: string;
  icon: IconName;
  tone?: "default" | "success" | "warning" | "danger";
}

export function StatCard({ label, value, hint, icon, tone = "default" }: StatCardProps): JSX.Element {
  return (
    <article className={`stat-card stat-card--${tone}`}>
      <div className="stat-icon">
        <Icon name={icon} size={19} />
      </div>
      <div>
        <div className="stat-label">{label}</div>
        <div className="stat-value">{value}</div>
        {hint ? <div className="stat-hint">{hint}</div> : null}
      </div>
    </article>
  );
}

interface SectionCardProps {
  title: string;
  description?: string;
  actions?: ReactNode;
  children: ReactNode;
}

export function SectionCard({ title, description, actions, children }: SectionCardProps): JSX.Element {
  return (
    <section className="card">
      <header className="card-header">
        <div>
          <h2>{title}</h2>
          {description ? <p className="muted">{description}</p> : null}
        </div>
        {actions ? <div className="card-header-actions">{actions}</div> : null}
      </header>
      {children}
    </section>
  );
}
