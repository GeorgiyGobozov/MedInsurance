/** Analytics: KPI summary, status distribution and program breakdown. */

import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { isRequestCanceled } from "@/api/cancel";
import { getApiErrorMessage } from "@/api/client";
import { fetchDashboardSummary } from "@/api/reports";
import { CLAIM_STATUS_LABELS, formatDateTime, formatMoney } from "@/auth/roles";
import { SectionCard, StatCard } from "@/shared/StatCard";
import { StatusBadge } from "@/shared/StatusBadge";
import type { DashboardSummary } from "@/types";

export function ReportsPage(): JSX.Element {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (signal: AbortSignal): Promise<void> => {
    setLoading(true);
    setError(null);
    try {
      setSummary(await fetchDashboardSummary(signal));
    } catch (caught) {
      if (isRequestCanceled(caught) || signal.aborted) {
        return;
      }
      setError(getApiErrorMessage(caught, "Не удалось загрузить аналитику"));
    } finally {
      if (!signal.aborted) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load]);

  if (loading) {
    return <div className="page-loader">Считаем показатели…</div>;
  }

  if (!summary) {
    return (
      <div className="page">
        <div className="alert alert--error">{error ?? "Данные недоступны"}</div>
      </div>
    );
  }

  const maxStatus = Math.max(1, ...summary.by_status.map((item) => item.count));
  const maxProgram = Math.max(1, ...summary.by_program.map((item) => item.claims));
  const conversion = summary.total_claims
    ? Math.round((summary.paid_claims / summary.total_claims) * 100)
    : 0;

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Аналитика</h1>
          <p className="muted">
            Сводные показатели по обработке заявок, суммам и срокам рассмотрения.
          </p>
        </div>
      </header>

      {error ? <div className="alert alert--error">{error}</div> : null}

      <div className="stats-grid">
        <StatCard label="Всего заявок" value={String(summary.total_claims)} icon="claims" />
        <StatCard label="В работе" value={String(summary.active_claims)} icon="clock" tone="warning" />
        <StatCard label="Оплачено заявок" value={String(summary.paid_claims)} icon="wallet" tone="success" hint={`${conversion}% от всех`} />
        <StatCard label="Отклонено" value={String(summary.rejected_claims)} icon="close" tone="danger" />
        <StatCard label="Сумма к оплате" value={formatMoney(summary.approved_amount)} icon="chart" />
        <StatCard label="Оплачено, сумма" value={formatMoney(summary.paid_amount)} icon="wallet" tone="success" />
        <StatCard
          label="Среднее рассмотрение"
          value={summary.average_review_hours !== null ? `${summary.average_review_hours} ч` : "—"}
          icon="clock"
        />
      </div>

      <div className="reports-grid">
        <SectionCard title="Распределение по статусам" description="Текущее состояние всех заявок">
          {summary.by_status.length === 0 ? (
            <p className="muted">Данных пока нет.</p>
          ) : (
            <ul className="bar-list">
              {summary.by_status.map((item) => (
                <li key={item.status} className="bar-row">
                  <span className="bar-label">
                    <StatusBadge status={item.status} />
                  </span>
                  <span className="bar-track">
                    <span
                      className="bar-fill"
                      style={{ width: `${Math.round((item.count / maxStatus) * 100)}%` }}
                    />
                  </span>
                  <span className="bar-value">{item.count}</span>
                </li>
              ))}
            </ul>
          )}
        </SectionCard>

        <SectionCard title="Программы ДМС" description="Заявки и одобренные суммы по программам">
          {summary.by_program.length === 0 ? (
            <p className="muted">Данных пока нет.</p>
          ) : (
            <ul className="bar-list">
              {summary.by_program.map((item) => (
                <li key={item.program} className="bar-row bar-row--wide">
                  <span className="bar-label">{item.program}</span>
                  <span className="bar-track">
                    <span
                      className="bar-fill bar-fill--accent"
                      style={{ width: `${Math.round((item.claims / maxProgram) * 100)}%` }}
                    />
                  </span>
                  <span className="bar-value">{item.claims}</span>
                  <span className="bar-amount">{formatMoney(item.approved_amount)}</span>
                </li>
              ))}
            </ul>
          )}
        </SectionCard>
      </div>

      <SectionCard
        title="Последние заявки"
        description="Откройте карточку, чтобы увидеть детали"
        actions={
          <Link className="button button--ghost" to="/claims">
            Все заявки
          </Link>
        }
      >
        {summary.recent_claims.length === 0 ? (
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
                </tr>
              </thead>
              <tbody>
                {summary.recent_claims.map((claim) => (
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
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>

      <div className="status-legend">
        {summary.by_status.map((item) => (
          <span key={item.status} className="status-legend-item">
            <StatusBadge status={item.status} />
            <span>
              {CLAIM_STATUS_LABELS[item.status]} — {item.count}
            </span>
          </span>
        ))}
      </div>
    </div>
  );
}
