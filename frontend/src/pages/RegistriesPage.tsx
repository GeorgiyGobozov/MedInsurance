/** Payment registries: build from approved claims, advance status, export to Excel. */

import { useCallback, useEffect, useState, type FormEvent } from "react";

import { isRequestCanceled } from "@/api/cancel";
import { getApiErrorMessage } from "@/api/client";
import { fetchOrganizations } from "@/api/organizations";
import {
  changeRegistryStatus,
  createRegistry,
  downloadRegistry,
  fetchRegistries,
} from "@/api/registries";
import {
  formatDate,
  formatDateTime,
  formatMoney,
  PAYMENT_TYPE_LABELS,
  REGISTRY_STATUS_LABELS,
} from "@/auth/roles";
import { EmptyState } from "@/shared/EmptyState";
import { Icon } from "@/shared/Icon";
import { Modal } from "@/shared/Modal";
import { StatusBadge } from "@/shared/StatusBadge";
import type {
  MedicalOrganization,
  Page,
  PaymentType,
  Registry,
  RegistryStatus,
} from "@/types";

const todayIso = (): string => new Date().toISOString().slice(0, 10);
const monthStartIso = (): string => {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), 1).toISOString().slice(0, 10);
};

interface RegistryFormProps {
  organizations: MedicalOrganization[];
  onClose: () => void;
  onCreated: () => void;
}

function RegistryForm({ organizations, onClose, onCreated }: RegistryFormProps): JSX.Element {
  const [organizationId, setOrganizationId] = useState<string>(
    organizations[0] ? String(organizations[0].id) : "",
  );
  const [paymentType, setPaymentType] = useState<PaymentType>("ACTUAL");
  const [periodStart, setPeriodStart] = useState<string>(monthStartIso());
  const [periodEnd, setPeriodEnd] = useState<string>(todayIso());
  const [comment, setComment] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    setError(null);
    if (organizationId === "") {
      setError("Выберите медицинскую организацию");
      return;
    }
    if (periodEnd < periodStart) {
      setError("Дата окончания не может быть раньше даты начала");
      return;
    }

    setSubmitting(true);
    try {
      await createRegistry({
        medical_organization_id: Number(organizationId),
        payment_type: paymentType,
        period_start: periodStart,
        period_end: periodEnd,
        comment: comment.trim() === "" ? null : comment.trim(),
      });
      onCreated();
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось сформировать реестр"));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal title="Новый реестр оплаты" onClose={onClose}>
      {error ? (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      ) : null}

      <form className="form" onSubmit={handleSubmit}>
        <p className="muted">
          В реестр попадут заявки в статусе «Одобрена к оплате» по выбранной клинике, типу
          оплаты и периоду согласования. Каждая заявка включается только в один реестр.
        </p>

        <label className="field">
          <span>Медицинская организация</span>
          <select
            value={organizationId}
            required
            onChange={(event) => setOrganizationId(event.target.value)}
          >
            <option value="">Выберите клинику</option>
            {organizations.map((organization) => (
              <option key={organization.id} value={organization.id}>
                {organization.name}
              </option>
            ))}
          </select>
        </label>

        <div className="form-row">
          <label className="field">
            <span>Тип оплаты</span>
            <select
              value={paymentType}
              onChange={(event) => setPaymentType(event.target.value as PaymentType)}
            >
              <option value="ACTUAL">Фактовая</option>
              <option value="ADVANCE">Авансовая</option>
            </select>
          </label>

          <label className="field">
            <span>Период с</span>
            <input
              type="date"
              value={periodStart}
              required
              onChange={(event) => setPeriodStart(event.target.value)}
            />
          </label>

          <label className="field">
            <span>Период по</span>
            <input
              type="date"
              value={periodEnd}
              required
              onChange={(event) => setPeriodEnd(event.target.value)}
            />
          </label>
        </div>

        <label className="field">
          <span>Комментарий</span>
          <textarea
            value={comment}
            rows={2}
            maxLength={2000}
            onChange={(event) => setComment(event.target.value)}
          />
        </label>

        <div className="form-actions">
          <button type="submit" className="button button--primary" disabled={submitting}>
            {submitting ? "Формируем…" : "Сформировать реестр"}
          </button>
          <button type="button" className="button" onClick={onClose}>
            Отмена
          </button>
        </div>
      </form>
    </Modal>
  );
}

export function RegistriesPage(): JSX.Element {
  const [data, setData] = useState<Page<Registry> | null>(null);
  const [organizations, setOrganizations] = useState<MedicalOrganization[]>([]);
  const [page, setPage] = useState<number>(1);
  const [status, setStatus] = useState<RegistryStatus | "">("");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState<number>(0);
  const [formOpen, setFormOpen] = useState<boolean>(false);
  const [expanded, setExpanded] = useState<number | null>(null);

  const load = useCallback(
    async (signal: AbortSignal): Promise<void> => {
      setLoading(true);
      setError(null);
      try {
        const [registryPage, organizationList] = await Promise.all([
          fetchRegistries(
            { page, size: 10, status: status === "" ? undefined : status },
            signal,
          ),
          fetchOrganizations(signal, true),
        ]);
        setData(registryPage);
        setOrganizations(organizationList);
      } catch (caught) {
        if (isRequestCanceled(caught) || signal.aborted) {
          return;
        }
        setError(getApiErrorMessage(caught, "Не удалось загрузить реестры"));
      } finally {
        if (!signal.aborted) {
          setLoading(false);
        }
      }
    },
    [page, status],
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load, reloadKey]);

  const advance = async (registry: Registry, target: RegistryStatus): Promise<void> => {
    try {
      await changeRegistryStatus(registry.id, target);
      setReloadKey((current) => current + 1);
    } catch (caught) {
      setError(getApiErrorMessage(caught, "Не удалось изменить статус реестра"));
    }
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Реестры оплаты</h1>
          <p className="muted">
            Реестр объединяет одобренные заявки клиники и выгружается в Excel для расчётов.
          </p>
        </div>
        <button
          type="button"
          className="button button--primary"
          onClick={() => setFormOpen(true)}
        >
          <Icon name="plus" size={16} />
          Новый реестр
        </button>
      </header>

      <div className="toolbar">
        <label className="field field--inline">
          <span>Статус</span>
          <select
            value={status}
            onChange={(event) => {
              setStatus(event.target.value as RegistryStatus | "");
              setPage(1);
            }}
          >
            <option value="">Все</option>
            {(Object.keys(REGISTRY_STATUS_LABELS) as RegistryStatus[]).map((option) => (
              <option key={option} value={option}>
                {REGISTRY_STATUS_LABELS[option]}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error ? (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="page-loader">Загружаем реестры…</div>
      ) : data && data.items.length > 0 ? (
        <>
          <div className="registry-list">
            {data.items.map((registry) => (
              <article key={registry.id} className="card registry-card">
                <header className="registry-head">
                  <div>
                    <div className="registry-title">
                      <span className="mono">{registry.number}</span>
                      <StatusBadge status={registry.status} />
                    </div>
                    <p className="muted">
                      {registry.medical_organization?.name ?? "Клиника"} ·{" "}
                      {PAYMENT_TYPE_LABELS[registry.payment_type]} оплата ·{" "}
                      {formatDate(registry.period_start)} — {formatDate(registry.period_end)}
                    </p>
                  </div>
                  <div className="registry-sum">
                    <span className="muted">Итого</span>
                    <strong>{formatMoney(registry.total_amount)}</strong>
                  </div>
                </header>

                <div className="registry-meta">
                  <span>Позиций: {registry.payments.length}</span>
                  <span>Создан: {formatDateTime(registry.created_at)}</span>
                  {registry.created_by ? <span>Автор: {registry.created_by.full_name}</span> : null}
                </div>

                {expanded === registry.id ? (
                  <div className="table-wrap">
                    <table className="table table--compact">
                      <thead>
                        <tr>
                          <th>Заявка</th>
                          <th>Пациент</th>
                          <th>Сумма</th>
                          <th>Статус платежа</th>
                        </tr>
                      </thead>
                      <tbody>
                        {registry.payments.map((payment) => (
                          <tr key={payment.id}>
                            <td className="mono">{payment.claim_number ?? `#${payment.claim_id}`}</td>
                            <td>{payment.patient_name ?? "—"}</td>
                            <td>{formatMoney(payment.amount)}</td>
                            <td>{payment.status}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : null}

                <div className="card-actions">
                  <button
                    type="button"
                    className="button button--ghost"
                    onClick={() => setExpanded(expanded === registry.id ? null : registry.id)}
                  >
                    {expanded === registry.id ? "Свернуть" : "Состав реестра"}
                  </button>
                  <button
                    type="button"
                    className="button button--ghost"
                    onClick={() => void downloadRegistry(registry.id, registry.number)}
                  >
                    <Icon name="download" size={16} />
                    Excel
                  </button>
                  {registry.status === "DRAFT" ? (
                    <button
                      type="button"
                      className="button"
                      onClick={() => void advance(registry, "SENT")}
                    >
                      Отправить в клинику
                    </button>
                  ) : null}
                  {registry.status !== "PAID" ? (
                    <button
                      type="button"
                      className="button button--primary"
                      onClick={() => void advance(registry, "PAID")}
                    >
                      Отметить оплаченным
                    </button>
                  ) : null}
                </div>
              </article>
            ))}
          </div>

          <div className="pagination">
            <span className="muted">
              Всего {data.total} · страница {data.page} из {Math.max(1, data.pages)}
            </span>
            <div className="pagination-actions">
              <button
                type="button"
                className="button"
                disabled={page <= 1}
                onClick={() => setPage((current) => Math.max(1, current - 1))}
              >
                Назад
              </button>
              <button
                type="button"
                className="button"
                disabled={page >= data.pages}
                onClick={() => setPage((current) => current + 1)}
              >
                Вперёд
              </button>
            </div>
          </div>
        </>
      ) : (
        <EmptyState
          title="Реестров пока нет"
          description="Сформируйте реестр из заявок, одобренных к оплате."
        >
          <button
            type="button"
            className="button button--primary"
            onClick={() => setFormOpen(true)}
          >
            Сформировать реестр
          </button>
        </EmptyState>
      )}

      {formOpen ? (
        <RegistryForm
          organizations={organizations}
          onClose={() => setFormOpen(false)}
          onCreated={() => {
            setFormOpen(false);
            setReloadKey((current) => current + 1);
          }}
        />
      ) : null}
    </div>
  );
}
