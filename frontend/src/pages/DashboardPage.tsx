/** Role-aware landing page with KPI cards, quick actions and the latest claims. */

import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { fetchMyClaims } from "@/api/claims";
import { isRequestCanceled } from "@/api/cancel";
import { getApiErrorMessage } from "@/api/client";
import { fetchDashboardSummary } from "@/api/reports";
import { useAuth } from "@/auth/context";
import { CLAIM_STATUS_LABELS, formatDateTime, formatMoney, ROLE_LABELS } from "@/auth/roles";
import { Icon, type IconName } from "@/shared/Icon";
import { SectionCard, StatCard } from "@/shared/StatCard";
import { StatusBadge } from "@/shared/StatusBadge";
import type { Claim, DashboardSummary, Role } from "@/types";

interface Shortcut {
  to: string;
  label: string;
  description: string;
  icon: IconName;
  roles: Role[];
}

const SHORTCUTS: Shortcut[] = [
  {
    to: "/claims/new",
    label: "Создать заявку",
    description: "Опишите услугу и приложите документы",
    icon: "plus",
    roles: ["patient"],
  },
  {
    to: "/claims",
    label: "Мои заявки",
    description: "Статусы и история рассмотрения",
    icon: "claims",
    roles: ["patient"],
  },
  {
    to: "/claims?scope=operator",
    label: "Очередь проверки",
    description: "Заявки, ожидающие проверки полиса",
    icon: "shield",
    roles: ["operator", "admin"],
  },
  {
    to: "/claims?scope=doctor",
    label: "Медицинская экспертиза",
    description: "Заявки после проверки полиса",
    icon: "clock",
    roles: ["doctor", "admin"],
  },
  {
    to: "/claims?scope=finance",
    label: "Финансовое согласование",
    description: "Одобренные заявки к расчёту суммы",
    icon: "wallet",
    roles: ["financier", "admin"],
  },
  {
    to: "/registries",
    label: "Реестры оплаты",
    description: "Формирование и экспорт реестров",
    icon: "registry",
    roles: ["financier", "admin"],
  },
  {
    to: "/reports",
    label: "Аналитика",
    description: "Сводные показатели по заявкам",
    icon: "chart",
    roles: ["admin", "operator", "doctor", "financier"],
  },
  {
    to: "/policies",
    label: "Справочник полисов",
    description: "Действующие полисы и лимиты",
    icon: "shield",
    roles: ["admin", "operator"],
  },
];

const WORKFLOW = [
  { title: "Заявка", text: "Пациент заполняет данные и отправляет заявку." },
  { title: "Проверка полиса", text: "Оператор подтверждает действие полиса и лимиты." },
  { title: "Медицинская экспертиза", text: "Врач-эксперт выносит заключение." },
  { title: "Оплата", text: "Финансист согласует сумму и реестр клиники." },
];

export function DashboardPage(): JSX.Element {
  const { user } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [myClaims, setMyClaims] = useState<Claim[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const load = useCallback(
    async (signal: AbortSignal): Promise<void> => {
      if (!user) {
        return;
      }
      setLoading(true);
      setError(null);
      try {
        if (user.role === "patient") {
          const page = await fetchMyClaims({ size: 6 }, signal);
          setMyClaims(page.items);
        } else {
          setSummary(await fetchDashboardSummary(signal));
        }
      } catch (caught) {
        if (isRequestCanceled(caught) || signal.aborted) {
          return;
        }
        setError(getApiErrorMessage(caught, "Не удалось загрузить показатели"));
      } finally {
        if (!signal.aborted) {
          setLoading(false);
        }
      }
    },
    [user],
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  if (!user) {
    return <div className="page-loader">Загружаем профиль…</div>;
  }

  const shortcuts = SHORTCUTS.filter((item) => item.roles.includes(user.role));
  const recent = summary?.recent_claims ?? myClaims.map((claim) => ({
    id: claim.id,
    number: claim.number,
    status: claim.status,
    patient_name: claim.author?.full_name ?? user.full_name,
    service_description: claim.service_description,
    created_at: claim.created_at,
  }));

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <p className="eyebrow">{ROLE_LABELS[user.role]}</p>
          <h1>Здравствуйте, {user.full_name.split(" ")[1] ?? user.full_name}</h1>
          <p className="muted">
            {user.role === "patient"
              ? "Здесь собраны ваши заявки и статус их рассмотрения."
              : "Оперативная сводка по заявкам и очереди вашей роли."}
          </p>
        </div>
        {shortcuts[0] ? (
          <Link className="button button--primary" to={shortcuts[0].to}>
            <Icon name={shortcuts[0].icon} size={17} />
            {shortcuts[0].label}
          </Link>
        ) : null}
      </header>

      {error ? (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      ) : null}

      {loading ? <div className="page-loader">Загружаем данные…</div> : null}

      {user.role === "patient" ? (
        <div className="stats-grid">
          <StatCard label="Всего заявок" value={String(myClaims.length)} icon="claims" />
          <StatCard
            label="В работе"
            value={String(
              myClaims.filter((claim) =>
                ["SUBMITTED", "POLICY_CHECK_OK", "MEDICAL_REVIEW", "APPROVED", "FINANCE_REVIEW"].includes(
                  claim.status,
                ),
              ).length,
            )}
            icon="clock"
          />
          <StatCard
            label="Оплачено"
            value={String(myClaims.filter((claim) => claim.status === "PAID").length)}
            icon="wallet"
            tone="success"
          />
          <StatCard
            label="Одобренная сумма"
            value={formatMoney(
              myClaims.reduce((sum, claim) => sum + Number(claim.approved_amount ?? 0), 0),
            )}
            icon="chart"
          />
        </div>
      ) : null}

      {summary ? (
        <div className="stats-grid">
          <StatCard label="Всего заявок" value={String(summary.total_claims)} icon="claims" />
          <StatCard label="В работе" value={String(summary.active_claims)} icon="clock" tone="warning" />
          <StatCard label="Оплачено" value={String(summary.paid_claims)} icon="wallet" tone="success" />
          <StatCard
            label="Сумма к оплате"
            value={formatMoney(summary.approved_amount)}
            hint={summary.average_review_hours ? `Среднее рассмотрение: ${summary.average_review_hours} ч` : undefined}
            icon="chart"
          />
        </div>
      ) : null}

      <div className="dashboard-grid">
        <SectionCard title="Быстрые действия" description="Переходы в разделы вашей роли">
          <div className="shortcut-grid">
            {shortcuts.map((shortcut) => (
              <Link key={shortcut.to} to={shortcut.to} className="shortcut">
                <span className="shortcut-icon">
                  <Icon name={shortcut.icon} size={19} />
                </span>
                <span>
                  <strong>{shortcut.label}</strong>
                  <small>{shortcut.description}</small>
                </span>
                <Icon name="arrow-right" size={16} />
              </Link>
            ))}
          </div>
        </SectionCard>

        <SectionCard title="Как проходит заявка" description="Единый процесс для всех участников">
          <ol className="workflow">
            {WORKFLOW.map((step, index) => (
              <li key={step.title}>
                <span className="workflow-index">{index + 1}</span>
                <div>
                  <strong>{step.title}</strong>
                  <p className="muted">{step.text}</p>
                </div>
              </li>
            ))}
          </ol>
        </SectionCard>
      </div>

      <SectionCard
        title={user.role === "patient" ? "Последние заявки" : "Последние поступления"}
        description="Откройте заявку, чтобы увидеть документы и историю"
        actions={
          <Link className="button button--ghost" to="/claims">
            Все заявки
            <Icon name="arrow-right" size={16} />
          </Link>
        }
      >
        {recent.length === 0 ? (
          <p className="muted">Заявок пока нет.</p>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Номер</th>
                  <th>Статус</th>
                  <th>Пациент</th>
                  <th>Услуга</th>
                  <th>Создана</th>
                  <th aria-label="Действия" />
                </tr>
              </thead>
              <tbody>
                {recent.map((claim) => (
                  <tr key={claim.id}>
                    <td className="mono">
                      <Link to={`/claims/${claim.id}`}>{claim.number}</Link>
                    </td>
                    <td>
                      <StatusBadge status={claim.status} />
                    </td>
                    <td>{claim.patient_name ?? "—"}</td>
                    <td className="cell-ellipsis" title={claim.service_description ?? ""}>
                      {claim.service_description ?? "—"}
                    </td>
                    <td>{formatDateTime(claim.created_at)}</td>
                    <td className="cell-actions">
                      <Link className="button button--ghost" to={`/claims/${claim.id}`}>
                        Открыть
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>

      <div className="status-legend">
        {(["DRAFT", "SUBMITTED", "POLICY_CHECK_OK", "MEDICAL_REVIEW", "APPROVED", "FINANCE_REVIEW", "PAID"] as const).map(
          (status) => (
            <span key={status} className="status-legend-item">
              <StatusBadge status={status} />
              <span>{CLAIM_STATUS_LABELS[status]}</span>
            </span>
          ),
        )}
      </div>
    </div>
  );
}
